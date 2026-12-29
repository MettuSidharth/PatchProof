# PatchProof

**Change a file. Know what to test.** A compact Python experiment in explainable test-impact analysis, actual mutation testing, and the limits of static dependency tracking.

![PatchProof workflow showing the actual temperature-conversion regression](docs/workflow.svg)

## Abstract

A change in a Python helper can break tests that never mention that helper's name: dependencies propagate through imports, re-exports, package initialisers and cycles. PatchProof parses trusted fixture source with Python's AST, constructs a module dependency graph, and selects tests with a visible path to changed modules. It compares this approach with naive matching by file name. It then injects a curated software defect into a disposable copy of a clean fixture and runs the full suite and both selected suites to measure actual failure recall and selection reduction. The local dashboard shows actual test results, not predicted or simulated pass badges.

## Run it

Python 3.10+ (standard library only).

    python -m patchproof scenarios
    python -m patchproof demo --case garden-offset
    python -m patchproof demo --case media-plugin --json
    python -m patchproof benchmark --report reports/rebuilt.json
    python -B -m unittest discover -s tests -v

The dashboard entry point is:

    python -m patchproof.web --port 8767

Open http://127.0.0.1:8767/ in the same computer's browser. Choose a regression and press Run tests. Stop with Ctrl+C. No API keys, dependencies, external requests or arbitrary code inputs. Only the original bundled fixture cases execute.

## Architecture

1. Static source discovery and AST parsing (never import the scanned source).
2. Construct directed edges from importing module to imported module, including common relative imports, package initialisers, literal dynamic imports, aliases and re-exports.
3. Breadth-first search from every test module to changed modules, retaining the shortest explanation path. Cycles terminate with a visited set.
4. Keep tests reaching known nonliteral dynamic imports or direct eval/exec sites conservatively; run the full suite for unknown/deleted paths, malformed code or missing change lists.
5. Execute only trusted bundled test fixtures in a temporary copy: clean suite, injected mutation full suite (the oracle), naive selected suite and conservative selected suite. A failing module is counted once even when multiple assertions fail.

The naive comparator selects test modules whose file names match changed source file names. It intentionally has no transitive graph. This is not an attempt to compare to an advanced production test-impact framework.

## Measured results

Recorded on Python 3.12 Linux. Full suite passed before every mutation; every injected mutation produced actual failing modules. The independent-in-design holdout fixture uses a different fictional application and separately authored changes, not an independently labelled or real-world corpus.

| Slice | Full-suite failing modules | Naive caught | PatchProof caught | PatchProof test modules selected |
|---|---:|---:|---:|---:|
| Garden development, 6 mutations | 14 | 4 (28.6%) | 14 (100%) | 14 / 36 (61.1% fewer) |
| Media distinct holdout, 7 mutations | 10 | 6 (60.0%) | 10 (100%) | 23 / 42 (45.2% fewer) |
| Reflective alias limitation probe, 1 mutation | 2 | 1 (50.0%) | 1 (50.0%) | 1 / 2 |
| Total | 26 | 11 (42.3%) | 25 (96.2%) | 38 / 80 (52.5% fewer) |

The limitation probe was added after the initial holdout run to demonstrate an explicitly recognized failure mode, not tuned away or pooled into the independent holdout score. The lost failure occurs through a reflective import alias that static inspection cannot resolve. **A full CI run remains mandatory.** Selection reduction is not the same as guaranteed runtime speedup. In the included recorded run, selected wall time was 1007.9 ms versus 1049.5 ms full, with the holdout slightly slower than full (493.5 vs 488.2 ms). Tiny subprocess startup overhead, machine load and execution order dominate these values. Reruns differ. Timing is the actual selected/full subprocess wall time; it excludes AST analysis and mutation setup, so it is not an end-to-end speedup.

See [benchmark-results.json](benchmark-results.json) for case-level result evidence, [BENCHMARK.md](BENCHMARK.md) for methodology and limitations, and [INTERVIEW_NOTES.md](INTERVIEW_NOTES.md) for study guidance.

## Repository map

- patchproof/core.py: AST graph discovery, BFS paths, naive and cautious selection.
- patchproof/benchmark.py: fixed allowlist of mutation scenarios; clean/full/selected test executions.
- patchproof/web.py and dashboard.html: loopback-only local HTTP dashboard.
- fixtures/: three original fictional applications and their test suites.
- tests/: 25 unit and local HTTP integration tests.
- docs/workflow.svg: self-contained vector diagram of an actual example.
- benchmark-results.json: reproducible benchmark output, with timing caveats.

## Supported scan scope

The scanner assumes a flat repository-root Python import layout (for example package/module.py with package initialisers); it discovers .py files rooted in that tree and tests under tests/ whose file names begin with test_. It ignores hidden files, bytecode directories, and symlinked files. It does not resolve arbitrary src-layout import configuration, namespace-package ambiguity, multiple roots, test plugins, pytest discovery patterns, external dependency code, or runtime import search paths. Modules are identified by root-relative dotted paths. The dashboard and public CLI only scan source from their fixed bundled fixtures, although the internal read-only scan function can inspect a caller-provided local path without importing it.

The analyzer recognizes static import/from statements, common aliases, relative imports, local submodule candidates and direct literal importlib.import_module or __import__ calls. Nonliteral recognized calls and direct eval/exec mark the reachable test as uncertain. It cannot discover every indirect alias, runtime plugin or dynamically generated dependency. Unknown/removed paths, non-Python changes, parse errors, and missing change lists trigger full-suite selection.

## Limits, sources and transparency

No uploaded code execution, no external services and no real user records. The temporary folder is a cleanup mechanism, **not a security sandbox**. This implementation does not claim to safely execute arbitrary code. The HTTP API accepts only exact bundled case IDs, never repository paths or commands. Python has runtime dependencies that static AST analysis cannot see: reflective imports, monkey-patching, extension modules, loading data/config files, generated modules, and imports hidden behind frameworks. The conservative selector demonstrated here can miss failures. It is assistive tooling and does not replace full tests.

SWE-bench's original methodology applies patches and uses test execution to check issue resolution ([official benchmark documentation](https://www.swebench.com/SWE-bench/guides/evaluation/)). This project borrows the principle of executable evidence only. No SWE-bench repositories, source code, or task text were copied or executed; the scores above are not SWE-bench or LLM results. The benchmark fixtures, implementation, documentation and visuals are original AI-assisted educational work, not original research or production tooling. Review and reproduce before claiming personal authorship or understanding.
