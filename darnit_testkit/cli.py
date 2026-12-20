"""CLI entrypoint for darnit-plugin-testkit."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from darnit_testkit.coupling_audit import audit_core_coupling, render_markdown
from darnit_testkit.harness import (
    assert_no_false_pass,
    assert_pass_evidence,
    render_corpus_markdown,
    run_hollow_mutations,
    run_plugin_corpus,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="darnit-testkit")
    sub = parser.add_subparsers(dest="command", required=True)

    audit_p = sub.add_parser("audit-coupling", help="Audit Baseline coupling in darnit core")
    audit_p.add_argument("src_dir", type=Path)
    audit_p.add_argument("--label", default=None, help="Display label for src_dir in reports")
    audit_p.add_argument("--md-out", type=Path, default=None)
    audit_p.add_argument("--json-out", type=Path, default=None)
    audit_p.add_argument(
        "--max-runtime-hits",
        type=int,
        default=None,
        help="Fail with exit code 1 if runtime coupling hits exceed this ratchet",
    )

    corpus_p = sub.add_parser("run-corpus", help="Run offline corpus checks for a plugin")
    corpus_p.add_argument("--framework", required=True)
    corpus_p.add_argument("--corpus", type=Path, required=True)
    corpus_p.add_argument("--fail-on-false-pass", action="store_true")
    corpus_p.add_argument(
        "--require-evidence",
        action="store_true",
        help="Fail if any PASS verdict lacks RFC-0001 evidence/authority metadata",
    )

    mutate_p = sub.add_parser(
        "mutate-corpus", help="Hollow out fixture files and ensure non-PASS controls stay non-PASS"
    )
    mutate_p.add_argument("--framework", required=True)
    mutate_p.add_argument("--corpus", type=Path, required=True)

    args = parser.parse_args(argv)

    if args.command == "audit-coupling":
        report = audit_core_coupling(args.src_dir, display_root=args.label)
        md = render_markdown(report)
        if args.md_out:
            args.md_out.write_text(md, encoding="utf-8")
        if args.json_out:
            args.json_out.parent.mkdir(parents=True, exist_ok=True)
            args.json_out.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
        print(md)
        if args.max_runtime_hits is not None:
            actual_hits = report.counts_by_category["runtime_coupling"]
            if actual_hits > args.max_runtime_hits:
                print(
                    f"Coupling ratchet exceeded: {actual_hits} > {args.max_runtime_hits}",
                    file=sys.stderr,
                )
                return 1
        return 0

    if args.command == "run-corpus":
        report = run_plugin_corpus(args.framework, args.corpus)
        print(render_corpus_markdown([report]))
        if args.fail_on_false_pass:
            try:
                assert_no_false_pass(report)
            except AssertionError as exc:
                print(str(exc), file=sys.stderr)
                return 1
        if args.require_evidence:
            try:
                assert_pass_evidence(report)
            except AssertionError as exc:
                print(str(exc), file=sys.stderr)
                return 1
        return 0

    if args.command == "mutate-corpus":
        verdicts = run_hollow_mutations(args.framework, args.corpus)
        bad = [v for v in verdicts if v.false_pass]
        print(
            f"Hollow-file mutations for `{args.framework}`: "
            f"{len(verdicts)} checks, {len(bad)} false PASS"
        )
        if bad:
            details = "; ".join(
                f"{v.fixture}/{v.mutated_file}/{v.control_id}: actual={v.actual}" for v in bad
            )
            print(f"Mutation false PASS detected: {details}", file=sys.stderr)
            return 1
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
