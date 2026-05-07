"""Tests for incremental loading configuration in dbt models."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


def test_stg_orders_is_incremental():
    """Verify stg_orders model uses incremental materialization."""
    project_root = os.path.join(os.path.dirname(__file__), '..')
    model_path = os.path.join(project_root, 'dbt_project', 'models', 'staging', 'stg_orders.sql')
    with open(model_path) as f:
        content = f.read()
    assert "materialized='incremental'" in content or 'materialized="incremental"' in content
    assert "unique_key='order_id'" in content or 'unique_key="order_id"' in content


def test_stg_orders_has_incremental_filter():
    """Verify stg_orders has is_incremental() filter on order_date."""
    project_root = os.path.join(os.path.dirname(__file__), '..')
    model_path = os.path.join(project_root, 'dbt_project', 'models', 'staging', 'stg_orders.sql')
    with open(model_path) as f:
        content = f.read()
    assert 'is_incremental()' in content
    assert 'order_date' in content
    assert 'max(order_date)' in content


def test_order_summary_remains_table_materialization():
    """Verify order_summary mart stays as table (full recompute for aggregations)."""
    project_root = os.path.join(os.path.dirname(__file__), '..')
    model_path = os.path.join(project_root, 'dbt_project', 'models', 'marts', 'order_summary.sql')
    with open(model_path) as f:
        content = f.read()
    assert "materialized='table'" in content or 'materialized="table"' in content
