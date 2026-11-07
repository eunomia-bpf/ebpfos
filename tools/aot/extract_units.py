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
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tools.aot.lower_unit import runner, write_if_changed


def extract(tree, units_tool, native, modules, jobs):
    run = runner(tree, native)
    sources, staging = tree/'src', tree/'src.staging'
    sources.mkdir(parents=True, exist_ok=True)
    # The staging copy is this extraction's own scratch, not a build output.
    shutil.rmtree(staging, ignore_errors=True)

    def shard(task):
        index, module, part = task
        out = staging/str(index)
        out.mkdir(parents=True, exist_ok=True)
        with (out/f'extract-{part}.log').open('w') as log:
            subprocess.run([str(units_tool), '--input', str(module), '--out', str(out),
                            '--native-pointer-results', '--shard', str(part), '--shards', str(jobs)],
                           stdout=subprocess.DEVNULL, stderr=log, env=run.environment(), check=True)

    tasks = [(index, module, part) for index, module in enumerate(modules) for part in range(jobs)]
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(shard, tasks))
    # A unit keeps its number for as long as its function exists. Names are
    # module_number, as before: they reach BTF names through constant pools,
    # which accept only identifier characters.
    ids = json.loads((sources/'ids.json').read_text()) if (sources/'ids.json').is_file() else {}
    next_id = max(ids.values(), default=-1)+1
    rows, changed = [], 0
    for index, _ in enumerate(modules):
        for table in sorted((staging/str(index)).glob('functions-*.tsv')):
            with table.open() as stream:
                for row in csv.DictReader(stream, delimiter='\t'):
                    key = f'{index}:{row["function"]}'
                    if key not in ids:
                        ids[key], next_id = next_id, next_id+1
                    name = f'{index}_{ids[key]}'
                    staged, target = staging/str(index)/(row['id']+'.bc'), sources/(name+'.bc')
                    if target.is_file() and filecmp.cmp(staged, target, shallow=False):
                        staged.unlink()
                    else:
                        os.replace(staged, target)
                        changed += 1
                    rows.append(dict(row, name=name, module=index))
    names = {row['name'] for row in rows}
    removed = [path for path in sources.glob('*.bc') if path.stem not in names]
    for path in removed:
        path.unlink()
    rows.sort(key=lambda row: row['name'])
    write_if_changed(sources/'ids.json', json.dumps(ids, indent=1, sort_keys=True)+'\n')
    write_if_changed(sources/'index.json', json.dumps(rows, indent=1)+'\n')
    shutil.rmtree(staging, ignore_errors=True)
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
