import unittest
from garden.units import celsius_to_fahrenheit
class Celsius(unittest.TestCase):
    def test_freezing(self): self.assertEqual(celsius_to_fahrenheit(0),32)
    def test_body(self): self.assertAlmostEqual(celsius_to_fahrenheit(37),98.6)
