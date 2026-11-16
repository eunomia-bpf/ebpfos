"""Select boot milestones from Linux's sections and initcall relocations.

This reads existing compiler/JIT output. It neither compiles functions nor
decides admission. Missing bodies remain visible in the scope CSV; the
ordinary AOT linker and Kbuild decide whether a supplied body links.
"""
import argparse
import csv
import json
from pathlib import Path

from tools.aot.elf import ELF, RELA
from tools.aot.link import read_tiers
from tools.eval.measure import verdict_labels
from tools.aot.place_sections import closure


def scopes(native, source_sections):
    image = ELF(native)
    functions = list(image.functions())
    sections = dict(source_sections)
    sections.update({name: image.sections[section].name
                     for _, name, section, _, _ in functions})
    by_section = {}
    for _, name, section, offset, size in functions:
        by_section.setdefault(section, []).append((name, offset, size))

    def target(info, addend):
        index = info >> 32
        symbol = image.symbols[index]
        if symbol[1] & 15 == 2:
            return image.symbol_name(symbol)
        # Initcall tables can name a section plus the function's offset.
        address = symbol[4]+addend
        return next((name for name, offset, _ in
                     by_section.get(image.symbol_sections[index], [])
                     if offset == address), None)

    initcalls, graph = set(), {}
    for relocation in image.sections:
        if relocation.header[1] != 4:
            continue
        source = image.sections[relocation.header[7]]
        table = (source.name.startswith(('.initcall', '.con_initcall'))
                 and source.name.endswith('.init'))
        callers = by_section.get(relocation.header[7], [])
        for at in range(0, len(relocation.data), RELA.size):
            offset, info, addend = RELA.unpack_from(relocation.data, at)
            name = target(info, addend)
            if name is None:
                continue
            if table:
                initcalls.add(name)
            if source.header[2] & 4:
                for caller, start, size in callers:
                    if start <= offset < start+size:
                        graph.setdefault(caller, set()).add(name)
    init = {name for name, section in sections.items()
            if section.startswith('.init.text')}
    calls = closure(initcalls, graph) & init
    # Keep the actual table entries even if their original annotation is
    # permanent; __init is a lifetime annotation, not the initcall interface.
    calls |= initcalls
    # Kbuild prefixes its position-independent startup objects with __pi_.
    # Their C entries can be in init or ordinary text, not just .head.text.
    early = {name for name, section in sections.items()
             if section.startswith(('.head.text', '.ref.text')) or name.startswith('__pi_')}
    early |= closure(early, graph) & init
    return sections, dict(initcalls=calls, inittext=init | calls,
                          early=init | calls | early), initcalls


def prepare(native, manifest, source_sections, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    sections, stages, roots = scopes(native, source_sections)
    entries = json.loads(Path(manifest).read_text())
    exported = {entry['function']: entry for entry in entries}
    rows = []
    for name in sorted(stages['early']):
        entry = exported.get(name)
        rows.append(dict(function=name, source_section=sections.get(name, ''),
                         initcall_entry=int(name in roots),
                         milestone='initcalls' if name in stages['initcalls'] else
                                   'inittext' if name in stages['inittext'] else 'early',
                         tier=entry['tier'] if entry else 'native',
                         reason='' if entry else 'no supplied JIT body; see compiler/export failure'))
    with (output/'scope.csv').open('w') as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    for stage, names in stages.items():
        (output/(stage+'.txt')).write_text(''.join(name+'\n' for name in sorted(names & exported.keys())))
    return rows


def label_tiers(rows, verdicts):
    """Join placement rows to their verdicts; native when nothing admitted it."""
    if not verdicts:
        for row in rows:
            row['tier'] = 'native'
        return rows
    by_function, by_section = verdict_labels(verdicts)
    for row in rows:
        tier = by_function.get(row['function'])
        if tier is None and row.get('replacement') == 'jit':
            shared = by_section.get(row.get('native_section', ''), set())
            tier = next(iter(shared)) if len(shared) == 1 else None
        row['tier'] = tier or 'native'
    return rows


def inventory(scope, tiers, compiler_results, failures, output, verdicts=None):
    """Record installed tiers separately from missing exports and later stages.

    The link record carries placement; the verdict comes from its own record
    (the exporter's manifest) and joins placement by name, else by the section
    an alias shares, so a verifier change relabels and relinks nothing.

    failures contains actual preparation/load/JIT/link diagnostics, keyed by
    function. An unknown refusal is an open defect, never a backend exception.
    """
    installed = label_tiers(read_tiers(tiers), verdicts)
    compiler = {row['function']: row for row in compiler_results}
    with Path(scope).open() as stream:
        rows = list(csv.DictReader(stream))
    known = {row['function'] for row in rows}
    for name, linked in installed.items():
        section = linked.get('native_section', '')
        if name not in known and (section.startswith('.init.text') or name.startswith('__pi_')
                                  or linked['tier'] in ('verified', 'trusted')):
            rows.append(dict(function=name, source_section=section, initcall_entry=0,
                             milestone='inittext' if section.startswith('.init.text')
                                       else 'boot-dependency', tier=linked['tier'], reason=''))
    for row in rows:
        name = row['function']
        linked = installed.get(name)
        emitted = row.pop('tier')
        row['tier'] = linked['tier'] if linked else 'absent'
        result = compiler.get(name)
        if row['tier'] in ('verified', 'trusted'):
            row['reason'] = 'installed JIT body'
        elif emitted in ('verified', 'trusted'):
            row['reason'] = 'emitted body outside this milestone'
        elif result and not result['compiled']:
            row['reason'] = 'compiler '+result['compiler_stage']+': '+result['compiler_message']
        else:
            row['reason'] = failures.get(name, 'open source/export binding defect; no supplied JIT body')
    with Path(output).open('w') as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('native', 'manifest', 'source-sections', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    prepare(args.native, args.manifest, json.loads(args.source_sections.read_text()), args.output)


if __name__ == '__main__':
    main()
