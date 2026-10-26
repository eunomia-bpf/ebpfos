"""Prepare source link units independently of a version's trust tier.

The compiler reader joins source declarations to emitted definitions and inline
copies. A unit is directional: changing a helper needs every body containing
that helper, but does not change unrelated helpers in those bodies.
"""
import argparse
import csv
import gzip
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path


def read(path):
    data = Path(path).read_bytes()
    return json.loads(gzip.decompress(data) if str(path).endswith('.gz') else data)


def write(path, value):
    Path(path).write_bytes(gzip.compress(json.dumps(value).encode()))


def units(inventory):
    entries = defaultdict(list)
    for entry in inventory['entries']:
        entries[entry['symbol']].append(entry)
    result = []
    names = set()
    for function in inventory['functions']:
        name = function['function']
        if name in names:
            raise ValueError('duplicate image function: ' + name)
        names.add(name)
        retired = {symbol for symbol in function['native_copies']
                   if inventory.get('requires_system_running') and len(entries[symbol]) == 1
                   and entries[symbol][0].get('retired_after_initmem')}
        copies = sorted({entries[symbol][0].get('equivalent_entry', symbol)
                         if len(entries[symbol]) == 1 else symbol
                         for symbol in function['native_copies'] if symbol not in retired})
        failures = []
        if not function['file'] or not function['line'] or not function['source_name']:
            failures.append(dict(symbol=name, reason='missing_source_declaration'))
        if not copies:
            failures.append(dict(symbol=name, reason='no_surviving_native_copy'))
        if function.get('unresolved_native_ranges') is None:
            failures.append(dict(symbol=name, reason='missing_native_range_accounting'))
        elif function['unresolved_native_ranges']:
            failures.append(dict(symbol=name, reason='unresolved_native_range'))
        if function.get('unresolved_inline_records', 0):
            failures.append(dict(symbol=name, reason='unresolved_inline_record'))
        for symbol in copies:
            candidates = entries[symbol]
            if len(candidates) != 1:
                failures.append(dict(symbol=symbol, reason='ambiguous_native_symbol' if candidates else 'missing_native_symbol'))
            elif candidates[0]['entry_kind'] not in ['ftrace', 'reserved_instruction']:
                failures.append(dict(symbol=symbol, reason=candidates[0]['entry_kind']))
        row = dict(function, symbols=copies, refusals=failures,
                   status='blocked' if failures else 'prepared')
        if retired:
            row.update(requires_system_running=True, retired_init_symbols=sorted(retired))
        result.append(row)
    return result


def transaction(prepared, names, *, reserve_entries=False):
    """Union complete source units before any binding is opened or modified."""
    return transactions(prepared, [names], reserve_entries=reserve_entries)[0]


def transactions(prepared, selections, *, reserve_entries=False):
    """Plan independent selections with one index, retaining whole-unit refusals."""
    by_name = {row['function']: row for row in prepared}
    by_source_name = defaultdict(list)
    for row in prepared:
        by_source_name[row['source_name']].append(row)
    return [_transaction(by_name, by_source_name, names, reserve_entries)
            for names in selections]


def _transaction(by_name, by_source_name, names, reserve_entries):
    requested = sorted(set(names))
    symbols = set()
    refused = []
    requires_system_running = False
    for name in requested:
        row = by_name.get(name)
        if row is None:
            candidates = by_source_name.get(name, [])
            declarations = {(r['file'], r['line'], r['source_name']) for r in candidates}
            if len(declarations) == 1:
                row = candidates[0]
            elif declarations:
                refused.append(dict(function=name, reason='ambiguous_source_function',
                                    candidates=sorted(r['function'] for r in candidates)))
                continue
        if row is None:
            refused.append(dict(function=name, reason='unknown_source_function'))
        else:
            requires_system_running |= row.get('requires_system_running', False)
            failures = [failure for failure in row['refusals']
                        if not (reserve_entries and failure['reason'] == 'missing_entry')]
            # Previously saved units lack per-source unresolved-owner counts.
            # Re-read the image rather than accepting an incomplete old plan.
            if row.get('unresolved_native_ranges') is None and not any(
                    r['reason'] == 'missing_native_range_accounting' for r in failures):
                failures.append(dict(symbol=row['function'], reason='missing_native_range_accounting'))
            if failures:
                refused.extend(dict(function=name, **failure) for failure in failures)
            else:
                symbols.update(row['symbols'])
    # No partially prepared selection escapes to a caller on failure.
    result = dict(functions=requested, symbols=[] if refused else sorted(symbols),
                  refusals=refused, status='blocked' if refused else 'prepared')
    if requires_system_running:
        result['requires_system_running'] = True
    return result


