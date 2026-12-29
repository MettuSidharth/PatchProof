import unittest
from media.api import clip_duration
class Timeline(unittest.TestCase):
    def test_duration(self): self.assertEqual(clip_duration(3,5,25),50)
