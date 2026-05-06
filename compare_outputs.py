#!/usr/bin/env python3
"""Compare legacy and modern pipeline outputs to reveal discrepancies.

Produces both console output and an HTML reconciliation dashboard with
row-level diffs and summary statistics.
"""

import csv
import os
import sys
from datetime import datetime


def load_output(path):
    """Load a CSV output file and return rows as list of dicts."""
    if not os.path.exists(path):
        print(f"Output file not found: {path}", file=sys.stderr)
        sys.exit(1)
    with open(path) as f:
        return list(csv.DictReader(f))


def compute_diffs(legacy_rows, modern_rows):
    """Compute row-level diffs between legacy and modern outputs.

    Returns a dict with:
      - matched: list of (legacy_row, modern_row) pairs that share a customer_id
      - legacy_only: rows only in legacy
      - modern_only: rows only in modern
      - field_diffs: list of dicts with per-field differences for matched rows
    """
    legacy_by_id = {r['customer_id']: r for r in legacy_rows}
    modern_by_id = {r['customer_id']: r for r in modern_rows}

    legacy_ids = set(legacy_by_id.keys())
    modern_ids = set(modern_by_id.keys())

    matched = []
    field_diffs = []

    for cid in sorted(legacy_ids & modern_ids, key=int):
        lr = legacy_by_id[cid]
        mr = modern_by_id[cid]
        matched.append((lr, mr))

        # Compare numeric fields
        diffs = {}
        for field in ('total_orders', 'total_revenue', 'avg_order_value'):
            lv = lr.get(field, '')
            mv = mr.get(field, '')
            if lv != mv:
                diffs[field] = {'legacy': lv, 'modern': mv}

        # Compare top_category if present
        lt = lr.get('top_category', '')
        mt = mr.get('top_category', '')
        if lt != mt:
            diffs['top_category'] = {'legacy': lt, 'modern': mt}

        if diffs:
            field_diffs.append({'customer_id': cid, 'diffs': diffs})

    legacy_only = [legacy_by_id[cid] for cid in sorted(legacy_ids - modern_ids, key=int)]
    modern_only = [modern_by_id[cid] for cid in sorted(modern_ids - legacy_ids, key=int)]

    return {
        'matched': matched,
        'legacy_only': legacy_only,
        'modern_only': modern_only,
        'field_diffs': field_diffs,
    }


def print_console_report(legacy_rows, modern_rows, diffs):
    """Print comparison summary to console."""
    print("=== Pipeline Output Comparison ===")
    print(f"Legacy rows:  {len(legacy_rows)}")
    print(f"Modern rows:  {len(modern_rows)}")
    print(f"Row difference: {len(modern_rows) - len(legacy_rows)}")
    print()

    if diffs['modern_only']:
        ids = ', '.join(r['customer_id'] for r in diffs['modern_only'])
        print(f"Customer IDs in modern but missing from legacy: {ids}")
        print()
        print("These customers may have been dropped by the legacy pipeline.")
    else:
        print("No missing customers detected.")

    if diffs['legacy_only']:
        ids = ', '.join(r['customer_id'] for r in diffs['legacy_only'])
        print(f"Customer IDs in legacy but missing from modern: {ids}")

    if diffs['field_diffs']:
        print()
        print(f"Field-level differences in {len(diffs['field_diffs'])} matched rows.")


