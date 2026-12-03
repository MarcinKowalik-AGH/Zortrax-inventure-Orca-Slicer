#!/usr/bin/env python3
"""Read-only live capability probe. No G-code or database writes."""
import argparse, json
from urllib.request import urlopen
from urllib.error import HTTPError
def main():
    a=argparse.ArgumentParser()
    a.add_argument('--url',default='http://127.0.0.1:7125')
    args=a.parse_args();base=args.url.rstrip('/')
    def get(path):
        with urlopen(base+path,timeout=5) as f:return json.load(f)['result']
    names=get('/printer/objects/list')['objects']
    chosen=[n for n in ('webhooks','print_stats','idle_timeout','inventure_mcu','inventure_tools','inventure_filament','inventure_materials','inventure_rfid','inventure_orca_sync') if n in names]
    status=get('/printer/objects/query?'+'&'.join(chosen))['status']
    board=status.get('inventure_mcu',{})
    commands=get('/printer/gcode/help')
    selected=[n for n in commands if n.startswith(('INVENTURE_TOOL_MATERIAL','INVENTURE_MATERIAL','INVENTURE_SPOOL_LOAD','INVENTURE_ZORTRAX','INVENTURE_FILAMENT','INVENTURE_RFID'))]
    try: lanes=get('/server/database/item?namespace=lane_data')['value']
    except HTTPError as e:
        if e.code!=404:raise
        lanes={}
    result={'host_revision':board.get('host_revision'),'mcu_release':board.get('mcu_release'),
      'objects':chosen,'commands':selected,'webhooks':status.get('webhooks'),
      'source_status':board.get('filament_jam',{}).get('sources'),
      'input_age':board.get('inputs_age'),'raw_inputs':{k:v for k,v in board.get('inputs',{}).get('raw',{}).items() if k in ('t0_a','t0_b','t1_a','t1_b')},
      'material_service':board.get('material_service'),'material_object':status.get('inventure_materials'),
      'filament_object':{k:v for k,v in status.get('inventure_filament',{}).items() if k in ('enabled','running','loaded','configured_generation')},
      'rfid_object_fields':list(status.get('inventure_rfid',{})),'normalized_sync':status.get('inventure_orca_sync'),
      'lane_keys':list(lanes) if isinstance(lanes,dict) else []}
    print(json.dumps(result,indent=2,default=str))
if __name__=='__main__':main()
