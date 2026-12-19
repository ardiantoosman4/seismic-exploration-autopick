"""Import rules between the layers of sepick (docs/architecture/overview.md, decision S-002).

1. Only orchestration modules (``experiment``, ``plotting``) may import orchestration modules.
2. The picker core may not import evaluation or benchmark code, nor the analytic reference travel
   times in ``kinematics.analytic``: the picker must never see the answers it is judged against.
3. ``inference`` is generic dynamic programming: it imports no other sepick subpackage, so it can
   be tested against brute force on plain arrays.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

PACKAGE = "sepick"
SRC = Path(__file__).resolve().parents[1] / "src" / PACKAGE

PICKER_CORE = frozenset({"io", "preprocessing", "likelihood", "kinematics", "inference", "picking"})
ASSESSMENT = frozenset({"evaluation", "benchmarks"})
ORCHESTRATION = frozenset({"experiment", "plotting"})
ANALYTIC_REFERENCE = f"{PACKAGE}.kinematics.analytic"


def _layer(module: str) -> str | None:
    """Layer of a module: 'sepick.kinematics.signed_moveout' -> 'kinematics'.

    None for the package root and for modules outside sepick.
    """
    parts = module.split(".")
    if parts[0] != PACKAGE or len(parts) < 2:
        return None
    return parts[1]


def _within(module: str, target: str) -> bool:
    return module == target or module.startswith(target + ".")


def forbidden(importer: str, imported: str) -> str | None:
    """Return why module ``importer`` may not import ``imported``, or None if it may."""
    src, dst = _layer(importer), _layer(imported)
    if dst is None:
        return None
    if dst in ORCHESTRATION and src not in ORCHESTRATION:
        return "only experiment orchestration may import experiment or plotting code"
    if src in PICKER_CORE:
        if dst in ASSESSMENT:
            return "the picker must not depend on evaluation or benchmark code"
        if _within(imported, ANALYTIC_REFERENCE) and not _within(importer, ANALYTIC_REFERENCE):
            return "the picker must not use the analytic reference travel times"
    if src == "inference" and dst != "inference":
        return "inference is generic dynamic programming and imports no other sepick layer"
    return None


def imports_of(source: str, module: str, is_package: bool) -> list[str]:
    """Absolute names of everything imported by ``source`` (the code of ``module``).

    For ``from X import name`` both ``X`` and ``X.name`` are returned, because ``name`` may be a
    submodule. Relative imports are resolved against ``module``.
    """
    found: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = module.split(".")
                if not is_package:
                    base = base[:-1]
                base = base[: len(base) - (node.level - 1)]
                prefix = ".".join(base)
                target = f"{prefix}.{node.module}" if node.module else prefix
            else:
                target = node.module or ""
            found.append(target)
            found.extend(f"{target}.{alias.name}" for alias in node.names if alias.name != "*")
    return found


def _module_name(path: Path) -> tuple[str, bool]:
    parts = list(path.relative_to(SRC.parent).with_suffix("").parts)
    is_package = parts[-1] == "__init__"
    if is_package:
        parts = parts[:-1]
    return ".".join(parts), is_package


def test_package_follows_import_rules() -> None:
    violations = []
    for path in sorted(SRC.rglob("*.py")):
        module, is_package = _module_name(path)
        for imported in imports_of(path.read_text(encoding="utf-8"), module, is_package):
            reason = forbidden(module, imported)
            if reason:
                violations.append(f"{module} imports {imported}: {reason}")
    assert not violations, "\n".join(violations)


@pytest.mark.parametrize(
    ("importer", "imported", "allowed"),
    [
        ("sepick.likelihood.signed_slant_stack", "sepick.kinematics.signed_moveout", True),
        ("sepick.picking.first_break", "sepick.inference.viterbi", True),
        ("sepick.picking.first_break", "sepick.evaluation.accuracy", False),
        ("sepick.io.segy_reader", "sepick.benchmarks.sta_lta", False),
        ("sepick.kinematics.signed_moveout", "sepick.kinematics.analytic", False),
        ("sepick.kinematics.analytic", "sepick.kinematics.signed_moveout", True),
        ("sepick.evaluation.accuracy", "sepick.kinematics.analytic", True),
        ("sepick.inference.viterbi", "sepick.inference.transitions", True),
        ("sepick.inference.viterbi", "sepick.kinematics.signed_moveout", False),
        ("sepick.evaluation.accuracy", "sepick.io.picks", True),
        ("sepick.evaluation.accuracy", "sepick.plotting", False),
        ("sepick", "sepick.experiment", False),
        ("sepick.experiment", "sepick.plotting", True),
        ("sepick.io.segy_reader", "numpy", True),
    ],
)
def test_rules(importer: str, imported: str, allowed: bool) -> None:
    assert (forbidden(importer, imported) is None) is allowed


def test_relative_imports_are_resolved() -> None:
    source = "from ..evaluation import accuracy\nfrom . import analytic\nimport numpy as np\n"
    found = imports_of(source, "sepick.kinematics.signed_moveout", is_package=False)
    assert "sepick.evaluation.accuracy" in found
    assert "sepick.kinematics.analytic" in found
    assert "numpy" in found


def test_relative_imports_in_package_init_are_resolved() -> None:
    found = imports_of("from . import viterbi\n", "sepick.inference", is_package=True)
    assert "sepick.inference.viterbi" in found
