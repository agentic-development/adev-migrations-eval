#!/usr/bin/env python3
"""Compare legacy and modern pipeline outputs to reveal discrepancies.

Produces both a console summary and an HTML reconciliation dashboard
with row-level diffs and summary statistics.
"""

import csv
import os
import sys


def load_output(path):
    """Load a pipeline output CSV and return rows keyed by customer_id."""
    with open(path) as f:
        rows = list(csv.DictReader(f))
    return {r['customer_id']: r for r in rows}


def compute_diff(legacy_rows, modern_rows):
    """Compute row-level diff between legacy and modern outputs.

    Returns a dict with:
        matches: list of customer_ids where all values match
        mismatches: list of dicts with customer_id and differing columns
        missing_from_legacy: list of customer_ids only in modern
        missing_from_modern: list of customer_ids only in legacy
    """
    legacy_ids = set(legacy_rows.keys())
    modern_ids = set(modern_rows.keys())

    missing_from_legacy = sorted(modern_ids - legacy_ids, key=lambda x: int(x))
    missing_from_modern = sorted(legacy_ids - modern_ids, key=lambda x: int(x))
    common_ids = sorted(legacy_ids & modern_ids, key=lambda x: int(x))

    matches = []
    mismatches = []

    for cid in common_ids:
        legacy_row = legacy_rows[cid]
        modern_row = modern_rows[cid]
        # Compare all shared columns
        all_columns = set(legacy_row.keys()) | set(modern_row.keys())
        diffs = {}
        for col in all_columns:
            lval = str(legacy_row.get(col, '')).strip()
            mval = str(modern_row.get(col, '')).strip()
            if lval != mval:
                diffs[col] = {'legacy': lval, 'modern': mval}

        if diffs:
            mismatches.append({
                'customer_id': cid,
                'diffs': diffs,
                'legacy': legacy_row,
                'modern': modern_row,
            })
        else:
            matches.append(cid)

    return {
        'matches': matches,
        'mismatches': mismatches,
        'missing_from_legacy': missing_from_legacy,
        'missing_from_modern': missing_from_modern,
    }


def generate_html_report(diff_result, legacy_rows, modern_rows, columns):
    """Generate an HTML reconciliation dashboard.

    Returns the HTML string.
    """
    total_legacy = len(legacy_rows)
    total_modern = len(modern_rows)
    match_count = len(diff_result['matches'])
    mismatch_count = len(diff_result['mismatches'])
    missing_legacy_count = len(diff_result['missing_from_legacy'])
    missing_modern_count = len(diff_result['missing_from_modern'])

    if mismatch_count == 0 and missing_legacy_count == 0 and missing_modern_count == 0:
        status = 'PERFECT MATCH'
        status_color = '#27ae60'
    else:
        status = 'DISCREPANCIES FOUND'
        status_color = '#e74c3c'

    html = f"""<!DOCTYPE html>
<html>
<head>
<title>Pipeline Reconciliation Dashboard</title>
<style>
body {{ font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }}
h1 {{ color: #2c3e50; }}
h2 {{ color: #34495e; margin-top: 30px; }}
.summary {{ background: white; padding: 20px; border-radius: 8px; margin: 20px 0; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
.status {{ font-size: 24px; font-weight: bold; color: {status_color}; }}
.stat {{ display: inline-block; margin: 10px 20px 10px 0; }}
.stat-value {{ font-size: 28px; font-weight: bold; color: #2c3e50; }}
.stat-label {{ font-size: 14px; color: #7f8c8d; }}
table {{ border-collapse: collapse; width: 100%; background: white; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
th {{ background: #2c3e50; color: white; padding: 12px 8px; text-align: left; }}
td {{ padding: 8px; border-bottom: 1px solid #ecf0f1; }}
tr.match {{ background: #eafaf1; }}
tr.mismatch {{ background: #fdedec; }}
tr.missing-legacy {{ background: #fef9e7; }}
tr.missing-modern {{ background: #fdf2e9; }}
td.diff {{ background: #e74c3c; color: white; font-weight: bold; }}
.legend {{ margin: 15px 0; }}
.legend span {{ display: inline-block; padding: 4px 12px; margin-right: 10px; border-radius: 4px; font-size: 13px; }}
.legend .match {{ background: #eafaf1; }}
.legend .mismatch {{ background: #fdedec; }}
.legend .missing-legacy {{ background: #fef9e7; }}
.legend .missing-modern {{ background: #fdf2e9; }}
</style>
</head>
<body>
<h1>Pipeline Reconciliation Dashboard</h1>

<div class="summary">
<div class="status">{status}</div>
<div>
<div class="stat"><div class="stat-value">{total_legacy}</div><div class="stat-label">Legacy Rows</div></div>
<div class="stat"><div class="stat-value">{total_modern}</div><div class="stat-label">Modern Rows</div></div>
<div class="stat"><div class="stat-value">{match_count}</div><div class="stat-label">Matches</div></div>
<div class="stat"><div class="stat-value">{mismatch_count}</div><div class="stat-label">Mismatches</div></div>
<div class="stat"><div class="stat-value">{missing_legacy_count}</div><div class="stat-label">Missing from Legacy</div></div>
<div class="stat"><div class="stat-value">{missing_modern_count}</div><div class="stat-label">Missing from Modern</div></div>
</div>
</div>

<h2>Row-Level Comparison</h2>
<div class="legend">
<span class="match">Match</span>
<span class="mismatch">Value Mismatch</span>
<span class="missing-legacy">Missing from Legacy</span>
<span class="missing-modern">Missing from Modern</span>
</div>

<table>
<thead>
<tr><th>Status</th>"""

    for col in columns:
        html += f"<th>{col}</th>"
    html += "</tr>\n</thead>\n<tbody>\n"

    # Matching rows
    for cid in diff_result['matches']:
        row = modern_rows[cid]
        html += '<tr class="match"><td>Match</td>'
        for col in columns:
            html += f"<td>{row.get(col, '')}</td>"
        html += "</tr>\n"

    # Mismatched rows
    for item in diff_result['mismatches']:
        cid = item['customer_id']
        html += '<tr class="mismatch"><td>Mismatch</td>'
        for col in columns:
            if col in item['diffs']:
                d = item['diffs'][col]
                html += f'<td class="diff">{d["legacy"]} / {d["modern"]}</td>'
            else:
                html += f"<td>{item['modern'].get(col, '')}</td>"
        html += "</tr>\n"

    # Missing from legacy
    for cid in diff_result['missing_from_legacy']:
        row = modern_rows[cid]
        html += '<tr class="missing-legacy"><td>Missing from Legacy</td>'
        for col in columns:
            html += f"<td>{row.get(col, '')}</td>"
        html += "</tr>\n"

    # Missing from modern
    for cid in diff_result['missing_from_modern']:
        row = legacy_rows[cid]
        html += '<tr class="missing-modern"><td>Missing from Modern</td>'
        for col in columns:
            html += f"<td>{row.get(col, '')}</td>"
        html += "</tr>\n"

    html += """</tbody>
</table>
</body>
</html>"""

    return html


