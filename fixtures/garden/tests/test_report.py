import unittest
from garden.public import summary
class Report(unittest.TestCase):
    def test_hot(self): self.assertEqual(summary(30), {"fahrenheit":86,"warning":True})
    def test_cold(self): self.assertEqual(summary(0),{"fahrenheit":32,"warning":False})
