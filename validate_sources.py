#!/usr/bin/env python3
"""Entry point for source CSV validation.

Loads validation rules and checks all source CSVs for schema correctness,
required field completeness, and referential integrity.
"""

import os
import sys
import yaml

from validation.validators import validate_sources


def main():
    project_root = os.path.dirname(os.path.abspath(__file__))
    rules_path = os.path.join(project_root, 'validation', 'rules.yaml')
    data_dir = os.path.join(project_root, 'data', 'source')

    # Load rules
    try:
        with open(rules_path) as f:
            rules = yaml.safe_load(f)
    except FileNotFoundError:
        print(f"Rules file not found: {rules_path}", file=sys.stderr)
        sys.exit(1)
    except yaml.YAMLError as e:
        print(f"Rules parse error: {e}", file=sys.stderr)
        sys.exit(1)

    # Run validation
    report = validate_sources(data_dir, rules)

    # Print report
    if report['violations']:
        # Group by type
        by_type = {}
        for v in report['violations']:
            vtype = v['type']
            by_type.setdefault(vtype, []).append(v)

        for vtype, violations in by_type.items():
            print(f"=== {vtype.upper()} VIOLATIONS ===")
            for v in violations:
                print(f"  {v['message']}")
            print()

    print(f"Result: {report['summary']}")

    sys.exit(0 if report['passed'] else 1)


if __name__ == '__main__':
    main()
