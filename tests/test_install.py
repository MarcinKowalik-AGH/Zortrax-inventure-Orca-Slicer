#!/usr/bin/env python3
"""Offline temporary-directory installation/rollback test; no actual Orca or printer."""
import json, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
V='Zortrax Inventure'
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)/'OrcaSlicer'; system=root/'system'; system.mkdir(parents=True)
    (system/'Zortrax.json').write_text('M300 sentinel')
    (root/'OrcaSlicer.conf').write_text('global sentinel')
    def run(*args):
        return subprocess.check_output([sys.executable,str(ROOT/'install.py'),'--config-dir',str(root),*args],text=True)
    run()
    assert not (system/(V+'.json')).exists()
    plugin=root/'orca_plugins'/'zortrax_inventure'/'inventure.py'
    assert not plugin.exists()
    other=root/'orca_plugins'/'other'/'other.py';other.parent.mkdir(parents=True);other.write_text('other plugin sentinel')
    msg=run('--apply')
    backup=Path(msg.split('Completed; backup: ',1)[1].strip())
    cat=json.loads((system/(V+'.json')).read_text())
    assert [len(cat[k]) for k in ('machine_model_list','machine_list','process_list','filament_list')]==[3,3,18,64]
    for e in cat['machine_list']:
        m=json.loads((system/V/e['sub_path']).read_text())
        for key in ('bed_custom_model','bed_custom_texture'):
            asset=Path(m[key]);assert asset.is_absolute() and asset.is_file()
        assert m['printable_area']==['12x5','125x5','125x125','12x125']
    assert plugin.is_file();compile(plugin.read_text(),str(plugin),'exec')
    assert 'Generic PLA @Zortrax Inventure 0.4' in plugin.read_text()
    for e in cat['machine_list']:
        m=json.loads((system/V/e['sub_path']).read_text())
        assert 'LOAD=1 PRIME=1' in m['machine_start_gcode']
        if 'Dual' in m['name']:assert 'P1' in m['change_filament_gcode']
    cache=system/(V+'.opc');cache.write_text('simulated compiled cache')
    assert 'Already current' in run('--apply')
    assert cache.read_text()=='simulated compiled cache'
    run('--restore',str(backup))
    assert not (system/(V+'.json')).exists() and not cache.exists()
    assert not (root/'vendor'/V/'model').exists()
    assert not plugin.exists() and other.read_text()=='other plugin sentinel'
    assert (system/'Zortrax.json').read_text()=='M300 sentinel'
    assert (root/'OrcaSlicer.conf').read_text()=='global sentinel'
print('PASS: isolated install, asset paths, repeat install and restore; no Orca GUI/CLI/hardware test')
