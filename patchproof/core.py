"""Read-only AST dependency graph. Never imports or executes scanned source."""
from __future__ import annotations
import ast
from collections import deque
from dataclasses import dataclass
from importlib.util import resolve_name
from pathlib import Path

@dataclass
class Graph:
    modules: dict[str, str]
    edges: dict[str, set[str]]
    dynamic: set[str]
    parse_errors: list[str]
    tests: list[str]

def module_name(path: str) -> str:
    parts = list(Path(path).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)

def scan(root: Path) -> Graph:
    root = root.resolve()
    modules = {}
    for path in sorted(root.rglob("*.py")):
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            continue
        rel = path.relative_to(root).as_posix()
        if any(part.startswith(".") or part == "__pycache__" for part in Path(rel).parts):
            continue
        name = module_name(rel)
        if name:
            modules[name] = rel
    edges = {name: set() for name in modules}
    dynamic, errors = set(), []
    for name, rel in modules.items():
        # Importing a concrete module executes its package initialisers too.
        bits = name.split(".")
        edges[name].update(".".join(bits[:i]) for i in range(1, len(bits)) if ".".join(bits[:i]) in modules)
        try:
            tree = ast.parse((root / rel).read_text(encoding="utf-8"), filename=rel)
        except (OSError, UnicodeError, SyntaxError) as exc:
            errors.append(f"{rel}: {type(exc).__name__}")
            continue
        package = name if rel.endswith("/__init__.py") else name.rpartition(".")[0]
        il_alias = {"importlib"}
        fn_alias = {"__import__"}
        def add(candidate: str):
            if candidate in modules and candidate != name:
                edges[name].add(candidate)
            prefixes = candidate.split(".")
            edges[name].update(".".join(prefixes[:i]) for i in range(1,len(prefixes)) if ".".join(prefixes[:i]) in modules and ".".join(prefixes[:i]) != name)
        for item in ast.walk(tree):
            if isinstance(item,ast.Import):
                for alias in item.names:
                    add(alias.name)
                    if alias.name == "importlib":
                        il_alias.add(alias.asname or alias.name)
            elif isinstance(item,ast.ImportFrom):
                try:
                    base = resolve_name("." * item.level + (item.module or ""), package) if item.level else item.module or ""
                except (ImportError,ValueError):
                    dynamic.add(name); continue
                add(base)
                for alias in item.names:
                    add(base + "." + alias.name if base else alias.name)
                    if base == "importlib" and alias.name == "import_module":
                        fn_alias.add(alias.asname or alias.name)
                    # Wildcard imports of unknown packages cannot be resolved.
                    if alias.name == "*" and base not in modules:
                        dynamic.add(name)
        for item in ast.walk(tree):
            if not isinstance(item,ast.Call):
                continue
            func = item.func
            dynamic_call = isinstance(func,ast.Name) and func.id in fn_alias
            dynamic_call |= isinstance(func,ast.Attribute) and isinstance(func.value,ast.Name) and func.value.id in il_alias and func.attr == "import_module"
            if isinstance(func,ast.Name) and func.id in {"eval","exec"}:
                dynamic.add(name)
            if dynamic_call:
                if item.args and isinstance(item.args[0],ast.Constant) and isinstance(item.args[0].value,str):
                    target = item.args[0].value
                    if target.startswith("."):
                        # Relative dynamic import requires the explicit runtime
                        # package; conservatively treat it as unresolved.
                        dynamic.add(name)
                    else:
                        add(target)
                else:
                    dynamic.add(name)
    tests = sorted(n for n,p in modules.items() if p.startswith("tests/") and Path(p).name.startswith("test_"))
    return Graph(modules,edges,dynamic,errors,tests)

def shortest_path(graph: Graph, start: str, goals: set[str]) -> list[str] | None:
    queue = deque([(start,[start])]); seen={start}
    while queue:
        current,path = queue.popleft()
        if current in goals:
            return path
        for next_module in sorted(graph.edges.get(current,set())):
            if next_module not in seen:
                seen.add(next_module);queue.append((next_module,path+[next_module]))
    return None

def impact(graph: Graph, changed: list[str]) -> dict:
    paths = {v:k for k,v in graph.modules.items()}
    normalized = [str(p).replace("\\","/") for p in changed]
    unknown = [p for p in normalized if p not in paths]
    goals = {paths[p] for p in normalized if p in paths}
    naive = sorted(t for t in graph.tests if any(Path(graph.modules[t]).stem == "test_"+Path(p).stem or graph.modules[t]==p for p in normalized))
    reasons, fallback = {}, []
    if graph.parse_errors:
        fallback.append("A source file could not be parsed; use full suite.")
    if unknown:
        fallback.append("Unknown, removed or non-Python changed path: "+", ".join(unknown))
    if not changed:
        fallback.append("No changed-path list supplied; use full suite.")
    if fallback:
        for t in graph.tests:
            reasons[t]={"kind":"full_fallback","path":[t],"message":"; ".join(fallback)}
    else:
        for t in graph.tests:
            path=shortest_path(graph,t,goals)
            if path:
                reasons[t]={"kind":"static_path","path":path,"message":"Test reaches a changed module through imports."}
                continue
            dyn=shortest_path(graph,t,graph.dynamic)
            if dyn:
                reasons[t]={"kind":"dynamic_fallback","path":dyn,"message":"Reachable nonliteral dynamic import or execution; keep this test conservatively."}
    return {"changed":normalized,"naive":naive,"selected":sorted(reasons),"reasons":reasons,"fallback":fallback,
            "graph":{"modules":graph.modules,"edges":{k:sorted(v) for k,v in graph.edges.items()},"dynamic":sorted(graph.dynamic),"parse_errors":graph.parse_errors},"all_tests":graph.tests}