def selection(units_path, functions_path, *, reserve_entries=False):
    """Expand an explicit source change before compiling or loading its unit."""
    names = [line.strip() for line in Path(functions_path).read_text().splitlines()
             if line.strip() and not line.lstrip().startswith('#')]
    if not names:
        raise ValueError('empty source function selection')
    plan = transaction(read(units_path), names, reserve_entries=reserve_entries)
    if plan['refusals']:
        raise ValueError('source link unit refused: ' + json.dumps(plan['refusals']))
    return plan


def check_manifest(plan, lines):
    """A native generation must supply every containing entry exactly once."""
    symbols = []
    for line in lines:
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        fields = line.split()
        if len(fields) != 3:
            raise ValueError('native manifest needs three names per row')
        symbols.append(fields[0])
    if len(symbols) != len(set(symbols)):
        raise ValueError('duplicate source entry in native manifest')
    missing = sorted(set(plan['symbols']) - set(symbols))
    extra = sorted(set(symbols) - set(plan['symbols']))
    if missing or extra:
        raise ValueError('incomplete source link unit: ' + json.dumps(dict(missing=missing, extra=extra)))


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reader', type=Path, required=True)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--functions', type=Path)
    parser.add_argument('--inlining-record', type=Path, action='append', default=[],
                        help='LLVM YAML inlining records from this image link')
    parser.add_argument('--inline-input-map', type=Path,
                        help='JSON record/input pairs from actual compiler commands; input is LLVM IR before the recorded optimization')
    parser.add_argument('--after-initmem', action='store_true',
                        help='Conditional source units after init memory is freed; binding must require SYSTEM_RUNNING')
    args = parser.parse_args(arguments)
    args.out.mkdir(parents=True, exist_ok=True)
    command = [str(p.resolve()) for p in [args.reader, args.source, args.image]]
    records = args.inlining_record
    record_directory = args.image.resolve().parent/'inlining'
    if not records and record_directory.is_dir():
        records = sorted(record_directory.rglob('*.yaml'))
    command.extend(str(p.resolve()) for p in records)
    if args.after_initmem:
        command.append('--after-initmem')
    if args.inline_input_map:
        for row in read(args.inline_input_map):
            command.extend(['--inline-input', str(Path(row['record']).resolve()),
                            str(Path(row['input']).resolve())])
    (args.out/'command.json').write_text(json.dumps(command)+'\n')
    process = subprocess.run(command, capture_output=True)
    (args.out/'reader.log').write_bytes(process.stderr)
    if process.returncode:
        raise RuntimeError('source link-unit reader failed: ' + str(process.returncode))
    inventory = json.loads(process.stdout)
    write(args.out/'inventory.json.gz', inventory)
    prepared = units(inventory)
    write(args.out/'units.json.gz', prepared)
    selected = (args.functions.read_text().splitlines() if args.functions else
                [row['function'] for row in prepared])
    write(args.out/'transaction.json.gz', transaction(prepared, selected))
    counts = Counter(row['status'] for row in prepared)
    failures = Counter(reason['reason'] for row in prepared for reason in row['refusals'])
    with (args.out/'coverage.csv').open('w') as output:
        writer = csv.writer(output, lineterminator='\n')
        writer.writerow(['metric', 'count'])
        writer.writerow(['image_functions', inventory.get('llvm_definitions', len(prepared))])
        writer.writerow(['source_functions', len(prepared)])
        for name, count in sorted(counts.items()):
            writer.writerow(['source_units_' + name, count])
        for origin in ['llvm_definition', 'dwarf_inline', 'dwarf_definition']:
            rows = [row for row in prepared if row.get('origin', 'llvm_definition') == origin]
            writer.writerow([origin + '_units', len(rows)])
            writer.writerow([origin + '_units_prepared', sum(row['status'] == 'prepared' for row in rows)])
        writer.writerow(['inline_only_source_units', sum(not row['native_definitions'] for row in prepared)])
        writer.writerow(['units_with_inline_copies', sum(set(row['symbols']) - set(row['native_definitions']) != set() for row in prepared)])
        writer.writerow(['maximum_unit_symbols', max((len(row['symbols']) for row in prepared), default=0)])
        for name, count in sorted(failures.items()):
            writer.writerow(['blocked_members_' + name, count])
        for name in ['inline_ranges', 'unresolved_native_ranges', 'ir_instructions_without_location']:
            writer.writerow([name, inventory[name]])
        for name in ['optimization_inline_records', 'ambiguous_inline_record_locations', 'unresolved_inline_record_owners']:
            writer.writerow([name, inventory.get(name, 0)])
    print(json.dumps(dict(functions=len(prepared), source_units=dict(counts),
                          scope='preparation only; no execution or relinkability claim')))


if __name__ == '__main__':
    main()
