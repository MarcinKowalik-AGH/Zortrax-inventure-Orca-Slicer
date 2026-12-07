#!/usr/bin/env python3
"""Build native Orca 2.5 presets from pinned M300 source snapshots."""
import json, copy, uuid, hashlib, re
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'sources/m300'
V='Zortrax Inventure'
MODES=['Single','Dual Multicolor','Dual Support']
M=[f'{V} {m} 0.4 nozzle' for m in MODES]
H=['0.08','0.10','0.15','0.20','0.25','0.30']
Q=['SuperDetail','Fine','Detail','Standard','Draft','SuperDraft']
SUP=[('Z-SUPPORT','PVA',220,True),('Z-SUPPORT Plus','PVA',220,True),('Z-SUPPORT Premium','BVOH',220,True),('Generic PVA','PVA',210,True),('Generic BVOH','BVOH',220,True),('Generic HIPS Support','HIPS',230,False)]
# R0.6 operator-selected experimental MVS ceilings, in mm^3/s.
# PLA/PETG/GLASS/ULTRAT/ABS/SEMIFLEX/Premium use the prior Z-Suite
# comparison and requested integer targets; other entries are conservative
# family estimates, not measured OEM hotend throughput.
MAX_FLOW = {
    'Generic ABS': 8,
    'Generic ASA': 8,
    'Generic PA': 6,
    'Generic PC': 6,
    'Generic PETG': 12,
    'Generic PLA': 14,
    'Generic TPU': 3,
    'Z-ABS 2': 8,
    'Z-ABS': 8,
    'Z-ASA Pro': 8,
    'Z-ESD': 8,
    'Z-FLEX': 3,
    'Z-GLASS': 12,
    'Z-HIPS': 6,
    'Z-NYLON': 6,
    'Z-PCABS': 6,
    'Z-PEEK': 1,
    'Z-PEI 1010': 1,
    'Z-PEI 9085': 1,
    'Z-PETG': 12,
    'Z-PHA': 8,
    'Z-PLA': 14,
    'Z-PLA Pro': 14,
    'Z-SEMIFLEX': 2,
    'Z-ULTRAT': 10,
    'Z-ULTRAT Plus': 10,
    'Z-SUPPORT': 4,
    'Z-SUPPORT Plus': 4,
    'Z-SUPPORT Premium': 8,
    'Generic PVA': 4,
    'Generic BVOH': 8,
    'Generic HIPS Support': 6,
}
# Round display/control quantities only. Do not round geometry, layer heights,
# distances, flow ratios, extrusion widths, tolerances or compensation curves.
INTEGER_PROCESS_SUFFIXES = ('_speed', '_acceleration', '_jerk', '_angle', '_time',
                            '_speed_delta', '_temperature_delta')
INTEGER_PROCESS_KEYS = {'default_acceleration','default_jerk','preheat_time',
                        'standby_temperature_delta','interlocking_orientation',
                        'infill_direction','solid_infill_direction','skirt_start_angle',
                        'wipe_tower_rotation_angle','lateral_lattice_angle_1','lateral_lattice_angle_2'}
def whole_quantity(value):
    if not isinstance(value,str):return value
    match=re.fullmatch(r'([+-]?(?:\d+(?:\.\d*)?|\.\d+))(%)?',value)
    if not match:return value
    rounded=int(Decimal(match[1]).to_integral_value(rounding=ROUND_HALF_UP))
    return str(rounded)+(match[2] or '')
def round_process_quantities(process):
    for k,v in process.items():
        # Some percentage speed/acceleration fields are relative, not mm/s.
        # Keep the percent suffix and never compare them to an absolute cap.
        if k in INTEGER_PROCESS_KEYS or k.endswith(INTEGER_PROCESS_SUFFIXES):
            if isinstance(v,list):process[k]=[whole_quantity(x) for x in v]
            else:process[k]=whole_quantity(v)
        elif isinstance(v,str) and re.fullmatch(r'[+-]?\d+(?:\.\d+)?%',v):
            process[k]=whole_quantity(v)
    return process
