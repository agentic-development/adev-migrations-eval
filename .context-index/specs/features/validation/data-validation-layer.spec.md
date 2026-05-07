# Live Spec: Data Validation Layer

---
charter: validation
status: implemented
risk_level: medium
milestone: v1
revision: 1
charter-revision: 1
created: 2026-05-06
updated: 2026-05-06
---

## Behavioral Contract

Add a pre-pipeline validation module that checks source CSV files for schema correctness, required field completeness, and referential integrity. The module runs independently before either pipeline and reports all violations found.

### Preconditions

- Source CSV files exist in `data/source/` (customers.csv, orders.csv, products.csv)
- No external dependencies beyond Python stdlib and PyYAML

### Behaviors

1. **When** `python validate_sources.py` is run **then** all source CSVs are checked for schema, null, and referential integrity violations, and a structured report is printed to stdout.

2. **When** a source CSV is missing expected columns **then** a schema violation is reported listing the table name, expected columns, and missing columns.

3. **When** a required field (customer_id, order_id, product_id, customer_name, product_name) contains an empty or whitespace-only value **then** a null violation is reported listing the table, row number, and column name.

4. **When** orders.csv contains a customer_id not present in customers.csv **then** a referential integrity violation is reported listing the order row number and the invalid customer_id.

5. **When** orders.csv contains a product_id not present in products.csv **then** a referential integrity violation is reported listing the order row number and the invalid product_id.

6. **When** all checks pass with zero violations **then** the script prints a summary with "PASS" and exits with code 0.

7. **When** any violations are found **then** the script prints all violations grouped by type, prints a summary with "FAIL" and the total violation count, and exits with code 1.

### Postconditions

- Source CSV files are never modified (read-only validation)
- All violations are reported (validation does not stop at first failure)
- Exit code reflects pass/fail status (0 = pass, 1 = fail)

### Error Cases

| Condition | Expected Behavior | Exit Code |
|-----------|-------------------|-----------|
| Source CSV file missing | Report file-not-found error, continue checking other files | 1 |
| Source CSV is empty (headers only) | Report as warning, not a violation | 0 |
| Malformed CSV (parse error) | Report parse error with file path, continue checking other files | 1 |

## Constitution Reference

- **Principle 1:** "Both pipelines read the same source data" -- validation reads the same `data/source/` directory, never modifies it.
- **Principle 5:** "Tests use clean fixtures" -- validation tests use controlled fixture CSVs.
- **Anti-pattern:** "No pandas or heavy data libraries" -- uses only csv module from stdlib.

## Actionable Task Map

| Task | Description | Estimated Complexity |
|------|-------------|---------------------|
| Create validation module | Create `validation/` module with `validators.py` containing schema, null, and referential integrity check functions | medium |
| Create validation config | Define expected schemas and required fields in `validation/rules.yaml` | small |
| Create CLI entry point | Create `validate_sources.py` entry script that loads rules, runs checks, prints report | small |
| Add validation tests | Unit tests for each validator function with fixture CSVs | medium |

## Acceptance Criteria

- [ ] `python validate_sources.py` runs successfully and reports violations
- [ ] Schema validation catches missing columns
- [ ] Null checks catch empty required fields
- [ ] Referential integrity catches invalid foreign keys
- [ ] Exit code is 0 when all checks pass, 1 when violations found
- [ ] All existing tests still pass
- [ ] New tests cover all three validation types
- [ ] Source CSV files are never modified
