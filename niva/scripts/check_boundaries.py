#!/usr/bin/env python3
"""
================================================================================
 NIVA  ·  scripts/check_boundaries.py  ·  Enforce the 4-layer import rules
================================================================================
 Owner   : @Aashish (Part 4 · system harness)  ·  rules agreed by all four
 Run     : make check      (also step 0 of make system-test and CI)
 What    : Parses every .py file under src/ with `ast` (no code is executed)
           and fails if a module imports a layer it is not allowed to see.
 Why     : "Strictly through defined interfaces" only holds if a machine checks
           it. One accidental `from src.storage import ...` inside the engine
           and the parallel build silently becomes a serial one.
================================================================================
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"

# layer -> layers it may import (besides itself)
ALLOWED: dict[str, set[str]] = {
    "contracts": set(),
    "core": {"contracts"},
    "storage": {"contracts", "core"},
    "engine": {"contracts", "core"},
    "interface": {"contracts", "core"},
}
COMPOSITION_ROOT = SRC / "interface" / "app.py"   # the one file allowed to import everything
FORBIDDEN_THIRD_PARTY = {
    # Keep heavy/IO libraries out of the pure layers.
    "core": {"fastapi", "pipecat", "openai", "sqlite3", "redis", "requests", "httpx"},
    "engine": {"fastapi", "pipecat", "sqlite3", "redis"},
}


def layer_of(path: Path) -> str:
    rel = path.relative_to(SRC)
    return "contracts" if rel.name == "contracts.py" and len(rel.parts) == 1 else rel.parts[0]


def imported_modules(tree: ast.AST) -> list[tuple[int, str]]:
    out: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out += [(node.lineno, a.name) for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            out.append((node.lineno, node.module))
    return out


def main() -> int:
    errors: list[str] = []
    for path in sorted(SRC.rglob("*.py")):
        if "web" in path.parts:
            continue
        layer = layer_of(path) if path.parent != SRC or path.name == "contracts.py" else None
        if layer is None:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for lineno, mod in imported_modules(tree):
            parts = mod.split(".")
            if parts[0] == "src" and len(parts) >= 2:
                target = parts[1]
                if target == layer or path == COMPOSITION_ROOT:
                    continue
                if target not in ALLOWED.get(layer, set()):
                    errors.append(f"{path.relative_to(ROOT)}:{lineno}  layer '{layer}' must not import '{mod}'")
            elif parts[0] in FORBIDDEN_THIRD_PARTY.get(layer, set()):
                errors.append(f"{path.relative_to(ROOT)}:{lineno}  layer '{layer}' must stay free of '{parts[0]}'")
    if errors:
        print("✗ Boundary violations:\n  " + "\n  ".join(errors))
        return 1
    print("✓ Module boundaries OK (contracts ← core ← storage/engine; interface/app.py wires all)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
