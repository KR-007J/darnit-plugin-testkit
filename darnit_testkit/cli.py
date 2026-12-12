"""CLI entrypoint for darnit-plugin-testkit."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from darnit_testkit.coupling_audit import audit_core_coupling, render_markdown
from darnit_testkit.harness import (
    assert_no_false_pass,
    render_corpus_markdown,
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

    corpus_p = sub.add_parser("run-corpus", help="Run offline corpus checks for a plugin")
    corpus_p.add_argument("--framework", required=True)
    corpus_p.add_argument("--corpus", type=Path, required=True)
    corpus_p.add_argument("--fail-on-false-pass", action="store_true")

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
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
