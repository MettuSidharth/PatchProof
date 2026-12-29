"""Run ONLY bundled original scenarios; no user-supplied code or paths execute."""
from __future__ import annotations
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from .core import scan,impact

ROOT=Path(__file__).resolve().parent.parent
FIXTURES=ROOT/"fixtures"
# Each scenario contains a trusted, hand-written one-line mutation, not model output.
SCENARIOS={
 "garden-offset":("garden","Temperature conversion offset",{"garden/units.py":("+ 32","+ 31")}),
 "garden-threshold":("garden","Boundary warning lost",{"garden/threshold.py":(">= 30","> 30")}),
 "garden-soil":("garden","Wrong dryness boundary",{"garden/soil.py":("< 20","< 19")}),
 "garden-cycle":("garden","Cycle hides changed multiplier",{"garden/math_b.py":("* 2","* 3")}),
 "garden-reexport":("garden","Re-exported report logic",{"garden/report.py":("too_hot(celsius)","not too_hot(celsius)")}),
 "garden-init":("garden","Package initialiser regression",{"garden/__init__.py":('"""Fictional greenhouse monitoring package."""','raise RuntimeError("fixture import regression")')}),
 "media-frames":("media","Frame count rounding error",{"media/timecode.py":("round(seconds * fps)","round(seconds * fps) + 1")}),
 "media-plugin":("media","Dynamic audio plug-in changes",{"media/audio.py":("min(1,value)","min(0.9,value)")}),
 "media-caption":("media","Caption spacing regression",{"media/caption.py":('" ".join','"-".join')}),
 "media-colors":("media","Brightness arithmetic",{"media/colors.py":("//3","//2")}),
 "media-reexport":("media","Timeline duration regression",{"media/timeline.py":("end-start","end")}),
 "media-rename":("media","Module renamed without updating re-export",{"media/api.py":None}),
 "reflect-alias":("reflect","Reflective import alias (known limitation)",{"reflect/settings.py":("return True","return False")}),
 "media-parse":("media","Malformed changed source",{"media/timecode.py":("return round(seconds * fps)","return (")}),
}
CHILD = r"""
import importlib, json, sys, unittest, time
rows=[]
class Silent:
    def write(self, _): pass
    def flush(self): pass
for module in sys.argv[1:]:
    start=time.perf_counter()
    try:
        suite=unittest.defaultTestLoader.loadTestsFromName(module)
        result=unittest.TextTestRunner(stream=Silent()).run(suite)
        rows.append({"module":module,"tests":result.testsRun,"failures":len(result.failures),"errors":len(result.errors),"passed":result.wasSuccessful(),"test_ms":(time.perf_counter()-start)*1000})
    except Exception as exc:
        rows.append({"module":module,"tests":0,"failures":0,"errors":1,"passed":False,"test_ms":(time.perf_counter()-start)*1000,"load_error":type(exc).__name__})
print(json.dumps(rows))
"""

def slice_name(family):
    return {"garden":"development","media":"distinct holdout fixture","reflect":"post-holdout limitation probe"}[family]

def scenarios():
    return [{"id":k,"family":v[0],"title":v[1],"slice":slice_name(v[0])} for k,v in SCENARIOS.items()]

def _run(root:Path,tests:list[str])->dict:
    if not tests:
        return {"modules":[],"failed":[],"tests":0,"wall_ms":0.0}
    env={k:v for k,v in os.environ.items() if not k.startswith("PYTHON")}
    env["PYTHONDONTWRITEBYTECODE"]="1"
    start=time.perf_counter()
    proc=subprocess.run([sys.executable,"-B","-c",CHILD,*tests],cwd=root,env=env,capture_output=True,text=True,timeout=12,check=False)
    elapsed=(time.perf_counter()-start)*1000
    if proc.returncode!=0:
        raise RuntimeError("Trusted fixture runner failed (not a test result): "+proc.stderr[-300:])
    rows=json.loads(proc.stdout)
    if [r["module"] for r in rows]!=tests:
        raise RuntimeError("Fixture runner did not execute expected modules")
    return {"modules":rows,"failed":[r["module"] for r in rows if not r["passed"]],"tests":sum(r["tests"] for r in rows),"wall_ms":round(elapsed,3)}

