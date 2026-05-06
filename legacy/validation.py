"""Data validation layer for source CSVs.

Provides schema checks, null checks, and referential integrity validation
that runs before the pipeline processes data.
"""


class ValidationError:
    """Represents a single validation failure."""

    def __init__(self, check_type, source, message):
        self.check_type = check_type
        self.source = source
        self.message = message

    def __repr__(self):
        return f"ValidationError({self.check_type}, {self.source}, {self.message!r})"

    def __str__(self):
        return f"[{self.check_type}] {self.source}: {self.message}"


def validate_schema(data, source_name, required_columns):
    """Check that all required columns exist in the data.

    Returns a list of ValidationError for any missing columns.
    """
    errors = []
    if not data:
        errors.append(ValidationError(
            'schema', source_name, 'No data rows found'
        ))
        return errors

    actual_columns = set(data[0].keys())
    for col in required_columns:
        if col not in actual_columns:
            errors.append(ValidationError(
                'schema', source_name,
                f"Missing required column: {col}"
            ))
    return errors


def validate_nulls(data, source_name, non_null_columns):
    """Check that specified columns have no null or empty values.

    Returns a list of ValidationError for rows with null/empty values
    in the specified columns.
    """
    errors = []
    for i, row in enumerate(data):
        for col in non_null_columns:
            value = row.get(col, '')
            if value is None or str(value).strip() == '':
                errors.append(ValidationError(
                    'null_check', source_name,
                    f"Row {i + 1}: null or empty value in column '{col}'"
                ))
    return errors


def validate_referential_integrity(child_data, parent_data, child_name,
                                   parent_name, child_key, parent_key):
    """Check that all child key values exist in the parent table.

    Returns a list of ValidationError for orphaned references.
    """
    errors = []
    parent_keys = {row.get(parent_key) for row in parent_data
                   if row.get(parent_key) is not None}

    orphaned = set()
    for row in child_data:
        ck = row.get(child_key)
        if ck is not None and ck not in parent_keys:
            orphaned.add(ck)

    for key_val in sorted(orphaned):
        errors.append(ValidationError(
            'referential_integrity', child_name,
            f"{child_key}={key_val} not found in {parent_name}.{parent_key}"
        ))

    return errors


def run_validation(sources, config):
    """Run all validation checks defined in the config.

    Args:
        sources: dict mapping source name to list of row dicts
        config: parsed YAML config dict (must contain 'validation' key)

    Returns:
        List of ValidationError. Empty list means all checks passed.
    """
    validation_config = config.get('validation', {})
    if not validation_config:
        return []

    errors = []

    # Schema checks
    schemas = validation_config.get('schemas', {})
    for source_name, schema_def in schemas.items():
        if source_name in sources:
            required = schema_def.get('required_columns', [])
            errors.extend(validate_schema(sources[source_name], source_name, required))

    # Null checks
    null_checks = validation_config.get('null_checks', {})
    for source_name, columns in null_checks.items():
        if source_name in sources:
            errors.extend(validate_nulls(sources[source_name], source_name, columns))

    # Referential integrity checks
    ref_checks = validation_config.get('referential_integrity', [])
    for check in ref_checks:
        child_name = check['child']
        parent_name = check['parent']
        if child_name in sources and parent_name in sources:
            errors.extend(validate_referential_integrity(
                sources[child_name], sources[parent_name],
                child_name, parent_name,
                check['child_key'], check['parent_key'],
            ))

    return errors
