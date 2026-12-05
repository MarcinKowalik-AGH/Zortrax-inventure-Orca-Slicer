#!/usr/bin/env python3
"""Opt-in native lane_data exporter for the versioned Inventure sync API.
Default: read-only preview. Never sends G-code or changes Klipper configuration.
"""
import argparse,json,re,signal,sys,time,tempfile
from pathlib import Path
from urllib.request import build_opener,ProxyHandler,HTTPRedirectHandler,Request
from urllib.error import HTTPError

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.generate import build
from tools.rfid_adapter import rfid_snapshot
OWNER="zortrax_inventure_sync_v1"
KEYS=("inventure_t0","inventure_t1")
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):raise ValueError("Unexpected redirect")
class API:
    def __init__(self):
        # This exporter is intended to run beside Moonraker, not remotely.
        self.base="http://127.0.0.1:7125"
        self.opener=build_opener(ProxyHandler({}),NoRedirect())
    def call(self,path,body=None,method=None):
        data=None if body is None else json.dumps(body).encode()
        req=Request(self.base+path,data=data,method=method,headers={"Content-Type":"application/json"})
        with self.opener.open(req,timeout=4) as f:return json.load(f)["result"]
    def status(self):
        names=self.call("/printer/objects/list")["objects"]
        if "inventure_mcu" not in names:raise ValueError("Not an Inventure host")
        want=[n for n in ("webhooks","inventure_mcu","inventure_rfid","inventure_orca_sync") if n in names]
        return self.call("/printer/objects/query?"+"&".join(want))["status"]
    def lanes(self):
        try:return self.call("/server/database/item?namespace=lane_data")["value"]
        except HTTPError as e:
            if e.code==404:return {}
            raise
    def put(self,key,value):
        self.call("/server/database/item",{"namespace":"lane_data","key":key,"value":value})
    def delete(self,key):
        self.call("/server/database/item?namespace=lane_data&key="+key,method="DELETE")
def catalog():
    with tempfile.TemporaryDirectory() as tmp:
        cat=build(Path(tmp)); result={}
        for e in cat["filament_list"]:
            f=json.loads((Path(tmp)/"Zortrax Inventure"/e["sub_path"]).read_text())
            if f["name"].endswith(" [Dual Support]"):continue
            result[f["name"]]={"id":f["filament_id"],"type":f["filament_type"][0],"printable":int(f["filament_printable"][0])!=0}
        return result
def owned(record):
    return isinstance(record,dict) and record.get("inventure_owner")==OWNER
def desired(status,materials):
    """Only verified versioned host records; no inference from inlet pins."""
    board=status.get("inventure_mcu",{})
    sync=status.get("inventure_orca_sync")
    if sync is None:
        rfid=rfid_snapshot(status)
        if rfid is None:return None,"R30 RFID / versioned sync API absent or unsupported"
        result={}
        for t in rfid:
            # Export only a host-confirmed load with a matching currently visible tag.
            if not t["fresh"] or not t["identity_match"]:continue
            loaded=t["loaded"]
            if loaded.get("stock_ledger") and loaded.get("effective_remaining_mm") is None:continue
            name=loaded["canonical"]+" @Zortrax Inventure 0.4"
            f=materials.get(name)
            if not f or f.get("printable") is False:continue
            color=loaded["color"]
            if not isinstance(color,str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}",color):color=""
            idx=t["channel"]
            result[KEYS[idx]]={"lane":str(idx),"material":f["type"],"filament_id":f["id"],"color":color,
                "bed_temp":0,"inventure_owner":OWNER,"inventure_generation":loaded["identity"] or loaded["uid"],
                "inventure_evidence":"rfid_verified_host_loaded","inventure_material":name,
                "inventure_remaining_mm":loaded.get("effective_remaining_mm"),"inventure_stock_state":loaded.get("stock_state")}
        return result,"R30 verified cassette + matching confirmed load only"
    if not isinstance(sync,dict) or sync.get("api_version")!=1:
        return None,"versioned sync API unsupported"
    generation=sync.get("generation")
    if type(generation) not in (str,int) or generation=="":return None,"missing generation"
    age=board.get("status_age")
    if status.get("webhooks",{}).get("state")!="ready" or board.get("connected") is not True or type(age) not in (int,float) or not 0<=age<=.75:
        return {}, "host not ready or stale"
    if sync.get("host_revision")!=board.get("host_revision"):return {}, "host revision mismatch"
    tools=sync.get("tools")
    if not isinstance(tools,list) or len(tools)!=2 or any(not isinstance(t,dict) or type(t.get("tool")) is not int for t in tools) or {t["tool"] for t in tools}!={0,1}:
        return None,"invalid tool schema"
    result={}
    for t in tools:
        if t.get("fresh") is not True or t.get("loaded") is not True or t.get("presence") is not True:continue
        if t.get("source") not in ("CASSETTE","EXTERNAL"):continue
        if t.get("evidence") not in ("rfid_verified","operator_confirmed"):continue
        name=t.get("material_name")
        if not isinstance(name,str):continue
        if name not in materials:name=name+" @Zortrax Inventure 0.4"
        if name not in materials or materials[name].get("printable") is False:continue
        color=t.get("color")
        if not isinstance(color,str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}",color):color=""
        i=t["tool"];f=materials[name]
        result[KEYS[i]]={"lane":str(i),"material":f["type"],"filament_id":f["id"],"color":color,
          "bed_temp":0,"inventure_owner":OWNER,"inventure_generation":generation,
          "inventure_evidence":t["evidence"],"inventure_material":name}
    return result,"qualified records only"
