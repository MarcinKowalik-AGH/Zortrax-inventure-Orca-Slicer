#!/usr/bin/env python3
"""Actual Orca 2.5.2 smoke slicing; exact pinned R30 parser accepts output.
No host connection, no physical motion. Do not send these G-codes to hardware.
"""
import argparse,hashlib,json,os,re,struct,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from tools.generate import build,validate,V,MAX_FLOW
from r30_parser import parser,lifecycle
def solid(path,overhang=False):
    # Extrude a connected 2D x/z polygon along y; watertight test geometry.
    poly=[(0,0),(8,0),(8,8),(20,8),(20,11),(0,11)] if overhang else [(0,0),(10,0),(10,10),(0,10)]
    tris=[(0,1,2),(0,2,5),(2,3,4),(2,4,5)] if overhang else [(0,1,2),(0,2,3)]
    def v(i,y):return (poly[i][0],y,poly[i][1])
    facets=[]
    for a,b,c in tris:facets.extend([(v(a,0),v(b,0),v(c,0)),(v(c,10),v(b,10),v(a,10))])
    for i in range(len(poly)):
        j=(i+1)%len(poly);facets.extend([(v(i,0),v(i,10),v(j,10)),(v(i,0),v(j,10),v(j,0))])
    path.write_bytes(b'Inventure synthetic test geometry'.ljust(80,b' ')+struct.pack('<I',len(facets))+b''.join(struct.pack('<12fH',0,0,0,*a,*b,*c,0) for a,b,c in facets))
