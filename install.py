#!/usr/bin/env python3
"""Install native Inventure presets and visual tray, preserving other vendors."""
import argparse, datetime, hashlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path
from tools.generate import build, validate, V
PLUGIN=Path('orca_plugins')/'zortrax_inventure'/'inventure.py'
PATHS=[Path('system')/(V+'.json'),Path('system')/V,Path('system')/(V+'.opc'),Path('vendor')/V/'model',PLUGIN]
def checked(root,rel):
    p=root
    for part in rel.parts:
        p=p/part
        if p.is_symlink(): raise ValueError('Refusing symlink '+str(p))
    if p.is_dir() and any(q.is_symlink() for q in p.rglob('*')): raise ValueError('Refusing nested symlink '+str(p))
    return p
def copy(src,dst):
    if src.is_dir():
        dst.parent.mkdir(parents=True,exist_ok=True);shutil.copytree(src,dst)
    elif src.is_file():
        dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
def remove(p):
    if p.is_dir(): shutil.rmtree(p)
    elif p.exists(): p.unlink()
def signature(p):
    if p.is_file():return hashlib.sha256(p.read_bytes()).hexdigest()
    if p.is_dir():return {str(q.relative_to(p)):signature(q) for q in sorted(p.rglob('*')) if q.is_file()}
    return None
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--config-dir',type=Path,default=Path.home()/'Library/Application Support/OrcaSlicer')
    mode=a.add_mutually_exclusive_group(); mode.add_argument('--apply',action='store_true');mode.add_argument('--restore',type=Path)
    a.add_argument('--cleaning',choices=('short','full'),default='short',help='Dual tool-change cleaning: P1 short (default) or P2 full')
    args=a.parse_args();root=args.config_dir.resolve()
    if not root.is_dir():raise SystemExit('Orca configuration directory not found')
    if sys.platform=='darwin' and subprocess.run(['pgrep','-if','OrcaSlicer.app/Contents/MacOS'],capture_output=True).returncode==0:raise SystemExit('Quit OrcaSlicer first')
    for rel in PATHS:checked(root,rel)
    with tempfile.TemporaryDirectory() as tmp:
        stage=Path(tmp)
        if args.restore:
            source=args.restore.resolve()
            receipt=json.loads((source/'receipt.json').read_text())
            if receipt.get('schema')!='inventure-r03' or receipt.get('root')!=str(root):raise ValueError('Backup mismatch')
            for rel in PATHS:
                if signature(checked(source,rel))!=receipt['before'][str(rel)]:raise ValueError('Damaged backup '+str(rel))
                if rel!=PATHS[2] and signature(checked(root,rel))!=receipt['after'][str(rel)]:raise ValueError('Active files changed since install; refusing restore')
        else:
            system=stage/'system';cat=build(system,args.cleaning);validate(system,cat)
            model=stage/'vendor'/V/'model';model.parent.mkdir(parents=True,exist_ok=True)
            shutil.copytree(system/V/'model',model)
            absolute=root/'vendor'/V/'model'
            for e in cat['machine_list']:
                p=system/V/e['sub_path'];obj=json.loads(p.read_text())
                obj['bed_custom_model']=str(absolute/'Inventure_visual_tray.stl')
                obj['bed_custom_texture']=str(absolute/'Inventure_tray.svg')
                p.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
            plugin_source=Path(__file__).resolve().parent/'plugins'/'inventure.py'
            code=plugin_source.read_text()
            materials={}
            for e in cat['filament_list']:
                f=json.loads((system/V/e['sub_path']).read_text())
                if f['name'].endswith(' [Dual Support]'):continue
                materials[f['name'].split(' @')[0]]={'name':f['name'],'id':f['filament_id'],'type':f['filament_type'][0],'support':f['filament_is_support'][0]=='1','printable':int(f.get('filament_printable',['0'])[0])!=0}
            target=stage/PLUGIN;target.parent.mkdir(parents=True,exist_ok=True)
            if 'CATALOG = {}  # installer embeds exact generated filament catalog' not in code:raise ValueError('Plugin catalog marker missing')
            code=code.replace('CATALOG = {}  # installer embeds exact generated filament catalog','CATALOG = '+repr(materials),1)
            marker='from tools.rfid_adapter import rfid_snapshot, canonical_material  # EMBED_RFID_ADAPTER'
            if code.count(marker)!=1:raise ValueError('Plugin RFID adapter marker missing')
            code=code.replace(marker,(Path(__file__).resolve().parent/'tools'/'rfid_adapter.py').read_text(),1)
            compile(code,str(target),'exec');target.write_text(code)
            source=stage
        changed=[rel for rel in PATHS if signature(checked(source,rel))!=signature(checked(root,rel))]
        cache=PATHS[2]
        if not args.restore:
            changed=[rel for rel in changed if rel!=cache]
            if any(rel!=PLUGIN for rel in changed) and checked(root,cache).exists():changed.append(cache)
        if not args.apply and not args.restore:
            print('PLAN ONLY:',*[str(x) for x in changed],sep='\n');return
        if not changed:print('Already current; no changes or backup.');return
        backup=root.parent/('Orca-Inventure-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'));backup.mkdir(mode=0o700)
        before={str(rel):signature(checked(root,rel)) for rel in PATHS}
        for rel in PATHS:copy(checked(root,rel),backup/rel)
        if any(signature(backup/rel)!=before[str(rel)] for rel in PATHS):raise ValueError('Backup verification failed')
        try:
            for rel in changed:
                dest=checked(root,rel);remove(dest);copy(checked(source,rel),dest)
            after={str(rel):signature(checked(root,rel)) for rel in PATHS}
            (backup/'receipt.json').write_text(json.dumps({'schema':'inventure-r03','root':str(root),'before':before,'after':after},indent=2))
        except Exception:
            for rel in changed:
                dest=checked(root,rel);remove(dest);copy(backup/rel,dest)
            raise
        print('Completed; backup:',backup)
if __name__=='__main__':main()
