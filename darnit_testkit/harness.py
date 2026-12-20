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
    unsubstantiated_pass: bool = False
    evidence_gap: str = ""


@dataclass(frozen=True)
class MutationVerdict:
    fixture: str
    mutated_file: str
    control_id: str
    actual: str
    false_pass: bool


@dataclass
class PluginCorpusReport:
    framework: str
    fixtures_run: int
    verdicts: list[ControlVerdict] = field(default_factory=list)

    @property
    def false_passes(self) -> list[ControlVerdict]:
        return [v for v in self.verdicts if v.false_pass]

    @property
    def unsubstantiated_passes(self) -> list[ControlVerdict]:
        return [v for v in self.verdicts if v.unsubstantiated_pass]

    @property
    def mismatches(self) -> list[ControlVerdict]:
        return [v for v in self.verdicts if not v.matched]

    def to_dict(self) -> dict:
        return {
            "framework": self.framework,
            "fixtures_run": self.fixtures_run,
            "total_verdicts": len(self.verdicts),
            "false_pass_count": len(self.false_passes),
            "unsubstantiated_pass_count": len(self.unsubstantiated_passes),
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


def _result_field(result: object, key: str, default: object = None) -> object:
    if isinstance(result, dict):
        return result.get(key, default)
    return getattr(result, key, default)


def check_pass_evidence(result: object) -> str:
    """Return a reason string if a PASS verdict lacks RFC-0001 substantiation, else ''."""
    status = str(_result_field(result, "status", "")).upper()
    if status != "PASS":
        return ""
    gaps: list[str] = []
    evidence = _result_field(result, "evidence")
    if not isinstance(evidence, dict) or not evidence:
        gaps.append("empty_evidence")
    concluded_by = _result_field(result, "concluded_by") or _result_field(
        result, "resolving_pass_handler"
    )
    if not concluded_by or str(concluded_by).strip().lower() == "none":
        gaps.append("missing_concluded_by")
    authority = _result_field(result, "authority")
    if not authority or str(authority).strip().lower() == "none":
        gaps.append("missing_authority")
    pass_history = _result_field(result, "pass_history")
    if not isinstance(pass_history, list) or not pass_history:
        gaps.append("empty_pass_history")
    return ",".join(gaps)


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

            actual_results = {
                str(_result_field(r, "id") or _result_field(r, "control_id")): r for r in results
            }
            for cid, expected in sorted(expected_map.items()):
                res_obj = actual_results.get(cid)
                actual = (
                    str(_result_field(res_obj, "status", "")).upper()
                    if res_obj is not None
                    else "MISSING"
                )
                false_pass = expected in NON_PASS_EXPECTED and actual == "PASS"
                evidence_gap = check_pass_evidence(res_obj) if res_obj is not None else ""
                verdicts.append(
                    ControlVerdict(
                        fixture=fdir.name,
                        control_id=cid,
                        expected=expected,
                        actual=actual,
                        false_pass=false_pass,
                        matched=(actual == expected),
                        unsubstantiated_pass=bool(evidence_gap),
                        evidence_gap=evidence_gap,
                    )
                )

    return PluginCorpusReport(
        framework=framework_name,
        fixtures_run=len(fixture_dirs),
        verdicts=verdicts,
    )


def run_hollow_mutations(
    framework_name: str,
    corpus_dir: Path,
    *,
    payload: str = "# TODO\n",
) -> list[MutationVerdict]:
    """Replace each fixture file one at a time with a hollow placeholder and flag PASS verdicts.

    For every control labeled non-PASS on the original fixture, replacing any file in that
    fixture with a stub payload must not cause the control to flip to PASS.
    """
    impl = get_implementation(framework_name)
    if impl is None:
        raise ValueError(f"Unknown Darnit framework implementation: {framework_name!r}")

    fixture_dirs = sorted(
        p for p in corpus_dir.iterdir() if p.is_dir() and (p / "labels.toml").is_file()
    )
    if not fixture_dirs:
        raise ValueError(f"No fixture directories with labels.toml found in {corpus_dir}")

    verdicts: list[MutationVerdict] = []
    with _offline_env():
        for fdir in fixture_dirs:
            labels_data = tomllib.loads((fdir / "labels.toml").read_text(encoding="utf-8"))
            expected_map = {
                str(k): str(v).upper() for k, v in labels_data.get("controls", {}).items()
            }
            if not expected_map:
                continue
            rel_files = sorted(
                p.relative_to(fdir).as_posix()
                for p in fdir.rglob("*")
                if p.is_file() and p.name != "labels.toml"
            )
            for rel_file in rel_files:
                with tempfile.TemporaryDirectory(
                    prefix=f"darnit-mutate-{fdir.name}-",
                    ignore_cleanup_errors=True,
                ) as tmp:
                    repo_dir = Path(tmp)
                    _copy_fixture_repo(fdir, repo_dir)
                    (repo_dir / rel_file).write_text(payload, encoding="utf-8")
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
                    str(_result_field(r, "id") or _result_field(r, "control_id")): str(
                        _result_field(r, "status", "")
                    ).upper()
                    for r in results
                }
                for cid, expected in sorted(expected_map.items()):
                    if expected not in NON_PASS_EXPECTED:
                        continue
                    actual = actual_map.get(cid, "MISSING")
                    verdicts.append(
                        MutationVerdict(
                            fixture=fdir.name,
                            mutated_file=rel_file,
                            control_id=cid,
                            actual=actual,
                            false_pass=(actual == "PASS"),
                        )
                    )
    return verdicts


def assert_no_false_pass(report: PluginCorpusReport) -> None:
    """Fail if any non-passing fixture control concluded PASS."""
    fps = report.false_passes
    if fps:
        details = "; ".join(
            f"{v.fixture}/{v.control_id}: expected={v.expected}, actual={v.actual}" for v in fps
        )
        raise AssertionError(f"False PASS detected in {report.framework}: {details}")


def assert_pass_evidence(report: PluginCorpusReport) -> None:
    """Fail if any PASS verdict lacks RFC-0001 evidence/authority metadata."""
    bad = report.unsubstantiated_passes
    if bad:
        details = "; ".join(f"{v.fixture}/{v.control_id}: {v.evidence_gap}" for v in bad)
        raise AssertionError(f"Unsubstantiated PASS detected in {report.framework}: {details}")


def render_corpus_markdown(reports: list[PluginCorpusReport]) -> str:
    """Render a summary Markdown table across plugin corpus runs."""
    lines = [
        "# Framework-Neutral Plugin Corpus Verification Results",
        "",
        "| Framework | Fixtures | Controls Evaluated | False PASS | Unsubstantiated PASS | Exact Match |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for rep in reports:
        total = len(rep.verdicts)
        matched = total - len(rep.mismatches)
        lines.append(
            f"| `{rep.framework}` | {rep.fixtures_run} | {total} | "
            f"{len(rep.false_passes)} | {len(rep.unsubstantiated_passes)} | {matched}/{total} |"
        )
    return "\n".join(lines) + "\n"
