#!/usr/bin/env python3
"""Recheck U's saved six-function handoff; no compilation, loading or timing."""
import argparse
import csv
import gzip
import io
import json
import re
import struct
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SOURCE = ROOT / 'results/u-overhead-locks-refresh-20261019/source'


def packed(path, value):
    path.write_bytes(gzip.compress(value))


def elf_undefined(data):
    """Read undefined global symbols independently of llvm-nm."""
    if data[:6] != b'\x7fELF\x02\x01':
        raise ValueError('expected the saved little-endian ELF64 object')
    offset = struct.unpack_from('<Q', data, 40)[0]
    size, count = struct.unpack_from('<HH', data, 58)
    sections = [struct.unpack_from('<IIQQQQIIQQ', data, offset + i * size)
                for i in range(count)]
    names = set()
    for section in sections:
        if section[1] != 2:
            continue
        strings = sections[section[6]]
        strings = data[strings[4]:strings[4] + strings[5]]
        for cursor in range(section[4], section[4] + section[5], section[9]):
            name, info, _, index, _, _ = struct.unpack_from('<IBBHQQ', data, cursor)
            if index == 0 and info >> 4 in (1, 2) and name:
                names.add(strings[name:strings.index(b'\0', name)].decode())
    return names


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--report-dir', type=Path, default=HERE)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir()
    source = args.source.resolve()
    snapshots = out / 'inputs'
    snapshots.mkdir()

    def read(name):
        data = (source / name).read_bytes()
        (snapshots / Path(name).name).write_bytes(data)
        return json.loads(gzip.decompress(data))

    compiled = {x['function']: x for x in read('compiled.json.gz')}
    verified = {x['function']: x for x in read('verified.json.gz')}
    prepared = {x['function']: x for x in read('entry/functions.json.gz')}
    order = (source.parent / 'functions.txt').read_text().splitlines()
    rows = []
    symbols = {}
    for name in order:
        comp, record = compiled[name], verified[name]
        verdict = record['verdict']
        externs = set()
        index = record.get('load_index')
        if index is not None:
            # load_index is the loader's ordinal, not the source function id.
            data = gzip.decompress((source / f'verify/load-objects/{index}.o.gz').read_bytes())
            packed(snapshots / f'{name}.o.gz', data)
            with tempfile.TemporaryDirectory(prefix='wk-u-handoff-', dir='/var/tmp') as work:
                obj = Path(work) / 'load.o'
                obj.write_bytes(data)
                result = subprocess.run(['llvm-nm-18', '--undefined-only', str(obj)],
                                        check=True, capture_output=True, text=True)
            packed(out / f'{name}.nm.log.gz', result.stdout.encode())
            externs = {line.split()[-1] for line in result.stdout.splitlines() if line.split()}
            if externs != elf_undefined(data):
                raise ValueError(f'{name}: ELF and llvm-nm undefined symbols differ')
            symbols[name] = sorted(externs)
        processed = re.search(r'processed (\d+) insns', verdict.get('verifier_log', ''))
        admitted = bool(verdict.get('admitted'))
        reason = verdict.get('verifier_message') or comp.get('diagnostic', '')
        indirect = re.search(r'unresolved indirect call[^\n]*', reason)
        if indirect:
            reason = indirect[0]
        if name == 'drivers_autoprobe_store':
            if not {'bus_to_subsys', 'kobject_put'} <= externs:
                raise ValueError('saved admitted object no longer has the native imports being diagnosed')
            log = verdict['verifier_log']
            if not all(re.search(r'call ' + callee + r'#\d+', log)
                       for callee in ('bus_to_subsys', 'kobject_put')):
                raise ValueError('native imports were not called in the saved verifier log')
            reason = 'saved admission binds bus_to_subsys and kobject_put to native functions; compiled closure and owned bus-state fixture not established'
        rows.append(dict(function=name, compiled=int(comp.get('ready', False)),
                         compiler_stage=comp.get('stage', ''),
                         verifier_attempted=int(verdict.get('stock_verifier_attempted', False)),
                         admitted=int(admitted),
                         entry_prepared=int(prepared.get(name, {}).get('status') == 'emitted'),
                         stop=reason, new_body_price=0,
                         load_index=index if index is not None else '',
                         saved_load_instructions=verdict.get('load_instructions', ''),
                         saved_processed_instructions=processed[1] if processed else '',
                         unresolved_ELF_symbols=';'.join(sorted(externs)),
                         hook_free_execution_established=0, new_KVM_boots=0))
    report = args.report_dir.resolve()
    report.mkdir(parents=True, exist_ok=True)
    for name in ('analysis.md', 'results.csv'):
        if (report / name).exists():
            packed(out / ('before-' + name + '.gz'), (report / name).read_bytes())
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    csv_data = stream.getvalue().encode()
    raw = str(out.relative_to(ROOT)) if out.is_relative_to(ROOT) else str(out)
    analysis = (
        'Rechecking U\'s October 19 six-function handoff adds no compilation, KVM run or body price: '
        'four saved compilations and one saved admission remain. The admitted '
        '`drivers_autoprobe_store` object calls native `bus_to_subsys` and `kobject_put` '
        '(42 loaded/48 processed instructions); its prepared native entry does not establish '
        'a hook-free compiled closure. The previous proposed sysfs substitution measurement '
        'uses a route removed by the design and is superseded: a future price needs compiled '
        'callees and bus state built through component exports, with a separate native oracle. '
        'The two TTY locks and cache-info function retain loader failures; '
        '`sync_lazytime` retains an unresolved indirect call and `refcount_warn_saturate` '
        'an absent configured source. CSV reproduces these six outcomes and the saved ELF '
        'imports, independently decoded and checked against llvm-nm; no new admission, '
        'execution, timing or whole-image gain is claimed. '
        f'[CSV](results.csv); replay `python3 {HERE.relative_to(ROOT)}/recheck.py --out results/<new-run>`. '
        f'Raw `{raw}/`; original execution `results/u-overhead-locks-refresh-20261019/`. '
        'Earlier extraction `results/wk-rq2-handoff-check-20261022-01/` retains pre-format-fix bytes.\n')
    (report / 'results.csv').write_bytes(csv_data)
    (report / 'analysis.md').write_text(analysis)
    packed(out / 'report.csv.gz', csv_data)
    packed(out / 'analysis.md.gz', analysis.encode())
    packed(out / 'recheck.py.gz', Path(__file__).read_bytes())
    packed(out / 'controls.json.gz', json.dumps(dict(
        historical_functions=len(rows), historical_compiled=sum(x['compiled'] for x in rows),
        historical_admitted=sum(x['admitted'] for x in rows),
        ELF_nm_symbol_sets_equal=symbols, new_KVM_boots=0, new_prices=0,
        source=str(source), complete=True), indent=2).encode())
    print(json.dumps(dict(functions=len(rows), new_KVM_boots=0, new_prices=0,
                          CSV_bytes=len(csv_data), raw=raw)))


if __name__ == '__main__':
    main()
