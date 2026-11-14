"""Prepare source constant pools in the existing reusable input directory."""
import argparse
import json
from pathlib import Path
import os

from runtime.link.image import prepare as prepare_image
from tools.aot.constant_pools import emit_pools, pool
from tools.aot.frames import frames
from tools.aot.outputs import replace_if_changed
from tools.aot.prepare import prepare as prepare_export
from tools.common import thread_map


def prepare_entry(entry, *, codegen):
    """Finish one emitted entry while its retained LLVM input is available.

    Made like a make target: bound.o and constants.o change only when their
    bytes do, and bound.json, newer than every input, makes them current
    (docs/design/engineering.md, "Three minutes from edit to boot").
    """
    source = Path(entry['object'])
    folder = source.parent
    obj, sidecar, record = folder/'bound.o', folder/'constants.o', folder/'bound.json'
    code = [Path(__file__), Path(__file__).with_name('constant_pools.py')]
    inputs = [folder/'load.bc', source, Path(codegen), *code]
    # The pool mapping comes from this object alone, never from an earlier
    # entry (audit 2026-11-07 F23).
    entry = {key: value for key, value in entry.items() if key != 'constant_pool'}
    if record.is_file() and obj.is_file() and all(
            path.stat().st_mtime <= record.stat().st_mtime for path in inputs):
        return {**entry, **json.loads(record.read_text())}
    # Pool names are re-emitted from the retained load.bc.
    with_pools, bound, constants = folder/'pools.tmp.o', folder/'bound.tmp.o', folder/'constants.tmp.o'
    emit_pools(source, bound, codegen=codegen, pool_namespace=folder.name,
             source_invariants=True)
    present = pool(bound, with_pools, constants)
    replace_if_changed(with_pools.resolve(), obj)
    if present:
        replace_if_changed(constants, sidecar)
    result = {'object': str(obj), **({'constant_pool': str(sidecar)} if present else {})}
    record.write_text(json.dumps(result)+'\n')
    return {**entry, **result}


def prepare(inputs, names_tool, jobs=4, *, codegen=None):
    inputs = Path(inputs).resolve()
    entries = json.loads((inputs/'entries.json').read_text())
    codegen = codegen or Path(names_tool).resolve().parent/'bpf-codegen'
    with thread_map(lambda entry: prepare_entry(entry, codegen=codegen),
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
    for name in ('inputs', 'names-tool'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--codegen', type=Path)
    args = parser.parse_args()
    prepare(args.inputs, args.names_tool, args.jobs, codegen=args.codegen)


if __name__ == '__main__':
    main()
