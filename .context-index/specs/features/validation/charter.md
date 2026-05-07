# Feature Charter: Data Validation Layer

---
status: approved
revision: 1
updated: 2026-05-06
---

## Business Intent

Provide pre-pipeline data quality validation for source CSVs, catching schema violations, null values in required fields, and broken referential integrity before either pipeline processes the data. This prevents pipelines from silently producing incorrect results when source data is malformed.

## Scope and Boundaries

### In Scope

- Schema validation: verify expected columns exist in each source CSV
- Null checks: verify required fields are not empty or missing
- Referential integrity: verify foreign keys (e.g., customer_id in orders) reference valid IDs in parent tables
- Structured violation reporting: clear output listing all violations found

### Out of Scope

- Data transformation or correction (validation is read-only)
- Runtime integration into pipeline execution (validation is invoked separately)
- Validation of output CSVs (only source data is validated)

### Dependencies

| Module | Direction | Description |
|--------|-----------|-------------|
| data/source/ | reads | Source CSV files to validate |

## Domain Model

### Entities

| Entity | Description | Key Attributes |
|--------|-------------|----------------|
| ValidationRule | A single check to run against source data | type (schema/null/referential), table, columns, reference_table, reference_column |
| Violation | A single failed check | rule_type, table, row_number, column, message |
| ValidationReport | Aggregated result of all checks | violations (list), pass (bool), summary (str) |

### Invariants

- A validation run always checks all rules and reports all violations (does not stop at first failure)
- Referential integrity checks only run after schema checks pass for the referenced tables

## Capability Map

| Capability | Description | Priority | Phase | Status |
|------------|-------------|----------|-------|--------|
| schema-validation | Verify expected columns exist in each CSV | must-have | v1 | specified |
| null-checks | Verify required fields are not empty | must-have | v1 | specified |
| referential-integrity | Verify foreign keys reference valid IDs | must-have | v1 | specified |
| violation-reporting | Structured output of all violations | must-have | v1 | specified |

## Interface Contracts

### Exposed

| Name | Type | Description |
|------|------|-------------|
| validate_sources(data_dir) | function | Run all validation checks, return ValidationReport |
| validate_sources.py | CLI | Entry point script, exit 0 if clean, exit 1 if violations |

### Consumed

None. Reads CSV files directly from the filesystem.

## Quality Attributes

| Attribute | Requirement |
|-----------|-------------|
| Performance | All validation completes in under 1 second for current dataset |
| Usability | Each violation message includes table name, row number, column, and human-readable description |
| Reliability | Never crashes on malformed data; reports violations instead |