def read(p): return json.loads(p.read_text())
def uid(n): return str(uuid.uuid5(uuid.NAMESPACE_URL,'zortrax-inventure-r01/'+n))
def fname(n): return n+' @Zortrax Inventure 0.4'
HOST_BASELINE='c2931fafb7f95bde5fa8fa2f55552e4b62bce2fa'
CLEANING={'short':1,'full':2}
# Orca 2.5 stable uses 0 to mark an incompatible first-layer plate preset.
# Its Klipper writer skips initial bed heating. Other layers use 0.
UNHEATED_PLATE_PREVIEW_TEMP='1'
def change_gcode(cleaning):
    # Explicit targets: Orca 2.5.2 emits both second-layer targets even
    # with ooze prevention off, so R30 intentionally leaves scheduling to
    # this file. Keep outgoing nozzle hot until Klipper finishes its retract.
    return ('{if layer_num >= 0}\n'
            'M104 T{next_extruder} S{new_filament_temp}\n'
            'T{next_extruder} P'+str(CLEANING[cleaning])+'\n'
            '{if previous_extruder >= 0 and previous_extruder != next_extruder}\n'
            '{if layer_num == 0}\n'
            'M104 T{previous_extruder} S{first_layer_temperature[previous_extruder]-20}\n'
            '{else}\n'
            'M104 T{previous_extruder} S{nozzle_temperature[previous_extruder]-20}\n'
            '{endif}\n{endif}\n'
            '{else}\nT{next_extruder}\n{endif}\n')
