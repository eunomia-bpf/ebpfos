"""Prepare the one fixed version of ptrview's per-mm page-table functions.

This splices fixed definitions into a flat copy of kernel/ebpfos/ptview.c and
compiles that copy as the same logical source file through the existing
producer, exactly as experiments/usecases/mballoc-policy-20261124/prepare.py
does for fs/ext4/mballoc.c. No source tree is copied and nothing is rebuilt for
an image: this produces one component version.
"""
import argparse
import importlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))

def splice(original, definition, functions):
    """Replace each named definition span with the one fixed body of that name."""
    spans = importlib.import_module(
        'experiments.usecases.component-composition.alternate').scan
    found = {name: (begin, end) for name, begin, end in spans(original)}
    helpers = [name for name in functions if name not in found]
    replaced = [name for name in functions if name in found]
    bodies = {name: (begin, end) for name, begin, end in spans(definition)}
    text = original
    for name in sorted(replaced, key=lambda n: found[n][0], reverse=True):
        if name not in bodies:
            raise SystemExit('definition file has no ' + name)
        body = definition[bodies[name][0]:bodies[name][1]].strip()
        begin, end = found[name]
        text = text[:begin] + body + '\n' + text[end:]
    # Address-taken callbacks absent from Native keep private component names.
    # Insert them after the original types/dependencies and before their root.
    if helpers:
        at = min(found[name][0] for name in replaced)
        prefix = '\n\n'.join(definition[bodies[name][0]:bodies[name][1]].strip()
                              for name in helpers)
        text = text[:at] + prefix + '\n\n' + text[at:]
    # A replacement may use an existing source-local helper header. Keep its
    # preamble, just as we keep its definitions, under the original recipe.
    preamble = definition[:min(begin for begin, _ in bodies.values())]
    return preamble + text


