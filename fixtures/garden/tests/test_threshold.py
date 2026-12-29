import unittest
from garden.threshold import too_hot
class Threshold(unittest.TestCase):
    def test_edge(self): self.assertTrue(too_hot(30));self.assertFalse(too_hot(29))
