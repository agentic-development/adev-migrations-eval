"""Tests for the legacy pipeline deprecation report."""

import sys
import os
import subprocess

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from deprecation_report import generate_report, format_report, scan_dbt_models

PROJECT_ROOT = os.path.join(os.path.dirname(__file__), '..')


def test_scan_dbt_models_finds_all():
    dbt_dir = os.path.join(PROJECT_ROOT, 'dbt_project')
    models = scan_dbt_models(dbt_dir)
    assert 'stg_customers' in models
    assert 'stg_orders' in models
    assert 'stg_products' in models
    assert 'order_summary' in models


def test_generate_report_all_migrated():
    config = {
        'sources': {'customers': 'path', 'orders': 'path', 'products': 'path'},
        'joins': {'orders_customers': {}, 'orders_products': {}},
        'columns': {'order_summary': []},
    }
    dbt_models = {'stg_customers', 'stg_orders', 'stg_products', 'order_summary'}
    entries = generate_report(config, dbt_models)
    migrated = [e for e in entries if e['status'] == 'migrated']
    assert len(migrated) >= 5  # 3 sources + 2 joins at minimum


def test_generate_report_detects_unmigrated():
    config = {
        'sources': {'customers': 'path', 'new_source': 'path'},
        'joins': {'orders_customers': {}},
        'columns': {'order_summary': []},
    }
    dbt_models = {'stg_customers', 'order_summary'}
    entries = generate_report(config, dbt_models)
    unmigrated = [e for e in entries if e['status'] == 'unmigrated']
    assert len(unmigrated) >= 1


def test_format_report_contains_sections():
    entries = [
        {'section': 'sources', 'entry': 'customers', 'dbt_model': 'stg_customers', 'status': 'migrated'},
        {'section': 'sources', 'entry': 'unknown', 'dbt_model': '', 'status': 'unmigrated'},
    ]
    report = format_report(entries)
    assert 'Deprecation Report' in report
    assert 'Migrated' in report
    assert 'Unmigrated' in report
    assert 'WARNING' in report


def test_deprecation_report_script_runs():
    result = subprocess.run(
        [sys.executable, 'deprecation_report.py'],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"Deprecation report failed: {result.stderr}"
    assert 'Deprecation Report' in result.stdout
