import unittest
from media.preset import apply
class Preset(unittest.TestCase):
    def test_plugin(self): self.assertEqual(apply("audio",2),1)
