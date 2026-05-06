# Constitution: adev-migrations-eval

## Identity

adev-migrations-eval is a dual-pipeline data migration project comparing a legacy Python ETL pipeline with a modern dbt+DuckDB pipeline. It processes CSV source data through both pipelines and provides tooling to compare outputs.

## Non-Negotiable Principles

1. **Both pipelines read the same source data** -- `data/source/` is the single source of truth. No pipeline may modify source files.
2. **Outputs must be comparable** -- Both pipelines produce CSV files with identical column schemas in `data/output/`.
3. **Legacy pipeline is config-driven** -- All pipeline behavior flows from `legacy/config.yaml`. No hardcoded data paths or column names in Python code.
4. **Modern pipeline uses standard SQL** -- dbt models use standard SQL patterns (LEFT JOIN, GROUP BY). No custom Python in the dbt pipeline.
5. **Tests use clean fixtures** -- Unit test data must not contain NULL/empty values that could trigger edge cases in transforms.

## Coding Standards

### Language and Runtime

- **Primary language:** Python 3.11+
- **Package manager:** pip
- **Test runner:** pytest
- **SQL dialect:** DuckDB (for dbt models)

### Conventions

- **Naming:** snake_case for functions/variables, snake_case for files
- **File structure:** legacy pipeline in `legacy/`, dbt project in `dbt_project/`, tests in `tests/`, source data in `data/source/`
- **Import ordering:** stdlib first, then third-party, then local
- **Error handling:** raise descriptive exceptions with context (file paths, expected vs actual)

### Patterns to Follow

- CSV loaders return list of dicts (DictReader/DictWriter)
- Transform functions take and return list of dicts (pure functions)
- Pipeline orchestrator loads config, calls transforms in sequence, writes output
- dbt staging models read from source CSVs, mart models join and aggregate

### Anti-Patterns to Avoid

- No pandas or heavy data libraries (keep it simple with csv module)
- No hardcoded file paths (read from config.yaml)
- No network calls or external API dependencies

## Quality Gates

```bash
python -m pytest tests/
```