def assemble_package(args, entries):
    """Use the control's compact runtime transport when merging its entries."""
    from runtime.link.image import prepare as package
    from tools.aot.outputs import write_if_changed

    for entry in entries:
        entry['tier'] = 'trusted'
    if args.base_package:
        targets = {entry['target'] for entry in entries}
        previous = json.loads((args.base_package / 'entries.json').read_text())
        entries = [entry for entry in previous if entry['target'] not in targets] + entries
    package(entries, args.out / 'package', pack_objects=bool(args.base_package),
            native_image=args.tree / 'inputs/aot.vmlinux' if args.base_package else None)
    write_if_changed(args.out / 'package/entries.json', json.dumps(entries, indent=2) + '\n')
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--definition', type=Path,
                        default=Path(__file__).with_name('ptview-drain.c'))
    parser.add_argument('--source', default='kernel/ebpfos/ptview.c')
    parser.add_argument('--recipe', type=Path, default=Path('kernel/ebpfos/.ptview.o.cmd'))
    parser.add_argument('--roots', nargs='+', help='publication roots; other replaced definitions stay in their callers')
    parser.add_argument('--additional-units', type=Path,
                        help='additional source/recipe/definition/roots records in this same component')
    parser.add_argument('--base-package', type=Path,
                        help='retain the existing package entries, replacing only the selected targets')
    parser.add_argument('--package-only', action='store_true',
                        help='reuse existing bound objects and run only the runtime packaging step')
    args = parser.parse_args()

    source = ROOT / 'kernel' / args.source
    scan = importlib.import_module('experiments.usecases.component-composition.alternate').scan
    functions = tuple(name for name, _, _ in scan(args.definition.read_text()))
    roots = tuple(args.roots or functions)
    units = json.loads(args.additional_units.read_text()) if args.additional_units else []
    record = dict(targets=list(roots), definitions=list(functions), source=str(source),
                  definition=str(args.definition), recipe=str(args.recipe),
                  image_build=False, guest=False, publication=False)
    if units: record['additional_units'] = units
    if args.base_package: record['base_package'] = str(args.base_package)
    record.update(package_only=args.package_only, compact_runtime=bool(args.base_package))
    if args.dry_run:
        print(json.dumps(record))
        return

    if args.package_only:
        retained = json.loads((args.out / 'preparation.json').read_text())
        entries = assemble_package(args, json.loads((args.out / 'bound/entries.json').read_text()))
        retained.update(record, entries=len(entries), package=str(args.out / 'package'))
        (args.out / 'preparation.json').write_text(json.dumps(retained, indent=2) + '\n')
        print(json.dumps(dict(package=str(args.out / 'package'), entries=len(entries),
                              package_only=True, source_compilation=False)))
        return

    from runtime.link.source_proposal import prepare, original_facts
    from tools.aot.bind_koperations import TargetBindings, prepare as bind
    from tools.aot.outputs import write_if_changed

    args.out.mkdir(parents=True, exist_ok=True)
    from tools.common import thread_map
    specifications = [(source, args.definition, args.recipe, functions, roots, args.out)]
    specifications.extend((ROOT / 'kernel' / unit['source'], ROOT / unit['definition'],
        Path(unit['recipe']), None, unit['roots'], args.out / 'units' / Path(unit['source']).stem)
        for unit in units)

    def compile_unit(specification):
        unit_source, definition, recipe, names, targets, unit_out = specification
        if names is None:
            names = [name for name, _, _ in scan(definition.read_text())]
        unit_out.mkdir(parents=True, exist_ok=True)
        changed_unit = unit_out / unit_source.name
        write_if_changed(changed_unit, splice(unit_source.read_text(), definition.read_text(), names))
        unit_overlay = unit_out / 'source-overlay.json'
        write_if_changed(unit_overlay, json.dumps(dict(version=0, roots=[dict(type='file',
            name=str(unit_source.resolve()), **{'external-contents': str(changed_unit.resolve()),
            'use-external-name': False})]), indent=2) + '\n')
        compiled = prepare(args.tree, recipe, list(names), unit_out / 'component',
            source=unit_source, overlay=unit_overlay, targets=list(targets), original=True,
            lower_only=True)
        originals = json.loads((unit_out / 'component/original/prepared/entries.json').read_text())
        return unit_out, targets, compiled, originals

    with thread_map(compile_unit, specifications, jobs=len(specifications)) as results:
        compiled_units = list(results)
    original_entries = [entry for _, _, _, originals in compiled_units for entry in originals]
    compiler = args.tree / 'compiler'
    inputs = args.tree / 'inputs'
    # All proposed callees are one component, including calls across source
    # units. A Native kfunc import enters the unchanged global mapping; merely
    # publishing its replacement beside the caller does not redirect that call.
    # Use the existing provider importer with these names removed from its
    # Native boundary, so it links the proposed bodies into each caller.
    providers = json.loads((inputs / 'prepared/source-providers.json').read_text())
    proposed = {row['function']: row['unit']
                for _, _, compiled, _ in compiled_units for row in compiled
                if row['stage'] == 'compiled'}
    for name, unit in proposed.items():
        providers.get('units', {}).pop(name, None)
        providers[name] = unit
    provider_path = args.out / 'source-providers.json'
    write_if_changed(provider_path, json.dumps(providers, indent=2) + '\n')
    native_symbols = args.out / 'native-callable-symbols.txt'
    write_if_changed(native_symbols, '\n'.join(sorted(
        set((inputs / 'native-callable-symbols.txt').read_text().splitlines()) - proposed.keys())) + '\n')
    facts = original_facts(original_entries, compiler / 'bpf-codegen', args.out / 'original-facts')
    from tools.aot.census import prepare as prepare_census

    def package_unit(unit):
        unit_out, targets, _, _ = unit
        prepared = unit_out / 'component/prepared'
        prepare_census(unit_out / 'component/compiled', inputs / 'native.o', prepared,
            compiler / 'census-unit', compiler / 'bpf-codegen',
            providers=provider_path, native_symbols=native_symbols, selection=set(targets),
            codegen_options=('--source-invariants-from=' + str(facts),),
            object_arguments=compiler / 'types.so')
        return json.loads((prepared / 'entries.json').read_text())

    with thread_map(package_unit, compiled_units, jobs=len(compiled_units)) as results:
        entries = [entry for unit in results for entry in unit]
    # The restricted Native list above selects call imports only. Publication
    # still targets the same real text entries as the original producer;
    # otherwise census would interpret these deliberately excluded names as
    # table-only roots and never install their text replacements.
    original_targets = {entry['target']: entry for entry in original_entries}
    entries = [dict(entry, text_target=original_targets[entry['target']].get('text_target', True))
               for entry in entries]
    changed = args.out / source.name
    overlay = args.out / 'source-overlay.json'
    image = args.tree / 'inputs/native.vmlinux'
    resolver = TargetBindings(image, census=compiler / 'census-unit',
                              ids=compiler / 'koperation-ids')
    bound = args.out / 'bound'
    bind(entries, resolver, bound, codegen=compiler / 'bpf-codegen', bind_pools=True,
         original_entries=original_entries)
    entries = json.loads((bound / 'entries.json').read_text())
    entries = assemble_package(args, entries)
    record.update(package=str(args.out / 'package'), changed_source=str(changed),
                  overlay=str(overlay), entries=len(entries),
                  proposed_callees=sorted(proposed), native_boundary=str(native_symbols),
                  source_providers=str(provider_path))
    (args.out / 'preparation.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(dict(record, entries=len(entries))))


if __name__ == '__main__':
    main()
