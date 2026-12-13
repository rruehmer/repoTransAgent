#!/usr/bin/env python3
"""Run the Java-to-Python migration benchmark."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

ROOT_DIR = Path(__file__).resolve().parent
DATASET_DIR = ROOT_DIR / "dataset"
WORKSPACE_DIR = ROOT_DIR / "workspace"
RESULTS_DIR = ROOT_DIR / "results"

PROMPTS: Dict[str, str] = {
    "baseline": (
        "Migrate the Java repository '{repository_name}' to Python. "
        "Create Python files that implement the same functionality. "
        "Do not add external dependencies."
    ),
    "iter1": (
        "Migrate the Java repository '{repository_name}' to Python.\n"
        "Follow these rules strictly:\n"
        "1. Before reading any Java source, read 'test_migration.py' and analyze all "
        "expected Python module names, class names, method signatures, edge cases, "
        "and test semantics.\n"
        "2. Work only inside the current directory '.'. Never run git commands and "
        "never read, write, search, or access any path outside '.'.\n"
        "3. Map every Java package to a corresponding Python package directory and "
        "preserve the package-relative module structure.\n"
        "4. Preserve Java semantics carefully (especially integer division using '//', "
        "exceptions, state transitions, and state handling).\n"
        "5. Keep 'test_migration.py' completely unchanged and do not add external dependencies."
    ),
    "iter2": (
        "Migrate the Java repository '{repository_name}' to Python.\n"
        "Follow this strict workflow:\n"
        "1. Test-first analysis: Read 'test_migration.py' before any Java source and "
        "extract every expected Python module, class, method signature, and edge case.\n"
        "2. Isolation: Work only inside the current directory '.'. Never run git "
        "commands and never read, write, search, or access any path outside '.'.\n"
        "3. Package mapping: Map every Java package to a corresponding Python package "
        "directory and preserve the package-relative module structure.\n"
        "4. Plan-first interface mapping: Before writing any Python code, inspect all "
        "'.java' files and create an exact method-by-method mapping against "
        "'test_migration.py'. For every Java method, compare the expected Python "
        "module/class/method, parameter types, exact return-value meaning, rounding "
        "rules, exceptions, state transitions, and edge cases. Explicitly determine "
        "whether a method returns a discount amount, a remaining amount, a state, or "
        "another value. Do not write Python code until this mapping is complete.\n"
        "5. Implement: Write clean, idiomatic Python modules without external "
        "dependencies, following the completed mapping. Keep 'test_migration.py' "
        "completely unchanged.\n"
        "6. Strict verification and self-healing: Run 'pytest -v' in the current "
        "directory. If any test fails, inspect the full traceback, fix the Python "
        "implementation, and rerun 'pytest -v'. Repeat this verify/fix loop until all "
        "tests pass or exactly 3 fix attempts have been made. Never modify "
        "'test_migration.py' to make a test pass."
    ),
}


PYTEST_COUNTS = {
    "passed": re.compile(r"(?<!\w)(\d+) passed(?!\w)"),
    "failed": re.compile(r"(?<!\w)(\d+) failed(?!\w)"),
    "errors": re.compile(r"(?<!\w)(\d+) errors?(?!\w)"),
    "skipped": re.compile(r"(?<!\w)(\d+) skipped(?!\w)"),
}
PYTEST_DURATION = re.compile(r"\bin\s+(\d+(?:\.\d+)?)s\b")


def parse_pytest_summary(output: str) -> Dict[str, Any]:
    """Extract pytest's summary counts and reported runtime."""
    counts = {
        "passed": 0,
        "failed": 0,
        "errors": 0,
        "skipped": 0,
    }
    for name, pattern in PYTEST_COUNTS.items():
        match = pattern.search(output)
        if match:
            counts[name] = int(match.group(1))

    duration_match = PYTEST_DURATION.search(output)
    return {
        **counts,
        "failed": counts["failed"] + counts["errors"],
        "summary_found": any(
            pattern.search(output) for pattern in PYTEST_COUNTS.values()
        ),
        "reported_seconds": (
            float(duration_match.group(1)) if duration_match else None
        ),
    }


