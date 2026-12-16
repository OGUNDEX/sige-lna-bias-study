from pathlib import Path
import unittest,math
from verify import verify,failures,read,REF,check_grid
class Study(unittest.TestCase):
    def test_data(self):verify()
    def test_limits_are_strict(self):
        self.assertEqual(failures(-10,15,2),'S11 S21 NF')
        self.assertEqual(failures(-10.001,15.001,1.999),'none')
        with self.assertRaises(ValueError):failures(-30,math.nan,1)
    def test_duplicate(self):
        group=read(REF,'stress_20')
        with self.assertRaises(ValueError):check_grid(group[:-1]+[group[0]])
    def test_conversions(self):
        z=complex(31.0559,1.98213)
        self.assertAlmostEqual(20*math.log10(abs((z-50)/(z+50))),-12.58,places=2)
        self.assertAlmostEqual(20*math.log10(abs(complex(-2.65092,5.56043))),15.79,places=2)
        self.assertAlmostEqual(10*math.log10(1+(4.86501e-10)**2/(4*1.380649e-23*290*50)),1.12,places=2)
if __name__=='__main__':unittest.main()
