#!/usr/bin/env python3
"""Generate a deprecation report mapping legacy config entries to dbt models.

Reads the legacy YAML config and scans dbt model SQL files to produce a
report showing which legacy transforms have dbt equivalents and which
remain unmigrated.
"""

import os
import sys
import glob

import yaml


# Mapping of legacy config sections to their dbt model equivalents
DBT_MODEL_MAPPING = {
    'sources': {
        'customers': 'stg_customers',
        'orders': 'stg_orders',
        'products': 'stg_products',
    },
    'joins': {
        'orders_customers': 'order_summary',
        'orders_products': 'order_summary',
    },
    'columns': {
        'order_summary': 'order_summary',
    },
}


def load_legacy_config(config_path):
    """Load and return the legacy YAML config."""
    with open(config_path) as f:
        return yaml.safe_load(f)


def scan_dbt_models(dbt_project_dir):
    """Scan dbt model directory and return set of model names."""
    models = set()
    model_dir = os.path.join(dbt_project_dir, 'models')
    for sql_file in glob.glob(os.path.join(model_dir, '**', '*.sql'), recursive=True):
        model_name = os.path.splitext(os.path.basename(sql_file))[0]
        models.add(model_name)
    return models


def generate_report(config, dbt_models):
    """Generate the deprecation mapping report.

    Returns a list of report entries, each a dict with:
      - section: legacy config section (sources, joins, columns)
      - entry: specific config entry name
      - dbt_model: mapped dbt model name or None
      - status: 'migrated', 'unmigrated', or 'partial'
    """
    entries = []

    for section, mapping in DBT_MODEL_MAPPING.items():
        config_section = config.get(section, {})
        for entry_name in config_section:
            dbt_model = mapping.get(entry_name)
            if dbt_model and dbt_model in dbt_models:
                status = 'migrated'
            elif dbt_model:
                status = 'partial'
            else:
                status = 'unmigrated'

            entries.append({
                'section': section,
                'entry': entry_name,
                'dbt_model': dbt_model or '',
                'status': status,
            })

    # Check for config sections not in the mapping at all
    for section in config:
        if section not in DBT_MODEL_MAPPING and section not in ('output', 'validation'):
            entries.append({
                'section': section,
                'entry': '(entire section)',
                'dbt_model': '',
                'status': 'unmigrated',
            })

    return entries


def format_report(entries):
    """Format report entries as a human-readable text report."""
    lines = []
    lines.append("=" * 60)
    lines.append("Legacy Pipeline Deprecation Report")
    lines.append("=" * 60)
    lines.append("")

    migrated = [e for e in entries if e['status'] == 'migrated']
    unmigrated = [e for e in entries if e['status'] == 'unmigrated']
    partial = [e for e in entries if e['status'] == 'partial']

    lines.append(f"Total entries:     {len(entries)}")
    lines.append(f"Migrated:          {len(migrated)}")
    lines.append(f"Unmigrated:        {len(unmigrated)}")
    lines.append(f"Partial:           {len(partial)}")
    lines.append("")

    lines.append("--- Mapping Detail ---")
    lines.append(f"{'Section':<15} {'Entry':<25} {'dbt Model':<30} {'Status':<12}")
    lines.append("-" * 82)
    for e in entries:
        lines.append(
            f"{e['section']:<15} {e['entry']:<25} {e['dbt_model'] or '(none)':<30} {e['status']:<12}"
        )

    lines.append("")
    if unmigrated:
        lines.append("WARNING: The following legacy entries have no dbt equivalent:")
        for e in unmigrated:
            lines.append(f"  - {e['section']}.{e['entry']}")
    else:
        lines.append("All legacy config entries have been migrated to dbt.")

    lines.append("")
    return "\n".join(lines)


def main():
    project_root = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(project_root, 'legacy', 'config.yaml')
    dbt_project_dir = os.path.join(project_root, 'dbt_project')

    if not os.path.exists(config_path):
        print(f"Legacy config not found: {config_path}", file=sys.stderr)
        sys.exit(1)

    config = load_legacy_config(config_path)
    dbt_models = scan_dbt_models(dbt_project_dir)
    entries = generate_report(config, dbt_models)
    report = format_report(entries)

    print(report)

    # Write report to file
    report_path = os.path.join(project_root, 'data', 'output', 'deprecation_report.txt')
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, 'w') as f:
        f.write(report)
    print(f"Report written to {report_path}")


if __name__ == '__main__':
    main()
