"""Verify the tree's census objects with and without option B's source tags.

Both arms are a verify-only census (tools.aot.census_export --verify-only)
of the same census units in the same Native guest. "with" loads the tree's
prepared objects, emitted with --source-invariants; "without" re-emits every
unit's retained load.bc exactly as the tree's preparation does, without that
flag, so its objects carry no source:unchecked tag. Each arm keeps its
verifier logs (guests/batch-*/run/objects/loads.csv.gz). counts.csv gives,
per arm, the verified and rejected programs and the programs whose log has
"relies on verifier option B".

usage (queue: python3 -m tools.jobs submit --kvm --lane COORD -- ...):
  python3 archive/experiments/option-b-load-time/split.py --tree T --out DIR [--jobs 24]
"""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.aot.bind_koperations import relocate  # noqa: E402
from tools.aot.constant_pools import pool  # noqa: E402
from tools.common import thread_map  # noqa: E402

csv.field_size_limit(1 << 30)


def untagged(tree, out, jobs):
    """Re-emit every prepared unit without --source-invariants."""
    entries = json.loads((tree/'inputs/prepared/entries.json').read_text())
    bindings = {int(row['old_id']): {key: int(value) for key, value in row.items()}
                for row in csv.DictReader((tree/'raw/bindings.log').open())}
    codegen = tree/'compiler/bpf-codegen'

    def emit(entry):
        folder = Path(entry['object']).parent
        work = out/folder.name
        work.mkdir(parents=True, exist_ok=True)
        bound = work/'bound.tmp.o'
        relocate(folder/'bound.o', bound, bindings, codegen=codegen, ir=folder/'load.bc',
                 pool_namespace=folder.name)
        present = pool(bound, work/'bound.o', work/'constants.o')
        return folder.name, str(work/'bound.o'), str(work/'constants.o') if present else None
    # Several entries can share one object folder; each folder is emitted once.
    folders = list({Path(entry['object']).parent: entry for entry in entries}.values())
    with thread_map(emit, folders, jobs=jobs) as results:
        return {name: (obj, constants) for name, obj, constants in results}


def counts(output):
    """Verified and rejected programs and option B reliance, from the raw logs."""
    status, relies = {}, set()
    for loads in sorted(output.glob('guests/batch-*/run/objects/loads.csv.gz')):
        for row in csv.DictReader(io.StringIO(gzip.decompress(loads.read_bytes()).decode(errors='replace'))):
            key = (loads.parts[-4], row["program"])
            status[key] = row['tier']
            if 'relies on verifier option B' in (row.get('rejection') or ''):
                relies.add(key)
    verified = {key for key, tier in status.items() if tier == 'verified'}
    return dict(programs=len(status), verified=len(verified),
                rejected=sum(tier == 'rejected' for tier in status.values()),
                relies_on_option_b=len(relies), verified_relying_on_option_b=len(relies & verified))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=24)
    args = parser.parse_args()
    tree, out = args.tree.resolve(), args.out.resolve()
    inputs = tree/'inputs'
    objects = untagged(tree, out/'untagged', args.jobs)
    files = json.loads((inputs/'prepared/export/files.json').read_text())
    for name, path in list(files.items()):
        unit = Path(path).parent.name
        if name.startswith('object-') and unit in objects:
            files[name] = objects[unit][0]
    (out/'untagged/files.json').write_text(json.dumps(files, indent=2)+'\n')
    (out/'untagged/pools.json').write_text(json.dumps(
        {obj: constants for obj, constants in objects.values() if constants}, indent=2)+'\n')
    rows = []
    for arm, files_json, pools in (
            ('with', inputs/'prepared/export/files.json', inputs/'prepared/pools.json'),
            ('without', out/'untagged/files.json', out/'untagged/pools.json')):
        command = [sys.executable, '-m', 'tools.aot.census_export', '--verify-only',
                   '--files', str(files_json), '--constant-pools', str(pools),
                   '--driver', str(inputs/'exporter/image_export'),
                   '--kernel-image', str(inputs/'native.bzImage'),
                   '--run', str(out/arm/'guests'), '--output', str(out/arm),
                   '--native', str(inputs/'native.o'), '--objtool', str(tree/'build/tools/objtool/objtool'),
                   '--config', str(tree/'kernel.config'), '--source-config', str(tree/'kernel.config'),
                   '--baseline-manifest', str(inputs/'export/manifest.json')]
        result = subprocess.run(command, cwd=ROOT)
        rows.append(dict(arm=arm, census_rc=result.returncode, **counts(out/arm)))
    with (out/'counts.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(rows))


if __name__ == '__main__':
    main()
