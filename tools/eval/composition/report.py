"""Stream a retained catalog into historical reason/subsystem diagnostics."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import resource
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

# jq's upstream streaming parser skips the enormous repeated ownership arrays.
# Keep only the image facts needed to classify holders and their entry barriers.
FILTER = '''select(length == 2) | select(
 (.[0][0] == "components" and (
   (.[0]|length) == 3 and (.[0][2] | IN("id","kind","root_function","replaceable","boot_only","inline_ranges_complete")) or
   (.[0]|length) == 4 and (.[0][2] | IN("entry_points","unbound_entries","native_only_holders")))) or
 (.[0][0] == "functions" and (.[0]|length) == 3 and (.[0][2] | IN("function","file"))) or
 (.[0][0] == "entries" and (.[0]|length) == 3 and (.[0][2] | IN("symbol","entry_kind","syscall_slot"))))'''

REASONS = ('boot_only', 'incomplete_inline_coverage', 'unbound_entries', 'native_only_holders', 'no_entry_points')
SUBSYSTEMS = ('file_systems', 'network', 'drivers', 'scheduler', 'system_calls', 'mixed', 'other', 'unknown')


def reasons(row):
    return [name for name, present in (
        ('boot_only', row.get('boot_only', False)),
        ('incomplete_inline_coverage', not row.get('inline_ranges_complete', False)),
        ('unbound_entries', bool(row.get('unbound_entries'))),
        ('native_only_holders', bool(row.get('native_only_holders'))),
        ('no_entry_points', not row.get('entry_points'))) if present]


def report(catalog, out, *, facts=None, image='pre-job-224 isolation image'):
    out.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    data = {name: defaultdict(dict) for name in ('components', 'functions', 'entries')}
    if facts is not None:
        with (facts/'components.csv').open() as stream:
            for index, row in enumerate(csv.DictReader(stream)):
                for field in ('replaceable', 'boot_only', 'inline_ranges_complete'):
                    row[field] = row[field] == 'True'
                for field in ('entry_points', 'unbound_entries', 'native_only_holders'):
                    row[field] = int(row[field])
                row['holder_functions'] = set(json.loads(row['holder_functions']))
                if not row['root_function']:
                    row.pop('root_function')
                data['components'][index] = row
        with (facts/'function-sources.csv').open() as stream:
            for index, row in enumerate(csv.DictReader(stream)):
                data['functions'][index] = row
                if row['syscall'] == '1':
                    data['entries'][index] = dict(symbol=row['function'], entry_kind='syscall', syscall_slot=0)
    else:
        with subprocess.Popen(['gzip', '-dc', str(catalog)], stdout=subprocess.PIPE) as decompressor:
            with subprocess.Popen(['jq', '--stream', '-c', FILTER], stdin=decompressor.stdout,
                                  stdout=subprocess.PIPE, text=True) as parser:
                decompressor.stdout.close()
                for line in parser.stdout:
                    path, value = json.loads(line)
                    row = data[path[0]][path[1]]
                    if len(path) == 3:
                        row[path[2]] = value
                    else:
                        row.setdefault(path[2], set()).add(value)
                if parser.wait():
                    raise RuntimeError('jq streaming catalog read failed')
            if decompressor.wait():
                raise RuntimeError('catalog decompression failed')
    functions = {r['function']: r.get('file', '') for r in data['functions'].values()}
    native_kinds = {r['symbol']: r['entry_kind'] for r in data['entries'].values()}
    syscall_roots = {r['symbol'] for r in data['entries'].values() if 'syscall_slot' in r}
    for row in data['components'].values():
        if row.get('id') == 'operations:sys_call_table':
            syscall_roots.update(row.get('holder_functions', row.get('entry_points', ())))

    def classify(row):
        roots = {row['root_function']} if 'root_function' in row else row.get('holder_functions', row.get('entry_points', set()))
        if row.get('id') == 'operations:sys_call_table' or roots & syscall_roots:
            return 'system_calls'
        groups = set()
        for root in roots:
            file = '/'+functions.get(root, '').replace(chr(92), '/')
            if file == '/':
                groups.add('unknown')
            else:
                groups.add(next((name for path, name in (
                    ('/fs/', 'file_systems'), ('/net/', 'network'), ('/drivers/', 'drivers'),
                    ('/kernel/sched/', 'scheduler')) if path in file), 'other'))
        return next(iter(groups)) if len(groups) == 1 else 'mixed' if groups else 'unknown'

    totals = {name: Counter() for name in SUBSYSTEMS}
    combinations = Counter()
    binding_kinds = Counter()
    details = []
    for row in data['components'].values():
        subsystem = classify(row)
        totals[subsystem]['components'] += 1
        eligible = row.get('replaceable', False)
        totals[subsystem]['eligible' if eligible else 'ineligible'] += 1
        blocked = reasons(row) if not eligible else []
        for reason in blocked:
            totals[subsystem][reason] += 1
        if not eligible:
            combinations[subsystem, '+'.join(blocked) or 'unexplained'] += 1
            if facts is None:
                for kind in {native_kinds.get(name, 'no_native_entry_record') for name in row.get('unbound_entries', ())}:
                    binding_kinds[subsystem, kind] += 1
        details.append(dict(id=row['id'], subsystem=subsystem, eligible=eligible, reasons='+'.join(blocked)))

    def write(name, fields, rows):
        with (out/name).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fields, lineterminator=chr(10))
            writer.writeheader()
            writer.writerows(rows)
    write('subsystems.csv', ['subsystem', 'components', 'eligible', 'ineligible', *REASONS],
          [dict(subsystem=name, **{key: totals[name][key] for key in ('components', 'eligible', 'ineligible', *REASONS)}) for name in SUBSYSTEMS])
    write('reason-combinations.csv', ['subsystem', 'reasons', 'components'],
          [dict(subsystem=s, reasons=r, components=n) for (s, r), n in sorted(combinations.items())])
    write('unbound-entry-kinds.csv', ['subsystem', 'entry_kind', 'components'],
          [dict(subsystem=s, entry_kind=k, components=n) for (s, k), n in sorted(binding_kinds.items())])
    write('component-reasons.csv', ['id', 'subsystem', 'eligible', 'reasons'], details)
    profile = dict(wall_seconds=time.monotonic()-started,
        self_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        child_peak_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
        compressed_input_bytes=catalog.stat().st_size if catalog else None, image=image,
        reader_revision='be21fcdf44ab2b87932b638da661b72f8ac157fb' if facts is None else None,
        kernel='882409f4309717d8ea96c0d3d4b3daa3a0eadd1c' if facts is None else None,
        scope='Source-holder diagnostics for the stated image. Reasons overlap; combinations and subsystem rows partition components. Subsystem uses holder root or table methods; actual syscall-table membership takes precedence. Other, mixed and unknown remain explicit.')
    (out/'profile.json').write_text(json.dumps(profile, indent=2)+chr(10))
    print(json.dumps(dict(profile=profile, totals={s: dict(v) for s, v in totals.items()})), flush=True)


def compare_catalogs(reference, candidate, out):
    """Finite comparison requested before replacing the running discovery."""
    from runtime.link.components import Components
    from tools.common import thread_map
    left = {row['id']: row for row in Components.open(reference).list()}
    right = {row['id']: row for row in Components.open(candidate).list()}
    def one(name):
        old, new = left.get(name), right.get(name)
        keys = sorted(set(old or {}) | set(new or {}))
        changed = [key for key in keys if (old or {}).get(key) != (new or {}).get(key)]
        return dict(component=name, reference=int(old is not None), candidate=int(new is not None),
                    identical=int(old == new), changed_fields=';'.join(changed))
    with thread_map(one, sorted(set(left) | set(right))) as results:
        rows = list(results)
    out.mkdir(parents=True, exist_ok=True)
    with (out/'comparison.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=['component','reference','candidate','identical','changed_fields'])
        writer.writeheader();writer.writerows(rows)
    summary = dict(reference=str(reference), candidate=str(candidate), reference_components=len(left),
        candidate_components=len(right), identical=sum(row['identical'] for row in rows),
        different=sum(not row['identical'] for row in rows),
        scope='Every component JSON field compared, including complete members, private copies, entries and operation bindings; no digest or new admission policy.')
    (out/'comparison.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--catalog', type=Path)
    source.add_argument('--facts', type=Path)
    parser.add_argument('--image', default='pre-job-224 isolation image')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--compare-catalog', type=Path, help='compare every component field to --catalog')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if args.dry_run:
        print(json.dumps(dict(catalog=str(args.catalog), candidate=str(args.compare_catalog),
            out=str(args.out), guest=False, build=False)))
        return
    if args.compare_catalog:
        compare_catalogs(args.catalog, args.compare_catalog, args.out)
        return
    report(args.catalog, args.out, facts=args.facts, image=args.image)


if __name__ == '__main__':
    main()
