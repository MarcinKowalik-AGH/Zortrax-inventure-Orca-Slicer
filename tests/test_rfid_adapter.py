import unittest
from tools.rfid_adapter import rfid_snapshot,canonical_material
class RFIDTests(unittest.TestCase):
    def status(self):
        tag={'material':'Z-PLA','color':'BLUE','uid':'aabbccdd','remaining_mm':12000,'stock_status':5}
        loaded={'material':'Z-PLA','color':'BLUE','uid':'aabbccdd','remaining_mm':12000,'identity_sha256':'test'}
        return {'webhooks':{'state':'ready'},'inventure_mcu':{'connected':True,'status_age':.1,'inputs_age':.1,'host_revision':'r30',
            'filament_jam':{'sources':{'T0':'CASSETTE','T1':'EXTERNAL'}}},
            'inventure_rfid':{'enabled':True,'allow_writes':False,'channels':[
                {'channel':0,'tool':'T0','source':'CASSETTE','ready':True,'tag':tag,'filament_at_inlet':True,'loaded_material':loaded,'error':None,'module_ok':True},
                {'channel':1,'tool':'T1','source':'EXTERNAL','ready':False,'tag':None,'filament_at_inlet':True,'loaded_material':None,'error':{'code':'NO_TAG'}}]}}
    def test_identity(self):
        s=self.status();t=rfid_snapshot(s)
        self.assertTrue(t[0]['identity_match']);self.assertEqual(t[0]['loaded']['canonical'],'Z-PLA')
        self.assertIsNone(t[1]['loaded']);self.assertTrue(t[1]['inlet'])
    def test_seen_not_loaded(self):
        s=self.status();s['inventure_rfid']['channels'][0]['loaded_material']=None
        t=rfid_snapshot(s)[0];self.assertIsNotNone(t['tag']);self.assertIsNone(t['loaded']);self.assertFalse(t['identity_match'])
    def test_removed_and_replaced(self):
        s=self.status();c=s['inventure_rfid']['channels'][0];c['ready']=False;c['tag']=None
        t=rfid_snapshot(s)[0];self.assertIsNotNone(t['loaded']);self.assertFalse(t['identity_match'])
        c['ready']=True;c['tag']={'uid':'other','material':'Z-ABS'}
        self.assertTrue(rfid_snapshot(s)[0]['identity_conflict'])
        c['filament_at_inlet']=False;self.assertIsNone(rfid_snapshot(s)[0]['loaded'])
    def test_stale(self):
        s=self.status();s['inventure_mcu']['inputs_age']=3
        t=rfid_snapshot(s)[0];self.assertIsNone(t['loaded']);self.assertIsNone(t['tag']);self.assertIsNone(t['inlet'])
    def test_effective_stock(self):
        s=self.status();c=s['inventure_rfid']['channels'][0]
        c['loaded_material'].update(effective_remaining_mm=10345.5,stock_state='pending')
        c['tag'].update(effective_remaining_mm=10345.5,stock_state='pending')
        t=rfid_snapshot(s)[0]
        self.assertEqual(t['loaded']['effective_remaining_mm'],10345.5)
        self.assertEqual(t['loaded']['remaining_mm'],12000)
        c['loaded_material'].update(effective_remaining_mm=None,stock_state='interrupted')
        self.assertIsNone(rfid_snapshot(s)[0]['loaded']['effective_remaining_mm'])
    def test_cached_display_not_authority(self):
        s=self.status();c=s['inventure_rfid']['channels'][0]
        c['display']={'tag':dict(c['tag']),'loaded_material':dict(c['loaded_material']),'filament_at_inlet':True,'tag_current':False}
        c.update(ready=False,tag=None,loaded_material=None,filament_at_inlet=None)
        r=rfid_snapshot(s)[0]
        self.assertIsNone(r['tag']);self.assertIsNone(r['loaded'])
        self.assertIsNotNone(r['display']['loaded']);self.assertFalse(r['identity_match'])
    def test_identity_conflict(self):
        s=self.status();s['inventure_rfid']['channels'][0]['tag']['identity_sha256']='other'
        self.assertTrue(rfid_snapshot(s)[0]['identity_conflict'])
    def test_legacy_and_alias(self):
        s=self.status();del s['inventure_rfid']['channels'][0]['loaded_material']
        self.assertIsNone(rfid_snapshot(s))
        self.assertEqual(canonical_material('Z-ABS v2'),'Z-ABS 2')
        self.assertEqual(canonical_material('Z-ESD v2'),'Z-ESD v2')
if __name__=='__main__':unittest.main()
