import json
import tempfile
from pathlib import Path
import unittest
from patchproof.core import scan,impact
from patchproof.benchmark import FIXTURES,run_case,run_benchmark

class StaticTests(unittest.TestCase):
    def test_reexport(self):
        r=impact(scan(FIXTURES/"garden"),["garden/units.py"])
        self.assertEqual(r["naive"],["tests.test_units"])
        self.assertEqual(r["selected"],["tests.test_report","tests.test_units"])
        self.assertIn("garden.public",r["reasons"]["tests.test_report"]["path"])
    def test_package_initialiser(self):
        g=scan(FIXTURES/"garden")
        r=impact(g,["garden/__init__.py"])
        self.assertEqual(r["selected"],g.tests)
        self.assertEqual(run_case("garden-init")["conservative"]["recall"],1)
    def test_cycle(self):
        r=impact(scan(FIXTURES/"garden"),["garden/math_b.py"])
        self.assertIn("tests.test_math",r["selected"])
    def test_literal_dynamic(self):
        r=impact(scan(FIXTURES/"garden"),["garden/soil.py"])
        self.assertIn("tests.test_literal",r["selected"])
        self.assertEqual(r["reasons"]["tests.test_literal"]["kind"],"static_path")
    def test_nonliteral_dynamic(self):
        r=impact(scan(FIXTURES/"media"),["media/caption.py"])
        self.assertIn("tests.test_preset",r["selected"])
        self.assertEqual(r["reasons"]["tests.test_preset"]["kind"],"dynamic_fallback")
    def test_rename(self):
        g=scan(FIXTURES/"media");r=impact(g,["media/deleted.py"])
        self.assertEqual(r["selected"],g.tests)
        self.assertTrue(r["fallback"])
    def test_no_changes(self):
        g=scan(FIXTURES/"garden");self.assertEqual(impact(g,[])["selected"],g.tests)
    def test_config_fallback(self):
        g=scan(FIXTURES/"media");self.assertEqual(impact(g,["pyproject.toml"])["selected"],g.tests)
    def test_ast_parse_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"tests").mkdir();(root/"bad.py").write_text("return (")
            (root/"tests/test_one.py").write_text("import bad")
            g=scan(root);self.assertEqual(impact(g,["bad.py"])["selected"],g.tests)
    def test_scanner_does_not_execute(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"danger.py").write_text("raise RuntimeError('must not execute')")
            self.assertEqual(scan(root).parse_errors,[])
    def test_windows_paths(self):
        g=scan(FIXTURES/"garden");self.assertEqual(impact(g,["garden\\units.py"])["selected"],impact(g,["garden/units.py"])["selected"])

class RunnerTests(unittest.TestCase):
    def test_bad_case_never_runs(self):
        with self.assertRaises(ValueError):run_case("../anything")
    def test_real_mutation(self):
        r=run_case("garden-offset")
        self.assertEqual(set(r["full"]["failed"]),{"tests.test_report","tests.test_units"})
        self.assertEqual(r["naive"]["recall"],.5);self.assertEqual(r["conservative"]["recall"],1)
    def test_dynamic_case(self):
        r=run_case("media-plugin");self.assertIn("tests.test_preset",r["full"]["failed"]);self.assertEqual(r["conservative"]["recall"],1)
    def test_rename_case(self):
        r=run_case("media-rename");self.assertTrue(r["decision"]["fallback"]);self.assertEqual(r["conservative"]["recall"],1)
    def test_parse_case(self):
        r=run_case("media-parse");self.assertTrue(r["decision"]["fallback"])
        self.assertEqual(r["conservative"]["recall"],1)
    def test_limitation_probe(self):
        r=run_case("reflect-alias");self.assertEqual(r["slice"],"post-holdout limitation probe");self.assertIn("tests.test_indirect",r["conservative"]["missed"])
    def test_benchmark_counts(self):
        r=run_benchmark()
        self.assertEqual(r["development"]["conservative"]["detected"],14)
        self.assertEqual(r["holdout"]["conservative"]["detected"],10)
        self.assertEqual(r["overall"]["conservative"]["detected"],25)
        self.assertEqual(r["overall"]["oracle_failure_modules"],26)
