import unittest
from reflect.adapter import status
class Adapter(unittest.TestCase):
    def test_reflective(self): self.assertTrue(status())
