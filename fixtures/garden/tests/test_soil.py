import unittest
from garden.soil import dry
class Soil(unittest.TestCase):
    def test_edge(self): self.assertTrue(dry(19));self.assertFalse(dry(20))
