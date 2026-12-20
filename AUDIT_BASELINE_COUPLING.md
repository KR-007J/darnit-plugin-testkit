# Darnit Core Baseline-Coupling Audit

- **Source scanned:** `packages/darnit/src/darnit`
- **Files scanned:** `127`
- **Files with Baseline references:** `21`
- **Runtime coupling hits:** `11` across `5` modules
- **Legacy migration hits:** `11` across `3` modules
- **Docs/comment/docstring hits:** `63` across `20` files

## Runtime Coupling Modules (Highest Decoupling Priority)

| Module | Line | Pattern(s) | Snippet |
|---|---:|---|---|
| `agent/graph.py` | 402 | `openssf-baseline` | `name = framework_name or "openssf-baseline"` |
| `agent/graph.py` | 416 | `openssf-baseline` | `name = framework_name or "openssf-baseline"` |
| `cli.py` | 720 | `openssf-baseline` | `framework = next(iter(impls)) if len(impls) == 1 else "openssf-baseline"` |
| `cli.py` | 1108 | `openssf-baseline` | `"args": ["serve", "--framework", "openssf-baseline"],` |
| `cli.py` | 1113 | `openssf-baseline` | `"args": ["--from", "darnit-mcp", "darnit", "serve", "--framework", "openssf-baseline"],` |
| `cli.py` | 1607 | `openssf-baseline` | `DEFAULT_FRAMEWORK = "openssf-baseline"` |
| `config/loader.py` | 76 | `x-openssf-baseline` | `schema_key="x-openssf-baseline",` |
| `config/merger.py` | 754 | `openssf-baseline` | `framework = load_framework_by_name("openssf-baseline")` |
| `config/merger.py` | 757 | `openssf-baseline` | `"No framework specified and 'openssf-baseline' not found. "` |
| `config/merger.py` | 758 | `darnit-baseline` | `"Please install darnit-baseline or specify a framework."` |
| `config/schema.py` | 476 | `x-openssf-baseline` | `x_openssf_baseline: BaselineExtension \| None = Field(default=None, alias="x-openssf-baseline")` |

## Legacy `.baseline.toml` Migration Modules

- `cli.py`
- `config/merger.py`
- `config/operator/migrate.py`
