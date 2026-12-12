"""Framework-neutral offline corpus verification toolkit and coupling auditor for Darnit."""

from darnit_testkit.coupling_audit import CouplingHit, CouplingReport, audit_core_coupling, render_markdown
from darnit_testkit.harness import (
    ControlVerdict,
    PluginCorpusReport,
    assert_no_false_pass,
    render_corpus_markdown,
    run_plugin_corpus,
)

__all__ = [
    "ControlVerdict",
    "CouplingHit",
    "CouplingReport",
    "PluginCorpusReport",
    "assert_no_false_pass",
    "audit_core_coupling",
    "render_corpus_markdown",
    "render_markdown",
    "run_plugin_corpus",
]