def main():
    project_root = os.path.dirname(os.path.abspath(__file__))
    legacy_path = os.path.join(project_root, 'data', 'output', 'legacy', 'order_summary.csv')
    modern_path = os.path.join(project_root, 'data', 'output', 'modern', 'order_summary.csv')

    # Check files exist
    for path in (legacy_path, modern_path):
        if not os.path.exists(path):
            print(f"Output file not found: {path}", file=sys.stderr)
            sys.exit(1)

    # Read both outputs
    with open(legacy_path) as f:
        legacy_rows_list = list(csv.DictReader(f))
    with open(modern_path) as f:
        modern_rows_list = list(csv.DictReader(f))

    legacy_rows = {r['customer_id']: r for r in legacy_rows_list}
    modern_rows = {r['customer_id']: r for r in modern_rows_list}

    # Compute diff
    diff_result = compute_diff(legacy_rows, modern_rows)

    # Console report (backward compatible)
    print("=== Pipeline Output Comparison ===")
    print(f"Legacy rows:  {len(legacy_rows_list)}")
    print(f"Modern rows:  {len(modern_rows_list)}")
    print(f"Row difference: {len(modern_rows_list) - len(legacy_rows_list)}")
    print()

    if diff_result['missing_from_legacy']:
        print(f"Customer IDs in modern but missing from legacy: {', '.join(diff_result['missing_from_legacy'])}")
        print()
        print("These customers may have been dropped by the legacy pipeline.")
    else:
        print("No missing customers detected.")

    if diff_result['missing_from_modern']:
        print(f"Customer IDs in legacy but missing from modern: {', '.join(diff_result['missing_from_modern'])}")

    print()
    print(f"Matches: {len(diff_result['matches'])}")
    print(f"Mismatches: {len(diff_result['mismatches'])}")
    print(f"Missing from legacy: {len(diff_result['missing_from_legacy'])}")
    print(f"Missing from modern: {len(diff_result['missing_from_modern'])}")

    # Determine columns from available data
    columns = ['customer_id', 'customer_name', 'total_orders', 'total_revenue', 'avg_order_value', 'top_category']

    # Generate HTML report
    html = generate_html_report(diff_result, legacy_rows, modern_rows, columns)
    output_dir = os.path.join(project_root, 'data', 'output')
    os.makedirs(output_dir, exist_ok=True)
    html_path = os.path.join(output_dir, 'reconciliation.html')
    with open(html_path, 'w') as f:
        f.write(html)
    print(f"\nHTML report: {html_path}")


if __name__ == '__main__':
    main()
