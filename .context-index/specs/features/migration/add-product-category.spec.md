# Live Spec: Add Product Category Dimension

---
charter: migration
status: implemented
risk_level: low
milestone: v1
revision: 1
created: 2026-05-06
updated: 2026-05-06
---

## Behavioral Contract

Extend both the legacy and modern pipelines to include product category in the order summary output. Currently, the order summary aggregates by customer only. After this change, the output includes a product category breakdown per customer.

### Preconditions

- Both pipelines run successfully (`python run_legacy.py` and `dbt run`)
- Source data includes `products.csv` with a `category` column
- Existing tests pass

### Behaviors

1. **When** `python run_legacy.py` completes **then** `data/output/legacy/order_summary.csv` includes a `top_category` column showing the product category with the highest order count per customer.

2. **When** `dbt run` completes **then** `data/output/modern/order_summary.csv` includes the same `top_category` column with identical semantics.

3. **When** both outputs are compared **then** the `top_category` values match between legacy and modern for the 22 customers present in both (the 3 missing customers in legacy still show the planted bug discrepancy).

### Postconditions

- Both output CSVs have a new `top_category` column
- Existing tests still pass
- New tests verify the `top_category` column exists and has valid category values

### Error Cases

| Condition | Expected Behavior | Exit Code |
|-----------|-------------------|-----------|
| Product not found for an order | Use "Unknown" as category | 0 |

## Actionable Task Map

| Task | Description | Estimated Complexity |
|------|-------------|---------------------|
| Extend legacy transforms | Add product join and category aggregation to `transforms.py` | small |
| Update legacy config | Add products source and category column to `config.yaml` | small |
| Add dbt category model | Create or extend mart model to include top_category | small |
| Update compare tool | Add top_category to comparison output | small |
| Add tests | Test category aggregation with fixture data | small |

## Acceptance Criteria

- [ ] Legacy output includes `top_category` column
- [ ] Modern output includes `top_category` column
- [ ] Compare tool handles the new column
- [ ] All existing tests still pass
- [ ] New tests cover category aggregation
