"""Unit tests for the data validation layer."""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from legacy.validation import (
    validate_schema,
    validate_nulls,
    validate_referential_integrity,
    run_validation,
)


def test_validate_schema_passes_with_all_columns():
    data = [{'id': '1', 'name': 'Alice', 'email': 'a@b.com'}]
    errors = validate_schema(data, 'test', ['id', 'name', 'email'])
    assert len(errors) == 0


def test_validate_schema_fails_on_missing_column():
    data = [{'id': '1', 'name': 'Alice'}]
    errors = validate_schema(data, 'test', ['id', 'name', 'email'])
    assert len(errors) == 1
    assert 'email' in errors[0].message


def test_validate_schema_empty_data():
    errors = validate_schema([], 'test', ['id'])
    assert len(errors) == 1
    assert 'No data' in errors[0].message


def test_validate_nulls_passes_with_no_nulls():
    data = [{'id': '1', 'name': 'Alice'}]
    errors = validate_nulls(data, 'test', ['id', 'name'])
    assert len(errors) == 0


def test_validate_nulls_detects_empty_string():
    data = [{'id': '1', 'name': ''}]
    errors = validate_nulls(data, 'test', ['name'])
    assert len(errors) == 1
    assert 'name' in errors[0].message


def test_validate_nulls_detects_none():
    data = [{'id': '1', 'name': None}]
    errors = validate_nulls(data, 'test', ['name'])
    assert len(errors) == 1


def test_validate_referential_integrity_passes():
    child = [{'order_id': '1', 'customer_id': '10'}]
    parent = [{'customer_id': '10', 'name': 'Alice'}]
    errors = validate_referential_integrity(child, parent, 'orders', 'customers', 'customer_id', 'customer_id')
    assert len(errors) == 0


def test_validate_referential_integrity_detects_orphan():
    child = [{'order_id': '1', 'customer_id': '99'}]
    parent = [{'customer_id': '10', 'name': 'Alice'}]
    errors = validate_referential_integrity(child, parent, 'orders', 'customers', 'customer_id', 'customer_id')
    assert len(errors) == 1
    assert '99' in errors[0].message


def test_run_validation_with_full_config():
    sources = {
        'customers': [
            {'customer_id': '1', 'customer_name': 'Alice', 'email': 'a@b.com', 'region': 'North', 'created_at': '2023-01-01'},
        ],
        'orders': [
            {'order_id': '1', 'customer_id': '1', 'product_id': '1', 'quantity': '2', 'order_date': '2023-02-01', 'total_amount': '59.98'},
        ],
        'products': [
            {'product_id': '1', 'product_name': 'Widget', 'category': 'Gadgets', 'price': '29.99'},
        ],
    }
    config = {
        'validation': {
            'schemas': {
                'customers': {'required_columns': ['customer_id', 'customer_name']},
            },
            'null_checks': {
                'orders': ['order_id', 'customer_id'],
            },
            'referential_integrity': [
                {'child': 'orders', 'child_key': 'customer_id', 'parent': 'customers', 'parent_key': 'customer_id'},
            ],
        }
    }
    errors = run_validation(sources, config)
    assert len(errors) == 0


def test_run_validation_no_config():
    errors = run_validation({}, {})
    assert len(errors) == 0
