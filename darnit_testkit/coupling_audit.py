"""AST-aware audit of Baseline coupling inside darnit core."""

from __future__ import annotations

import ast
import io
import re
import tokenize
from dataclasses import asdict, dataclass, field
from pathlib import Path

PATTERNS: tuple[str, ...] = (
    "openssf-baseline",
    "darnit-baseline",
    "darnit_baseline",
    ".baseline.toml",
    "x-openssf-baseline",
    "BASELINE_TOML",
)
_PATTERN_RE = re.compile("|".join(re.escape(p) for p in PATTERNS))


@dataclass(frozen=True)
class CouplingHit:
    file: str
    line: int
    category: str  # "runtime_coupling" | "legacy_migration" | "doc_or_comment"
    patterns: tuple[str, ...]
    snippet: str


@dataclass
class CouplingReport:
    src_dir: str
    files_scanned: int
    files_with_hits: int
    hits: list[CouplingHit] = field(default_factory=list)

    @property
    def counts_by_category(self) -> dict[str, int]:
        counts = {"runtime_coupling": 0, "legacy_migration": 0, "doc_or_comment": 0}
        for hit in self.hits:
            counts[hit.category] = counts.get(hit.category, 0) + 1
        return counts

    @property
    def modules_by_category(self) -> dict[str, list[str]]:
        grouped: dict[str, set[str]] = {
            "runtime_coupling": set(),
            "legacy_migration": set(),
            "doc_or_comment": set(),
        }
        for hit in self.hits:
            grouped.setdefault(hit.category, set()).add(hit.file)
        return {k: sorted(v) for k, v in grouped.items()}

    def to_dict(self) -> dict:
        return {
            "src_dir": self.src_dir,
            "files_scanned": self.files_scanned,
            "files_with_hits": self.files_with_hits,
            "counts_by_category": self.counts_by_category,
            "modules_by_category": self.modules_by_category,
            "hits": [asdict(h) for h in self.hits],
        }


def _docstring_lines(source: str) -> set[int]:
    """Return 1-based line numbers belonging to Python docstrings."""
    lines: set[int] = set()
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return lines
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            if (
                node.body
                and isinstance(node.body[0], ast.Expr)
                and isinstance(node.body[0].value, ast.Constant)
                and isinstance(node.body[0].value.value, str)
            ):
                doc_node = node.body[0]
                end = doc_node.end_lineno or doc_node.lineno
                lines.update(range(doc_node.lineno, end + 1))
    return lines


def _code_only_line(line_text: str) -> str:
    """Return the portion of a Python line outside trailing # comments."""
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(line_text).readline))
    except tokenize.TokenError:
        return line_text
    comment_cols = [tok.start[1] for tok in tokens if tok.type == tokenize.COMMENT]
    if not comment_cols:
        return line_text
    return line_text[: comment_cols[0]]


def _is_non_logic_message_line(code_text: str) -> bool:
    """True for CLI help/logger/error example strings that don't route control flow."""
    stripped = code_text.lstrip()
    return stripped.startswith(("help=", "logger."))


def _classify_line(rel_path: str, line_no: int, line_text: str, doc_lines: set[int]) -> str:
    stripped = line_text.lstrip()
    if rel_path.endswith(".md") or line_no in doc_lines or stripped.startswith("#"):
        return "doc_or_comment"
    if rel_path.endswith(".py"):
        code_only = _code_only_line(line_text)
        if not _PATTERN_RE.search(code_only):
            return "doc_or_comment"
        if ".baseline.toml" in code_only or "BASELINE_TOML" in code_only or "migrate" in rel_path:
            return "legacy_migration"
        if _is_non_logic_message_line(code_only):
            return "doc_or_comment"
        return "runtime_coupling"
    if ".baseline.toml" in line_text or "BASELINE_TOML" in line_text or "migrate" in rel_path:
        return "legacy_migration"
    return "runtime_coupling"


def audit_core_coupling(src_dir: Path, display_root: str | None = None) -> CouplingReport:
    """Scan a darnit core source tree for Baseline-specific coupling."""
    root = src_dir.resolve()
    files = sorted(
        p
        for p in root.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.suffix in {".py", ".md"}
    )
    hits: list[CouplingHit] = []
    files_with_hits: set[str] = set()

    for path in files:
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        doc_lines = _docstring_lines(text) if path.suffix == ".py" else set()

        for idx, line in enumerate(text.splitlines(), start=1):
            matches = tuple(dict.fromkeys(_PATTERN_RE.findall(line)))
            if not matches:
                continue
            category = _classify_line(rel, idx, line, doc_lines)
            files_with_hits.add(rel)
            hits.append(
                CouplingHit(
                    file=rel,
                    line=idx,
                    category=category,
                    patterns=matches,
                    snippet=line.strip()[:140],
                )
            )

    return CouplingReport(
        src_dir=display_root or str(root),
        files_scanned=len(files),
        files_with_hits=len(files_with_hits),
        hits=hits,
    )


def render_markdown(report: CouplingReport) -> str:
    """Render a concise Markdown summary of Baseline coupling."""
    counts = report.counts_by_category
    mods = report.modules_by_category
    lines = [
        "# Darnit Core Baseline-Coupling Audit",
        "",
        f"- **Source scanned:** `{report.src_dir}`",
        f"- **Files scanned:** `{report.files_scanned}`",
        f"- **Files with Baseline references:** `{report.files_with_hits}`",
        f"- **Runtime coupling hits:** `{counts['runtime_coupling']}` across `{len(mods['runtime_coupling'])}` modules",
        f"- **Legacy migration hits:** `{counts['legacy_migration']}` across `{len(mods['legacy_migration'])}` modules",
        f"- **Docs/comment/docstring hits:** `{counts['doc_or_comment']}` across `{len(mods['doc_or_comment'])}` files",
        "",
        "## Runtime Coupling Modules (Highest Decoupling Priority)",
        "",
        "| Module | Line | Pattern(s) | Snippet |",
        "|---|---:|---|---|",
    ]
    for hit in report.hits:
        if hit.category != "runtime_coupling":
            continue
        snippet = hit.snippet.replace("|", "\\|").replace("`", "'")
        lines.append(f"| `{hit.file}` | {hit.line} | `{', '.join(hit.patterns)}` | `{snippet}` |")
    lines.extend(["", "## Legacy `.baseline.toml` Migration Modules", ""])
    for mod in mods["legacy_migration"]:
        lines.append(f"- `{mod}`")
    return "\n".join(lines) + "\n"
