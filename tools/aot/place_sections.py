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

from tools.aot.elf import ELF, RELA
from tools.aot.x86 import branch_relocations


def lifetime(section):
    for family in ('init', 'exit', 'ref', 'noinstr'):
        if section == '.'+family+'.text' or section.startswith('.'+family+'.text.'):
            return family
    return 'permanent'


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
    families = ('.init.text.nofill', '.init.text', '.exit.text', '.ref.text',
                '.noinstr.text', '.sched.text', '.spinlock.text', '.cpuidle.text',
                '.entry.text', '.irqentry.text', '.softirqentry.text', '.text')
    return original+'.'+name if original in families else original


def place(entries, native, source_sections, decoder, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    image = ELF(native)
    known = {name: image.sections[section].name
             for _, name, section, _, _ in image.functions()}
    # The native ELF is a fallback for assembly and inputs without retained IR.
    # It cannot override the section on the original LLVM definition.
    # Fresh exports carry the compiler's section through the BPF object.
    # The source map and native ELF support retained, older inputs only.
    known.update({e['function']: e['source_section'] for e in entries if e.get('source_section')})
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
    permanent = {name for name in graph if name in known and lifetime(known[name]) == 'permanent'}
    permanent |= address_taken
    reached = {family: closure({name for name in graph if name in known and
                               lifetime(known[name]) == family}, graph)
               for family in ('init', 'exit', 'ref', 'noinstr')}
    # A helper shared by different source families cannot acquire either
    # caller's shorter or special lifetime. This is the same join used by
    # the compiler's section attribute producer.
    permanent |= {name for name in helpers
                  if sum(name in names for names in reached.values()) > 1}
    permanent = closure(permanent, graph)
    init = reached['init']-permanent
    extra = {}
    for family in ('exit', 'noinstr'):
        extra[family] = reached[family]-permanent
    ref = reached['ref']-permanent
    # A compiler-created helper is not an original Linux entry point. If no
    # permanent caller or escaped address reaches it, boot-only lifetime is
    # sufficient even when it was exported unused beside a permanent root.
    init |= helpers-permanent-ref-set().union(*extra.values())
    placed, decisions = [], []
    for index, original in enumerate(entries):
        entry = original.copy()
        name = entry['function']
        # Every exported body is placed, including a native symbol which was
        # originally grouped or placed differently by its machine compiler.
        kind = lifetime(known[name]) if name in known else ('ref' if name in ref else
            'noinstr' if name in extra['noinstr'] else 'exit' if name in extra['exit'] else
            'init' if name in init else 'permanent')
        obj = objects[name]
        _, _, section, _, _ = next(f for f in obj.functions() if f[1] == name)
        old = obj.sections[section].name
        if name in known:
            target = body_section(known[name], name)
        else:
            target = '.'+kind+'.text.'+name if kind != 'permanent' else '.text.'+name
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
