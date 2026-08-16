from __future__ import annotations

import ast
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SRC_DIR = REPO_ROOT / "src" / "growthscore_reports"

# Anything importing these would create a network path, subprocess/eval
# escape hatch, or an LLM call, none of which belong in the report
# renderer per prompts/claude-reports.md ("no LLM to generate report
# prose") and AGENTS.md ("Never send messages... modify external state").
FORBIDDEN_MODULES = {
    "socket",
    "requests",
    "httpx",
    "urllib.request",
    "http.client",
    "ftplib",
    "smtplib",
    "openai",
    "anthropic",
    "subprocess",
}

# Only stdlib + this package's own modules may be imported.
ALLOWED_TOP_LEVEL_STDLIB = {
    "__future__",
    "ast",
    "dataclasses",
    "html",
    "json",
    "pathlib",
    "re",
}


def _imported_module_names(tree: ast.AST) -> set[str]:
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module and node.level == 0:
                names.add(node.module)
    return names


class NoNetworkOrLLMDependencyTests(unittest.TestCase):
    def test_no_forbidden_imports_in_package_source(self):
        py_files = sorted(SRC_DIR.glob("*.py"))
        self.assertTrue(py_files, "expected package source files to exist")
        for path in py_files:
            with self.subTest(file=path.name):
                tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
                imported = _imported_module_names(tree)
                forbidden_hit = imported & FORBIDDEN_MODULES
                self.assertFalse(forbidden_hit, f"{path.name} imports forbidden module(s): {forbidden_hit}")

    def test_only_stdlib_and_local_imports_in_package_source(self):
        py_files = sorted(SRC_DIR.glob("*.py"))
        for path in py_files:
            with self.subTest(file=path.name):
                tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
                for node in ast.walk(tree):
                    if isinstance(node, ast.ImportFrom) and node.level > 0:
                        continue  # relative import within this package
                    imported = _imported_module_names(ast.Module(body=[node], type_ignores=[]))
                    for name in imported:
                        top_level = name.split(".")[0]
                        self.assertIn(
                            top_level,
                            ALLOWED_TOP_LEVEL_STDLIB,
                            f"{path.name} imports non-stdlib module {name!r}",
                        )

    def test_growthscore_reports_contributes_no_project_dependencies(self):
        # The merged root pyproject.toml carries the core lane's runtime
        # dependencies (sqlalchemy/alembic/typer/pydantic). growthscore_reports
        # itself must not require any of those or anything else: it has zero
        # third-party imports (checked above), so the merged dependency list
        # must be exactly the core lane's original set, not a superset added
        # on this lane's behalf.
        import tomllib

        pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        dependencies = set(pyproject["project"]["dependencies"])
        core_only_dependencies = {
            dep for dep in dependencies if dep.split(">=")[0].split("==")[0].strip() in
            {"sqlalchemy", "alembic", "typer", "pydantic"}
        }
        self.assertEqual(dependencies, core_only_dependencies)


if __name__ == "__main__":
    unittest.main()
