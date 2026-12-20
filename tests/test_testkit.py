"""Tests for darnit-plugin-testkit."""

from __future__ import annotations

import os
from pathlib import Path

import darnit
import pytest

from darnit_testkit import (
    ControlVerdict,
    PluginCorpusReport,
    assert_no_false_pass,
    assert_pass_evidence,
    audit_core_coupling,
    check_pass_evidence,
    run_hollow_mutations,
    run_plugin_corpus,
)
from darnit_testkit.cli import main as cli_main

ROOT = Path(__file__).resolve().parent.parent


def _resolve_darnit_core_src() -> Path:
    env_override = os.environ.get("DARNIT_CORE_SRC")
    if env_override:
        return Path(env_override).resolve()
    return Path(darnit.__file__).resolve().parent


def test_coupling_audit_detects_runtime_and_migration_buckets() -> None:
    report = audit_core_coupling(_resolve_darnit_core_src())
    counts = report.counts_by_category
    assert report.files_scanned > 50
    assert counts["runtime_coupling"] > 0
    assert counts["legacy_migration"] > 0
    assert "cli.py" in report.modules_by_category["runtime_coupling"]


def test_coupling_audit_on_synthetic_tree(tmp_path: Path) -> None:
    (tmp_path / "runtime.py").write_text(
        '"""Example referencing openssf-baseline."""\n'
        'DEFAULT_FRAMEWORK = "openssf-baseline"\n'
        'name: str  # e.g., "openssf-baseline"\n'
        'help="Framework name (e.g., openssf-baseline)"\n',
        encoding="utf-8",
    )
    (tmp_path / "migrate.py").write_text(
        'BASELINE_TOML = ".baseline.toml"\n',
        encoding="utf-8",
    )
    report = audit_core_coupling(tmp_path, display_root="synthetic/darnit")
    assert report.src_dir == "synthetic/darnit"
    assert report.files_scanned == 2
    assert report.counts_by_category == {
        "runtime_coupling": 1,
        "legacy_migration": 1,
        "doc_or_comment": 3,
    }


def test_coupling_audit_cli_ratchet_enforces_limit(tmp_path: Path) -> None:
    (tmp_path / "runtime.py").write_text(
        'DEFAULT_FRAMEWORK = "openssf-baseline"\n',
        encoding="utf-8",
    )
    assert cli_main(["audit-coupling", str(tmp_path), "--max-runtime-hits", "1"]) == 0
    assert cli_main(["audit-coupling", str(tmp_path), "--max-runtime-hits", "0"]) == 1


@pytest.mark.parametrize("framework", ["hello", "community-spec", "gittuf", "amber"])
def test_plugin_corpora_offline_zero_false_pass(framework: str) -> None:
    report = run_plugin_corpus(framework, ROOT / "corpora" / framework)
    assert report.fixtures_run >= 1
    assert len(report.verdicts) >= 1
    assert_no_false_pass(report)
    assert_pass_evidence(report)
    assert not report.mismatches, f"Unexpected mismatches in {framework}: {report.mismatches}"


@pytest.mark.parametrize("framework", ["hello", "community-spec", "amber"])
def test_hollow_file_mutations_never_flip_to_pass(framework: str) -> None:
    verdicts = run_hollow_mutations(framework, ROOT / "corpora" / framework)
    assert verdicts, f"Expected at least one hollow-file mutation check for {framework}"
    assert not any(v.false_pass for v in verdicts), f"Mutation false PASS: {verdicts}"


def test_check_and_assert_pass_evidence() -> None:
    substantiated = {
        "id": "SYN-01.01",
        "status": "PASS",
        "evidence": {"found_file": "SECURITY.md"},
        "concluded_by": "file_exists",
        "authority": "dispositive",
        "pass_history": [{"phase": "deterministic"}],
    }
    assert check_pass_evidence(substantiated) == ""

    bare_pass = {"id": "SYN-01.02", "status": "PASS", "evidence": {}, "authority": "none"}
    gap = check_pass_evidence(bare_pass)
    assert "empty_evidence" in gap
    assert "missing_concluded_by" in gap
    assert "missing_authority" in gap
    assert "empty_pass_history" in gap

    bad_report = PluginCorpusReport(
        framework="synthetic",
        fixtures_run=1,
        verdicts=[
            ControlVerdict(
                fixture="empty",
                control_id="SYN-01.02",
                expected="PASS",
                actual="PASS",
                false_pass=False,
                matched=True,
                unsubstantiated_pass=True,
                evidence_gap=gap,
            )
        ],
    )
    with pytest.raises(AssertionError, match="Unsubstantiated PASS detected"):
        assert_pass_evidence(bad_report)


def test_assert_no_false_pass_rejects_false_pass_verdict() -> None:
    bad_report = PluginCorpusReport(
        framework="synthetic",
        fixtures_run=1,
        verdicts=[
            ControlVerdict(
                fixture="placeholder-readme",
                control_id="SYN-01.01",
                expected="WARN",
                actual="PASS",
                false_pass=True,
                matched=False,
            )
        ],
    )
    with pytest.raises(AssertionError, match="False PASS detected"):
        assert_no_false_pass(bad_report)
