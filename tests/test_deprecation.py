"""Tests for the legacy deprecation report."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from deprecation_report import (
    find_dbt_models,
    map_sources,
    map_joins,
    map_transforms,
    generate_report,
)


def test_find_dbt_models():
    """Verify dbt models are discovered from the models directory."""
    project_root = os.path.join(os.path.dirname(__file__), '..')
    dbt_models_dir = os.path.join(project_root, 'dbt_project', 'models')
    models = find_dbt_models(dbt_models_dir)
    assert 'stg_orders' in models
    assert 'stg_customers' in models
    assert 'stg_products' in models
    assert 'order_summary' in models


def test_map_sources_all_migrated():
    """Verify all sources map to dbt staging models."""
    config = {
        'sources': {
            'customers': 'data/source/customers.csv',
            'orders': 'data/source/orders.csv',
            'products': 'data/source/products.csv',
        }
    }
    dbt_models = {
        'stg_customers': 'dbt_project/models/staging/stg_customers.sql',
        'stg_orders': 'dbt_project/models/staging/stg_orders.sql',
        'stg_products': 'dbt_project/models/staging/stg_products.sql',
    }
    mappings = map_sources(config, dbt_models)
    assert len(mappings) == 3
    assert all(m['status'] == 'migrated' for m in mappings)


def test_map_sources_unmigrated():
    """Verify unmigrated source is detected."""
    config = {
        'sources': {
            'customers': 'data/source/customers.csv',
            'inventory': 'data/source/inventory.csv',
        }
    }
    dbt_models = {
        'stg_customers': 'dbt_project/models/staging/stg_customers.sql',
    }
    mappings = map_sources(config, dbt_models)
    migrated = [m for m in mappings if m['status'] == 'migrated']
    unmigrated = [m for m in mappings if m['status'] == 'unmigrated']
    assert len(migrated) == 1
    assert len(unmigrated) == 1
    assert unmigrated[0]['name'] == 'inventory'


def test_map_joins():
    """Verify join config maps to dbt mart model."""
    config = {
        'joins': {
            'orders_customers': {
                'left': 'orders',
                'right': 'customers',
                'key': 'customer_id',
            }
        }
    }
    dbt_models = {'order_summary': 'dbt_project/models/marts/order_summary.sql'}
    mappings = map_joins(config, dbt_models)
    assert len(mappings) == 1
    assert mappings[0]['status'] == 'migrated'


def test_map_transforms_includes_planted_bug():
    """Verify the planted bug transform is listed as unmigrated."""
    dbt_models = {'order_summary': 'dbt_project/models/marts/order_summary.sql'}
    mappings = map_transforms(dbt_models)
    bug_transform = next(m for m in mappings if m['name'] == '_has_empty_value')
    assert bug_transform['status'] == 'unmigrated'
    assert bug_transform.get('note') is not None


def test_generate_report_partial():
    """Verify report shows PARTIALLY MIGRATED when _has_empty_value is unmigrated."""
    project_root = os.path.join(os.path.dirname(__file__), '..')
    import yaml
    config_path = os.path.join(project_root, 'legacy', 'config.yaml')
    dbt_models_dir = os.path.join(project_root, 'dbt_project', 'models')
    with open(config_path) as f:
        config = yaml.safe_load(f)
    report = generate_report(config, dbt_models_dir)
    # _has_empty_value is always unmigrated (planted bug)
    assert report['unmigrated_count'] >= 1
    assert 'PARTIALLY MIGRATED' in report['summary']
