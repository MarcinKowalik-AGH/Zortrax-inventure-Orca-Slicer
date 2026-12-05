"""Pure adapter for R30 RFID status (05840d0 and c2931fa)."""
import math
import re

RFID_SCHEMA = "r30-cartridge-rfid-20261204"
def _rf_obj(value):
    return value if isinstance(value,dict) else {}
def _rf_fresh(age):
    return type(age) in (float,int) and math.isfinite(age) and 0<=age<=.75
def canonical_material(value):
    if not isinstance(value,str):return None
    # Audited aliases only; do not map arbitrary variants to similar materials.
    aliases={"z-abs v2":"Z-ABS 2","basf ultrafuse bvoh":"Generic BVOH"}
    return aliases.get(value.strip().casefold(),value.strip())
def _rf_text(value):
    return value.strip()[:120] if isinstance(value,str) and value.strip() else None
def _rf_len(value):
    return value if type(value) in (int,float) and math.isfinite(value) and value>=0 else None
def _rf_tag(value):
    value=_rf_obj(value)
    material=_rf_text(value.get("material"))
    if not material:return None
    uid=_rf_text(value.get("uid"))
    # New host stock ledger is authoritative. Never substitute old tag stock
    # when effective_remaining_mm is explicitly unavailable.
    ledger="effective_remaining_mm" in value or "stock_state" in value
    state=_rf_text(value.get("stock_state")) if ledger else "legacy_tag"
    effective=_rf_len(value.get("effective_remaining_mm")) if ledger else None
    if ledger and state not in ("on_tag","pending"):effective=None
    return {"material":material,"canonical":canonical_material(material),
            "color":_rf_text(value.get("color")),"uid":uid,
            "identity":_rf_text(value.get("identity_sha256")),
            "remaining_mm":_rf_len(value.get("remaining_mm")),
            "effective_remaining_mm":effective,"stock_state":state,"stock_ledger":ledger,
            "stock_status":value.get("stock_status") if type(value.get("stock_status")) is int else None}
def rfid_snapshot(status):
    """Cassette seen != material loaded. Reject unknown/stale or malformed schemas."""
    board=_rf_obj(status.get("inventure_mcu"))
    root=_rf_obj(status.get("inventure_rfid"))
    channels=root.get("channels")
    if root.get("enabled") is not True or root.get("allow_writes") is not False or not isinstance(channels,list) or len(channels)!=2:
        return None
    if any(not isinstance(c,dict) or type(c.get("channel")) is not int or c.get("tool")!="T"+str(c["channel"]) or not {"ready","tag","filament_at_inlet","source","loaded_material","error"}<=c.keys() for c in channels) or {c["channel"] for c in channels}!={0,1}:
        return None
    fresh=(_rf_obj(status.get("webhooks")).get("state")=="ready" and board.get("connected") is True
           and _rf_fresh(board.get("status_age")) and _rf_fresh(board.get("inputs_age")))
    sources=_rf_obj(_rf_obj(board.get("filament_jam")).get("sources"))
    result=[]
    for c in sorted(channels,key=lambda c:c["channel"]):
        source=c["source"] if c["source"] in ("CASSETTE","EXTERNAL") else "UNKNOWN"
        if c["tool"] in sources and sources[c["tool"]]!=source:source="UNKNOWN"
        inlet=c["filament_at_inlet"] if fresh and type(c["filament_at_inlet"]) is bool else None
        tag=_rf_tag(c["tag"]) if fresh and c["ready"] is True and c["error"] is None else None
        loaded=_rf_tag(c["loaded_material"]) if fresh and inlet is True and source=="CASSETTE" else None
        # The debounced display fields improve UI continuity only. Do not
        # promote cached display data into authoritative sync or motion gates.
        display=_rf_obj(c.get("display"))
        display_inlet=display.get("filament_at_inlet") if fresh and type(display.get("filament_at_inlet")) is bool else None
        display_tag=_rf_tag(display.get("tag")) if fresh else None
        display_loaded=_rf_tag(display.get("loaded_material")) if fresh and display_inlet is True and source=="CASSETTE" else None
        # The host can retain a loaded record after removing the cassette.
        # If a different cassette is now visible, never claim it is the loaded one.
        match=bool(tag and loaded and tag["uid"] and loaded["uid"] and tag["uid"].casefold()==loaded["uid"].casefold()
                   and tag["canonical"]==loaded["canonical"]
                   and (not tag["identity"] or not loaded["identity"] or tag["identity"]==loaded["identity"]))
        conflict=bool(tag and loaded and not match)
        result.append({"tool":c["tool"],"channel":c["channel"],"source":source if fresh else "UNKNOWN",
            "inlet":inlet,"tag":tag,"loaded":loaded,"identity_match":match,"identity_conflict":conflict,
            "error":_rf_text(_rf_obj(c["error"]).get("code")) if fresh else None,
            "module_ok":c.get("module_ok") if fresh else None,"busy":c.get("busy") if fresh else None,
            "fresh":fresh,"display":{"inlet":display_inlet,"tag":display_tag,"loaded":display_loaded,
                       "tag_current":bool(fresh and display.get("tag_current") is True)},
            "stock_write_error":_rf_text(c.get("stock_write_error")) if fresh else None})
    return result
