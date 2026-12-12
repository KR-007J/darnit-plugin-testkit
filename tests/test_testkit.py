"""Tests for darnit-plugin-testkit."""

from __future__ import annotations

from pathlib import Path

import pytest

from darnit_testkit import (
    ControlVerdict,
    PluginCorpusReport,
    assert_no_false_pass,
    audit_core_coupling,
    run_plugin_corpus,
)

ROOT = Path(__file__).resolve().parent.parent
DARNIT_CORE_SRC = Path("/home/krish/lfx-prep/darnit/packages/darnit/src/darnit")


def test_coupling_audit_detects_runtime_and_migration_buckets() -> None:
    report = audit_core_coupling(DARNIT_CORE_SRC)
    counts = report.counts_by_category
    assert report.files_scanned > 50
    assert counts["runtime_coupling"] > 0
    assert counts["legacy_migration"] > 0
    assert "cli.py" in report.modules_by_category["runtime_coupling"]


@pytest.mark.parametrize("framework", ["hello", "community-spec", "gittuf"])
def test_plugin_corpora_offline_zero_false_pass(framework: str) -> None:
    report = run_plugin_corpus(framework, ROOT / "corpora" / framework)
    assert report.fixtures_run >= 1
    assert len(report.verdicts) >= 1
    assert_no_false_pass(report)
    assert not report.mismatches, f"Unexpected mismatches in {framework}: {report.mismatches}"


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
