"""Validation functions for source CSV data quality checks."""

import csv
import os


def validate_schema(file_path, required_columns):
    """Check that a CSV file contains all required columns.

    Returns a list of violation dicts. Empty list means pass.
    """
    violations = []
    table_name = os.path.basename(file_path)

    if not os.path.exists(file_path):
        violations.append({
            'type': 'file_not_found',
            'table': table_name,
            'message': f"Source file not found: {file_path}",
        })
        return violations

    try:
        with open(file_path, newline='') as f:
            reader = csv.DictReader(f)
            actual_columns = reader.fieldnames or []
    except Exception as e:
        violations.append({
            'type': 'parse_error',
            'table': table_name,
            'message': f"CSV parse error in {file_path}: {e}",
        })
        return violations

    missing = [c for c in required_columns if c not in actual_columns]
    if missing:
        violations.append({
            'type': 'schema',
            'table': table_name,
            'expected_columns': required_columns,
            'missing_columns': missing,
            'message': f"{table_name}: missing columns {missing}",
        })

    return violations


def validate_nulls(file_path, required_fields):
    """Check that required fields are not empty or whitespace-only.

    Returns a list of violation dicts. Empty list means pass.
    """
    violations = []
    table_name = os.path.basename(file_path)

    if not os.path.exists(file_path):
        return []  # file_not_found is caught by schema validation

    try:
        with open(file_path, newline='') as f:
            reader = csv.DictReader(f)
            for row_num, row in enumerate(reader, start=2):  # row 1 is header
                for field in required_fields:
                    value = row.get(field, '')
                    if value is None or str(value).strip() == '':
                        violations.append({
                            'type': 'null',
                            'table': table_name,
                            'row': row_num,
                            'column': field,
                            'message': f"{table_name} row {row_num}: "
                                       f"required field '{field}' is empty",
                        })
    except Exception:
        pass  # parse errors caught by schema validation

    return violations


def validate_referential_integrity(data_dir, child_table, child_column,
                                   parent_table, parent_column):
    """Check that all values in child_column exist in parent_column.

    Returns a list of violation dicts. Empty list means pass.
    """
    violations = []
    child_file = os.path.join(data_dir, f"{child_table}.csv")
    parent_file = os.path.join(data_dir, f"{parent_table}.csv")

    if not os.path.exists(child_file) or not os.path.exists(parent_file):
        return []  # file_not_found is caught by schema validation

    try:
        # Load parent IDs
        parent_ids = set()
        with open(parent_file, newline='') as f:
            for row in csv.DictReader(f):
                val = row.get(parent_column, '').strip()
                if val:
                    parent_ids.add(val)

        # Check child references
        with open(child_file, newline='') as f:
            for row_num, row in enumerate(csv.DictReader(f), start=2):
                val = row.get(child_column, '').strip()
                if val and val not in parent_ids:
                    violations.append({
                        'type': 'referential_integrity',
                        'table': f"{child_table}.csv",
                        'row': row_num,
                        'column': child_column,
                        'invalid_value': val,
                        'reference_table': f"{parent_table}.csv",
                        'message': f"{child_table}.csv row {row_num}: "
                                   f"{child_column}={val} not found in "
                                   f"{parent_table}.csv",
                    })
    except Exception:
        pass  # parse errors caught by schema validation

    return violations


def validate_sources(data_dir, rules):
    """Run all validation checks against source data.

    Args:
        data_dir: path to the directory containing source CSVs
        rules: parsed rules.yaml dict

    Returns:
        dict with 'violations' list, 'passed' bool, and 'summary' str.
    """
    all_violations = []

    # Schema validation
    for table_name, table_config in rules.get('schemas', {}).items():
        file_path = os.path.join(
            os.path.dirname(data_dir.rstrip('/')),
            '..', table_config['file']
        ) if not os.path.isabs(table_config['file']) else table_config['file']
        # Resolve relative to project root (parent of data_dir's parent)
        project_root = os.path.dirname(os.path.dirname(data_dir.rstrip('/')))
        file_path = os.path.join(project_root, table_config['file'])

        schema_violations = validate_schema(
            file_path, table_config['required_columns']
        )
        all_violations.extend(schema_violations)

        # Only run null checks if schema is valid
        if not schema_violations:
            null_violations = validate_nulls(
                file_path, table_config.get('required_fields', [])
            )
            all_violations.extend(null_violations)

    # Referential integrity checks
    for ref_rule in rules.get('referential_integrity', []):
        ref_violations = validate_referential_integrity(
            data_dir,
            ref_rule['child_table'],
            ref_rule['child_column'],
            ref_rule['parent_table'],
            ref_rule['parent_column'],
        )
        all_violations.extend(ref_violations)

    passed = len(all_violations) == 0
    summary = "PASS" if passed else f"FAIL ({len(all_violations)} violations)"

    return {
        'violations': all_violations,
        'passed': passed,
        'summary': summary,
    }
