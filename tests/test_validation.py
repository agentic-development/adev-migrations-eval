"""Tests for the data validation layer."""

import csv
import os
import sys
import tempfile
import shutil

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from validation.validators import (
    validate_schema,
    validate_nulls,
    validate_referential_integrity,
    validate_sources,
)


def _write_csv(path, headers, rows):
    """Helper to write a CSV fixture file."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for row in rows:
            writer.writerow(row)


class TestSchemaValidation:
    def test_valid_schema(self, tmp_path):
        csv_path = str(tmp_path / 'test.csv')
        _write_csv(csv_path, ['id', 'name', 'value'], [['1', 'a', '10']])
        result = validate_schema(csv_path, ['id', 'name', 'value'])
        assert result == []

    def test_missing_columns(self, tmp_path):
        csv_path = str(tmp_path / 'test.csv')
        _write_csv(csv_path, ['id', 'name'], [['1', 'a']])
        result = validate_schema(csv_path, ['id', 'name', 'value', 'extra'])
        assert len(result) == 1
        assert result[0]['type'] == 'schema'
        assert 'value' in result[0]['missing_columns']
        assert 'extra' in result[0]['missing_columns']

    def test_file_not_found(self):
        result = validate_schema('/nonexistent/file.csv', ['id'])
        assert len(result) == 1
        assert result[0]['type'] == 'file_not_found'

    def test_empty_csv_headers_only(self, tmp_path):
        csv_path = str(tmp_path / 'test.csv')
        _write_csv(csv_path, ['id', 'name'], [])
        result = validate_schema(csv_path, ['id', 'name'])
        assert result == []


class TestNullValidation:
    def test_no_nulls(self, tmp_path):
        csv_path = str(tmp_path / 'test.csv')
        _write_csv(csv_path, ['id', 'name'], [['1', 'Alice'], ['2', 'Bob']])
        result = validate_nulls(csv_path, ['id', 'name'])
        assert result == []

    def test_empty_required_field(self, tmp_path):
        csv_path = str(tmp_path / 'test.csv')
        _write_csv(csv_path, ['id', 'name'], [['1', 'Alice'], ['2', '']])
        result = validate_nulls(csv_path, ['id', 'name'])
        assert len(result) == 1
        assert result[0]['type'] == 'null'
        assert result[0]['row'] == 3  # row 1=header, 2=first data, 3=second data
        assert result[0]['column'] == 'name'

    def test_whitespace_only_field(self, tmp_path):
        csv_path = str(tmp_path / 'test.csv')
        _write_csv(csv_path, ['id', 'name'], [['1', '   ']])
        result = validate_nulls(csv_path, ['id', 'name'])
        assert len(result) == 1
        assert result[0]['column'] == 'name'


class TestReferentialIntegrity:
    def test_valid_references(self, tmp_path):
        data_dir = str(tmp_path)
        _write_csv(os.path.join(data_dir, 'orders.csv'),
                   ['order_id', 'customer_id'],
                   [['1', '10'], ['2', '20']])
        _write_csv(os.path.join(data_dir, 'customers.csv'),
                   ['customer_id', 'name'],
                   [['10', 'Alice'], ['20', 'Bob']])
        result = validate_referential_integrity(
            data_dir, 'orders', 'customer_id', 'customers', 'customer_id')
        assert result == []

    def test_invalid_reference(self, tmp_path):
        data_dir = str(tmp_path)
        _write_csv(os.path.join(data_dir, 'orders.csv'),
                   ['order_id', 'customer_id'],
                   [['1', '10'], ['2', '99']])
        _write_csv(os.path.join(data_dir, 'customers.csv'),
                   ['customer_id', 'name'],
                   [['10', 'Alice']])
        result = validate_referential_integrity(
            data_dir, 'orders', 'customer_id', 'customers', 'customer_id')
        assert len(result) == 1
        assert result[0]['type'] == 'referential_integrity'
        assert result[0]['invalid_value'] == '99'


class TestValidateSources:
    def test_all_valid(self, tmp_path):
        data_dir = str(tmp_path / 'data' / 'source')
        os.makedirs(data_dir, exist_ok=True)
        _write_csv(os.path.join(data_dir, 'customers.csv'),
                   ['customer_id', 'name'],
                   [['1', 'Alice']])
        _write_csv(os.path.join(data_dir, 'orders.csv'),
                   ['order_id', 'customer_id'],
                   [['1', '1']])

        rules = {
            'schemas': {
                'customers': {
                    'file': 'data/source/customers.csv',
                    'required_columns': ['customer_id', 'name'],
                    'required_fields': ['customer_id', 'name'],
                },
                'orders': {
                    'file': 'data/source/orders.csv',
                    'required_columns': ['order_id', 'customer_id'],
                    'required_fields': ['order_id', 'customer_id'],
                },
            },
            'referential_integrity': [
                {
                    'child_table': 'orders',
                    'child_column': 'customer_id',
                    'parent_table': 'customers',
                    'parent_column': 'customer_id',
                },
            ],
        }

        report = validate_sources(data_dir, rules)
        assert report['passed'] is True
        assert report['summary'] == 'PASS'

    def test_with_violations(self, tmp_path):
        data_dir = str(tmp_path / 'data' / 'source')
        os.makedirs(data_dir, exist_ok=True)
        _write_csv(os.path.join(data_dir, 'customers.csv'),
                   ['customer_id'],  # missing 'name' column
                   [['1']])

        rules = {
            'schemas': {
                'customers': {
                    'file': 'data/source/customers.csv',
                    'required_columns': ['customer_id', 'name'],
                    'required_fields': ['customer_id'],
                },
            },
            'referential_integrity': [],
        }

        report = validate_sources(data_dir, rules)
        assert report['passed'] is False
        assert 'FAIL' in report['summary']
