# /// script
# requires-python = ">=3.10"
# dependencies = []
# [tool.orcaslicer.plugin]
# name = "Zortrax Inventure Filament Manager"
# description = "Live Inventure T0/T1 status and existing Klipper material service via Moonraker"
# author = "Zortrax Inventure community project"
# version = "0.5.0"
# ///
"""Experimental Orca plugin. No firmware changes; never synthesize motion."""
import json
import re
import threading
import time
from urllib.parse import urlsplit, urlencode
from urllib.request import build_opener, ProxyHandler, HTTPRedirectHandler, Request

VERSION = "0.5.0"
CATALOG = {}  # installer embeds exact generated filament catalog
OWN = "zortrax_inventure"
from tools.rfid_adapter import rfid_snapshot, canonical_material  # EMBED_RFID_ADAPTER
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("Unexpected HTTP redirect; enter Moonraker URL directly")

def endpoint(value):
    p = urlsplit(str(value).strip())
    if p.scheme not in ("http", "https") or not p.hostname or p.username or p.password or p.query or p.fragment or p.path not in ("", "/"):
        raise ValueError("Enter direct Moonraker URL: http://PRINTER-IP:7125")
    port = p.port
    if port is None:
        raise ValueError("Enter an explicit Moonraker port, normally 7125")
    return p.scheme + "://" + p.netloc

class Client:
    def __init__(self, base, key=""):
        self.base = endpoint(base)
        self.key = str(key)
        self.opener = build_opener(ProxyHandler({}), NoRedirect())
    def call(self, path, body=None):
        headers = {"Accept":"application/json"}
        if self.key:
            headers["X-Api-Key"] = self.key
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        req = Request(self.base+path, data=data, headers=headers)
        with self.opener.open(req, timeout=3) as r:
            raw = r.read(4*1024*1024+1)
        if len(raw)>4*1024*1024:
            raise ValueError("Moonraker response too large")
        d = json.loads(raw)
        if "error" in d:
            raise ValueError(str(d["error"]))
        return d["result"]
    def query(self):
        names = self.call("/printer/objects/list")["objects"]
        wanted = ("webhooks","gcode","print_stats","idle_timeout","inventure_mcu","inventure_tools",
                  "inventure_filament","inventure_materials","inventure_rfid","inventure_orca_sync")
        chosen = [n for n in wanted if n in names]
        if "inventure_mcu" not in chosen:
            raise ValueError("No Inventure MCU object; wrong printer or unsupported host")
        return self.call("/printer/objects/query?"+ "&".join(chosen))["status"]
    def commands(self):
        return self.call("/printer/gcode/help")
    def lanes(self):
        try:
            return self.call("/server/database/item?namespace=lane_data")["value"]
        except Exception:
            return {}
    def gcode(self, command):
        return self.call("/printer/gcode/script", {"script":command})
    def prompts(self):
        return self.call("/server/gcode_store?count=100")["gcode_store"]

def obj(x):
    return x if isinstance(x,dict) else {}
