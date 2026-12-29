import unittest
from media.timecode import frames
class Frames(unittest.TestCase):
    def test_seconds(self): self.assertEqual(frames(1.5,24),36)
