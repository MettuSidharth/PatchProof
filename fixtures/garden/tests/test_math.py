import unittest
from garden.math_a import adjusted
from garden.math_b import safe
class Math(unittest.TestCase):
    def test_cycle(self): self.assertEqual(adjusted(4),8);self.assertEqual(safe(-1),0)
