"""Tests for the output reconciliation dashboard."""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from compare_outputs import compute_diffs, generate_html_report


def test_compute_diffs_matched():
    legacy = [{'customer_id': '1', 'customer_name': 'Alice', 'total_orders': '3', 'total_revenue': '100.00', 'avg_order_value': '33.33'}]
    modern = [{'customer_id': '1', 'customer_name': 'Alice', 'total_orders': '3', 'total_revenue': '100.00', 'avg_order_value': '33.33'}]
    diffs = compute_diffs(legacy, modern)
    assert len(diffs['matched']) == 1
    assert len(diffs['legacy_only']) == 0
    assert len(diffs['modern_only']) == 0
    assert len(diffs['field_diffs']) == 0


def test_compute_diffs_detects_modern_only():
    legacy = []
    modern = [{'customer_id': '1', 'customer_name': 'Alice', 'total_orders': '3', 'total_revenue': '100.00', 'avg_order_value': '33.33'}]
    diffs = compute_diffs(legacy, modern)
    assert len(diffs['modern_only']) == 1
    assert len(diffs['matched']) == 0


def test_compute_diffs_detects_field_differences():
    legacy = [{'customer_id': '1', 'customer_name': 'Alice', 'total_orders': '3', 'total_revenue': '100.00', 'avg_order_value': '33.33'}]
    modern = [{'customer_id': '1', 'customer_name': 'Alice', 'total_orders': '4', 'total_revenue': '120.00', 'avg_order_value': '30.00'}]
    diffs = compute_diffs(legacy, modern)
    assert len(diffs['field_diffs']) == 1
    assert 'total_orders' in diffs['field_diffs'][0]['diffs']


def test_generate_html_report_structure():
    legacy = [{'customer_id': '1', 'customer_name': 'Alice', 'total_orders': '3', 'total_revenue': '100.00', 'avg_order_value': '33.33'}]
    modern = [
        {'customer_id': '1', 'customer_name': 'Alice', 'total_orders': '3', 'total_revenue': '100.00', 'avg_order_value': '33.33'},
        {'customer_id': '2', 'customer_name': 'Bob', 'total_orders': '1', 'total_revenue': '50.00', 'avg_order_value': '50.00'},
    ]
    diffs = compute_diffs(legacy, modern)
    html = generate_html_report(legacy, modern, diffs)
    assert '<!DOCTYPE html>' in html
    assert 'Reconciliation Dashboard' in html
    assert 'Modern Only' in html
    assert 'Bob' in html


def test_generate_html_report_with_category_diffs():
    legacy = [{'customer_id': '1', 'customer_name': 'Alice', 'top_category': 'Gadgets', 'total_orders': '3', 'total_revenue': '100.00', 'avg_order_value': '33.33'}]
    modern = [{'customer_id': '1', 'customer_name': 'Alice', 'top_category': 'Electronics', 'total_orders': '3', 'total_revenue': '100.00', 'avg_order_value': '33.33'}]
    diffs = compute_diffs(legacy, modern)
    assert len(diffs['field_diffs']) == 1
    assert 'top_category' in diffs['field_diffs'][0]['diffs']