def generate_html_report(legacy_rows, modern_rows, diffs):
    """Generate an HTML reconciliation dashboard.

    Returns the HTML string.
    """
    total_legacy = len(legacy_rows)
    total_modern = len(modern_rows)
    matched_count = len(diffs['matched'])
    diff_count = len(diffs['field_diffs'])
    legacy_only_count = len(diffs['legacy_only'])
    modern_only_count = len(diffs['modern_only'])

    # Determine all columns
    all_cols = ['customer_id', 'customer_name']
    if legacy_rows and 'top_category' in legacy_rows[0]:
        all_cols.append('top_category')
    all_cols.extend(['total_orders', 'total_revenue', 'avg_order_value'])

    html_parts = []
    html_parts.append(f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Pipeline Reconciliation Dashboard</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; margin: 2em; background: #f5f5f5; }}
  h1 {{ color: #333; }}
  .summary {{ display: flex; gap: 1em; margin-bottom: 2em; flex-wrap: wrap; }}
  .card {{ background: white; border-radius: 8px; padding: 1.5em; box-shadow: 0 1px 3px rgba(0,0,0,0.12); min-width: 160px; }}
  .card .number {{ font-size: 2em; font-weight: bold; }}
  .card .label {{ color: #666; font-size: 0.9em; }}
  .card.ok .number {{ color: #2e7d32; }}
  .card.warn .number {{ color: #e65100; }}
  .card.info .number {{ color: #1565c0; }}
  table {{ border-collapse: collapse; width: 100%; background: white; border-radius: 8px; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,0.12); margin-bottom: 2em; }}
  th {{ background: #37474f; color: white; padding: 0.75em 1em; text-align: left; }}
  td {{ padding: 0.6em 1em; border-bottom: 1px solid #eee; }}
  tr:hover {{ background: #f5f5f5; }}
  .diff {{ background: #fff3e0; }}
  .missing {{ background: #fce4ec; }}
  .extra {{ background: #e8f5e9; }}
  .section {{ margin-top: 2em; }}
  .section h2 {{ color: #455a64; border-bottom: 2px solid #cfd8dc; padding-bottom: 0.3em; }}
  .timestamp {{ color: #999; font-size: 0.85em; }}
</style>
</head>
<body>
<h1>Pipeline Reconciliation Dashboard</h1>
<p class="timestamp">Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>

<div class="summary">
  <div class="card info"><div class="number">{total_legacy}</div><div class="label">Legacy Rows</div></div>
  <div class="card info"><div class="number">{total_modern}</div><div class="label">Modern Rows</div></div>
  <div class="card ok"><div class="number">{matched_count}</div><div class="label">Matched</div></div>
  <div class="card {'warn' if diff_count else 'ok'}"><div class="number">{diff_count}</div><div class="label">With Differences</div></div>
  <div class="card {'warn' if modern_only_count else 'ok'}"><div class="number">{modern_only_count}</div><div class="label">Modern Only</div></div>
  <div class="card {'warn' if legacy_only_count else 'ok'}"><div class="number">{legacy_only_count}</div><div class="label">Legacy Only</div></div>
</div>
""")

    # Field-level diffs table
    if diffs['field_diffs']:
        html_parts.append("""<div class="section">
<h2>Field-Level Differences</h2>
<table>
<tr><th>Customer ID</th><th>Field</th><th>Legacy Value</th><th>Modern Value</th></tr>
""")
        for fd in diffs['field_diffs']:
            cid = fd['customer_id']
            for field, vals in fd['diffs'].items():
                html_parts.append(
                    f'<tr class="diff"><td>{cid}</td><td>{field}</td>'
                    f'<td>{vals["legacy"]}</td><td>{vals["modern"]}</td></tr>\n'
                )
        html_parts.append("</table>\n</div>\n")

    # Modern-only rows
    if diffs['modern_only']:
        html_parts.append("""<div class="section">
<h2>Rows Only in Modern Pipeline</h2>
<table>
""")
        html_parts.append("<tr>" + "".join(f"<th>{c}</th>" for c in all_cols) + "</tr>\n")
        for row in diffs['modern_only']:
            cells = "".join(f"<td>{row.get(c, '')}</td>" for c in all_cols)
            html_parts.append(f'<tr class="extra">{cells}</tr>\n')
        html_parts.append("</table>\n</div>\n")

    # Legacy-only rows
    if diffs['legacy_only']:
        html_parts.append("""<div class="section">
<h2>Rows Only in Legacy Pipeline</h2>
<table>
""")
        html_parts.append("<tr>" + "".join(f"<th>{c}</th>" for c in all_cols) + "</tr>\n")
        for row in diffs['legacy_only']:
            cells = "".join(f"<td>{row.get(c, '')}</td>" for c in all_cols)
            html_parts.append(f'<tr class="missing">{cells}</tr>\n')
        html_parts.append("</table>\n</div>\n")

    # Full comparison table
    html_parts.append("""<div class="section">
<h2>Full Row Comparison</h2>
<table>
<tr><th>Customer ID</th><th>Customer Name</th><th>Pipeline</th>""")
    for c in all_cols[2:]:
        html_parts.append(f"<th>{c}</th>")
    html_parts.append("</tr>\n")

    diff_ids = {fd['customer_id'] for fd in diffs['field_diffs']}
    for lr, mr in diffs['matched']:
        cid = lr['customer_id']
        cls = ' class="diff"' if cid in diff_ids else ''
        legacy_vals = "".join(f"<td>{lr.get(c, '')}</td>" for c in all_cols[2:])
        modern_vals = "".join(f"<td>{mr.get(c, '')}</td>" for c in all_cols[2:])
        html_parts.append(
            f'<tr{cls}><td rowspan="2">{cid}</td><td rowspan="2">{lr.get("customer_name", "")}</td>'
            f'<td>Legacy</td>{legacy_vals}</tr>\n'
        )
        html_parts.append(f'<tr{cls}><td>Modern</td>{modern_vals}</tr>\n')

    html_parts.append("</table>\n</div>\n")

    html_parts.append("</body>\n</html>\n")
    return "".join(html_parts)


def main():
    project_root = os.path.dirname(os.path.abspath(__file__))
    legacy_path = os.path.join(project_root, 'data', 'output', 'legacy', 'order_summary.csv')
    modern_path = os.path.join(project_root, 'data', 'output', 'modern', 'order_summary.csv')

    legacy_rows = load_output(legacy_path)
    modern_rows = load_output(modern_path)

    diffs = compute_diffs(legacy_rows, modern_rows)

    # Console report
    print_console_report(legacy_rows, modern_rows, diffs)

    # HTML dashboard
    html = generate_html_report(legacy_rows, modern_rows, diffs)
    html_path = os.path.join(project_root, 'data', 'output', 'reconciliation_dashboard.html')
    os.makedirs(os.path.dirname(html_path), exist_ok=True)
    with open(html_path, 'w') as f:
        f.write(html)
    print(f"\nHTML dashboard written to {html_path}")


if __name__ == '__main__':
    main()
