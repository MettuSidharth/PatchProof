import unittest
from media.caption import readable
class Caption(unittest.TestCase):
    def test_spacing(self): self.assertEqual(readable(" hi   there "),"hi there")
