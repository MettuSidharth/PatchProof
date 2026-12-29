# Reproducing the benchmark

The benchmark executes real tests against planted defects created for this project. It is synthetic, not an external benchmark of AI or production repositories.

    python -m patchproof benchmark --report reports/rebuilt.json

The fixtures are:
- Garden: conversion, threshold, soil dryness, cyclic calculations, public re-export and package initialiser.
- Media: frame conversion, dynamic plug-in selection, captions, colors, timeline public API, removed/renamed module, and syntax error.
- Reflect: a deliberately hard reflective alias scenario, added separately after the initial holdout evaluation to expose an analyzer limitation.

Every case starts from a new temporary copy of original fixtures. Run clean tests first and refuse to score if they fail. Inject a single predefined mutation. Perform static analysis of that mutated copy. Run all original test modules for actual failure evidence, then run the naive and conservative selected test modules in separate fresh Python subprocesses. Test-load/import errors count as failure modules; an infrastructure-level process error or timeout is not counted as a passing test. Cases with no full-suite failure cause the benchmark to fail rather than silently inflating scores.

## Metrics

- Failure recall: intersection of actual failing modules in a selected run with actual failing modules in the full run, divided by full-run failures. Failure counts are by module, not individual assertions.
- Module reduction: one minus number of selected test modules divided by full suite size. Aggregate counts sum scenario/module pairs; they are not unique modules or independent trials.
- Observed wall time: measured around each actual subprocess, including interpreter startup but excluding graph analysis/copy/mutation. It is a noisy measurement on tiny suites, not an SLA.
- No tests selected: 0 ms and no detected failures; this intentionally reveals naive false confidence, rather than treating an empty run as a passing test.

The 6 development mutations and 7 separately created holdout mutations are authored synthetic cases. The holdout application differs from the development application; no statistical claims or real-world generalization follow. The 1 reflective-alias case was added after the initial holdout run as a limitation probe, not as a held-out improvement. The engine misses a test in this scenario because a callable imported via getattr is rebound to a local variable. No change was made to mask that limitation. Known nonliteral calls such as importlib.import_module(variable) select reachable tests conservatively, but general Python reflection is undecidable statically.

The first completed run exposed a test-loading issue where import-time RuntimeError could escape the unittest loader. The trusted runner now reports such exceptions as test module load errors. This corrects evaluation plumbing; no dependency-selection change was made.

No third-party dataset is bundled. The methodological inspiration is [SWE-bench evaluation documentation](https://www.swebench.com/SWE-bench/guides/evaluation/), which uses executable test evidence. Public repository benchmarks require pinned environments, dependency audits, provenance and safe sandboxing, and may be future work rather than falsely claimed results.
