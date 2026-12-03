#!/usr/bin/env python3
"""Build native Orca 2.5 presets from pinned M300 source snapshots."""
import json, copy, uuid, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'sources/m300'
V='Zortrax Inventure'
MODES=['Single','Dual Multicolor','Dual Support']
M=[f'{V} {m} 0.4 nozzle' for m in MODES]
H=['0.08','0.10','0.15','0.20','0.25','0.30']
Q=['SuperDetail','Fine','Detail','Standard','Draft','SuperDraft']
SUP=[('Z-SUPPORT','PVA',220,True),('Z-SUPPORT Plus','PVA',220,True),('Z-SUPPORT Premium','BVOH',220,True),('Generic PVA','PVA',210,True),('Generic BVOH','BVOH',220,True),('Generic HIPS Support','HIPS',230,False)]
def read(p): return json.loads(p.read_text())
def uid(n): return str(uuid.uuid5(uuid.NAMESPACE_URL,'zortrax-inventure-r01/'+n))
def fname(n): return n+' @Zortrax Inventure 0.4'
def build(root):
    root=Path(root); root.mkdir(parents=True,exist_ok=True)
    cat=dict(name=V,version='02.05.00.02',force_update='0',description='R0.2 experimental Inventure R30 Klipper profiles')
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
    def material(f,n,support=False,soluble=False):
        f=copy.deepcopy(f); f.update(name=fname(n),setting_id=uid(fname(n)),filament_id='I'+hashlib.sha256(n.encode()).hexdigest()[:11],filament_settings_id=[fname(n)],compatible_printers=M[1:] if support else M,filament_is_support=['1' if support else '0'],filament_soluble=['1' if soluble else '0'])
        for k in f:
            if 'plate_temp' in k or 'bed_temperature' in k: f[k]=['0']
        t={'ABS':60,'ASA':60,'PETG':40,'PA':60,'PC':60,'HIPS':60}.get(f['filament_type'][0],0)
        f['chamber_temperature']=[str(t)]; f['activate_chamber_temp_control']=['1' if t else '0']
        f['filament_max_volumetric_speed']=[str(min(5,float(f['filament_max_volumetric_speed'][0])))]
        f['filament_notes']=['R0.1 experimental; verify head and spool limits; provisional chamber/flow. '+('Support candidate, unqualified.' if support else 'M300 0.4 material baseline.')]
        if max(map(float,f['nozzle_temperature']+f['nozzle_temperature_initial_layer']))>270:
            f['filament_printable']=['0']; f['filament_notes'][0]+=' REFERENCE ONLY: exceeds provisional 270 C qualification ceiling.'
        add('filament_list','filament',f)
    for f,n in zip(materials,source_names): material(f,n)
    for n,t,temp,soluble in SUP:
        f=copy.deepcopy(next(f for f in materials if f['name'].startswith('Generic PLA @')))
        f.update(filament_type=[t],filament_vendor=['Zortrax' if n.startswith('Z-') else 'Generic'],nozzle_temperature=[str(temp)],nozzle_temperature_initial_layer=[str(temp)],nozzle_temperature_range_low=[str(temp-10)],nozzle_temperature_range_high=[str(temp+10)],filament_density=['1.2'],filament_max_volumetric_speed=['3'])
        material(f,n,True,soluble)
    for i,mode in enumerate(MODES):
        model=V+' '+mode; name=M[i]; dual=i>0
        default=[fname('Generic PLA')]+([fname('Generic BVOH' if i==2 else 'Generic PLA')] if dual else [])
        add('machine_model_list','machine',dict(type='machine_model',name=model,model_id='INVENTURE_'+str(i),family=V,machine_tech='FFF',nozzle_diameter='0.4',default_materials=';'.join(dict.fromkeys(default)),bed_model='model/Inventure_visual_tray.stl',bed_texture='model/Inventure_tray.svg',hotend_model='',url='https://support.zortrax.com/inventure-specification/',default_bed_type='High Temp Plate'))
        m=copy.deepcopy(base)
        for k,val in m.items():
            if dual and isinstance(val,list) and len(val)==1 and k.startswith(('extruder_','nozzle_','printer_extruder_','default_nozzle_','retract','deretract','long_retract','wipe','z_hop','grab_length','travel_slope','physical_extruder_map')): m[k]=val*2
        start='G90\nM83\nPRINT_START TOOL=0 T0_TEMP={first_layer_temperature[0]} LOAD=0 MESH=AUTO\n'
        if dual: start='G90\nM83\nPRINT_START TOOL={initial_tool}{if is_extruder_used[0]} T0_TEMP={first_layer_temperature[0]}{endif}{if is_extruder_used[1]} T1_TEMP={first_layer_temperature[1]}{endif} LOAD=0 MESH=AUTO\n'
        m.update(name=name,printer_settings_id=name,printer_model=model,setting_id=uid(name),default_print_profile='0.20mm Standard @'+name,default_filament_profile=default,nozzle_diameter=['0.4']*(2 if dual else 1),physical_extruder_map=['0','1'] if dual else ['0'],printer_extruder_id=['1','2'] if dual else ['1'],extruder_offset=['0x0']*(2 if dual else 1),extruder_colour=['#3989CE','#D9A34E'] if dual else ['#3989CE'],printable_area=['12x5','125x5','125x125','12x125'],printable_height='130',bed_mesh_min='12,5',bed_mesh_max='125,125',support_chamber_temp_control='1',single_extruder_multi_material='0',manual_filament_change='0',machine_start_gcode=start,machine_end_gcode='PRINT_END\n',machine_pause_gcode='PAUSE\n',file_start_gcode='; Inventure R0.1 '+mode+' experimental\n',layer_change_gcode='',change_filament_gcode='',retract_length_toolchange=['0']*(2 if dual else 1),retract_restart_extra_toolchange=['0']*(2 if dual else 1),printer_notes='Experimental slice-only. R30 owns home, offsets, tool changes and purge. Verify live envelope and one-to-one logical/physical mapping.')
        for k in ('machine_max_acceleration_x','machine_max_acceleration_y','machine_max_acceleration_extruding','machine_max_acceleration_travel'): m[k]=['200','200']
        for k in ('machine_max_speed_x','machine_max_speed_y'): m[k]=['100','100']
        add('machine_list','machine',m)
        for h,q in zip(H,Q):
            p=copy.deepcopy(proc); n=h+'mm '+q+' @'+name
            p.update(name=n,setting_id=uid(n),compatible_printers=[name],layer_height=str(float(h)),initial_layer_print_height='0.2',filename_format='{input_filename_base}_Inventure_'+str(i)+'_'+h.replace('.','p')+'.gcode',enable_prime_tower='0',flush_into_infill='0',flush_into_objects='0',flush_into_support='0',interlocking_beam='0',enable_support='1' if i==2 else '0',support_filament='2' if i==2 else '0',support_interface_filament='2' if i==2 else '0',wall_filament='0',sparse_infill_filament='0',solid_infill_filament='0',default_acceleration='200',outer_wall_speed='20',inner_wall_speed='25',sparse_infill_speed='25',internal_solid_infill_speed='40',top_surface_speed='30',travel_speed='100',initial_layer_speed='10',initial_layer_infill_speed='10',support_speed='30',support_interface_speed='25',raft_layers='2')
            for k,val in p.items():
                if k.endswith('acceleration') and isinstance(val,str):
                    try:
                        if float(val)>200:p[k]='200'
                    except ValueError:pass
            add('process_list','process',p)
    import shutil
    model=root/V/'model'; model.mkdir(parents=True,exist_ok=True)
    for asset in ('Inventure_visual_tray.stl','Inventure_tray.svg'):
        shutil.copy2(ROOT/'assets'/asset,model/asset)
    write(root/(V+'.json'),cat)
    return cat
def validate(root,cat):
    root=Path(root); seen=set(); ids=set()
    for k,n in [('machine_model_list',3),('machine_list',3),('process_list',18),('filament_list',32)]:
        assert len(cat[k])==n,k
        for e in cat[k]:
            f=read(root/V/e['sub_path']); assert f['name']==e['name'] and f['name'] not in seen; seen.add(f['name'])
            if 'setting_id' in f:
                assert f['setting_id'] not in ids; ids.add(f['setting_id'])
            if k=='filament_list': assert all(all(float(x)==0 for x in val) for key,val in f.items() if 'plate_temp' in key)
            if k=='machine_list':
                assert all(x=='0.4' for x in f['nozzle_diameter'])
                assert all(x=='0x0' for x in f['extruder_offset'])
                assert 'PRINT_START' in f['machine_start_gcode'] and f['machine_end_gcode']=='PRINT_END\n'
            if k=='process_list' and 'Dual Support' in f['name']: assert f['support_filament']==f['support_interface_filament']=='2'
    print('PASS: static catalog checks only')
if __name__=='__main__':
    import argparse
    a=argparse.ArgumentParser(); a.add_argument('--output',type=Path,default=ROOT/'profiles'); args=a.parse_args()
    validate(args.output,build(args.output))
