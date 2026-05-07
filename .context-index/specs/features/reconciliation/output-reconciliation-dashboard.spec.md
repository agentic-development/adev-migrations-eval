# Live Spec: Output Reconciliation Dashboard

---
charter: reconciliation
status: implemented
risk_level: low
milestone: v1
revision: 1
charter-revision: 1
created: 2026-05-06
updated: 2026-05-06
---

## Behavioral Contract

Extend `compare_outputs.py` to produce an HTML report with row-level diffs and summary statistics, replacing the plain-text output with a richer reconciliation dashboard.

### Preconditions

- Both pipeline outputs exist in `data/output/legacy/` and `data/output/modern/`
- No external dependencies beyond Python stdlib

### Behaviors

1. **When** `python compare_outputs.py` is run **then** an HTML report is generated at `data/output/reconciliation.html` and a summary is printed to stdout.

2. **When** both outputs have matching rows **then** matching rows are shown in green in the HTML report.

3. **When** a customer exists in modern output but not in legacy **then** the row is highlighted in yellow with a "missing from legacy" label.

4. **When** a customer exists in legacy but not in modern **then** the row is highlighted in orange with a "missing from modern" label.

5. **When** both outputs have the same customer but different values **then** the differing cells are highlighted in red in the HTML report.

6. **When** the report is generated **then** a summary section shows total rows per pipeline, count of matches, mismatches, and missing rows.

7. **When** both outputs are identical **then** the summary shows "PERFECT MATCH" status.

### Postconditions

- HTML report is written to `data/output/reconciliation.html`
- Source and output CSV files are not modified
- Console summary is still printed for backward compatibility

### Error Cases

| Condition | Expected Behavior | Exit Code |
|-----------|-------------------|-----------|
| Legacy output missing | Print error, exit 1 | 1 |
| Modern output missing | Print error, exit 1 | 1 |

## Actionable Task Map

| Task | Description | Estimated Complexity |
|------|-------------|---------------------|
| Add row-level diffing | Compare rows by customer_id, detect value mismatches | medium |
| Generate HTML report | Produce styled HTML with color-coded diff table | medium |
| Add summary statistics | Compute match/mismatch/missing counts | small |
| Add tests | Unit tests for diff logic and HTML generation | medium |

## Acceptance Criteria

- [ ] `python compare_outputs.py` generates `data/output/reconciliation.html`
- [ ] HTML report shows row-level diffs with color coding
- [ ] Summary statistics are included in both console and HTML
- [ ] Backward-compatible console output is preserved
- [ ] All existing tests still pass
