"""Framework-neutral offline corpus verification harness for Darnit plugins."""

from __future__ import annotations

import contextlib
import os
import shutil
import tempfile
import tomllib
from collections.abc import Iterator
from dataclasses import asdict, dataclass, field
from pathlib import Path

from darnit.core.discovery import get_implementation
from darnit.tools.audit import run_sieve_audit

NON_PASS_EXPECTED = frozenset({"FAIL", "WARN", "PENDING", "ERROR", "N/A"})


@dataclass(frozen=True)
class ControlVerdict:
    fixture: str
    control_id: str
    expected: str
    actual: str
    false_pass: bool
    matched: bool


@dataclass
class PluginCorpusReport:
    framework: str
    fixtures_run: int
    verdicts: list[ControlVerdict] = field(default_factory=list)

    @property
    def false_passes(self) -> list[ControlVerdict]:
        return [v for v in self.verdicts if v.false_pass]

    @property
    def mismatches(self) -> list[ControlVerdict]:
        return [v for v in self.verdicts if not v.matched]

    def to_dict(self) -> dict:
        return {
            "framework": self.framework,
            "fixtures_run": self.fixtures_run,
            "total_verdicts": len(self.verdicts),
            "false_pass_count": len(self.false_passes),
            "mismatch_count": len(self.mismatches),
            "verdicts": [asdict(v) for v in self.verdicts],
        }


@contextlib.contextmanager
def _offline_env() -> Iterator[None]:
    keys = ("GH_TOKEN", "GITHUB_TOKEN")
    prev = {k: os.environ.get(k) for k in keys}
    try:
        for k in keys:
            os.environ[k] = ""
        yield
    finally:
        for k, val in prev.items():
            if val is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = val


def _copy_fixture_repo(fixture_dir: Path, dest: Path) -> None:
    for item in fixture_dir.iterdir():
        if item.name == "labels.toml":
            continue
        target = dest / item.name
        if item.is_dir():
            shutil.copytree(item, target)
        else:
            shutil.copy2(item, target)


def run_plugin_corpus(framework_name: str, corpus_dir: Path) -> PluginCorpusReport:
    """Run all offline fixtures in corpus_dir against framework_name."""
    impl = get_implementation(framework_name)
    if impl is None:
        raise ValueError(f"Unknown Darnit framework implementation: {framework_name!r}")

    fixture_dirs = sorted(
        p for p in corpus_dir.iterdir() if p.is_dir() and (p / "labels.toml").is_file()
    )
    if not fixture_dirs:
        raise ValueError(f"No fixture directories with labels.toml found in {corpus_dir}")

    verdicts: list[ControlVerdict] = []
    with _offline_env():
        for fdir in fixture_dirs:
            labels_data = tomllib.loads((fdir / "labels.toml").read_text(encoding="utf-8"))
            expected_map: dict[str, str] = {
                str(k): str(v).upper() for k, v in labels_data.get("controls", {}).items()
            }
            with tempfile.TemporaryDirectory(
                prefix=f"darnit-fixture-{fdir.name}-",
                ignore_cleanup_errors=True,
            ) as tmp:
                repo_dir = Path(tmp)
                _copy_fixture_repo(fdir, repo_dir)
                results, _summary = run_sieve_audit(
                    owner="local-fixture",
                    repo=fdir.name,
                    local_path=str(repo_dir),
                    default_branch="main",
                    evaluate_claims=False,
                    stop_on_llm=True,
                    framework_name=framework_name,
                    write_cache=False,
                )

            actual_map = {
                (r["id"] if isinstance(r, dict) else r.control_id): str(
                    r["status"] if isinstance(r, dict) else r.status
                ).upper()
                for r in results
            }
            for cid, expected in sorted(expected_map.items()):
                actual = actual_map.get(cid, "MISSING")
                false_pass = expected in NON_PASS_EXPECTED and actual == "PASS"
                verdicts.append(
                    ControlVerdict(
                        fixture=fdir.name,
                        control_id=cid,
                        expected=expected,
                        actual=actual,
                        false_pass=false_pass,
                        matched=(actual == expected),
                    )
                )

    return PluginCorpusReport(
        framework=framework_name,
        fixtures_run=len(fixture_dirs),
        verdicts=verdicts,
    )


def assert_no_false_pass(report: PluginCorpusReport) -> None:
    """Fail if any non-passing fixture control concluded PASS."""
    fps = report.false_passes
    if fps:
        details = "; ".join(
            f"{v.fixture}/{v.control_id}: expected={v.expected}, actual={v.actual}" for v in fps
        )
        raise AssertionError(f"False PASS detected in {report.framework}: {details}")


def render_corpus_markdown(reports: list[PluginCorpusReport]) -> str:
    """Render a summary Markdown table across plugin corpus runs."""
    lines = [
        "# Framework-Neutral Plugin Corpus Verification Results",
        "",
        "| Framework | Fixtures | Controls Evaluated | False PASS | Exact Match |",
        "|---|---:|---:|---:|---:|",
    ]
    for rep in reports:
        total = len(rep.verdicts)
        matched = total - len(rep.mismatches)
        lines.append(
            f"| `{rep.framework}` | {rep.fixtures_run} | {total} | "
            f"{len(rep.false_passes)} | {matched}/{total} |"
        )
    return "\n".join(lines) + "\n"