def run():
    ap=argparse.ArgumentParser();ap.add_argument('--orca',required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    source=out/'profiles';cat=build(source);validate(source,cat)
    full=out/'profiles_full';validate(full,build(full,'full'))
    def p(name,group):return source/V/group/(name+'.json')
    cube=out/'cube.stl';other=out/'cube2.stl';over=out/'overhang.stl';solid(cube);solid(other);solid(over,True)
    base=' @Zortrax Inventure 0.4'
    cases=[
        ('single','Single',['Generic PLA'+base],[cube],'1',(0,)),
        ('sequential','Single',['Generic PLA'+base],[cube,other],'1,1',(0,)),
        ('multi','Dual Multicolor',['Generic PLA'+base,'Z-PLA'+base],[cube,other],'1,2',(0,1)),
        ('t1_only','Dual Multicolor',['Generic PLA'+base,'Z-PLA'+base],[cube],'2',(1,)),
        ('multi_full','Dual Multicolor',['Generic PLA'+base,'Z-PLA'+base],[cube,other],'1,2',(0,1)),
        ('chamber','Single',['Generic ABS'+base],[cube],'1',(0,)),
        ('petg','Single',['Generic PETG'+base],[cube],'1',(0,)),
        ('flex','Single',['Z-SEMIFLEX'+base],[cube],'1',(0,)),
        ('support_pva','Dual Support',['Z-PLA'+base+' [Dual Support]','Generic PVA'+base+' [Dual Support]'],[over],'1',(0,1)),
        ('support_full','Dual Support',['Generic PLA'+base+' [Dual Support]','Generic BVOH'+base+' [Dual Support]'],[over],'1',(0,1)),
        ('support','Dual Support',['Generic PLA'+base+' [Dual Support]','Generic BVOH'+base+' [Dual Support]'],[over],'1',(0,1)),
    ]
    scope=lifecycle();prepare=scope['prepare_file'];results=[]
    for label,mode,filaments,models,ids,expected in cases:
        folder=out/label;folder.mkdir(exist_ok=True)
        machine=V+' '+mode+' 0.4 nozzle';process='0.20mm Standard @'+machine
        fpaths=[p(n,'filament') for n in filaments]
        mp=(full if label.endswith('_full') else source)/V/'machine'/(machine+'.json');pp=p(process,'process')
        effective=folder/'effective.json'
        if label=='sequential':
            # Synthetic clearance lets two fixtures exercise Orca's sequential
            # bed-temperature path within the small tray.
            machine_settings=json.loads(mp.read_text())
            machine_settings['extruder_clearance_radius']='20'
            mp=folder/'sequential-machine.json'
            mp.write_text(json.dumps(machine_settings))
            process_settings=json.loads(pp.read_text())
            process_settings.update(print_sequence='by object',curr_bed_type='High Temp Plate')
            pp=folder/'sequential-process.json'
            pp.write_text(json.dumps(process_settings))
        mapping=','.join(str(i+1) for i in range(len(fpaths)))
        cmd=[a.orca,'--load-settings',str(mp)+';'+str(pp),'--load-filaments',';'.join(map(str,fpaths)),
             '--filament-map-mode','Manual','--filament-map',mapping,
             '--export-settings',str(effective),'--slice','0','--outputdir',str(folder)]
        if len(models)>1:
            # Explicit spacing keeps the CLI from overlapping first layers.
            assembly=folder/'assembly.json'
            assigned=[int(slot) for slot in ids.split(',')]
            assembly.write_text(json.dumps({'plates':[{'plate_name':label,'need_arrange':False,
                'objects':[{'path':str(model),'count':1,'filaments':[assigned[i]],
                            'pos_x':[38+60*i],'pos_y':[65],'pos_z':[0]} for i,model in enumerate(models)]}]}))
            cmd+=['--load-assemble-list',str(assembly)]
        else:
            cmd+=['--load-filament-ids',ids,'--arrange','1',*map(str,models)]
        errs=[];actual=None;modes=[];stock=None;motion_hash=None
        try:
            proc=subprocess.run(cmd,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=180,
                env=dict(os.environ,LIBGL_ALWAYS_SOFTWARE='1',WEBKIT_DISABLE_DMABUF_RENDERER='1'))
            (folder/'orca.log').write_text(proc.stdout)
            if proc.returncode:
                errs.append('Orca exit '+str(proc.returncode))
                if (folder/'result.json').is_file():errs.append(json.loads((folder/'result.json').read_text()).get('error_string',''))
            files=list(folder.glob('*.gcode'))
            if len(files)!=1:errs.append('Expected 1 G-code, got '+str(len(files)))
            else:
                raw=files[0].read_bytes()
                plan,prepared=prepare(raw)
                gcode=raw.decode('utf-8-sig')
                if not re.search(r'(?m)^; first_layer_bed_temperature = 1\s*$',gcode):
                    errs.append('Missing the first-layer plate compatibility value')
                bed_commands=re.findall(r'(?im)^[ \t]*M(?:140|190)(?=[ \tA-Z]|$)[^;\r\n]*',gcode)
                if label=='sequential' and not bed_commands:
                    errs.append('Sequential fixture did not exercise the bed control path')
                for bed_command in bed_commands:
                    if not re.fullmatch(r'M140[ \t]*S0(?:\.0+)?',bed_command.strip().upper()):
                        errs.append('Unexpected executable bed command: '+bed_command)
                actual=list(plan.tools)
                if not plan.auto_load or not plan.prime or plan.chamber_target is None:errs.append('Missing host start options')
                if label=='chamber' and not plan.chamber_target>0:errs.append('Missing positive chamber target')
                current=plan.first;switches=[];modes=[];body=False
                previous_code='';targets=list(plan.targets);await_standby=None
                for line in prepared.splitlines():
                    code=line.split(';',1)[0].strip().upper()
                    if code.startswith('PRINT_START '):body=True;continue
                    if not body:continue
                    if code=='PRINT_END':break
                    if not code:continue
                    # Orca fan mover may insert only fan setpoints inside the
                    # custom block. They do not alter nozzle heat or coordinates.
                    if re.fullmatch(r'M(?:106|107)(?:\s.*)?',code):continue
                    if await_standby is not None:
                        outgoing,prior=await_standby
                        temp=scope['NOZZLE_TEMP'].match(code)
                        fields=scope['_parameters'](code[temp.end():],0) if temp else {}
                        if not temp or fields.get('T')!=outgoing or not 0<fields.get('S',0)<prior:
                            errs.append('Missing standby after physical switch: '+code)
                        await_standby=None
                    temp=scope['NOZZLE_TEMP'].match(code)
                    if temp:
                        fields=scope['_parameters'](code[temp.end():],0)
                        idx=int(fields.get('T',current))
                        if idx in (0,1):targets[idx]=fields.get('S',0)
                    m=scope['TOOLS'].fullmatch(code)
                    if m and int(m[1])!=current:
                        incoming=int(m[1])
                        before=scope['NOZZLE_TEMP'].match(previous_code)
                        fields=scope['_parameters'](previous_code[before.end():],0) if before else {}
                        if not before or fields.get('T')!=incoming or fields.get('S',0)<180:
                            errs.append('Missing explicit working target before '+code)
                        if targets[current] is None or targets[current]<180:
                            errs.append('Outgoing target not hot before '+code)
                        await_standby=(current,targets[current])
                        current=incoming;switches.append(current);modes.append(int(m[2] or 0))
                    previous_code=code
                want=2 if label.endswith('_full') else 1
                if len(expected)==2 and (not switches or any(n!=want for n in modes)):errs.append('Wrong cleaning modes '+str(modes))
                if len(expected)==1 and switches:errs.append('Unexpected physical switch')
                # Run actual stock parser on every Orca file, with representative purge lengths.
                stock=scope['stock_requirements'](prepared,plan,[(20,20),(1,2.02),(50,50)],[0,0],False)
                motion_hash=hashlib.sha256('\n'.join(line.split(';',1)[0].strip() for line in prepared.splitlines() if re.match(r'^G[01]\s',line)).encode()).hexdigest()
                if await_standby is not None:errs.append('Last tool change missing standby')
                # Explicit inactive targets are a documented R30 fallback:
                # no second independent schedule; host still waits at P1/P2.
                scheduled,waits,ranges=scope['schedule_dual_heat'](prepared,plan,[(0,170,310)]*2)
                if len(expected)==2 and (ranges or waits or scheduled!=prepared):errs.append('Unexpected second thermal scheduler')
                prepare(scheduled.encode())
                if tuple(plan.tools)!=expected:errs.append('Declared/actual used tools differ from expected: '+str(actual))
                if plan.first not in expected:errs.append('Unexpected first tool')
                if any(t is not None and (t<180 or t>270) for t in plan.targets):errs.append('Temperature outside experimental bounds')
                if re.search(r'(?m)^G28(?:\s|$)',prepared):errs.append('Unexpected slicer homing')
                limits={'X':(12,125),'Y':(5,125),'Z':(0,130)}
                for line in prepared.splitlines():
                    code=line.split(';',1)[0].strip()
                    if not re.match(r'^G[01]\s',code):continue
                    for axis,val in re.findall(r'\b([XYZ])([+-]?(?:\d+(?:\.\d*)?|\.\d+))',code):
                        lo,hi=limits[axis]
                        if not lo-.001<=float(val)<=hi+.001:
                            errs.append('Out-of-polygon '+axis+val);break
                    if errs and errs[-1].startswith('Out-of-polygon'):break
            if not effective.exists():errs.append('No effective settings')
            else:
                actual_config=json.loads(effective.read_text())
                expected_flow=[MAX_FLOW[n.split(' @')[0]] for n in filaments]
                actual_flow=actual_config.get('filament_max_volumetric_speed',[])
                if not isinstance(actual_flow,list):actual_flow=[actual_flow]
                if [float(v) for v in actual_flow]!=expected_flow:errs.append('Effective MVS mismatch '+str(actual_flow)+' expected '+str(expected_flow))
                if float(actual_config.get('bridge_speed',0))!=67:errs.append('Effective integer bridge speed mismatch')
                if label=='sequential' and (actual_config['print_sequence']!='by object' or actual_config['curr_bed_type']!='High Temp Plate'):
                    errs.append('Sequential fixture must use High Temp Plate and print by object')
        except Exception as e:errs.append(str(e))
        result={'case':label,'status':'FAIL' if errs else 'PASS','expected_tools':list(expected),'actual_tools':actual,'cleaning_modes':sorted(set(modes)),'switches':len(modes),'stock_fixture_mm':stock,'model_motion_sha256':motion_hash,'errors':errs}
        results.append(result);print(json.dumps(result),flush=True)
        (out/'results.json').write_text(json.dumps(results,indent=2)+'\n')
    by_case={r['case']:r for r in results}
    for base_case in ('multi','support'):
        short,long=by_case[base_case],by_case[base_case+'_full']
        if short['status']==long['status']=='PASS':
            if short['model_motion_sha256']!=long['model_motion_sha256'] or short['switches']!=long['switches']:
                long['errors'].append('P2 changes model path or number of switches');long['status']='FAIL'
            if not all(b>a for a,b in zip(short['stock_fixture_mm'],long['stock_fixture_mm'])):
                long['errors'].append('Full cleaning stock fixture must exceed short cleaning for both used tools');long['status']='FAIL'
    (out/'results.json').write_text(json.dumps(results,indent=2)+'\n')
    print('ORCA_252_SUMMARY',json.dumps({'tests':len(results),'pass':sum(x['status']=='PASS' for x in results),'fail':sum(x['status']=='FAIL' for x in results)}))
    if any(x['errors'] for x in results):raise SystemExit(1)
if __name__=='__main__':run()
