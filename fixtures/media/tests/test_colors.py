import unittest
from media.colors import brightness
class Colors(unittest.TestCase):
    def test_average(self): self.assertEqual(brightness(12,36,6),18)
