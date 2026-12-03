#!/usr/bin/env python3
"""Generate and install only isolated Inventure vendor."""
import argparse,datetime,json,shutil,subprocess,sys,tempfile
from pathlib import Path
from tools.generate import build,validate,V
NAMES=(V+'.json',V,V+'.opc')
def copy(src,dst):
    if src.is_dir():shutil.copytree(src,dst)
    elif src.is_file():shutil.copy2(src,dst)
def remove(p):
    if p.is_symlink():raise ValueError('Refusing symlink '+str(p))
    if p.is_dir():shutil.rmtree(p)
    elif p.exists():p.unlink()
def main():
    a=argparse.ArgumentParser()
    a.add_argument('--config-dir',type=Path,default=Path.home()/'Library/Application Support/OrcaSlicer')
    a.add_argument('--apply',action='store_true'); a.add_argument('--restore',type=Path)
    args=a.parse_args(); root=args.config_dir.resolve(); system=root/'system'
    if not root.is_dir():raise SystemExit('Orca configuration directory not found')
    if sys.platform=='darwin' and subprocess.run(['pgrep','-if','OrcaSlicer.app/Contents/MacOS'],capture_output=True).returncode==0:raise SystemExit('Quit OrcaSlicer first')
    if system.is_symlink() or any((system/n).is_symlink() for n in NAMES):raise SystemExit('Refusing symlink')
    with tempfile.TemporaryDirectory() as tmp:
        source=Path(tmp); validate(source,build(source))
        if not args.apply and not args.restore:
            print('PLAN ONLY:',system,NAMES);return
        if args.restore:
            source=args.restore
            if json.loads((source/'receipt.json').read_text())!={'root':str(root),'vendor':V}:raise ValueError('Backup mismatch')
        system.mkdir(exist_ok=True)
        backup=root.parent/('Orca-Inventure-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'));backup.mkdir()
        for n in NAMES:copy(system/n,backup/n)
        (backup/'receipt.json').write_text(json.dumps({'root':str(root),'vendor':V}))
        try:
            for n in NAMES:remove(system/n);copy(source/n,system/n)
        except Exception:
            for n in NAMES:remove(system/n);copy(backup/n,system/n)
            raise
        print('Completed; backup:',backup)
if __name__=='__main__':main()
