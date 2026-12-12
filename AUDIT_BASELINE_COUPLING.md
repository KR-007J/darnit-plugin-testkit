# Darnit Core Baseline-Coupling Audit

- **Source scanned:** `/home/krish/lfx-prep/darnit/packages/darnit/src/darnit`
- **Files scanned:** `127`
- **Files with Baseline references:** `21`
- **Runtime coupling hits:** `20` across `6` modules
- **Legacy migration hits:** `11` across `3` modules
- **Docs/comment/docstring hits:** `54` across `19` files

## Runtime Coupling Modules (Highest Decoupling Priority)

| Module | Line | Pattern(s) | Snippet |
|---|---:|---|---|
| `agent/graph.py` | 402 | `openssf-baseline` | `name = framework_name or "openssf-baseline"` |
| `agent/graph.py` | 416 | `openssf-baseline` | `name = framework_name or "openssf-baseline"` |
| `cli.py` | 709 | `openssf-baseline` | `framework = next(iter(impls)) if len(impls) == 1 else "openssf-baseline"` |
| `cli.py` | 747 | `darnit-baseline` | `logger.info("No frameworks found. Install a framework package like darnit-baseline.")` |
| `cli.py` | 826 | `darnit-baseline` | `logger.warning("No skills found in darnit-baseline package. Skipping skill installation.")` |
| `cli.py` | 1097 | `openssf-baseline` | `"args": ["serve", "--framework", "openssf-baseline"],` |
| `cli.py` | 1102 | `openssf-baseline` | `"args": ["--from", "darnit-mcp", "darnit", "serve", "--framework", "openssf-baseline"],` |
| `cli.py` | 1581 | `openssf-baseline` | `DEFAULT_FRAMEWORK = "openssf-baseline"` |
| `cli.py` | 1897 | `openssf-baseline` | `help="Framework to use (default: openssf-baseline if installed, else the only installed framework). Ignored if config file is provided.",` |
| `cli.py` | 1956 | `openssf-baseline` | `help="Audit profile name to filter controls (e.g., 'level1_quick' or 'openssf-baseline:level1_quick')",` |
| `cli.py` | 2010 | `openssf-baseline` | `help="Filter to a specific implementation (e.g., 'openssf-baseline')",` |
| `cli.py` | 2059 | `openssf-baseline` | `help="Framework name to use (e.g., openssf-baseline)",` |
| `cli.py` | 2100 | `openssf-baseline` | `help="Framework name (e.g., openssf-baseline).",` |
| `config/framework_schema.py` | 1154 | `openssf-baseline` | `name: str  # e.g., "openssf-baseline"` |
| `config/loader.py` | 66 | `x-openssf-baseline` | `schema_key: str  # Key in ProjectConfig (e.g., "x-openssf-baseline")` |
| `config/loader.py` | 76 | `x-openssf-baseline` | `schema_key="x-openssf-baseline",` |
| `config/merger.py` | 752 | `openssf-baseline` | `framework = load_framework_by_name("openssf-baseline")` |
| `config/merger.py` | 755 | `openssf-baseline` | `"No framework specified and 'openssf-baseline' not found. "` |
| `config/merger.py` | 756 | `darnit-baseline` | `"Please install darnit-baseline or specify a framework."` |
| `config/schema.py` | 476 | `x-openssf-baseline` | `x_openssf_baseline: BaselineExtension \| None = Field(default=None, alias="x-openssf-baseline")` |

## Legacy `.baseline.toml` Migration Modules

- `cli.py`
- `config/merger.py`
- `config/operator/migrate.py`