def norm(data, commands, lanes=None):
    board=obj(data.get("inventure_mcu"))
    jam=obj(board.get("filament_jam")); monitor=obj(jam.get("monitor"))
    src=obj(jam.get("sources"))
    ms=obj(board.get("material_service"))
    tools=obj(data.get("inventure_tools"))
    p=obj(data.get("print_stats")).get("state")
    idle=obj(data.get("idle_timeout")).get("state")
    state=obj(data.get("webhooks")).get("state")
    age=board.get("inputs_age")
    fresh=board.get("connected") is True and isinstance(age,(int,float)) and 0<=age<=.75
    raw=obj(obj(board.get("inputs")).get("raw")) if fresh else {}
    status_age=board.get("status_age")
    fresh=fresh and isinstance(status_age,(int,float)) and 0<=status_age<=.75
    ready=state=="ready" and fresh
    idle_ok=ready and p in ("standby","complete","cancelled") and idle in ("Idle","Ready")
    pause=obj(tools.get("pause"))
    parked_service=(p=="paused" and pause.get("phase")=="paused" and pause.get("parked") is True
                    and {"pcb_cooling","material"}<=pause.keys() and not pause.get("pcb_cooling") and "INVENTURE_PAUSE_MATERIAL" in commands)
    reply_ok=ready and (p in ("standby","complete","cancelled") or parked_service) and board.get("allow_actuators") is True
    load_ok=(idle_ok and reply_ok and tools.get("running") is False
             and jam.get("active") is False and "transport_owner" in monitor and monitor["transport_owner"] is None
             and "session" in ms and ms["session"] is None and "INVENTURE_TOOL_MATERIAL" in commands)
    load_ok=load_ok or (parked_service and reply_ok and pause.get("material") is None and "INVENTURE_TOOL_MATERIAL" in commands)
    out={"revision":str(board.get("host_revision") or "unknown"),
         "mcu":str(board.get("mcu_release") or "unknown"),"state":state or "unknown",
         "print_state":p or "unknown","fresh":fresh,"load_allowed":bool(load_ok),
         "idle":bool(idle_ok),"reply_allowed":bool(reply_ok),"parked_service":bool(parked_service),"pause":pause,"menu_supported":"INVENTURE_TOOL_MATERIAL" in commands,
         "status_supported":True,"tools":[]}
    lanes=obj(lanes)
    rfid=rfid_snapshot(data)
    out["rfid_schema"]="R30 cartridge status" if rfid is not None else "not available / unknown schema"
    out["stock_error"]=obj(data.get("inventure_rfid")).get("stock_error")
    for i in range(2):
        t="T"+str(i)
        hits=[v for v in lanes.values() if isinstance(v,dict) and str(v.get("lane"))==str(i)]
        lane=hits[0] if len(hits)==1 else {}
        fid=lane.get("filament_id")
        preset=next((v["name"] for v in CATALOG.values() if v.get("id")==fid),None)
        source=src.get(t)
        rf=rfid[i] if rfid is not None else None
        exact=CATALOG.get(rf["loaded"]["canonical"],{}) if rf and rf["loaded"] else {}
        tag_preset=CATALOG.get(rf["tag"]["canonical"],{}) if rf and rf["tag"] else {}
        if rf is not None:source=rf["source"]
        out["tools"].append({"tool":t,"source":source if source in ("CASSETTE","EXTERNAL") else "UNKNOWN",
             "a":raw.get(t.lower()+"_a") if fresh else None,
             "b":raw.get(t.lower()+"_b") if fresh else None,
             "settings":obj(obj(ms.get("settings")).get(t)),
             "db_material":lane.get("material") or None,"db_color":lane.get("color") or None,
             "db_filament_id":fid,"preset":preset,"rfid":rf,
             "loaded_preset":exact.get("name"),"cassette_preset":tag_preset.get("name"),
             "loaded_printable":exact.get("printable"),"loaded_support":exact.get("support"),
             "identity_status":"Moonraker database, not proof of physical loading" if lane else "not available or not published"})
    return out

MENU_RE=re.compile(r"INVENTURE_ZORTRAX OP=CHOOSE TOKEN=[0-9a-f]{32} INDEX=[0-9]{1,2}")
SPOOL_RE=re.compile(r"INVENTURE_SPOOL_LOAD ACTION=(FLOW|RETRACTED|FINISH|CANCEL) RUN=[0-9a-f]{16}")
CASSETTE_RE=re.compile(r"INVENTURE_MATERIAL ACTION=(?:MORE DIR=(?:LOAD|UNLOAD) MM=5|FINISH) TOOL=T[01] SESSION=[a-zA-Z0-9_-]{1,128} PROMPT=[a-zA-Z0-9_-]{1,128}")
def allowed_prompt(command):
    return isinstance(command,str) and any(p.fullmatch(command) for p in (MENU_RE,SPOOL_RE,CASSETTE_RE))
def parse_prompt(records, after, now=None):
    """Only complete, fresh prompts emitted after this plugin opened material service."""
    now=time.time() if now is None else now
    if now-after>620:return None
    prompt=None
    for r in sorted(records,key=lambda x:x.get("time",0)):
        stamp=r.get("time",0)
        if not isinstance(stamp,(int,float)) or stamp<after or stamp>now+5:
            continue
        if r.get("type")!="response":
            continue
        message=str(r.get("message","")).strip()
        if message.startswith("// "):
            message=message[3:]
        if message.startswith("action:prompt_begin "):
            prompt={"title":message[20:],"text":[],"buttons":[],"shown":False,"time":stamp}
        elif message.startswith("action:prompt_end"):
            prompt=None
        elif prompt:
            if message.startswith("action:prompt_text "):
                prompt["text"].append(message[19:])
            elif message.startswith("action:prompt_button ") or message.startswith("action:prompt_footer_button "):
                parts=message.split(" ",1)[1].split("|")
                if len(parts)>=2 and allowed_prompt(parts[1]) and parts[0].strip().lower() not in ("back", "return", "main menu") and (not MENU_RE.fullmatch(parts[1]) or re.search(r"material|cassette|cartridge|spool|filament|load|unload|temperature|t[01]",prompt["title"],re.I)):
                    prompt["buttons"].append({"label":parts[0],"command":parts[1]})
            elif message=="action:prompt_show":
                prompt["shown"]=True
    if prompt and prompt["shown"] and prompt["buttons"] and now-prompt["time"]<110:
        return prompt
    return None

