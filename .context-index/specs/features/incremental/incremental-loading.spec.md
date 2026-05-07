# Live Spec: Incremental Loading

---
charter: incremental
status: implemented
risk_level: medium
milestone: v1
revision: 1
charter-revision: 1
created: 2026-05-06
updated: 2026-05-06
---

## Behavioral Contract

Make the dbt pipeline's staging orders model and mart order_summary model support incremental loading, processing only new orders since the last run based on order_date. On the first run (or full refresh), all rows are loaded. On subsequent runs, only orders with order_date greater than the max existing order_date are processed.

### Preconditions

- dbt project exists at `dbt_project/` with DuckDB adapter
- Source CSV files exist in `data/source/`
- stg_orders is currently materialized as a view

### Behaviors

1. **When** `dbt run` is executed for the first time (no existing table) **then** all orders from the source CSV are loaded into the staging orders model and the mart model processes all rows.

2. **When** `dbt run` is executed after a prior run **then** only orders with `order_date` newer than the max existing `order_date` in the staging table are loaded.

3. **When** `dbt run --full-refresh` is executed **then** all orders are reloaded from scratch, ignoring the incremental filter.

4. **When** new orders are appended to the source CSV with a later order_date **then** the next `dbt run` picks up only the new orders and the mart model aggregates reflect the additional orders.

5. **When** the mart order_summary model runs incrementally **then** customer aggregates are fully recomputed from the full orders table (the mart remains a `table` materialization since aggregations require full data).

### Postconditions

- stg_orders is materialized as `incremental` with `order_date` as the incremental key
- The mart order_summary remains a `table` materialization (full recompute on each run)
- Full refresh produces identical results to a clean first run

### Error Cases

| Condition | Expected Behavior | Exit Code |
|-----------|-------------------|-----------|
| No new orders since last run | Incremental run loads zero new rows, mart unchanged | 0 |
| Source CSV missing | dbt raises an error | 1 |

## Actionable Task Map

| Task | Description | Estimated Complexity |
|------|-------------|---------------------|
| Convert stg_orders to incremental | Change materialization from view to incremental, add is_incremental() filter on order_date | medium |
| Add unique_key config | Set unique_key to order_id for upsert semantics | small |
| Add incremental loading test | Test that incremental runs only pick up new rows | medium |

## Acceptance Criteria

- [ ] stg_orders uses `materialized='incremental'` with `unique_key='order_id'`
- [ ] Incremental filter uses `order_date` column
- [ ] Full refresh reloads all data
- [ ] All existing tests still pass
