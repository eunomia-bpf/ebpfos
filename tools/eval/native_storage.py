"""Summarize native storage diagnostics without changing import plans or bindings."""
import argparse
import collections
import csv
import gzip
import io
import json
from pathlib import Path


CHECKS = ('native_present', 'native_public', 'data_layout', 'constness',
          'alignment', 'section', 'physical_storage', 'source_type')


def stop(row):
    for key in CHECKS:
        if not row.get(key, False):
            return key
    return 'initializer' if not row['accepted'] else 'pass'


def read(path):
    path = Path(path)
    return json.loads(gzip.decompress(path.read_bytes()) if path.suffix == '.gz'
                      else path.read_bytes())


def csv_parts(out, name, fields, rows):
    """Keep every committed part below 1 MB, including unusually long values."""
    chunks, current = [], []
    def encoded(values):
        text = io.StringIO(newline='')
        writer = csv.DictWriter(text, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(values)
        return text.getvalue().encode()
    size = len(encoded([]))
    for row in rows:
        addition = len(encoded([row])) - len(encoded([]))
        if size + addition > 900_000 and current:
            chunks.append(encoded(current))
            current, size = [], len(encoded([]))
        current.append(row)
        size += addition
        if size > 900_000:
            raise ValueError('one CSV record exceeds the extract limit')
    chunks.append(encoded(current))
    paths = []
    for index, data in enumerate(chunks):
        suffix = '' if len(chunks) == 1 else '-' + str(index).zfill(3)
        path = out / (name + suffix + '.csv')
        path.write_bytes(data)
        paths.append(path.name)
    return paths


def summarize(reports, plans, out, raw):
    out.mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    storage, classes, preparation, leaves, details = [], [], [], [], []
    for label, path in reports:
        rows = read(path)
        by_name = {r['variable']: r for r in rows}
        if len(by_name) != len(rows):
            raise ValueError('duplicate public allocation in ' + label)
        counts = collections.Counter(stop(r) for r in rows)
        failures = [(reason, count) for reason, count in counts.most_common() if reason != 'pass']
        for rank, (reason, count) in enumerate(failures, 1):
            classes.append(dict(source=label, rank=rank, first_stop=reason,
                                objects=count, readonly=sum(r['readonly'] and stop(r) == reason for r in rows)))
        for row in rows:
            storage.append(dict(source=label, variable=row['variable'], readonly=int(row['readonly']),
                                first_stop=stop(row), accepted=int(row['accepted']),
                                initializer_refusals=len(row['initializer_refusals']),
                                **{k: int(row.get(k, False)) for k in CHECKS}))
            for leaf in row['initializer_refusals']:
                leaves.append(dict(source=label, variable=row['variable'], path=leaf['path'],
                                   source_kind=leaf['source_kind'], native_kind=leaf['native_kind'],
                                   source_value=leaf['source'], native_value=leaf['native']))
        for cohort, plan_path in plans:
            plan = read(plan_path)
            ready = [p for p in plan['root_plans'] if p['status'] == 'prepared']
            passed, missing, failed, used = 0, 0, 0, set()
            reasons = collections.Counter()
            for root in ready:
                variables = set(root.get('ordinary_definitions', []))
                variables.update(d['variable'] for d in root.get('public_data', []))
                used.update(variables)
                absent = variables - by_name.keys()
                refused = {v: stop(by_name[v]) for v in sorted(variables & by_name.keys())
                           if stop(by_name[v]) != 'pass'}
                if absent:
                    missing += 1
                elif refused:
                    failed += 1
                else:
                    passed += 1
                reasons.update(set(refused.values()))
                details.append(dict(source=label, cohort=cohort, function=root['function'],
                                    requested=sorted(variables), missing=sorted(absent), refusals=refused))
            assert passed + failed + missing == len(ready)
            preparation.append(dict(source=label, cohort=cohort, planned=len(ready),
                                    public_storage_checks_pass=passed, public_storage_checks_refuse=failed,
                                    source_allocations_missing=missing, public_allocations_requested=len(used),
                                    **{k: reasons[k] for k in CHECKS + ('initializer',)}))
    (raw / 'root-storage.json.gz').write_bytes(gzip.compress(json.dumps(details, sort_keys=True).encode()))
    index = {}
    for name, rows, fields in [
            ('storage', storage, ['source', 'variable', 'readonly', 'first_stop', 'accepted',
                                  'initializer_refusals', *CHECKS]),
            ('classes', classes, ['source', 'rank', 'first_stop', 'objects', 'readonly']),
            ('preparation', preparation, ['source', 'cohort', 'planned', 'public_storage_checks_pass',
                                         'public_storage_checks_refuse', 'source_allocations_missing',
                                         'public_allocations_requested', *CHECKS, 'initializer']),
            ('leaves', leaves, ['source', 'variable', 'path', 'source_kind', 'native_kind',
                               'source_value', 'native_value'])]:
        index[name] = csv_parts(out, name, fields, rows)
    (raw / 'extracts.json').write_text(json.dumps(index, indent=2) + '\n')
    return index


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', nargs=2, action='append', required=True, metavar=('NAME', 'JSON'))
    parser.add_argument('--plan', nargs=2, action='append', default=[], metavar=('COHORT', 'JSON'))
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--raw', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(summarize(args.report, args.plan, args.out, args.raw), sort_keys=True))


if __name__ == '__main__':
    main()
