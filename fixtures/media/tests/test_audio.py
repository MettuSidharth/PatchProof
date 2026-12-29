import unittest
from media.audio import normalize
class Audio(unittest.TestCase):
    def test_limit(self): self.assertEqual(normalize(2),1);self.assertEqual(normalize(-2),-1)
