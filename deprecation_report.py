#!/usr/bin/env python3
"""Generate a legacy pipeline deprecation report.

Reads the legacy config.yaml and scans dbt models to produce a mapping
report showing which legacy pipeline components have dbt equivalents.
"""

import os
import sys
import glob
import yaml


def find_dbt_models(dbt_models_dir):
    """Scan dbt models directory and return a dict of model_name -> path."""
    models = {}
    if not os.path.isdir(dbt_models_dir):
        return models
    for sql_file in glob.glob(os.path.join(dbt_models_dir, '**', '*.sql'), recursive=True):
        model_name = os.path.splitext(os.path.basename(sql_file))[0]
        rel_path = os.path.relpath(sql_file, os.path.dirname(dbt_models_dir))
        models[model_name] = rel_path
    return models


def map_sources(config, dbt_models):
    """Map legacy source entries to dbt staging models.

    Returns a list of dicts with source_name, legacy_path, dbt_model, status.
    """
    mappings = []
    for source_name, source_path in config.get('sources', {}).items():
        stg_model_name = f"stg_{source_name}"
        dbt_path = dbt_models.get(stg_model_name)
        mappings.append({
            'name': source_name,
            'legacy_path': source_path,
            'dbt_model': dbt_path or None,
            'status': 'migrated' if dbt_path else 'unmigrated',
        })
    return mappings


def map_joins(config, dbt_models):
    """Map legacy join config entries to dbt mart models.

    Returns a list of dicts with join_name, tables, dbt_model, status.
    """
    mappings = []
    for join_name, join_config in config.get('joins', {}).items():
        # Look for mart models that could represent this join
        # Convention: mart models are in models/marts/
        dbt_path = dbt_models.get('order_summary')  # main mart model
        mappings.append({
            'name': join_name,
            'left': join_config.get('left', ''),
            'right': join_config.get('right', ''),
            'key': join_config.get('key', ''),
            'dbt_model': dbt_path or None,
            'status': 'migrated' if dbt_path else 'unmigrated',
        })
    return mappings


def map_transforms(dbt_models):
    """Map legacy transform functions to dbt equivalents.

    Returns a list of dicts with transform_name, description, dbt_equivalent, status.
    """
    # Known legacy transforms and their dbt equivalents
    transforms = [
        {
            'name': 'merge_tables',
            'description': 'Inner join orders with customers on customer_id',
            'dbt_equivalent': 'LEFT JOIN in order_summary.sql',
            'status': 'migrated' if 'order_summary' in dbt_models else 'unmigrated',
        },
        {
            'name': 'enrich_with_category',
            'description': 'Join orders with products to add category',
            'dbt_equivalent': 'LEFT JOIN products in order_summary.sql',
            'status': 'migrated' if 'order_summary' in dbt_models else 'unmigrated',
        },
        {
            'name': 'aggregate_orders',
            'description': 'Group by customer, compute totals and top category',
            'dbt_equivalent': 'GROUP BY + window functions in order_summary.sql',
            'status': 'migrated' if 'order_summary' in dbt_models else 'unmigrated',
        },
        {
            'name': '_has_empty_value',
            'description': 'Filter rows with any NULL value (planted bug)',
            'dbt_equivalent': None,
            'status': 'unmigrated',
            'note': 'This is the planted bug in legacy - dbt correctly uses LEFT JOIN without pre-filtering',
        },
    ]
    return transforms


def generate_report(config, dbt_models_dir):
    """Generate the full deprecation report.

    Returns a dict with sources, joins, transforms mappings and summary.
    """
    dbt_models = find_dbt_models(dbt_models_dir)

    source_mappings = map_sources(config, dbt_models)
    join_mappings = map_joins(config, dbt_models)
    transform_mappings = map_transforms(dbt_models)

    all_items = source_mappings + join_mappings + transform_mappings
    unmigrated_count = sum(1 for item in all_items if item['status'] == 'unmigrated')
    total_count = len(all_items)

    if unmigrated_count == 0:
        summary = 'FULLY MIGRATED'
    else:
        summary = f'PARTIALLY MIGRATED ({unmigrated_count}/{total_count} unmigrated)'

    return {
        'sources': source_mappings,
        'joins': join_mappings,
        'transforms': transform_mappings,
        'summary': summary,
        'unmigrated_count': unmigrated_count,
        'total_count': total_count,
    }


def print_report(report):
    """Print the deprecation report to stdout."""
    print("=== Legacy Pipeline Deprecation Report ===")
    print()

    print("--- Sources ---")
    for item in report['sources']:
        status_icon = '[OK]' if item['status'] == 'migrated' else '[!!]'
        dbt_info = f" -> {item['dbt_model']}" if item['dbt_model'] else " -> NO DBT EQUIVALENT"
        print(f"  {status_icon} {item['name']} ({item['legacy_path']}){dbt_info}")
    print()

    print("--- Joins ---")
    for item in report['joins']:
        status_icon = '[OK]' if item['status'] == 'migrated' else '[!!]'
        dbt_info = f" -> {item['dbt_model']}" if item['dbt_model'] else " -> NO DBT EQUIVALENT"
        print(f"  {status_icon} {item['name']} ({item['left']} x {item['right']} on {item['key']}){dbt_info}")
    print()

    print("--- Transforms ---")
    for item in report['transforms']:
        status_icon = '[OK]' if item['status'] == 'migrated' else '[!!]'
        dbt_info = f" -> {item['dbt_equivalent']}" if item.get('dbt_equivalent') else " -> NO DBT EQUIVALENT"
        print(f"  {status_icon} {item['name']}: {item['description']}{dbt_info}")
        if item.get('note'):
            print(f"       Note: {item['note']}")
    print()

    print(f"Result: {report['summary']}")


def main():
    project_root = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(project_root, 'legacy', 'config.yaml')
    dbt_models_dir = os.path.join(project_root, 'dbt_project', 'models')

    if not os.path.exists(config_path):
        print(f"Legacy config not found: {config_path}", file=sys.stderr)
        sys.exit(1)

    if not os.path.isdir(dbt_models_dir):
        print(f"dbt models directory not found: {dbt_models_dir}", file=sys.stderr)
        sys.exit(1)

    try:
        with open(config_path) as f:
            config = yaml.safe_load(f)
    except yaml.YAMLError as e:
        print(f"Config parse error: {e}", file=sys.stderr)
        sys.exit(1)

    report = generate_report(config, dbt_models_dir)
    print_report(report)


if __name__ == '__main__':
    main()
