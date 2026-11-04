"""Restore source section placement for AOT definitions and derived helpers.

Original C definitions retain their original source sections. New outlined
helpers inherit section families from actual direct callers. Unreferenced
compiler helpers have no permanent entry; address-taking or permanent callers
keep a helper permanent. Export contexts are not runtime references.
No instruction or call-path adapter is generated.
"""
import argparse
import csv
import json
from pathlib import Path
import re

from tools.aot.elf import ELF, RELA
from tools.aot.x86 import branch_relocations


# The compiler owns the standard family table and its order. Python restores
# placement from the same declarations instead of maintaining a second list.
TEXT_FAMILIES = tuple(re.findall(r'"([^\"]+)"',
    (Path(__file__).resolve().parents[1]/'componentizer/sections/native_sections.h')
    .read_text().partition('NativeTextFamilies[] = {')[2].partition('};')[0]))


def section_family(section):
    for family in TEXT_FAMILIES:
        if section == family or section.startswith(family+'.'):
            return family
    return section


def closure(seeds, graph):
    result, pending = set(seeds), list(seeds)
    while pending:
        for target in graph.get(pending.pop(), set())-result:
            result.add(target)
            pending.append(target)
    return result


def body_section(original, name):
    # Split only the standard grouped text sections. Explicit subsections and
    # custom sections retain their exact IR spelling, including hot/cold or
    # other placement within a family.
    return original+'.'+name if original in TEXT_FAMILIES else original


def place(entries, native, source_sections, decoder, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    image = ELF(native)
    derived = {e['function'] for e in entries if e.get('derived_section')}
    known = {name: image.sections[section].name
             for _, name, section, _, _ in image.functions() if name not in derived}
    # The native ELF is a fallback for assembly and inputs without retained IR.
    # It cannot override the section on the original LLVM definition.
    # Fresh exports carry the compiler's section through the BPF object.
    # The source map and native ELF support retained, older inputs only.
    # A helper's per-load inheritance is provisional: another exported load
    # may supply a permanent caller. Join those callers below, while original
    # LLVM definitions retain their own placement.
    known.update({e['function']: e['source_section'] for e in entries
                  if e.get('source_section') and not e.get('derived_section')})
    known.update(source_sections)
    helpers = {e['function'] for e in entries if e['function'] not in known}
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
    inherited = {name: set() for name in helpers}
    families = {section_family(known[name]) for name in graph if name in known}
    for family in families:
        roots = {name for name in graph if name in known and section_family(known[name]) == family}
        for name in closure(roots, graph) & helpers:
            inherited[name].add(family)
    for name in closure(address_taken, graph) & helpers:
        inherited[name].add('.text')
    placed, decisions = [], []
    for index, original in enumerate(entries):
        entry = original.copy()
        name = entry['function']
        # Every exported body is placed, including a native symbol which was
        # originally grouped or placed differently by its machine compiler.
        obj = objects[name]
        _, _, section, _, _ = next(f for f in obj.functions() if f[1] == name)
        old = obj.sections[section].name
        if name in known:
            target = body_section(known[name], name)
        else:
            values = inherited[name]
            # Different callers or an escaped address require permanent text.
            # With no retained caller, fresh metadata keeps its inherited
            # spelling; legacy unreferenced helpers can remain boot-only.
            inherited_section = (next(iter(values)) if len(values) == 1 else '.text' if values else
                                 entry.get('source_section', '.init.text'))
            target = body_section(inherited_section, name)
        entry['section'] = target
        if target != old:
            obj.sections[section].name = target
            for relocation in obj.sections:
                if relocation.header[1] in (4, 9) and relocation.header[7] == section:
                    relocation.name = ('.rela' if relocation.header[1] == 4 else '.rel')+target
            destination = output/f'placed-{index}.o'
            obj.write(destination)
            entry['object'] = str(destination.resolve())
            decisions.append(dict(function=name, old_section=old, new_section=target,
                basis='source IR section' if name in source_sections else
                      'native section' if name in known else 'derived helper direct-call closure'))
        placed.append(entry)
    return placed, decisions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('manifest', 'native', 'source-sections', 'decoder', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    sections = json.loads(args.source_sections.read_text())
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
