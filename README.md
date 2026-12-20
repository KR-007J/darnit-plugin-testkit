# darnit-plugin-testkit

Framework-neutral offline corpus verification toolkit, RFC-0001 evidence-authority checks, hollow-file mutation harness, and Baseline-decoupling ratchet for [Darnit](https://github.com/darnitdevorg/darnit) plugins.

## What This Solves

1. **Core Decoupling Audit & CI Ratchet (`audit-coupling`):** Scans `packages/darnit/src/darnit` using Python `ast` + `tokenize` to separate true runtime coupling from inline comments, CLI help/logger strings, and `.baseline.toml` migration helpers:
   - `127` files scanned, `21` files with Baseline references
   - **`11` runtime coupling hits across `5` modules** (`agent/graph.py`, `cli.py`, `config/loader.py`, `config/merger.py`, `config/schema.py`)
   - **`11` legacy `.baseline.toml` migration hits across `3` modules**
   - **`63` doc/comment/docstring/help hits across `20` files**
   - Supports `--max-runtime-hits N` to fail CI if new Baseline coupling enters core
   - Full breakdown: [AUDIT_BASELINE_COUPLING.md](./AUDIT_BASELINE_COUPLING.md)
2. **Framework-Neutral Offline Corpus Runner (`run-corpus`):** Evaluates any installed plugin via Darnit's public `run_sieve_audit()` and `get_implementation()` APIs (zero imports from `tests/darnit_baseline/corpus/runner.py`, zero orchestrator monkey-patching, zero LLM calls) against declarative `labels.toml` fixtures.
   - Verifies both **no false PASS** (`--fail-on-false-pass`) and **RFC-0001 PASS substantiation** (`--require-evidence`: checks non-empty `evidence`, `concluded_by`/`resolving_pass_handler`, `authority`, and `pass_history`).
   - Verified across **`hello` (`2/2`), `community-spec` (`14/14`), `gittuf` (`3/3`), and `amber` (`12/12`)** — **`31/31` exact match, `0` false PASS, `0` unsubstantiated PASS** ([RESULTS.md](./RESULTS.md)).
3. **Hollow-File Mutation Harness (`mutate-corpus`):** Replaces each fixture file one at a time with `# TODO\n` and verifies no non-`PASS` control flips to `PASS`.
   - Verified across **`34` mutation checks** (`hello`: 1, `community-spec`: 21, `amber`: 12) — **`0` false PASS**.

## Usage

```bash
# Audit Baseline coupling in darnit core with a CI ratchet
python -m darnit_testkit audit-coupling /path/to/darnit/packages/darnit/src/darnit \
  --label packages/darnit/src/darnit --max-runtime-hits 11

# Run an offline plugin corpus gate (false-PASS + RFC-0001 evidence check)
python -m darnit_testkit run-corpus --framework amber --corpus corpora/amber \
  --fail-on-false-pass --require-evidence

# Run hollow-file mutation checks
python -m darnit_testkit mutate-corpus --framework amber --corpus corpora/amber

# Run test suite
pytest tests -v
```
