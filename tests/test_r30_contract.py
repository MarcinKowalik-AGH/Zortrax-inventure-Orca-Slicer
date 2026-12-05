import unittest
from r30_parser import parser,lifecycle
class Contract(unittest.TestCase):
    def setUp(self):self.prepare=parser()
    def test_valid(self):
        plan,prepared=self.prepare(b'M104 S220\nG90\nM83\nPRINT_START TOOL=0 T0_TEMP=220 T1_TEMP=220 LOAD=0 MESH=AUTO\nT0\nG1 X50 Y50 E1\nT1\nG1 X60 Y50 E1\nPRINT_END\n')
        self.assertEqual(plan.tools,(0,1));self.assertIn('; M104 S220',prepared)
    def test_cleaning_and_stock(self):
        scope=lifecycle()
        start='G90\nM83\nPRINT_START TOOL=0 T0_TEMP=220 T1_TEMP=220 CHAMBER_TEMP=40 LOAD=1 PRIME=1 MESH=AUTO\n'
        body='G1 X50 Y50 E10 F1200\nT1 P1\nG1 X60 Y50 E10\nT0 P2\nG1 X70 Y50 E10\nPRINT_END\n'
        plan,prepared=self.prepare((start+body).encode())
        self.assertTrue(plan.auto_load and plan.prime);self.assertEqual(plan.chamber_target,40)
        self.assertEqual(plan.tools,(0,1))
        stock=scope['stock_requirements'](prepared,plan,[(20,20),(1,2.02),(50,50)],[0,0],False)
        self.assertGreater(stock[0],20);self.assertGreater(stock[1],0)
        for invalid in ('T1 P3','T2 P1','T1 P1 P2'):
            with self.assertRaises(ValueError):self.prepare((start+body.replace('T1 P1',invalid)).encode())
        # Duplicate selection must not add cleaning stock.
        duplicate=prepared.replace('T1 P1\n','T1 P1\nT1 P2\n')
        self.assertEqual(scope['stock_requirements'](duplicate,plan,[(20,20),(1,2.02),(50,50)],[0,0],False),stock)
    def test_chamber_prelude_and_numbered_selection(self):
        raw=b'M191 S40\nPRINT_START TOOL=0 T0_TEMP=220 T1_TEMP=220\nN10 T1 P2*44\nPRINT_END\nM141 S0\n'
        plan,prepared=self.prepare(raw)
        self.assertEqual(plan.chamber_target,40);self.assertIn('T1 P2\n',prepared)
        self.assertIn('; M141 S0',prepared)
    def test_reject(self):
        for start,body in [('TOOL=INVALID T0_TEMP=220','T0\n'),('TOOL=0 T0_TEMP=220','T1\n'),('TOOL=0 T0_TEMP=220 T1_TEMP=220','T0\n'),('TOOL=0 T0_TEMP=220','G28\n')]:
            with self.subTest(start=start,body=body):
                with self.assertRaises(ValueError):self.prepare(('G90\nM83\nPRINT_START '+start+'\n'+body+'PRINT_END\n').encode())
if __name__=='__main__':unittest.main()
