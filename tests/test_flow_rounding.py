import json,tempfile,unittest
from pathlib import Path
from tools.generate import build,validate,V,MAX_FLOW,whole_quantity,round_process_quantities

class FlowTests(unittest.TestCase):
    def test_rounding(self):
        original={'bridge_speed':'66.666667','overhang_1_4_speed':'3.56888888','initial_layer_travel_speed':'99.6%','outer_wall_acceleration':'199.5','interlocking_orientation':'22.5','line_width':'0.44','layer_height':'0.08','outer_wall_flow_ratio':'0.95','raft_contact_distance':'0.15','resolution':'0.01'}
        expected=dict(original,bridge_speed='67',overhang_1_4_speed='4',initial_layer_travel_speed='100%',outer_wall_acceleration='200',interlocking_orientation='23')
        self.assertEqual(round_process_quantities(original),expected)
        self.assertEqual(whole_quantity('-1.5'),'-2')
        self.assertEqual(whole_quantity('0'),'0')
        self.assertEqual(whole_quantity('nil'),'nil')
    def test_all_materials_and_modes(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);cat=build(root);validate(root,cat)
            for e in cat['filament_list']:
                f=json.loads((root/V/e['sub_path']).read_text())
                material=f['name'].split(' @')[0]
                self.assertEqual(f['filament_max_volumetric_speed'],[str(MAX_FLOW[material])])
                if max(map(float,f['nozzle_temperature']+f['nozzle_temperature_initial_layer']))>270:
                    self.assertEqual(f['filament_printable'],['0'])
            self.assertEqual(len(MAX_FLOW),32)
            self.assertEqual(MAX_FLOW['Z-PLA'],MAX_FLOW['Generic PLA'])
            self.assertEqual(MAX_FLOW['Z-PETG'],MAX_FLOW['Generic PETG'])
            self.assertEqual(MAX_FLOW['Z-SUPPORT Premium'],MAX_FLOW['Generic BVOH'])
            self.assertEqual(MAX_FLOW['Z-SEMIFLEX'],2)
    def test_all_processes(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);cat=build(root)
            for e in cat['process_list']:
                f=json.loads((root/V/e['sub_path']).read_text())
                self.assertEqual(f['bridge_speed'],'67')
                self.assertEqual(f['raft_contact_distance'],'0.15')
                self.assertEqual(f['line_width'],'0.44')
                self.assertEqual(round_process_quantities(dict(f)),f)
                self.assertEqual(f['print_settings_id'],f['name'])
if __name__=='__main__':unittest.main()