def decode_process_output(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def sha256_file(path: Path) -> str:
    """Calculate the SHA-256 digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run_command(
    command: Sequence[str],
    cwd: Path,
    timeout_seconds: Optional[float],
) -> Dict[str, Any]:
    """Run one command and retain an explicit error if it cannot complete."""
    started = time.monotonic()
    try:
        completed = subprocess.run(
            list(command),
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_seconds,
            check=False,
        )
        return {
            "returncode": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
            "duration_seconds": round(time.monotonic() - started, 3),
            "error": None,
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "returncode": None,
            "stdout": decode_process_output(exc.stdout),
            "stderr": decode_process_output(exc.stderr),
            "duration_seconds": round(time.monotonic() - started, 3),
            "error": "timeout",
        }
    except FileNotFoundError as exc:
        return {
            "returncode": None,
            "stdout": "",
            "stderr": str(exc),
            "duration_seconds": round(time.monotonic() - started, 3),
            "error": "executable_not_found",
        }
    except OSError as exc:
        return {
            "returncode": None,
            "stdout": "",
            "stderr": str(exc),
            "duration_seconds": round(time.monotonic() - started, 3),
            "error": "os_error",
        }


def validate_iteration(iteration: str) -> str:
    if iteration in {".", ".."} or not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9_.-]*", iteration
    ):
        raise ValueError(
            "Iteration muss aus Buchstaben, Zahlen, Punkten, '_' oder '-' "
            "bestehen und darf nicht '.' oder '..' sein."
        )
    return iteration


def discover_repositories(dataset_dir: Path) -> List[Path]:
    if not dataset_dir.is_dir():
        raise FileNotFoundError(f"Dataset-Verzeichnis fehlt: {dataset_dir}")

    repositories = []
    for candidate in sorted(dataset_dir.iterdir(), key=lambda path: path.name):
        if not candidate.is_dir():
            continue
        if (candidate / "test_migration.py").is_file() and any(
            candidate.rglob("*.java")
        ):
            repositories.append(candidate)

    if not repositories:
        raise RuntimeError(
            f"Keine gültigen Repository-Ordner unter {dataset_dir} gefunden."
        )
    return repositories


def prepare_workspace(source: Path, target: Path) -> None:
    """Replace only this repository's target folder with a clean copy."""
    if target.is_symlink() or target.is_file():
        target.unlink()
    elif target.exists():
        shutil.rmtree(target)

    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        source,
        target,
        ignore=shutil.ignore_patterns(
            "__pycache__",
            "*.pyc",
            ".pytest_cache",
            ".mypy_cache",
        ),
    )


def build_migration_prompt(repository_name: str, iteration: str) -> str:
    template = PROMPTS.get(iteration, PROMPTS["baseline"])
    return template.format(repository_name=repository_name)


def evaluate_repository(
    source: Path,
    iteration: str,
    copilot_timeout: Optional[float],
    pytest_timeout: Optional[float],
) -> Dict[str, Any]:
    target = WORKSPACE_DIR / iteration / source.name
    prepare_workspace(source, target)
    test_file = target / "test_migration.py"
    test_hash_before = sha256_file(test_file)

    copilot_command = [
        "copilot",
        "-p",
        build_migration_prompt(source.name, iteration),
        "--no-ask-user",
        "--allow-all-tools",
    ]
    copilot = run_command(copilot_command, target, copilot_timeout)

    test_integrity_error: Optional[str] = None
    try:
        test_hash_after = sha256_file(test_file)
    except OSError as exc:
        test_integrity_ok = False
        test_integrity_error = f"test_migration.py could not be hashed: {exc}"
    else:
        test_integrity_ok = test_hash_before == test_hash_after
        if not test_integrity_ok:
            test_integrity_error = (
                "test_migration.py was modified during the Copilot run "
                f"(before={test_hash_before}, after={test_hash_after})"
            )

    pytest_command = [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        "--disable-warnings",
    ]
    pytest = run_command(pytest_command, target, pytest_timeout)
    summary = parse_pytest_summary(pytest["stdout"])

    combined_stderr = "\n".join(
        part for part in (copilot["stderr"].strip(), pytest["stderr"].strip()) if part
    )
    return {
        "name": source.name,
        "workspace_dir": str(target.relative_to(ROOT_DIR)),
        "copilot": copilot,
        "pytest": {
            **pytest,
            **summary,
        },
        "metrics": {
            "passed": summary["passed"],
            "failed": summary["failed"],
            "test_integrity_ok": test_integrity_ok,
            "test_integrity_error": test_integrity_error,
            "duration_seconds": round(
                copilot["duration_seconds"] + pytest["duration_seconds"], 3
            ),
            "stderr": combined_stderr,
        },
    }


def write_results(iteration: str, repositories: List[Dict[str, Any]]) -> Path:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    result_path = RESULTS_DIR / f"{iteration}.json"
    result = {
        "iteration": iteration,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "repository_count": len(repositories),
        "repositories": repositories,
    }
    result_path.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return result_path


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the Java-to-Python migration benchmark."
    )
    parser.add_argument(
        "--iteration",
        default="1",
        help="Iteration name used under workspace/ and results/ (default: 1).",
    )
    parser.add_argument(
        "--copilot-timeout",
        type=float,
        default=600.0,
        help="Copilot timeout in seconds (default: 600).",
    )
    parser.add_argument(
        "--pytest-timeout",
        type=float,
        default=300.0,
        help="pytest timeout in seconds (default: 300).",
    )
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    try:
        iteration = validate_iteration(args.iteration)
        repositories = discover_repositories(DATASET_DIR)
        results = [
            evaluate_repository(
                source,
                iteration,
                args.copilot_timeout,
                args.pytest_timeout,
            )
            for source in repositories
        ]
        result_path = write_results(iteration, results)
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        print(f"Fehler: {exc}", file=sys.stderr)
        return 1

    print(f"Ergebnisse gespeichert: {result_path}")
    integrity_errors = [
        repository["name"]
        for repository in results
        if not repository["metrics"]["test_integrity_ok"]
    ]
    if integrity_errors:
        print(
            "Test-Integritätsfehler: "
            + ", ".join(integrity_errors),
            file=sys.stderr,
        )
        return 1

    for repository in results:
        metrics = repository["metrics"]
        print(
            f"{repository['name']}: "
            f"{metrics['passed']} passed, {metrics['failed']} failed"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
