"""Tests for the output reconciliation dashboard."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from compare_outputs import compute_diff, generate_html_report


def test_compute_diff_perfect_match():
    """Verify perfect match when both outputs are identical."""
    legacy = {
        '1': {'customer_id': '1', 'name': 'Alice', 'total': '100'},
        '2': {'customer_id': '2', 'name': 'Bob', 'total': '200'},
    }
    modern = {
        '1': {'customer_id': '1', 'name': 'Alice', 'total': '100'},
        '2': {'customer_id': '2', 'name': 'Bob', 'total': '200'},
    }
    result = compute_diff(legacy, modern)
    assert len(result['matches']) == 2
    assert len(result['mismatches']) == 0
    assert len(result['missing_from_legacy']) == 0
    assert len(result['missing_from_modern']) == 0


def test_compute_diff_value_mismatch():
    """Verify detection of differing values for same customer."""
    legacy = {
        '1': {'customer_id': '1', 'name': 'Alice', 'total': '100'},
    }
    modern = {
        '1': {'customer_id': '1', 'name': 'Alice', 'total': '150'},
    }
    result = compute_diff(legacy, modern)
    assert len(result['matches']) == 0
    assert len(result['mismatches']) == 1
    assert 'total' in result['mismatches'][0]['diffs']
    assert result['mismatches'][0]['diffs']['total']['legacy'] == '100'
    assert result['mismatches'][0]['diffs']['total']['modern'] == '150'


def test_compute_diff_missing_from_legacy():
    """Verify detection of rows missing from legacy."""
    legacy = {
        '1': {'customer_id': '1', 'name': 'Alice'},
    }
    modern = {
        '1': {'customer_id': '1', 'name': 'Alice'},
        '2': {'customer_id': '2', 'name': 'Bob'},
    }
    result = compute_diff(legacy, modern)
    assert result['missing_from_legacy'] == ['2']
    assert result['missing_from_modern'] == []


def test_compute_diff_missing_from_modern():
    """Verify detection of rows missing from modern."""
    legacy = {
        '1': {'customer_id': '1', 'name': 'Alice'},
        '3': {'customer_id': '3', 'name': 'Carol'},
    }
    modern = {
        '1': {'customer_id': '1', 'name': 'Alice'},
    }
    result = compute_diff(legacy, modern)
    assert result['missing_from_legacy'] == []
    assert result['missing_from_modern'] == ['3']


def test_generate_html_report_contains_structure():
    """Verify HTML report contains expected structural elements."""
    legacy = {
        '1': {'customer_id': '1', 'name': 'Alice', 'total': '100'},
    }
    modern = {
        '1': {'customer_id': '1', 'name': 'Alice', 'total': '100'},
        '2': {'customer_id': '2', 'name': 'Bob', 'total': '200'},
    }
    diff_result = compute_diff(legacy, modern)
    columns = ['customer_id', 'name', 'total']
    html = generate_html_report(diff_result, legacy, modern, columns)

    assert '<!DOCTYPE html>' in html
    assert 'Reconciliation Dashboard' in html
    assert 'DISCREPANCIES FOUND' in html
    assert 'Missing from Legacy' in html
    assert 'Bob' in html


def test_generate_html_report_perfect_match():
    """Verify HTML report shows PERFECT MATCH when outputs are identical."""
    legacy = {'1': {'customer_id': '1', 'name': 'Alice'}}
    modern = {'1': {'customer_id': '1', 'name': 'Alice'}}
    diff_result = compute_diff(legacy, modern)
    columns = ['customer_id', 'name']
    html = generate_html_report(diff_result, legacy, modern, columns)

    assert 'PERFECT MATCH' in html


def test_generate_html_report_highlights_diffs():
    """Verify HTML report highlights differing cells."""
    legacy = {'1': {'customer_id': '1', 'total': '100'}}
    modern = {'1': {'customer_id': '1', 'total': '150'}}
    diff_result = compute_diff(legacy, modern)
    columns = ['customer_id', 'total']
    html = generate_html_report(diff_result, legacy, modern, columns)

    assert 'class="diff"' in html
    assert '100 / 150' in html
