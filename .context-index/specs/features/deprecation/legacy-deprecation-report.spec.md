# Live Spec: Legacy Deprecation Report

---
charter: deprecation
status: implemented
risk_level: low
milestone: v1
revision: 1
charter-revision: 1
created: 2026-05-06
updated: 2026-05-06
---

## Behavioral Contract

Generate a report showing which legacy pipeline config entries (sources, joins, transforms) map to which dbt models, highlighting any unmigrated transforms or config entries that have no dbt equivalent.

### Preconditions

- Legacy config exists at `legacy/config.yaml`
- dbt models exist in `dbt_project/models/`
- No external dependencies beyond Python stdlib and PyYAML

### Behaviors

1. **When** `python deprecation_report.py` is run **then** a structured report is printed to stdout showing the mapping between legacy config entries and dbt models.

2. **When** a legacy source has a corresponding dbt staging model **then** it is listed as "migrated" with the dbt model path.

3. **When** a legacy source has no corresponding dbt staging model **then** it is listed as "unmigrated".

4. **When** a legacy join config has a corresponding dbt mart model **then** it is listed as "migrated" with the dbt model path.

5. **When** a legacy transform function is used in the pipeline but has no dbt equivalent **then** it is listed as "unmigrated" in the transforms section.

6. **When** all legacy entries are migrated **then** the report prints a "FULLY MIGRATED" summary.

7. **When** unmigrated entries exist **then** the report prints a "PARTIALLY MIGRATED" summary with a count of unmigrated items.

### Postconditions

- No files are modified (read-only report)
- Report covers sources, joins, and transforms sections

### Error Cases

| Condition | Expected Behavior | Exit Code |
|-----------|-------------------|-----------|
| Legacy config missing | Print error, exit 1 | 1 |
| dbt models directory missing | Print error, exit 1 | 1 |

## Actionable Task Map

| Task | Description | Estimated Complexity |
|------|-------------|---------------------|
| Create deprecation report module | Create `deprecation_report.py` that reads legacy config and scans dbt models | medium |
| Add mapping logic | Map sources to stg_* models, joins to mart models, transforms to SQL patterns | medium |
| Add tests | Unit tests for mapping logic | small |

## Acceptance Criteria

- [ ] `python deprecation_report.py` produces a readable migration status report
- [ ] Sources are mapped to dbt staging models
- [ ] Joins are mapped to dbt mart models
- [ ] Transforms are listed with migration status
- [ ] All existing tests still pass
