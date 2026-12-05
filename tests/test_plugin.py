import importlib.util,sys,types,unittest
from pathlib import Path
orca=types.ModuleType('orca')
orca.base=type('Base',(),{})
orca.plugin=lambda cls:cls
orca.pages=types.SimpleNamespace(PagesPluginCapabilityBase=type('Page',(),{}))
sys.modules['orca']=orca
p=Path(__file__).resolve().parents[1]/'plugins'/'inventure.py'
spec=importlib.util.spec_from_file_location('iv_plugin',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Tests(unittest.TestCase):
    def status(self):
        return {'webhooks':{'state':'ready'},'print_stats':{'state':'standby'},'idle_timeout':{'state':'Ready'},
          'inventure_mcu':{'connected':True,'inputs_age':.1,'status_age':.1,'allow_actuators':True,
          'inputs':{'raw':{'t0_a':1,'t0_b':0}},'filament_jam':{'active':False,'sources':{'T0':'EXTERNAL'},'monitor':{'transport_owner':None}},'material_service':{'session':None}},'inventure_tools':{'running':False}}
    def test_gate(self):
        data=self.status();cmd={'INVENTURE_TOOL_MATERIAL':''}
        self.assertTrue(m.norm(data,cmd)['load_allowed'])
        data['print_stats']['state']='printing';self.assertFalse(m.norm(data,cmd)['load_allowed'])
        data['print_stats']['state']='standby';data['inventure_mcu']['inputs_age']=3
        self.assertFalse(m.norm(data,cmd)['load_allowed'])
        self.assertIsNone(m.norm(data,cmd)['tools'][0]['a'])
    def test_reply_while_service_moves(self):
        data=self.status();data['idle_timeout']['state']='Printing'
        snap=m.norm(data,{'INVENTURE_TOOL_MATERIAL':''})
        self.assertFalse(snap['load_allowed']);self.assertTrue(snap['reply_allowed'])
        data['print_stats']['state']='printing';self.assertFalse(m.norm(data,{})['reply_allowed'])
    def test_unknown(self):
        self.assertFalse(m.norm({}, {})['load_allowed'])
    def test_allowlist(self):
        self.assertEqual(m.service_command('T1','EXTERNAL','UNLOAD'),'INVENTURE_TOOL_MATERIAL TOOL=T1 SOURCE=EXTERNAL ACTION=UNLOAD')
        with self.assertRaises(ValueError):m.service_command('T1\nG28','EXTERNAL','LOAD')
        self.assertFalse(m.allowed_prompt('G28'))
    def test_prompt(self):
        cmd='INVENTURE_ZORTRAX OP=CHOOSE TOKEN='+'a'*32+' INDEX=1'
        def r(msg):return {'time':100,'type':'response','message':'// '+msg}
        records=[r('action:prompt_begin Load'),r('action:prompt_button Yes|'+cmd),r('action:prompt_show')]
        self.assertEqual(m.parse_prompt(records,99,101)['buttons'][0]['command'],cmd)
        self.assertIsNone(m.parse_prompt(records,101,102))
        self.assertIsNone(m.parse_prompt(records+[r('action:prompt_end')],99,101))
        self.assertIsNone(m.parse_prompt(records,99,300))
        unrelated=[r('action:prompt_begin Calibration'),r('action:prompt_button Yes|'+cmd),r('action:prompt_show')]
        self.assertIsNone(m.parse_prompt(unrelated,99,101))
    def test_parked_service_gate(self):
        data=self.status();cmd={'INVENTURE_TOOL_MATERIAL':'','INVENTURE_PAUSE_MATERIAL':''}
        data['print_stats']['state']='paused'
        data['inventure_tools']['pause']={'phase':'paused','parked':True,'pcb_cooling':[],'material':None}
        self.assertTrue(m.norm(data,cmd)['load_allowed'])
        data['inventure_tools']['pause']['material']='working'
        self.assertFalse(m.norm(data,cmd)['load_allowed'])
        self.assertTrue(m.norm(data,cmd)['reply_allowed'])
        data['inventure_tools']['pause']['parked']=False
        self.assertFalse(m.norm(data,cmd)['reply_allowed'])
        data['inventure_tools']['pause']['parked']=True;data['inventure_tools']['pause']['pcb_cooling']=['T0']
        self.assertFalse(m.norm(data,cmd)['load_allowed'])
    def test_live_rfid_not_db(self):
        from test_rfid_adapter import RFIDTests
        data=RFIDTests().status()
        m.CATALOG={'Z-PLA':{'name':'Z-PLA @Zortrax Inventure 0.4','id':'ivpla','printable':True,'support':False}}
        snap=m.norm(data,{})
        self.assertEqual(snap['tools'][0]['loaded_preset'],'Z-PLA @Zortrax Inventure 0.4')
        self.assertTrue(snap['tools'][0]['rfid']['identity_match'])
        data['inventure_rfid']['channels'][0]['loaded_material']=None
        snap=m.norm(data,{})
        self.assertIsNone(snap['tools'][0]['loaded_preset'])
        self.assertEqual(snap['tools'][0]['cassette_preset'],'Z-PLA @Zortrax Inventure 0.4')
    def test_url(self):
        self.assertEqual(m.endpoint('http://inventure.local:7125/'),'http://inventure.local:7125')
        with self.assertRaises(ValueError):m.endpoint('http://user:pass@printer:7125')
if __name__=='__main__':unittest.main()
