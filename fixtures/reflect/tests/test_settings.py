import unittest
from reflect.settings import enabled
class Config(unittest.TestCase):
    def test_enabled(self): self.assertTrue(enabled())
