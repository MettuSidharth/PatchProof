# Interview study notes

## 30 second explanation

PatchProof targets a developer workflow: if I change a Python module, I want to run relevant tests first without confusing a fast run with a safe one. The scanner builds a dependency graph from the AST, using graph reachability to show why a test is selected even when it imports the changed module indirectly. It executes three actual test suites on a deliberately mutated trusted sample to measure whether selected tests caught the same failures as the full suite. The known reflective import probe proves static analysis is incomplete. It is AI-assisted educational code, so explain the parts you personally understand and reproduce.

## Questions to practice

1. Why AST instead of regex? AST distinguishes language syntax, relative imports and calls from text/comments. It does not execute code or understand all runtime behavior.
2. Why graph edges test -> dependency? Searching from a test to changed modules returns its reason path. Reverse edges could optimize repeated queries.
3. Complexity? AST scanning scales with total source syntax nodes; a BFS is O(V+E) per test, with path-list copying overhead in this small educational implementation. For large graphs, traverse reverse dependencies from changed nodes and reconstruct paths using predecessors.
4. Why package __init__ edges? Importing a submodule also executes relevant package initialization; missing those edges can miss transitive failures.
5. Why literal vs nonliteral dynamic imports? Literal module names can be resolved statically. Computed runtime names may require conservative selection; reflection/aliases beyond the supported syntax can still escape.
6. What is the oracle? Actual full-suite failing modules on the same mutation after confirming clean tests passed. Compare actual selected-run failures, not merely predicted selection.
7. Why not use only selected tests for CI? The limitation probe misses one failure; unknown dependencies and external resources exist. Selected tests are a developer feedback tool, not proof of correctness.
8. Does 52.5% fewer test modules mean 52.5% faster? No. Test modules have unequal cost and interpreter startup dominates these tiny fixtures. Report measured wall time with its limits.
9. Why no arbitrary code upload? Running untrusted Python within the process or a temporary directory is not sandboxing; a safe system requires proper isolation. The demo executes only bundled, authored code with a fixed ID allowlist and timeout.
10. First improvement? Add source-control-aware before/after graph diff, runtime coverage edges, independently reviewed real repository fixtures, and proper isolated test execution. Validate false negative rates before any CI decision.

## Practical exercise

Run garden-offset and inspect tests.test_report -> garden.public -> garden.report -> garden.units. Explain why naive file-name matching sees only test_units. Run media-plugin and explain the nonliteral import fallback. Then run reflect-alias, reproduce the missed test, and propose an explicit policy or runtime signal without claiming perfect static coverage.
