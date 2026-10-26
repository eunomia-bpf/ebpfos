#!/usr/bin/env python3
"""Check the compiler-table interface and per-function F records."""
import argparse
import csv
import json
from pathlib import Path
import subprocess


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args(); out = args.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    (out / 'types.tsv').write_text('function\tinstruction\tbtf_id\ttype\tsource\n'
        'dynamic\t1\t11\tstate\tsource_layout\n'
        'other\t2\t12\tother\tsource_layout\n'
        'unresolved\t3\t0\t\tunresolved\n'
        'callee\t4\t0\t\tcallee_or_opaque_effect\n'
        'quoted"alias\t1\t11\tstate\tsource_layout\n')
    header = 'function\tbtf_id\toffset\tsize\n'
    (out / 'original.tsv').write_text(header + 'old\t3\t0\t4\n')
    (out / 'requests.tsv').write_text(header + 'dynamic\t11\t4\t4\n'
        'dynamic\t12\t0\t4\nunresolved\t11\t0\t4\ncallee\t11\t0\t4\n'
        'quoted"alias\t11\t4\t4\nold\t3\t0\t4\n')
    argv = [str(args.tool.resolve()), *[str(out / name) for name in
        ['types.tsv', 'original.tsv', 'requests.tsv', 'fields.tsv', 'tiers.csv']]]
    result = subprocess.run(argv, capture_output=True, text=True)
    (out / 'command.json').write_text(json.dumps(dict(argv=argv, exit=result.returncode,
                                                    stdout=result.stdout, stderr=result.stderr)))
    result.check_returncode(); counts = json.loads(result.stdout)
    rows = list(csv.DictReader((out / 'fields.tsv').open(), delimiter='\t'))
    tiers = list(csv.DictReader((out / 'tiers.csv').open()))
    conditions = {
        'independent_source_type_supplies_authority': any(r['function'] == 'dynamic' for r in rows),
        'unknown_and_opaque_destinations_grant_nothing': all(r['function'] not in ['unresolved', 'callee'] for r in rows),
        'another_functions_type_grants_nothing': all(r['btf_id'] != '12' for r in rows),
        'existing_exact_permission_survives_missing_inventory': any(r['function'] == 'old' for r in rows),
        'F_records_only_new_authority': {r['function'] for r in tiers} == {'dynamic', 'quoted"alias'},
        'counts_match_output': counts['added_rows'] == 2 and counts['F_functions'] == 2,
    }
    assert all(conditions.values()), conditions
    (out / 'malformed.tsv').write_text(header + 'dynamic\t11\t4294967295\t4\n')
    malformed = [*argv[:3], str(out / 'malformed.tsv'), *argv[4:]]
    refused = subprocess.run(malformed, capture_output=True, text=True)
    (out / 'malformed-command.json').write_text(json.dumps(dict(argv=malformed,
        exit=refused.returncode, stdout=refused.stdout, stderr=refused.stderr)))
    conditions['malformed_span_refused'] = refused.returncode != 0
    assert all(conditions.values())
    with (out / 'results.csv').open('w') as f:
        writer = csv.writer(f, lineterminator='\n'); writer.writerow(['case', 'passed'])
        writer.writerows((name, int(value)) for name, value in conditions.items())
    print(json.dumps(dict(controls=len(conditions), passed=True, verifier_runs=0)))


if __name__ == '__main__':
    main()
