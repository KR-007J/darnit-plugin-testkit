# darnit-plugin-testkit

Framework-neutral offline corpus verification toolkit and Baseline-decoupling audit for [Darnit](https://github.com/darnitdevorg/darnit) plugins.

## What This Solves

1. **Core Decoupling Audit (`audit-coupling`):** Scans `packages/darnit/src/darnit` using Python `ast` to separate real runtime coupling from `.baseline.toml` migration helpers and docstrings/comments:
   - `127` files scanned, `21` files with Baseline references
   - **`20` runtime coupling hits across `6` modules** (highest decoupling priority)
   - **`11` legacy `.baseline.toml` migration hits across `3` modules**
   - **`54` doc/comment/docstring hits across `19` files**
   - Full breakdown: [AUDIT_BASELINE_COUPLING.md](./AUDIT_BASELINE_COUPLING.md)
2. **Framework-Neutral Offline Corpus Runner (`run-corpus`):** Evaluates any installed plugin via Darnit's public `run_sieve_audit()` and `discover_implementations` APIs (zero imports from `tests/darnit_baseline/corpus/runner.py`, zero orchestrator monkey-patching, zero LLM calls) against declarative `labels.toml` fixtures.
   - Verified across `hello` (`2/2`), `community-spec` (`14/14`), and `gittuf` (`3/3`) with **0 false PASS** verdicts ([RESULTS.md](./RESULTS.md)).

## Usage

```bash
# Audit Baseline coupling in darnit core
python -m darnit_testkit audit-coupling /path/to/darnit/packages/darnit/src/darnit

# Run an offline plugin corpus gate
python -m darnit_testkit run-corpus --framework community-spec --corpus corpora/community-spec --fail-on-false-pass

# Run test suite
pytest tests -v
```
