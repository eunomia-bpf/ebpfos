"""Replace native function sections before the normal vmlinux link."""
import argparse
import csv
import io
import json
from pathlib import Path
import subprocess
import tempfile

from tools.aot.elf import ELF, object_input
from tools.aot.replace import replace_functions, separate_function_sections


def identity(source, output, record, *, census=None):
    return link(source, output, record, census=census)


def tier_table(rows, *, fieldnames=None):
    table = io.StringIO()
    writer = csv.DictWriter(table, fieldnames if fieldnames is not None else
                            (list(rows[0]) if rows else []), lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
    return table.getvalue()


def write_tiers(path, rows, *, fieldnames=None):
    path = Path(path)
    header = tier_table(rows[:1], fieldnames=fieldnames).splitlines(keepends=True)[0]
    chunks, current, size = [], [header], len(header.encode())
    for row in rows:
        line = tier_table([row], fieldnames=fieldnames)[len(header):]
        length = len(line.encode())
        if size+length > 1_000_000:
            chunks.append(''.join(current))
            current, size = [header], len(header.encode())
        current.append(line)
        size += length
    chunks.append(''.join(current))
    for index, data in enumerate(chunks):
        destination = path if not index else path.with_name(f'{path.stem}-{index:03d}{path.suffix}')
        destination.write_text(data)
    # Chunks past this table's last one keep only the header: no rows, and
    # nothing is deleted.
    for old in path.parent.glob(path.stem+'-[0-9][0-9][0-9]'+path.suffix):
        if int(old.stem.rsplit('-', 1)[1]) >= len(chunks):
            old.write_text(header)


def read_tiers(path):
    path = Path(path)
    files = [path, *sorted(path.parent.glob(path.stem+'-[0-9][0-9][0-9]'+path.suffix))]
    rows = []
    for source in files:
        with source.open() as stream:
            rows.extend(csv.DictReader(stream))
    return rows


def link(source, output, record, *, census=None, replacements=None, btf_ids=None, record_sizes=None, decoder=None, loaded_inputs=None):
    loaded_inputs = {} if loaded_inputs is None else loaded_inputs
    # Resolve shared data groups with the ordinary ELF linker before editing
    # function sections. Data is never compiled by this metadata editor.
    pools = sorted({entry['data'] for entry in replacements or [] if entry.get('data')})
    if pools:
        with tempfile.TemporaryDirectory(prefix='aot-data-', dir='/var/tmp') as temporary:
            base = Path(temporary)/'native-data.o'
            flat = Path(temporary)/'constant-data.o'
            subprocess.run(['ld.bfd', '-r', '--force-group-allocation',
                            *pools, '-o', str(flat)], check=True)
            subprocess.run(['ld.lld-18', '-r', str(source), str(flat),
                            '-o', str(base)], check=True)
            image = ELF(base)
    else:
        image = ELF(source)
    # Compiler-created subprograms have no displaced native definition. Seed
    # their actual exported text and symbols before resolving the complete
    # object set, then import their relocations through the same merge path.
    # No generated stub or alternate execution path enters the image.
    existing = {name for _, name, _, _, _ in image.functions()}
    for entry in replacements or []:
        name = entry['function']
        if name in existing:
            # An earlier collection's absence flag is not a link-time limit.
            # Bind this body through the ordinary replacement path below.
            continue
        jit = object_input(entry['object'], loaded_inputs)
        roots = [f for f in jit.functions() if f[1] == name]
        if len(roots) != 1 or roots[0][3] != 0:
            raise ValueError('Additional object must define its original function: '+name)
        _, _, text, _, size = roots[0]
        source_text = jit.sections[text]
        section = image.add_section(source_text.name, source_text.data,
                                    flags=source_text.header[2], align=source_text.header[8])
        image.add_global(name, section, size=size)
        image.symbols[-1][1] = 0x12  # STB_GLOBAL | STT_FUNC
        existing.add(name)
    if pools:
        # Data sidecars are separate ELF inputs: the ordinary linker cannot
        # bind their externs to native local symbols. Retain the native
        # allocation/entry itself, using an alias only when unambiguous.
        definitions = {}
        for number, symbol in enumerate(image.symbols):
            if image.symbol_sections[number]:
                definitions.setdefault(image.symbol_name(symbol), []).append(number)
        for number, symbol in enumerate(image.symbols):
            if image.symbol_sections[number]:
                continue
            name = image.symbol_name(symbol)
            choices = definitions.get(name, [])
            # kernel_symbol_addresses.h encodes the native target in this
            # compiler relocation identity; it denotes address bits, no stub.
            prefix = '__ebpfos_native_address_'
            if not choices and name.startswith(prefix):
                try:
                    target = bytes.fromhex(name[len(prefix):]).decode('utf-8')
                except (ValueError, UnicodeDecodeError):
                    continue
                choices = definitions.get(target, [])
            global_choices = [i for i in choices if image.symbols[i][1] >> 4]
            choices = global_choices or choices
            if len(choices) == 1:
                original = image.symbols[choices[0]]
                symbol[1] = (symbol[1] & 0xf0) | (original[1] & 15)
                symbol[3:] = original[3:]
                image.symbol_sections[number] = image.symbol_sections[choices[0]]
    separate_function_sections(image, [entry['function'] for entry in replacements or []], decoder)
    functions = list(image.functions())
    selected = {section for _, _, section, _, _ in functions
                if image.sections[section].header[2] & 4}
    if not selected:
        raise ValueError('Native object has no nonempty executable function definitions')
    for name, value in (btf_ids or {}).items():
        image.add_absolute(name, value)
    tiers, objects, sections_of = {}, {}, {}
    # One index, not one scan of every function per entry: a full image has
    # tens of thousands of entries.
    for _, symbol, sec, _, _ in functions:
        sections_of.setdefault(symbol, set()).add(sec)
    for entry in replacements or []:
        name, tier = entry['function'], entry['tier']
        objects[name] = entry['object']
        choices = sections_of.get(name, set())
        if len(choices) != 1:
            raise ValueError('AOT manifest has an absent or ambiguous native function: '+name)
        section = next(iter(choices))
        tiers[section] = tier
    # Placement was recovered before admission repacked functions into BPF
    # program sections. Apply it to displaced native text as well as new text;
    # otherwise the merge silently restores the old machine section name.
    for entry in replacements or []:
        if entry.get('section'):
            for section in sections_of.get(entry['function'], ()):
                image.sections[section].name = entry['section']
    rows = []
    for _, name, section, offset, size in functions:
        if section not in selected:
            continue
        rows.append(dict(function=name, native_section=image.sections[section].name,
                         offset=offset, size=size, tier=tiers.get(section, 'native'),
                         replacement=('jit' if section in tiers else 'native') if replacements is not None else 'identity',
                         offline_tier=''))
    if census:
        # The supplied record is diagnostic input only in the identity stage.
        # A native body cannot inherit the verdict of a different BPF body.
        verdicts = {}
        for row in csv.DictReader(Path(census).open()):
            key = row['function']
            verdicts.setdefault(key, set()).add(row['tier'])
        for row in rows:
            values = verdicts.get(row['function'], set())
            row['offline_tier'] = next(iter(values)) if len(values) == 1 else ''
    # Read-only image data: no checks or counters run.
    if objects:
        replace_functions(image, objects, record_sizes=record_sizes, decoder=decoder, loaded_inputs=loaded_inputs,
                          runtime_captures={entry['function']: entry.get('runtime_captures', [])
                                            for entry in replacements or []})
        # Aliases of a replaced body have the same tier and the new size.
        sizes = {(name, sec): size for _, name, sec, _, size in image.functions()}
        for row, (_, name, sec, _, _) in zip(rows, (f for f in functions if f[2] in selected)):
            row['size'] = sizes[(name, sec)]
    table = tier_table(rows)
    image.move_sections(selected)
    section = image.add_section('.rodata.ebpfos.aot.tiers', table.encode(), flags=2)
    image.add_global('__ebpfos_aot_tiers_start', section)
    image.add_global('__ebpfos_aot_tiers_end', section, len(table.encode()))
    image.write(output)
    write_tiers(record, rows)
    counts = {tier: sum(row['tier'] == tier for row in rows)
              for tier in ('verified', 'trusted', 'native')}
    return dict(**counts, replaced_sections=len(selected),
                mode='identity' if replacements is None else 'jit')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--tiers', type=Path, required=True)
    parser.add_argument('--census', type=Path)
    parser.add_argument('--manifest', type=Path,
                        help='JSON list of function, object and offline tier from the AOT exporter')
    parser.add_argument('--btf-image', type=Path)
    parser.add_argument('--btf-tool', type=Path)
    parser.add_argument('--x86-decoder', type=Path)
    args = parser.parse_args()
    entries = json.loads(args.manifest.read_text()) if args.manifest else None
    from tools.aot.btf import required_ids, resolve, record_sizes
    loaded_inputs = {}
    names = required_ids(entries, loaded_inputs=loaded_inputs)
    if names and not (args.btf_image and args.btf_tool):
        parser.error('Materialized BTF IDs need --btf-image and --btf-tool')
    ids = resolve(args.btf_tool, args.btf_image, names)
    widths = record_sizes(args.btf_tool, args.btf_image) if args.btf_image and args.btf_tool else None
    print(json.dumps(link(args.native, args.output, args.tiers, census=args.census,
                          replacements=entries, btf_ids=ids, record_sizes=widths, decoder=args.x86_decoder, loaded_inputs=loaded_inputs)))


if __name__ == '__main__':
    main()
