import unittest
from r30_parser import parser
class Contract(unittest.TestCase):
    def setUp(self):self.prepare=parser()
    def test_valid(self):
        plan,prepared=self.prepare(b'M104 S220\nG90\nM83\nPRINT_START TOOL=0 T0_TEMP=220 T1_TEMP=220 LOAD=0 MESH=AUTO\nT0\nG1 X50 Y50 E1\nT1\nG1 X60 Y50 E1\nPRINT_END\n')
        self.assertEqual(plan.tools,(0,1));self.assertIn('; M104 S220',prepared)
    def test_reject(self):
        for start,body in [('TOOL=INVALID T0_TEMP=220','T0\n'),('TOOL=0 T0_TEMP=220','T1\n'),('TOOL=0 T0_TEMP=220 T1_TEMP=220','T0\n'),('TOOL=0 T0_TEMP=220','G28\n')]:
            with self.subTest(start=start,body=body):
                with self.assertRaises(ValueError):self.prepare(('G90\nM83\nPRINT_START '+start+'\n'+body+'PRINT_END\n').encode())
if __name__=='__main__':unittest.main()
