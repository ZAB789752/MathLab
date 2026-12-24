"""Numerical cross-check of the independent analytic proof (not a proof by sampling)."""
import math
import unittest
from server import validate_widget
class ChallengeTests(unittest.TestCase):
    def f(self,a,b,x):return math.log(x/(2-x))+a*x+b*(x-1)**3
    def d(self,a,b,x):return 2/(x*(2-x))+a+3*b*(x-1)**2
    def test_params(self):
        self.assertIsNotNone(validate_widget({"type":"log_symmetry","params":{"a":-2,"b":-2/3,"x":1.4}},"math"))
        self.assertIsNone(validate_widget({"type":"log_symmetry","params":{"a":-2,"b":-2/3,"x":2}},"math"))
        self.assertIsNone(validate_widget({"type":"log_symmetry","params":{"a":-2,"b":-2/3,"x":1.4}},"chemistry"))
    def test_derivative_minimum(self):
        self.assertEqual(self.d(-2,0,1),0)
        self.assertLess(self.d(-2.01,0,1),0)
        for i in range(1,200):
            self.assertGreaterEqual(self.d(-2,0,i/100),0)
    def test_symmetry(self):
        for a,b in [(-2,0),(-1.5,-1),(3,2)]:
            for i in range(2,100):self.assertAlmostEqual(self.f(a,b,1+i/100)+self.f(a,b,1-i/100),2*a,places=10)
    def test_threshold(self):
        for b in [-2/3,0,2]:
            for i in range(2,100):
                t=i/100;self.assertGreater(self.f(-2,b,1+t),-2);self.assertLess(self.f(-2,b,1-t),-2)
        for b in [-2/3-.01,-1,-3]:
            self.assertLess(self.f(-2,b,1.02),-2)