def build(root,cleaning='short'):
    if cleaning not in CLEANING:raise ValueError('Choose short or full cleaning')
    root=Path(root); root.mkdir(parents=True,exist_ok=True)
    cat=dict(name=V,version='02.05.00.07',force_update='0',description='R0.6.0 experimental Inventure R30 Klipper profiles')
    for k in ('machine_model_list','machine_list','process_list','filament_list'): cat[k]=[]
    def write(p,o):
        p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+'\n')
    def add(group,folder,o):
        path=folder+'/'+o['name']+'.json'
        cat[group].append(dict(name=o['name'],sub_path=path)); write(root/V/path,o)
    base=read(next((SRC/'machine').glob('*.json')))
    proc=read(next((SRC/'process').glob('*.json')))
    materials=[read(p) for p in sorted((SRC/'filament').glob('*.json'))]
    assert len(materials)==26
    source_names=[f['name'].split(' @')[0] for f in materials]
    assert set(MAX_FLOW)==set(source_names)|{x[0] for x in SUP} and len(MAX_FLOW)==32
    def material(f,n,support=False,soluble=False):
        f=copy.deepcopy(f); f.update(name=fname(n),setting_id=uid(fname(n)),filament_id='I'+hashlib.sha256(n.encode()).hexdigest()[:11],filament_settings_id=[fname(n)],compatible_printers=M[1:] if support else M,filament_is_support=['1' if support else '0'],filament_soluble=['1' if soluble else '0'])
        too_hot=max(map(float,f['nozzle_temperature']+f['nozzle_temperature_initial_layer']))>270
        for k in f:
            if k.endswith('_plate_temp_initial_layer'):
                f[k]=['0' if too_hot else UNHEATED_PLATE_PREVIEW_TEMP]
            elif 'plate_temp' in k or 'bed_temperature' in k:
                f[k]=['0']
        t={'ABS':60,'ASA':60,'PETG':40,'PA':60,'PC':60,'HIPS':60}.get(f['filament_type'][0],0)
        f['chamber_temperature']=[str(t)]; f['activate_chamber_temp_control']=['1' if t else '0']
        f['filament_max_volumetric_speed']=[str(MAX_FLOW[n])]
        # Clean floating-point UI artifacts for fan percentages and speeds;
        # retain calibrated extrusion geometry and temperature settings.
        for k in ('fan_min_speed','fan_max_speed','overhang_fan_speed','slow_down_min_speed'):
            if k in f:f[k]=[whole_quantity(v) for v in f[k]]
        f['filament_notes']=['R0.6 experimental MVS %d mm3/s; nominal comparison/family target, not a physical hotend qualification. Verify head and cassette/spool limits. Provisional chamber. '%MAX_FLOW[n]+('Support candidate, unqualified.' if support else 'M300 0.4 material baseline.')]
        # Orca uses a bit mask, not a boolean: bit0 T0, bit1 T1.
        # The same material ID is deliberately retained across disjoint printer variants.
        f['compatible_printers']=[M[1]] if support else M[:2]
        f['filament_printable']=['0' if too_hot else '3']
        f['enable_pressure_advance']=['0']
        # Host owns nozzle switching, transport and cleaning; no extra ramming/idle setpoint.
        f['filament_change_length']=['0']; f['filament_change_length_nc']=['0']; f['idle_temperature']=['0']; f['filament_multitool_ramming']=['0']
        if too_hot:f['filament_notes'][0]+=' REFERENCE ONLY: exceeds provisional 270 C qualification ceiling.'
        add('filament_list','filament',f)
        s=copy.deepcopy(f)
        s['name']=f['name']+' [Dual Support]'
        s['setting_id']=uid(s['name']);s['filament_settings_id']=[s['name']]
        s['compatible_printers']=[M[2]]
        s['filament_printable']=['0' if too_hot else ('2' if support else '1')]
        add('filament_list','filament',s)
    for f,n in zip(materials,source_names): material(f,n)
    for n,t,temp,soluble in SUP:
        f=copy.deepcopy(next(f for f in materials if f['name'].startswith('Generic PLA @')))
        f.update(filament_type=[t],filament_vendor=['Zortrax' if n.startswith('Z-') else 'Generic'],nozzle_temperature=[str(temp)],nozzle_temperature_initial_layer=[str(temp)],nozzle_temperature_range_low=[str(temp-10)],nozzle_temperature_range_high=[str(temp+10)],filament_density=['1.2'],filament_max_volumetric_speed=['3'])
        material(f,n,True,soluble)
    for i,mode in enumerate(MODES):
        model=V+' '+mode; name=M[i]; dual=i>0
        default=([fname('Generic PLA')+' [Dual Support]',fname('Generic BVOH')+' [Dual Support]'] if i==2 else [fname('Generic PLA')]*(2 if dual else 1))
        add('machine_model_list','machine',dict(type='machine_model',name=model,model_id='INVENTURE_'+str(i),family=V,machine_tech='FFF',nozzle_diameter='0.4',default_materials=';'.join(dict.fromkeys(default)),bed_model='model/Inventure_visual_tray.stl',bed_texture='model/Inventure_tray.svg',hotend_model='',url='https://support.zortrax.com/inventure-specification/',default_bed_type='High Temp Plate'))
        m=copy.deepcopy(base)
        for k,val in m.items():
            if dual and isinstance(val,list) and len(val)==1 and k.startswith(('extruder_','nozzle_','printer_extruder_','default_nozzle_','retract','deretract','long_retract','wipe','z_hop','grab_length','travel_slope','physical_extruder_map','min_layer_height','max_layer_height')): m[k]=val*2
        # Invalid maps deliberately yield a rejected PRINT_START, not a motion command.
        # Orca placeholders are logical-filament indexed. Only 1:1 mapping is qualified.
        guard='{if size(filament_map)>1}INVALID{elsif filament_map[0]!=1}INVALID{else}0{endif}'
        start='G90\nM83\nPRINT_START TOOL='+guard+' T0_TEMP={first_layer_temperature[0]} CHAMBER_TEMP={overall_chamber_temperature} LOAD=1 PRIME=1 MESH=AUTO\n'
        if dual:
            guard='{if size(filament_map)>2}INVALID{elsif is_extruder_used[0] and filament_map[0]!=1}INVALID{elsif is_extruder_used[1] and filament_map[1]!=2}INVALID{else}{initial_tool}{endif}'
            start='G90\nM83\nPRINT_START TOOL='+guard+'{if is_extruder_used[0]} T0_TEMP={first_layer_temperature[0]}{endif}{if is_extruder_used[1]} T1_TEMP={first_layer_temperature[1]}{endif} CHAMBER_TEMP={overall_chamber_temperature} LOAD=1 PRIME=1 MESH=AUTO\n'
        m.update(name=name,printer_settings_id=name,printer_model=model,setting_id=uid(name),default_print_profile='0.20mm Standard @'+name,default_filament_profile=default,nozzle_diameter=['0.4']*(2 if dual else 1),physical_extruder_map=['0','1'] if dual else ['0'],printer_extruder_id=['1','2'] if dual else ['1'],extruder_offset=['0x0']*(2 if dual else 1),extruder_colour=['#3989CE','#D9A34E'] if dual else ['#3989CE'],printable_area=['12x5','125x5','125x125','12x125'],printable_height='130',bed_mesh_min='12,5',bed_mesh_max='125,125',best_object_pos='0.5,0.5',support_chamber_temp_control='1',single_extruder_multi_material='0',manual_filament_change='0',machine_start_gcode=start,machine_end_gcode='PRINT_END\n',machine_pause_gcode='PAUSE\n',file_start_gcode='; Inventure R0.6 '+mode+' experimental; host c2931fa or compatible; cleaning '+cleaning+'\n',layer_change_gcode='',change_filament_gcode=change_gcode(cleaning) if dual else '',retract_length_toolchange=['0']*(2 if dual else 1),retract_restart_extra_toolchange=['0']*(2 if dual else 1),printer_notes='Experimental slice-only; requires R30 lifecycle c2931fa or compatible (not older RC2). PRINT_START loads used cassette sources, prepares nozzles, chamber and prime lines. Host owns offsets, P1/P2 switching, stock and temperature readiness; file sets working/standby targets in safe order. Verify live envelope and 1:1 mapping.')
        # Orca also evaluates first-layer temperatures before each subsequent
        # object in sequential mode. Explicitly keep that bed target off.
        m.update(support_multi_bed_types='0',printing_by_object_gcode='M140 S0\n')
        for k in ('machine_max_acceleration_x','machine_max_acceleration_y','machine_max_acceleration_extruding','machine_max_acceleration_travel'): m[k]=['200','200']
        for k in ('machine_max_speed_x','machine_max_speed_y'): m[k]=['100','100']
        add('machine_list','machine',m)
        for h,q in zip(H,Q):
            p=copy.deepcopy(proc); n=h+'mm '+q+' @'+name
            p.update(name=n,setting_id=uid(n),compatible_printers=[name],layer_height=str(float(h)),initial_layer_print_height='0.2',filename_format='{input_filename_base}_Inventure_'+str(i)+'_'+h.replace('.','p')+'.gcode',enable_prime_tower='0',ooze_prevention='0',preheat_time='0',preheat_steps='1',flush_into_infill='0',flush_into_objects='0',flush_into_support='0',interlocking_beam='0',enable_support='1' if i==2 else '0',support_filament='2' if i==2 else '0',support_interface_filament='2' if i==2 else '0',support_interface_not_for_body='0',wall_filament='0',sparse_infill_filament='0',solid_infill_filament='0',default_acceleration='200',outer_wall_speed='20',inner_wall_speed='25',sparse_infill_speed='25',internal_solid_infill_speed='40',top_surface_speed='30',travel_speed='100',initial_layer_speed='10',initial_layer_infill_speed='10',support_speed='30',support_interface_speed='25',raft_layers='2')
            for k,val in p.items():
                if k.endswith('acceleration') and isinstance(val,str):
                    try:
                        if float(val)>200:p[k]='200'
                    except ValueError:pass
            # Remove source process identity/notes from M300; preserve the
            # actual process parameters and generated Inventure IDs.
            p['print_settings_id']=n
            p['notes']='R0.6 Inventure experimental. Integer speeds, accelerations and percentages; fractional geometry preserved.'
            round_process_quantities(p)
            add('process_list','process',p)
    import shutil
    model=root/V/'model'; model.mkdir(parents=True,exist_ok=True)
    for asset in ('Inventure_visual_tray.stl','Inventure_tray.svg'):
        shutil.copy2(ROOT/'assets'/asset,model/asset)
    write(root/(V+'.json'),cat)
    return cat
