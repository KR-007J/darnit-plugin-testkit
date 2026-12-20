"""Framework-neutral offline corpus verification toolkit and coupling auditor for Darnit."""

from darnit_testkit.coupling_audit import (
    CouplingHit,
    CouplingReport,
    audit_core_coupling,
    render_markdown,
)
from darnit_testkit.harness import (
    ControlVerdict,
    MutationVerdict,
    PluginCorpusReport,
    assert_no_false_pass,
    assert_pass_evidence,
    check_pass_evidence,
    render_corpus_markdown,
    run_hollow_mutations,
    run_plugin_corpus,
)

__all__ = [
    "ControlVerdict",
    "CouplingHit",
    "CouplingReport",
    "MutationVerdict",
    "PluginCorpusReport",
    "assert_no_false_pass",
    "assert_pass_evidence",
    "audit_core_coupling",
    "check_pass_evidence",
    "render_corpus_markdown",
    "render_markdown",
    "run_hollow_mutations",
    "run_plugin_corpus",
]
