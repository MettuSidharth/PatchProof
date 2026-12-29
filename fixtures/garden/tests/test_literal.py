import unittest
from garden.literal import check
class Literal(unittest.TestCase):
    def test_late_import(self): self.assertTrue(check(19));self.assertFalse(check(20))