def reconcile(api,wanted,apply):
    existing=api.lanes()
    if not isinstance(existing,dict):raise ValueError("Unexpected lane_data format")
    # Never claim the namespace if any other MMU owns a lane.
    conflict=any((k in KEYS or (isinstance(v,dict) and "lane" in v)) and not (k in KEYS and owned(v)) for k,v in existing.items())
    if conflict:wanted={}
    ops=[]
    for key in KEYS:
        value=existing.get(key)
        if owned(value) and key not in wanted:ops.append(("delete",key,None))
        elif key in wanted and (key not in existing or owned(value)) and value!=wanted[key]:
            ops.append(("put",key,wanted[key]))
    if apply:
        for op,key,value in ops:
            # Recheck per-key ownership before any mutation.
            current=api.lanes()
            if key in current and not owned(current[key]):raise ValueError("Lane ownership changed")
            if op=="delete":
                if key in current:api.delete(key)
            else:
                if any((k in KEYS or (isinstance(v,dict) and "lane" in v)) and not (k in KEYS and owned(v)) for k,v in current.items()):
                    raise ValueError("Foreign lane appeared")
                api.put(key,value)
    return {"conflict":conflict,"operations":[{"op":op,"key":key,"value":val} for op,key,val in ops]}
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--publish",action="store_true",help="opt in to continuous publication; requires supported RFID or host API")
    args=a.parse_args();api=API();materials=catalog()
    status=api.status();want,reason=desired(status,materials)
    if not args.publish:
        print(json.dumps({"mode":"read-only","reason":reason,"desired":want,"plan":reconcile(api,want or {},False)},indent=2));return
    if want is None:raise SystemExit("REFUSED: "+reason)
    stopping=False
    def stop(*_):
        nonlocal stopping
        stopping=True
    signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
    print("Opt-in publisher: only verified RFID/v1 records; no motion.",flush=True)
    # Clear previous-session records before republishing current evidence.
    reconcile(api,{},True)
    try:
        while not stopping:
            try:
                want,reason=desired(api.status(),materials)
                result=reconcile(api,want or {},True)
                if result["operations"] or result["conflict"]:print(json.dumps({"reason":reason,**result}),flush=True)
            except Exception as e:
                print("Sync unavailable:",str(e),file=sys.stderr,flush=True)
                try:reconcile(api,{},True)
                except Exception:pass
            time.sleep(2)
    finally:
        try:reconcile(api,{},True)
        except Exception as e:print("Could not clear owned lanes; inspect lane_data:",e,file=sys.stderr)
if __name__=="__main__":main()
