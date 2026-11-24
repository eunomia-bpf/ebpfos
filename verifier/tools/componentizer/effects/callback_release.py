"""Manual stored-code-address evidence survey; no loading or admission.

Reuse the ELF, BTF line and BPF instruction readers on retained runtime objects.
This is an ELF cross-check, not a substitute for missing source IR or a complete
escape analysis. A materialization with no supported sink remains explicit.
"""
import argparse
from bisect import bisect_right
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
import io
import json
import os
from pathlib import Path
import struct
import tarfile

from tools.aot.elf import ELF, btf_extensions
from verifier.tools.componentizer.effects.bytecode import decode


def survey(data):
    image = ELF(data, machine=247)
    functions = list(image.functions())
    names = {i: image.symbol_name(s) for i, s in enumerate(image.symbols)}
    ext = next((s.data for s in image.sections if s.name == '.BTF.ext'), None)
    btf = next((s.data for s in image.sections if s.name == '.BTF'), b'')
    lines = {}
    for kind, label, records in btf_extensions(ext, btf) or []:
        if kind == 'line':
            lines[bytes.fromhex(label).decode()] = records
    relocs = {}
    for i, section in enumerate(image.sections):
        if section.header[1] in (4, 9):
            for row in image.relocation_entries(i):
                relocs[section.header[7], row[0]] = row

    def target(row, section):
        offset, info = row[:2]
        symbol = image.symbols[info >> 32]
        if symbol[1] & 15 == 2:
            return names[info >> 32]
        # Section-relative function addresses also occur in data relocations.
        if symbol[1] & 15 == 3:
            addend = row[2] if len(row) > 2 else (
                struct.unpack_from('<q', section.data, offset)[0]
                if not section.header[2] & 4 else
                struct.unpack_from('<i', section.data, offset + 4)[0])
            matches = [name for _, name, owner, at, _ in functions
                       if owner == image.symbol_sections[info >> 32] and at == addend]
            if len(matches) == 1:
                return matches[0]
        return None

    def location(section, at):
        rows = lines.get(section.name, [])
        index = bisect_right([r[0] for r in rows], at) - 1
        if index < 0:
            return dict(file='', line=0, source='')
        _, file, source, coordinate = rows[index]
        return dict(file=bytes.fromhex(file).decode(), line=coordinate >> 10,
                    source=bytes.fromhex(source).decode().strip())

    records = []
    for _, owner, section_id, start, size in functions:
        section = image.sections[section_id]
        instructions = decode(section.data[start:start + size])
        for pc, insn in instructions.items():
            relocation = relocs.get((section_id, start + pc * 8))
            callback = target(relocation, section) if relocation else None
            if insn.code != 0x18 or not callback:
                continue
            registers = {insn.dst}
            sinks = []
            for at, later in instructions.items():
                if at <= pc:
                    continue
                cls, op = later.code & 7, later.code & 0xf0
                if cls == 3 and later.code & 0xe0 == 0x60 and later.src in registers:
                    sinks.append(dict(sink='stack_store' if later.dst == 10 else 'memory_store',
                        instruction=at, destination=f'r{later.dst}{later.off:+d}',
                        field_offset=later.off, **location(section, start + at * 8)))
                if cls in (5, 6):
                    if op == 0x80:
                        arguments = sorted(registers & set(range(1, 6)))
                        if arguments:
                            call = relocs.get((section_id, start + at * 8))
                            callee = names.get(call[1] >> 32, '') if call else ''
                            sinks.append(dict(sink='call_argument', instruction=at,
                                destination=callee or 'unresolved_call', field_offset='',
                                arguments=arguments, **location(section, start + at * 8)))
                        registers -= {0, 1, 2, 3, 4, 5}
                        if not registers:
                            break
                        continue
                    # Keep control-flow ambiguity explicit; no path is guessed.
                    break
                if cls in (4, 7) and op == 0xb0 and later.code & 8:
                    if later.src in registers:
                        registers.add(later.dst)
                    else:
                        registers.discard(later.dst)
                elif cls in (0, 1, 4, 7):
                    registers.discard(later.dst)
                if not registers:
                    break
            if not sinks:
                sinks = [dict(sink='unresolved_materialization', instruction=pc,
                              destination='', field_offset='', **location(section, start + pc * 8))]
            for sink in sinks:
                records.append(dict(callback=callback, storing_function=owner,
                    section=section.name, materialization=pc, **sink))

    for (section_id, at), relocation in relocs.items():
        section = image.sections[section_id]
        if not section.header[2] & 2 or section.header[2] & 4:
            continue
        callback = target(relocation, section)
        if not callback:
            continue
        owners = [(names[i], s[4]) for i, s in enumerate(image.symbols)
                  if s[1] & 15 == 1 and image.symbol_sections[i] == section_id
                  and s[4] <= at < s[4] + s[5]]
        owner, base = owners[0] if len(owners) == 1 else (section.name, 0)
        records.append(dict(callback=callback, storing_function='(static initializer)',
            section=section.name, materialization='', sink='static_initializer',
            instruction=at, destination=owner, field_offset=at - base,
            file='', line=0, source=''))
    return records