def service_command(tool, source, action):
    if tool not in ("T0","T1") or source not in ("CASSETTE","EXTERNAL") or action not in ("LOAD","UNLOAD"):
        raise ValueError("Unsupported material request")
    return "INVENTURE_TOOL_MATERIAL TOOL=%s SOURCE=%s ACTION=%s"%(tool,source,action)

PAGE = r"""<!doctype html><meta charset="utf-8"><style>
body{padding:16px;max-width:1000px;margin:auto} h2{margin:0 0 8px} .row{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px;margin:12px 0}
.card{border:1px solid var(--orca-border,#999);border-radius:8px;padding:12px}
small,.muted{color:var(--orca-muted,#888)} input[type=text]{min-width:220px}
button{margin:3px} pre{white-space:pre-wrap;overflow-wrap:anywhere}
</style><h2>Zortrax Inventure · Filament Manager</h2>
<p class="muted">R0.5.0 · experimental · local Moonraker · existing Klipper procedures only</p>
<div class="row"><input id="host" type="text" placeholder="http://printer-ip:7125"><input id="key" type="password" placeholder="API key (optional, session only)"><label><input id="control" type="checkbox"> Enable supervised Load / Unload</label><button id="connect">Connect</button><button id="disconnect">Disconnect</button><button id="refresh">Refresh</button></div>
<p id="status">Disconnected</p><p id="error" role="alert"></p>
<div class="cards" id="cards"></div>
<div class="card" id="prompt" hidden><h3 id="pt"></h3><div id="pd"></div><div id="pb"></div></div>
<p class="muted">RFID cassette and confirmed loaded material are separate. Effective stock is calculated by Klipper including pending extrusion/cleaning; unavailable ledger stock is never replaced with an old tag value. A/B alone do not prove a loaded nozzle. lane_data is separate database metadata. No automatic heating, loading or printing. Follow physical operator prompts.</p>
<script>
const $=id=>document.getElementById(id); let connected=false,waiting=false,snap=null,prompt=null,timer=null;
function send(d){window.orca.postMessage(d)}
function button(parent,label,fn,disabled=false){const b=document.createElement('button');b.textContent=label;b.disabled=disabled;b.onclick=fn;parent.appendChild(b)}
function line(parent,t){const p=document.createElement('p');p.textContent=t;parent.appendChild(p)}
function render(){const c=$('cards');c.replaceChildren();$('prompt').hidden=true;$('pb').replaceChildren();if(!snap)return;
 for(const t of snap.tools){const box=document.createElement('section');box.className='card';c.appendChild(box);
 const h=document.createElement('h3');h.textContent=t.tool+' · '+t.source;box.appendChild(h);
 line(box,'A / B raw: '+(t.a??'unknown')+' / '+(t.b??'unknown'));
 const rf=t.rfid;
 if(rf){
   const fmt=v=>{if(!v)return 'unknown / not detected';
     const length=v.stock_ledger?(v.effective_remaining_mm==null?'stock unavailable ('+v.stock_state+')':(v.effective_remaining_mm/1000).toFixed(2)+' m effective ('+v.stock_state+')'):(v.remaining_mm==null?'stock unknown':(v.remaining_mm/1000).toFixed(2)+' m on tag (legacy)');
     return v.material+' · '+(v.color??'color unknown')+(v.uid?' · UID '+v.uid:'')+' · '+length;};
   line(box,'RFID cassette: '+fmt(rf.tag));
   line(box,'Inlet: '+(rf.inlet===true?'present':rf.inlet===false?'empty':'unknown'));
   line(box,'Loaded (host): '+fmt(rf.loaded));
   if(!rf.tag&&rf.display.tag)line(box,'Last display sample (not sync evidence): '+fmt(rf.display.tag));
   if(!rf.loaded&&rf.display.loaded)line(box,'Last loaded display (not sync evidence): '+fmt(rf.display.loaded));
   if(rf.stock_write_error)line(box,'Stock writeback: '+rf.stock_write_error);
   if(rf.identity_conflict)line(box,'WARNING: visible cassette differs from loaded identity');
   if(rf.error)line(box,'Reader: '+rf.error);
   if(snap.stock_error)line(box,'Stock journal: '+snap.stock_error);
   line(box,'Loaded Orca preset: '+(t.loaded_preset??'no exact profile match')+(t.loaded_printable===false?' (REFERENCE ONLY)':''));
   line(box,'Cassette Orca preset: '+(t.cassette_preset??'no exact profile match'));
 } else line(box,'RFID: unavailable on this host version');
 line(box,'Material (DB): '+(t.db_material??'unknown')+' · '+(t.db_color??'color unknown'));
 line(box,'Orca preset: '+(t.preset??'no exact ID match'));line(box,'Identity: '+t.identity_status);
 line(box,'Load / unload settings: '+JSON.stringify(t.settings));
 if(snap.parked_service)line(box,'Print parked · use existing host filament procedure; resume via Fluidd/OLED');
 for(const src of ['CASSETTE','EXTERNAL'])for(const action of ['LOAD','UNLOAD'])button(box,src+' '+action,()=>{
 if(waiting)return;if(!confirm('Open '+t.tool+' '+src+' '+action+' on the connected Inventure? Stand by the printer.'))return;
 waiting=true;render();send({type:'service',tool:t.tool,source:src,action:action});
 },waiting||!snap.load_allowed||!!prompt||!snap.control_enabled);
 }
 $('prompt').hidden=!prompt;$('pb').replaceChildren();if(prompt){$('pt').textContent=prompt.title;$('pd').textContent=prompt.text.join('\n');
 prompt.buttons.forEach((b,i)=>button($('pb'),b.label,()=>{if(waiting)return;if(!confirm('Send this current printer prompt response? '+b.label))return;waiting=true;render();send({type:'reply',index:i})},waiting||!snap.reply_allowed||!snap.control_enabled));}
}
$('connect').onclick=()=>{if(waiting)return;if(!confirm('Connect to this local printer and read its status?'))return;waiting=true;send({type:'connect',host:$('host').value,key:$('key').value,control:$('control').checked});$('key').value=''};
$('disconnect').onclick=()=>{send({type:'disconnect'});connected=false;waiting=false;snap=null;prompt=null;$('status').textContent='Disconnected';render()};
$('refresh').onclick=()=>{if(connected&&!waiting){waiting=true;send({type:'refresh'})}};
window.orca.onMessage(d=>{waiting=false;if(d.type==='config'){$('host').value=d.host||'';return}
 if(d.type==='offline'){connected=false;snap=null;prompt=null;$('status').textContent='Disconnected';$('error').textContent=d.message||'';render();return}
 if(d.type==='error'){$('error').textContent=d.message;snap=null;prompt=null;$('status').textContent='Status unavailable; controls disabled';render();return}
 if(d.type==='state'){connected=true;snap=d.snapshot;prompt=d.prompt||null;$('status').textContent='Host '+snap.revision+' | '+snap.state+' | '+snap.print_state+(snap.fresh?' | live':' | stale')+' | '+snap.rfid_schema+(snap.control_enabled?' | supervised control':' | read only');$('error').textContent=d.message||'';render()}
});send({type:'ready'});
timer=setInterval(()=>{if(connected&&!waiting&&!document.hidden){waiting=true;send({type:'refresh'})}},4000);
</script>"""

