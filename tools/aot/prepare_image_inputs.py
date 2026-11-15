"""Prepare pools and target KOperation bindings in one reusable input directory."""
import argparse
import csv
import json
from pathlib import Path
import os

from runtime.link.image import prepare as prepare_image
from tools.aot.bind_koperations import TargetBindings, relocate
from tools.aot.constant_pools import pool
from tools.aot.frames import frames
from tools.aot.outputs import replace_if_changed
from tools.aot.prepare import prepare as prepare_export
from tools.common import thread_map


def prepare_entry(entry, bindings, *, codegen, bindings_path=None, resolver=None):
    """Finish one emitted entry while its retained LLVM input is available.

    Made like a make target: bound.o and constants.o change only when their
    bytes do, and bound.json, newer than every input, makes them current
    (docs/design/engineering.md, "Three minutes from edit to boot").
    """
    source = Path(entry['object'])
    folder = source.parent
    obj, sidecar, record = folder/'bound.o', folder/'constants.o', folder/'bound.json'
    code = [Path(__file__), Path(__file__).with_name('bind_koperations.py'),
            Path(__file__).with_name('constant_pools.py')]
    inputs = [folder/'load.bc', source, Path(codegen), *code, *([Path(bindings_path)] if bindings_path else [])]
    if resolver is not None:
        inputs.extend(resolver.inputs)
    # The pool mapping comes from this object alone, never from an earlier
    # entry (audit 2026-11-07 F23).
    entry = {key: value for key, value in entry.items() if key != 'constant_pool'}
    if record.is_file() and obj.is_file() and all(
            path.stat().st_mtime <= record.stat().st_mtime for path in inputs):
        return {**entry, **json.loads(record.read_text())}
    # Target IDs and pool names are re-emitted from the retained load.bc.
    # The existing BPF object is never an input to this binding step.
    with_pools, bound, constants = folder/'pools.tmp.o', folder/'bound.tmp.o', folder/'constants.tmp.o'
    if resolver is not None:
        bindings = resolver(folder/'load.bc', entry['program'], folder/'target-bindings')
    relocate(source, bound, bindings, codegen=codegen, pool_namespace=folder.name,
             source_invariants=True)
    present = pool(bound, with_pools, constants)
    replace_if_changed(with_pools.resolve(), obj)
    if present:
        replace_if_changed(constants, sidecar)
    result = {'object': str(obj), **({'constant_pool': str(sidecar)} if present else {})}
    record.write_text(json.dumps(result)+'\n')
    return {**entry, **result}


def prepare(inputs, names_tool, bindings, jobs=4, *, codegen=None, bindings_path=None,
            target_image=None, census=None, ids=None):
    inputs = Path(inputs).resolve()
    entries = json.loads((inputs/'entries.json').read_text())
    codegen = codegen or Path(names_tool).resolve().parent/'bpf-codegen'
    resolver = TargetBindings(target_image, census=census, ids=ids) if target_image else None
    with thread_map(lambda entry: prepare_entry(entry, bindings, codegen=codegen,
                    bindings_path=bindings_path, resolver=resolver),
                    entries, jobs=jobs) as mapped_results:
        updated = list(mapped_results)
    (inputs/'entries.json').write_text(json.dumps(updated, indent=2)+'\n')
    (inputs/'pools.json').write_text(json.dumps({entry['object']: entry['constant_pool']
        for entry in updated if entry.get('constant_pool')}, indent=2)+'\n')
    # Plan aliases are replaced in one rename by prepare_image; an alias of a
    # removed unit stays and nothing names it.
    prepare_image(updated, inputs, frame_reader=frames)
    prepare_export(inputs, inputs/'export')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('inputs', 'names-tool', 'bindings'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--codegen', type=Path)
    parser.add_argument('--target-image', type=Path)
    parser.add_argument('--census-unit', type=Path)
    parser.add_argument('--koperation-ids', type=Path)
    args = parser.parse_args()
    bindings = {int(row['old_id']): {key: int(value) for key, value in row.items()}
                for row in csv.DictReader(args.bindings.open())}
    prepare(args.inputs, args.names_tool, bindings, args.jobs, codegen=args.codegen,
            bindings_path=args.bindings, target_image=args.target_image,
            census=args.census_unit, ids=args.koperation_ids)


if __name__ == '__main__':
    main()