def validate(root,cat):
    root=Path(root); seen=set(); ids=set(); models={}; filaments={}; processes={}
    for k,n in [('machine_model_list',3),('machine_list',3),('process_list',18),('filament_list',64)]:
        assert len(cat[k])==n,k
        for e in cat[k]:
            f=read(root/V/e['sub_path']); assert f['name']==e['name'] and f['name'] not in seen; seen.add(f['name'])
            if 'setting_id' in f:
                assert f['setting_id'] not in ids; ids.add(f['setting_id'])
            if k=='filament_list':
                filaments[f['name']]=f
                material_name=f['name'].split(' @')[0]
                assert f['filament_max_volumetric_speed']==[str(MAX_FLOW[material_name])],f['name']
                expected='2' if f['filament_is_support']==['1'] else '1'
                if max(map(float,f['nozzle_temperature']+f['nozzle_temperature_initial_layer']))>270:expected='0'
                elif not f['name'].endswith(' [Dual Support]'):expected='3'
                assert f['filament_printable']==[expected],f['name']
                first_layer_temp='0' if expected=='0' else UNHEATED_PLATE_PREVIEW_TEMP
                assert f['hot_plate_temp_initial_layer']==[first_layer_temp]
                for key,val in f.items():
                    if key.endswith('_plate_temp_initial_layer'):
                        assert val==[first_layer_temp],(f['name'],key)
                    elif 'plate_temp' in key or 'bed_temperature' in key:
                        assert val==['0'],(f['name'],key)
                assert f['compatible_printers']==([M[2]] if f['name'].endswith(' [Dual Support]') else ([M[1]] if f['filament_is_support']==['1'] else M[:2]))
            if k=='machine_model_list':models[f['name']]=f
            if k=='process_list':
                processes[f['name']]=f
                assert round_process_quantities(copy.deepcopy(f))==f,f['name']
                assert f['print_settings_id']==f['name']
                assert f['layer_height'] in {str(float(h)) for h in H}
                assert f['initial_layer_print_height']=='0.2'
                for field in ('line_width','outer_wall_line_width','inner_wall_line_width','raft_contact_distance','support_object_xy_distance','resolution','slice_closing_radius'):
                    assert f[field]==read(next((SRC/'process').glob('*.json')))[field],(f['name'],field)
                assert f['enable_prime_tower']==f['ooze_prevention']==f['preheat_time']=='0'
            if k=='machine_list':
                assert all(x=='0.4' for x in f['nozzle_diameter'])
                assert f['gcode_flavor']=='klipper' and f['support_multi_bed_types']=='0'
                assert f['printing_by_object_gcode']=='M140 S0\n'
                count=1 if f['name']==M[0] else 2
                for field in ('nozzle_diameter','extruder_offset','min_layer_height','max_layer_height','retraction_length','retraction_speed','deretraction_speed','printer_extruder_id','physical_extruder_map','default_filament_profile'):
                    assert len(f[field])==count,(f['name'],field)
                assert f['physical_extruder_map']==[str(i) for i in range(count)]
                assert f['best_object_pos']=='0.5,0.5'
                assert all(x=='0x0' for x in f['extruder_offset'])
                assert 'PRINT_START' in f['machine_start_gcode'] and f['machine_end_gcode']=='PRINT_END\n'
                assert 'CHAMBER_TEMP={overall_chamber_temperature} LOAD=1 PRIME=1 MESH=AUTO' in f['machine_start_gcode']
                assert f['retract_length_toolchange']==['0']*count and f['retract_restart_extra_toolchange']==['0']*count
                assert f['change_filament_gcode'] in (change_gcode('short'),change_gcode('full')) if count==2 else f['change_filament_gcode']==''
            if k=='process_list' and 'Dual Support' in f['name']: assert f['support_filament']==f['support_interface_filament']=='2'
    for name,f in filaments.items():
        if name.endswith(' [Dual Support]'):
            base=filaments[name.removesuffix(' [Dual Support]')]
            assert base['filament_id']==f['filament_id']
            assert base['nozzle_temperature']==f['nozzle_temperature']
            assert base['filament_max_volumetric_speed']==f['filament_max_volumetric_speed']
    for e in cat['machine_list']:
        m=read(root/V/e['sub_path'])
        assert m['printer_model'] in models
        assert m['default_print_profile'] in processes
        assert all(m['name'] in filaments[n]['compatible_printers'] for n in m['default_filament_profile'])
    assert len({f['filament_id'] for f in filaments.values()})==32
    print('PASS: static catalog, masks, defaults, IDs, tool arrays, 64 flow values and integer process quantities')
if __name__=='__main__':
    import argparse
    a=argparse.ArgumentParser(); a.add_argument('--output',type=Path,default=ROOT/'profiles'); a.add_argument('--cleaning',choices=tuple(CLEANING),default='short'); args=a.parse_args()
    validate(args.output,build(args.output,args.cleaning))
