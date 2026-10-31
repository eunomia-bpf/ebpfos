"""Prepare pools and target KOperation bindings in one reusable input directory."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path
import os
import subprocess

from runtime.link.image import prepare as prepare_image
from tools.aot.bind_koperations import relocate
from tools.aot.constant_pools import pool
from tools.aot.frames import frames
from tools.aot.prepare import prepare as prepare_export


def prepare(inputs, names_tool, bindings, jobs=4, *, codegen=None):
    inputs = Path(inputs).resolve()
    entries = json.loads((inputs/'entries.json').read_text())

    def one(entry):
        obj = Path(entry['object'])
        folder = obj.parent
        original = folder/'compiled.o'
        # Retain the current compiler input, not a second expanded build. This
        # hard link also lets an interrupted transformation restart from BPF
        # IDs belonging to the source image rather than rebinding target IDs.
        if not original.exists():
            os.link(obj.resolve(), original)
        names = json.loads(subprocess.check_output([names_tool, '--details', folder/'load.bc']))
        with_pools, bound = folder/'pools.tmp.o', folder/'bound.tmp.o'
        sidecar = folder/'constants.o'
        for path in (with_pools, bound):
            path.unlink(missing_ok=True)
        relocate(original, bound, bindings,
                 codegen=codegen or Path(names_tool).resolve().parent/'bpf-codegen')
        present = pool(bound, with_pools, sidecar, names, folder.name)
        # An unchanged result is a link to an input. Retain its actual inode
        # before dropping temporary names, including after an interrupted run.
        retained = folder/'program.tmp.o'
        retained.unlink(missing_ok=True)
        os.link(with_pools.resolve(), retained)
        retained.replace(obj)
        # POSIX rename keeps both names when they already share an inode.
        retained.unlink(missing_ok=True)
        for path in (with_pools, bound):
            path.unlink()
        return {**entry, 'object': str(obj),
                **({'constant_pool': str(sidecar)} if present else {})}

    with ThreadPoolExecutor(max_workers=jobs) as workers:
        updated = list(workers.map(one, entries))
    (inputs/'entries.json').write_text(json.dumps(updated, indent=2)+'\n')
    (inputs/'pools.json').write_text(json.dumps({entry['object']: entry['constant_pool']
        for entry in updated if entry.get('constant_pool')}, indent=2)+'\n')
    # These are generated plan aliases. A prior retained preparation may have
    # materialized them while retiring an older input tree.
    for path in inputs.glob('object-*.o'):
        path.unlink()
    prepare_image(updated, inputs, frame_reader=frames)
    prepare_export(inputs, inputs/'export')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('inputs', 'names-tool', 'bindings'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--codegen', type=Path)
    args = parser.parse_args()
    bindings = {int(row['old_id']): {key: int(value) for key, value in row.items()}
                for row in csv.DictReader(args.bindings.open())}
    prepare(args.inputs, args.names_tool, bindings, args.jobs, codegen=args.codegen)


if __name__ == '__main__':
    main()
