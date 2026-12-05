import importlib.util,sys,unittest
from pathlib import Path
p=Path(__file__).resolve().parents[1]/"moonraker"/"bridge.py"
spec=importlib.util.spec_from_file_location("bridge",p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Fake:
    def __init__(self,records=None):self.records=dict(records or {})
    def lanes(self):return dict(self.records)
    def put(self,k,v):self.records[k]=v
    def delete(self,k):del self.records[k]
class Tests(unittest.TestCase):
    def status(self):
        return {"webhooks":{"state":"ready"},"inventure_mcu":{"connected":True,"status_age":.1,"host_revision":"r30"},
          "inventure_orca_sync":{"api_version":1,"generation":"g","host_revision":"r30","tools":[
          {"tool":0,"fresh":True,"loaded":True,"presence":True,"source":"EXTERNAL","evidence":"operator_confirmed","material_name":"Generic PLA","color":"#123456"},
          {"tool":1,"fresh":True,"loaded":False,"presence":False,"source":"CASSETTE","evidence":"unknown"}]}}
    def test_exact(self):
        mat={"Generic PLA @Zortrax Inventure 0.4":{"id":"exact_id","type":"PLA"}}
        want,_=m.desired(self.status(),mat);self.assertEqual(want["inventure_t0"]["filament_id"],"exact_id")
        self.assertNotIn("inventure_t1",want)
        a=Fake();m.reconcile(a,want,False);self.assertEqual(a.records,{})
        m.reconcile(a,want,True);self.assertEqual(a.records,want)
        m.reconcile(a,{},True);self.assertEqual(a.records,{})
    def test_stale(self):
        s=self.status();s["inventure_mcu"]["status_age"]=10
        self.assertEqual(m.desired(s,{})[0],{})
        del s["inventure_orca_sync"];self.assertIsNone(m.desired(s,{})[0])
    def test_r30_rfid(self):
        from test_rfid_adapter import RFIDTests
        s=RFIDTests().status();mat={'Z-PLA @Zortrax Inventure 0.4':{'id':'exact_id','type':'PLA','printable':True}}
        want,_=m.desired(s,mat)
        self.assertEqual(want['inventure_t0']['filament_id'],'exact_id')
        self.assertEqual(want['inventure_t0']['color'],'') # named color is not invented hex
        s['inventure_rfid']['channels'][0]['tag']['uid']='different'
        self.assertEqual(m.desired(s,mat)[0],{})
    def test_current_ledger(self):
        from test_rfid_adapter import RFIDTests
        s=RFIDTests().status();mat={'Z-PLA @Zortrax Inventure 0.4':{'id':'exact_id','type':'PLA','printable':True}}
        c=s['inventure_rfid']['channels'][0]
        c['loaded_material'].update(effective_remaining_mm=9950,stock_state='pending')
        want,_=m.desired(s,mat)
        self.assertEqual(want['inventure_t0']['inventure_remaining_mm'],9950)
        c['loaded_material'].update(effective_remaining_mm=None,stock_state='interrupted')
        self.assertEqual(m.desired(s,mat)[0],{})
    def test_foreign(self):
        foreign={"lane1":{"lane":"0","material":"PLA"}}
        a=Fake(foreign);p=m.reconcile(a,{"inventure_t0":{"lane":"0","inventure_owner":m.OWNER}},True)
        self.assertTrue(p["conflict"]);self.assertEqual(a.records,foreign)
if __name__=="__main__":unittest.main()