class Manager:
    def setup(self):
        self.client=None; self.lock=threading.Lock();self.active=False
        self.started=0;self.epoch=0;self.last_prompt=None;self.control_enabled=False;self.session_deadline=0
    def default_config(self):
        return {"host":""}
    def reply_ui(self,d):
        self.post_message(d)
    def handle(self,d):
        if not isinstance(d,dict):return
        typ=d.get("type")
        if typ=="ready":
            try: h=json.loads(self.get_config()).get("host","")
            except Exception:h=""
            self.reply_ui({"type":"config","host":h});return
        if typ=="disconnect":
            self.epoch+=1;self.client=None;self.started=0;self.last_prompt=None;self.control_enabled=False;self.session_deadline=0
            self.reply_ui({"type":"offline"});return
        if not self.lock.acquire(False):
            self.reply_ui({"type":"error","message":"Request still running; wait for refresh"});return
        try:
            if typ=="connect":
                client=Client(d.get("host",""),d.get("key",""))
                self.epoch+=1;self.client=client;self.started=0;self.last_prompt=None;self.control_enabled=d.get('control') is True;self.session_deadline=0
                self.save_config(json.dumps({"host":client.base}))
            elif typ not in ("refresh","service","reply") or self.client is None:
                self.lock.release();self.reply_ui({"type":"offline"});return
            client=self.client;epoch=self.epoch
            threading.Thread(target=self.worker,args=(typ,dict(d),client,epoch),daemon=True).start()
        except Exception as e:
            self.lock.release();self.reply_ui({"type":"error","message":str(e)})
    def worker(self,typ,d,client,epoch):
        try:
            data=client.query(); commands=obj(obj(data.get("gcode")).get("commands")) or client.commands()
            snapshot=norm(data,commands,client.lanes())
            msg=""
            if typ in ("service","reply") and not self.control_enabled:
                raise ValueError("Read-only connection; reconnect with supervised control explicitly enabled")
            if typ=="service":
                if snapshot["parked_service"] and snapshot["pause"].get("material") is not None:
                    raise ValueError("Finish the active paused material session on Fluidd/OLED")
                if self.started and self.last_prompt:
                    raise ValueError("Finish the current prompt first")
                if not snapshot["load_allowed"]:
                    raise ValueError("Printer not idle or safely parked, stale inputs, or material service unavailable")
                command=service_command(d.get("tool"),d.get("source"),d.get("action"))
                if epoch!=self.epoch:return
                # Never consume a prompt already present before our request.
                prior=client.prompts()
                self.started=max([time.time()]+[q.get("time",0)+.000001 for q in prior if type(q.get("time")) in (int,float)])
                self.session_deadline=time.monotonic()+600
                self.last_prompt=None
                client.gcode(command)
                msg="Material service requested; follow the printer's prompts."
            elif typ=="reply":
                if not snapshot["reply_allowed"]:
                    raise ValueError("Printer state changed; use physical controls/Fluidd")
                current=parse_prompt(client.prompts(),self.started) if self.started and time.monotonic()<self.session_deadline else None
                if not current or current!=self.last_prompt:
                    raise ValueError("Prompt changed; refresh before answering")
                idx=d.get("index")
                if type(idx) is not int or not 0<=idx<len(current["buttons"]):
                    raise ValueError("Invalid prompt selection")
                cmd=current["buttons"][idx]["command"]
                if not allowed_prompt(cmd) or cmd.split()[0] not in commands:
                    raise ValueError("Host no longer advertises this prompt command")
                if epoch!=self.epoch:return
                self.last_prompt=None
                client.gcode(cmd)
                msg="Prompt response sent once. Await printer state."
            if epoch!=self.epoch:return
            if typ in ("service","reply"):
                data=client.query(); commands=obj(obj(data.get("gcode")).get("commands")) or client.commands(); snapshot=norm(data,commands,client.lanes())
            prompt=parse_prompt(client.prompts(),self.started) if self.started and time.monotonic()<self.session_deadline else None
            if epoch!=self.epoch:return
            self.last_prompt=prompt
            snapshot["control_enabled"]=self.control_enabled
            if epoch==self.epoch:
                self.reply_ui({"type":"state","snapshot":snapshot,"prompt":prompt,"message":msg})
        except Exception as e:
            if epoch==self.epoch:
                self.last_prompt=None
                if typ in ("service","reply"):
                    self.started=0;self.session_deadline=0
                self.reply_ui({"type":"error","message":str(e)+"; no command is automatically retried."})
        finally:self.lock.release()

# Mock tests import this file with a minimal orca module; no network on import.
import orca
if hasattr(orca,"pages") and hasattr(orca.pages,"PagesPluginCapabilityBase"):
    class FilamentPage(orca.pages.PagesPluginCapabilityBase,Manager):
        def get_name(self):return "Inventure"
        def get_default_config(self):return self.default_config()
        def get_ui(self):return PAGE
        def on_load(self):self.setup()
        def on_unload(self):self.epoch+=1;self.client=None
        def on_message(self,data):self.handle(data)
    CAPABILITY=FilamentPage
else:
    class Fallback(orca.script.ScriptPluginCapabilityBase):
        def get_name(self):return "Inventure (Pages API unavailable)"
        def execute(self):
            return orca.ExecutionResult.failure(orca.PluginResult.RecoverableError,"Update Orca to a build exposing the Pages API.")
    CAPABILITY=Fallback

@orca.plugin
class InventurePlugin(orca.base):
    def register_capabilities(self):
        if hasattr(orca,"request_permissions") and CAPABILITY.__name__=="FilamentPage":
            orca.request_permissions(threading=True)
        orca.register_capability(CAPABILITY)