def _mutate(root:Path, changes:dict):
    changed=[]
    for rel,replacement in changes.items():
        path=root/rel;changed.append(rel)
        if replacement is None:
            new=path.with_name("renamed_"+path.name)
            path.rename(new);changed.append(new.relative_to(root).as_posix())
        else:
            before,after=replacement
            original=path.read_text(encoding="utf-8")
            if original.count(before)!=1:raise RuntimeError("Curated mutation no longer unique")
            path.write_text(original.replace(before,after),encoding="utf-8")
    return changed

def run_case(case_id:str)->dict:
    if case_id not in SCENARIOS:raise ValueError("Choose a bundled scenario")
    family,title,changes=SCENARIOS[case_id]
    with tempfile.TemporaryDirectory(prefix="patchproof-") as tmp:
        root=Path(tmp)/family;shutil.copytree(FIXTURES/family,root,ignore=shutil.ignore_patterns("__pycache__","*.pyc"))
        baseline=scan(root)
        clean=_run(root,baseline.tests)
        if clean["failed"]:raise RuntimeError("Clean fixture tests failed")
        modified=_mutate(root,changes)
        decision=impact(scan(root),modified)
        all_run=_run(root,baseline.tests)
        if not all_run["failed"]:raise RuntimeError("Mutation is not detected by curated full suite")
        naive_run=_run(root,decision["naive"])
        advised_run=_run(root,decision["selected"])
        oracle=set(all_run["failed"])
        # Do not infer failure recall merely from selection: actual selected-run failures count.
        def metrics(result,selected):
            observed=set(result["failed"])
            return {**result,"selected":selected,"detected":len(oracle&observed),"missed":sorted(oracle-observed),
                    "recall":len(oracle&observed)/len(oracle),"selected_modules":len(selected),
                    "module_reduction":1-len(selected)/len(baseline.tests),
                    "wall_saved_ms":round(all_run["wall_ms"]-result["wall_ms"],3)}
        return {"id":case_id,"family":family,"title":title,"slice":slice_name(family),
                "decision":decision,"baseline_tests":clean["tests"],
                "full":all_run,"naive":metrics(naive_run,decision["naive"]),
                "conservative":metrics(advised_run,decision["selected"])}

def aggregate(rows:list[dict])->dict:
    oracle=sum(len(r["full"]["failed"]) for r in rows)
    full_modules=sum(len(r["decision"]["all_tests"]) for r in rows)
    full_time=sum(r["full"]["wall_ms"] for r in rows)
    output={"cases":len(rows),"oracle_failure_modules":oracle,"full_test_modules":full_modules,"full_wall_ms":round(full_time,3)}
    for key in ("naive","conservative"):
        selected=sum(r[key]["selected_modules"] for r in rows)
        found=sum(r[key]["detected"] for r in rows)
        elapsed=sum(r[key]["wall_ms"] for r in rows)
        output[key]={"detected":found,"missed":oracle-found,"recall":found/oracle if oracle else None,
                     "selected_modules":selected,"module_reduction":1-selected/full_modules if full_modules else None,
                     "wall_ms":round(elapsed,3),"wall_saved_ms":round(full_time-elapsed,3),
                     "cases_with_missed_failure":sum(bool(r[key]["missed"]) for r in rows)}
    return output

def run_benchmark()->dict:
    rows=[run_case(k) for k in SCENARIOS]
    return {"methodology":"Actual trusted synthetic fixture mutations; full-suite failures as oracle; independent fixture family authored separately, not a real-world benchmark.",
            "development":aggregate([r for r in rows if r["family"]=="garden"]),
            "holdout":aggregate([r for r in rows if r["family"]=="media"]),
            "limitation_probe":aggregate([r for r in rows if r["family"]=="reflect"]),"overall":aggregate(rows),"cases":rows}
