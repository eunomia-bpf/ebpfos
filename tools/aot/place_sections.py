"""Restore init/ref lifetime metadata for definitions absent from native text.

Original C definitions retain their original source sections. New outlined
helpers inherit init/ref lifetime from actual direct callers. Unreferenced
compiler helpers have no permanent entry; address-taking or permanent callers
keep a helper permanent. Export contexts are not runtime references.
No instruction or call-path adapter is generated.
"""
import argparse
import csv
import json
from pathlib import Path

from tools.aot.elf import ELF, RELA
from tools.aot.x86 import branch_relocations


def lifetime(section):
    if section.startswith('.init.text'):
        return 'init'
    if section.startswith('.ref.text'):
        return 'ref'
    return 'permanent'


def closure(seeds, graph):
    result, pending = set(seeds), list(seeds)
    while pending:
        for target in graph.get(pending.pop(), set())-result:
            result.add(target)
            pending.append(target)
    return result


def place(entries, native, source_sections, decoder, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    image = ELF(native)
    known = dict(source_sections)
    known.update({name: image.sections[section].name for _, name, section, _, _ in image.functions()})
    helpers = {e['function'] for e in entries if e.get('new') and e['function'] not in known}
    graph, address_taken = {}, set()
    objects = {}
    for entry in entries:
        name = entry['function']
        obj = objects[name] = ELF(entry['object'])
        graph[name] = set()
        for rel in obj.sections:
            if rel.header[1] != 4:
                continue
            source = obj.sections[rel.header[7]]
            records = [RELA.unpack_from(rel.data, at) for at in range(0, len(rel.data), RELA.size)]
            selected = [(at, info, addend, obj.symbol_name(obj.symbols[info >> 32]))
                        for at, info, addend in records
                        if obj.symbol_name(obj.symbols[info >> 32]) in helpers]
            branches = branch_relocations(decoder, source.data,
                [at for at, info, _, _ in selected if info & 0xffffffff in (2, 4)]) if source.header[2] & 4 else set()
            for at, info, _, target in selected:
                if at in branches and info & 0xffffffff in (2, 4):
                    graph[name].add(target)
                else:
                    address_taken.add(target)
    # Data sidecars and retained native storage can publish a helper address.
    # Such an address is not an init-only direct call.
    for obj in [image, *(ELF(path) for path in {e['data'] for e in entries if e.get('data')})]:
        for rel in obj.sections:
            if rel.header[1] != 4 or not obj.sections[rel.header[7]].header[2] & 2:
                continue
            for at in range(0, len(rel.data), RELA.size):
                _, info, _ = RELA.unpack_from(rel.data, at)
                target = obj.symbol_name(obj.symbols[info >> 32])
                if target in helpers:
                    address_taken.add(target)
    permanent = {name for name in graph if name in known and lifetime(known[name]) == 'permanent'}
    permanent |= address_taken
    permanent = closure(permanent, graph)
    init = {name for name in graph if name in known and lifetime(known[name]) == 'init'}
    init = closure(init, graph)-permanent
    ref = {name for name in graph if name in known and lifetime(known[name]) == 'ref'}
    ref = closure(ref, graph)-permanent
    # A compiler-created helper is not an original Linux entry point. If no
    # permanent caller or escaped address reaches it, boot-only lifetime is
    # sufficient even when it was exported unused beside a permanent root.
    init |= helpers-permanent-ref
    placed, decisions = [], []
    for index, original in enumerate(entries):
        entry = original.copy()
        name = entry['function']
        if entry.get('new'):
            kind = lifetime(known[name]) if name in known else 'ref' if name in ref else 'init' if name in init else 'permanent'
            if kind in ('init', 'ref'):
                obj = objects[name]
                _, _, section, _, _ = next(f for f in obj.functions() if f[1] == name)
                old = obj.sections[section].name
                obj.sections[section].name = '.'+kind+'.text.'+name
                destination = output/f'placed-{index}.o'
                obj.write(destination)
                entry['object'] = str(destination.resolve())
                decisions.append(dict(function=name, old_section=old,
                    new_section=obj.sections[section].name,
                    basis='source IR section' if name in known else 'direct-call closure; no permanent reference'))
        placed.append(entry)
    return placed, decisions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('manifest', 'native', 'source-sections', 'decoder', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    sections = json.loads(args.source_sections.read_text())
    native = ELF(args.native)
    sections.update({name: native.sections[section].name for _, name, section, _, _ in native.functions()})
    entries, decisions = place(json.loads(args.manifest.read_text()), args.native, sections,
        args.decoder, args.output)
    (args.output/'manifest.json').write_text(json.dumps(entries, indent=2)+'\n')
    if decisions:
        with (args.output/'sections.csv').open('w') as stream:
            writer = csv.DictWriter(stream, list(decisions[0]), lineterminator='\n')
            writer.writeheader(); writer.writerows(decisions)
    print(json.dumps(dict(placed=len(decisions), total=len(entries))))


if __name__ == '__main__':
    main()
