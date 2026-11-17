"""Write every Source function unit under a stable name in a persistent build tree.

A unit whose bytes did not change keeps its file and time, so make lowers only
the units a kernel or compiler change touched (docs/design/engineering.md,
"Three minutes from edit to boot").
"""
import argparse
import csv
import filecmp
import json
import os
import subprocess
from pathlib import Path

from tools.aot.lower_stage import runner
from tools.aot.outputs import write_if_changed
from tools.common import memory_workers, file_lock


def extract(tree, units_tool, native, modules, jobs):
    # The generator and publisher share staging paths, stable IDs and index.
    # Serialize just these writers; each invocation still forks its measured
    # worker pool, and unrelated tree work does not take this resource lock.
    staging = tree/'src.staging'
    staging.mkdir(parents=True, exist_ok=True)
    with file_lock(staging/'.extract.lock'):
        return _extract(tree, units_tool, native, modules, jobs)


def _extract(tree, units_tool, native, modules, jobs):
    run = runner(tree, native)
    sources, staging = tree/'src', tree/'src.staging'
    sources.mkdir(parents=True, exist_ok=True)
    shards = []
    for index, module in enumerate(modules):
        out = staging/str(index)
        out.mkdir(parents=True, exist_ok=True)
        # The parsed module is shared COW across forked workers. Use the
        # common measured-cost/host/job budget; summed RSS is not a private
        # cost per worker. The queue enforces the actual proportional charge.
        workers = memory_workers(jobs, root=tree/'units')
        shards.append(workers)
        with (out/'extract.log').open('w') as log:
            log.write('workers %d\n' % workers)
            log.flush()
            subprocess.run([str(units_tool), '--input', str(module), '--out', str(out),
                            '--native-pointer-results', '--jobs', str(workers),
                            '--existing-units', str(sources), '--source-module-index', str(index)],
                           stdout=subprocess.DEVNULL, stderr=log, env=run.environment(), check=True)

    # A unit keeps its number for as long as its function exists. Names are
    # module_number, as before: they reach BTF names through constant pools,
    # which accept only identifier characters.
    ids = json.loads((sources/'ids.json').read_text()) if (sources/'ids.json').is_file() else {}
    next_id = max(ids.values(), default=-1)+1
    rows, changed = [], 0
    for index, workers in enumerate(shards):
        # Older attempts may have produced more shards. Read precisely the
        # partition written by this module's actual worker count.
        for table in sorted(staging/str(index)/f'functions-{part}.tsv' for part in range(workers)):
            with table.open() as stream:
                for row in csv.DictReader(stream, delimiter='\t'):
                    key = f'{index}:{row["function"]}'
                    if key not in ids:
                        ids[key], next_id = next_id, next_id+1
                    name = f'{index}_{ids[key]}'
                    staged, target = staging/str(index)/(row['id']+'.bc'), sources/(name+'.bc')
                    unchanged = row.pop('unchanged', '0') == '1'
                    if unchanged:
                        pass
                    elif target.is_file() and filecmp.cmp(staged, target, shallow=False):
                        # Keep equal scratch outputs too. The canonical unit
                        # retains its time; a later generation overwrites its
                        # own staging path without deleting build products.
                        pass
                    else:
                        os.replace(staged, target)
                        changed += 1
                    rows.append(dict(row, name=name, module=index))
    names = {row['name'] for row in rows}
    removed = [path for path in sources.glob('*.bc') if path.stem not in names]
    # A unit no longer in the image moves out of the unit set into removed/;
    # nothing is deleted.
    if removed:
        (sources/'removed').mkdir(exist_ok=True)
    for path in removed:
        os.replace(path, sources/'removed'/path.name)
    rows.sort(key=lambda row: row['name'])
    write_if_changed(sources/'ids.json', json.dumps(ids, indent=1, sort_keys=True)+'\n')
    write_if_changed(sources/'index.json', json.dumps(rows, indent=1)+'\n')
    print(json.dumps(dict(units=len(rows), changed=changed, removed=len(removed))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--units-tool', type=Path, required=True)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--modules', type=Path, required=True, help='source-modules.json of the Native build')
    parser.add_argument('--jobs', type=int, default=os.cpu_count())
    args = parser.parse_args()
    extract(args.tree.resolve(), args.units_tool.resolve(), args.native.resolve(),
            [Path(path) for path in json.loads(args.modules.read_text())], args.jobs)


if __name__ == '__main__':
    main()