def survey_object(item):
    name, packed = item
    try:
        return name, survey(gzip.decompress(packed) if packed[:2]==b'\x1f\x8b' else packed), ''
    except (ValueError, KeyError, IndexError, struct.error) as error:
        return name, [], str(error)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--parts', type=Path, nargs='+')
    inputs.add_argument('--package', type=Path, help='existing runtime package directory; no producer')
    inputs.add_argument('--retirement-run',type=Path,help='completed held-version guest run; read receipts/trace only')
    parser.add_argument('--stored-sites',type=Path,help='reviewed CSV for a completed retirement run')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=min(8, os.cpu_count() or 1))
    parser.add_argument('--annotations', type=Path, action='append',
                        help='Reviewed callback fields and Linux handoff contracts; data only')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args(argv)
    if args.dry_run:
        print(json.dumps(dict(parts=list(map(str, args.parts or [])), package=str(args.package),
            retirement_run=str(args.retirement_run),stored_sites=str(args.stored_sites),out=str(args.out),
            report_only=True, compilation=False, guest=False, workers=args.workers)))
        return 0
    if args.retirement_run:
        from verifier.tools.componentizer.effects.receipts import retirement_run
        retirement_run(args.retirement_run,args.out,args.stored_sites)
        return 0
    objects = []
    archive_members, ir_members, operations = 0, [], []
    def operation_rows(data):
        for line, row in enumerate(data.decode().splitlines(), 1):
            fields = row.split('\t')
            if len(fields) >= 4:
                operations.append(dict(object=fields[0], table=fields[1],
                    field=fields[2], callback=fields[3], line=line))
    if args.package:
        files=json.loads((args.package/'files.json').read_text())
        plan=(args.package/'image.tsv').read_text().splitlines()
        for name in dict.fromkeys(row.split('\t')[0] for row in plan if row):
            objects.append((name,Path(files[name]).read_bytes()))
        path=args.package/'operations.tsv'
        if path.exists():operation_rows(path.read_bytes())
    else:
        data = b''.join(part.read_bytes() for part in args.parts)
        with tarfile.open(fileobj=io.BytesIO(data), mode='r|gz') as archive:
            for item in archive:
                archive_members += 1
                if item.name.endswith(('.bc', '.bc.zst', '.ll')):
                    ir_members.append(item.name)
                if Path(item.name).name.startswith('object-') and item.name.endswith('.o.gz'):
                    objects.append((item.name, archive.extractfile(item).read()))
                if item.name == './operations.tsv':
                    operation_rows(archive.extractfile(item).read())

    args.out.mkdir(parents=True, exist_ok=True)
    merged, errors = {}, []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for name, rows, error in pool.map(survey_object, objects):
            if error:
                errors.append(dict(object=name, error=error))
            for row in rows:
                key = json.dumps(row, sort_keys=True)
                merged.setdefault(key, dict(**row, objects=[]))['objects'].append(name)
    rows = sorted(merged.values(), key=lambda r: (r['storing_function'], r['callback'],
                                                r['section'], r['instruction']))
    fields = ['callback', 'storing_function', 'sink', 'section', 'materialization',
              'instruction', 'destination', 'field_offset', 'arguments', 'file',
              'line', 'source', 'objects']
    with (args.out / 'address-sites.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fields, lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, 'objects': ';'.join(row['objects']),
                             'arguments': ';'.join(map(str, row.get('arguments', [])))})
    annotations = {'callbacks': {}, 'handoffs': {}}
    for path in args.annotations or []:
        reviewed=json.loads(path.read_text())
        for kind in annotations:annotations[kind].update(reviewed.get(kind,{}))
    stored = []
    for row in rows:
        if row['sink'] == 'memory_store':
            extra = annotations.get('callbacks', {}).get(row['callback'], {})
        elif row['sink'] == 'call_argument' and row['destination'] in annotations.get('handoffs', {}):
            extra = annotations['handoffs'][row['destination']]
        else:
            continue
        stored.append(dict(callback=row['callback'], storing_function=row['storing_function'],
            object_field=extra.get('object_field', 'unresolved'),
            callback_class=extra.get('class', 'unresolved'),
            evidence_kind='ELF direct store' if row['sink'] == 'memory_store' else 'ELF argument plus reviewed Linux handoff',
            file=row['file'], line=row['line'], source=row['source'],
            instruction=row['instruction'], destination=row['destination'],
            objects=';'.join(row['objects'])))
    for row in operations:
        stored.append(dict(callback=row['callback'], storing_function='(producer table binding)',
            object_field=row['table'] + '.' + row['field'], callback_class='operations_table',
            evidence_kind='retained operations.tsv; not an IR initializer scan', file='operations.tsv',
            line=row['line'], source='', instruction='', destination=row['table'], objects=row['object']))
    with (args.out / 'stored-callback-sites.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, list(stored[0]) if stored else ['callback'], lineterminator='\n')
        writer.writeheader()
        writer.writerows(stored)
    summary = dict(report_only=True, package=str(args.package) if args.package else None, archive_members=archive_members,
        objects=len(objects), ir_members=ir_members, sites=len(rows), errors=errors,
        sinks={kind: sum(row['sink'] == kind for row in rows)
               for kind in sorted({row['sink'] for row in rows})},
        stored_sites=len(stored), stored_callbacks=len({row['callback'] for row in stored}),
        operations_table_bindings=len(operations),
        classes={kind: sum(row['callback_class'] == kind for row in stored)
                 for kind in sorted({row['callback_class'] for row in stored})},
        scope='ELF/BTF cross-check only; no all-IR or complete escape-analysis claim',
        compilation=dict(CC=0, LD=0, AR=0))
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
