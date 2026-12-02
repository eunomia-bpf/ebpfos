#!/usr/bin/env python3
"""Map the census 1899 sample to retained component files without rebuilding."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.aot.census_export import accepted_selection
from tools.aot.prepare import plan_inputs, pool_labels

TREE = Path('/workspaces/store/trees/edit-loop-native')
ROOT = TREE / 'raw/options-fs-inputs-20261202'


def main():
    source = json.loads((ROOT / 'inputs/prepared/export/files.json').read_text())
    source['image.tsv'] = str(ROOT / 'inputs/prepared/export/image.tsv')
    pools = json.loads((ROOT / 'inputs/prepared/pools.json').read_text())
    pools = pool_labels(source, pools)
    rows, selection = accepted_selection(
        TREE / 'raw/verified-census-03-filesystems-20261121T2141Z', 10)
    wanted = {(row['object'], row['function']) for row in rows}
    plan = Path(source['image.tsv']).read_text().splitlines()
    indices = [i for i, line in enumerate(plan)
               if (line.split('\t')[0], line.split('\t')[2]) in wanted]
    plan = [plan[i] for i in indices]
    files = {name: source[name] for name in plan_inputs(plan)}
    if 'field-authority.tsv' in source:
        files['field-authority.tsv'] = source['field-authority.tsv']
    pools = pool_labels(pools, indices)
    paths = sorted({str(Path(path).relative_to(TREE))
                    for path in [*files.values(), *pools.values()]})
    (ROOT / 'copy-list.txt').write_text(''.join(path + '\n' for path in paths))
    files = {name: str(ROOT / Path(path).relative_to(TREE))
             for name, path in files.items()}
    pools = {name: str(ROOT / Path(path).relative_to(TREE))
             for name, path in pools.items()}
    (ROOT / 'image.tsv').write_text(''.join(line + '\n' for line in plan))
    files['image.tsv'] = str(ROOT / 'image.tsv')
    (ROOT / 'files.json').write_text(json.dumps(files, indent=2) + '\n')
    (ROOT / 'pools.json').write_text(json.dumps(pools, indent=2) + '\n')
    print(json.dumps(dict(selection, matched_plan_entries=len(plan),
                          component_files=len(paths), output=str(ROOT))))


if __name__ == '__main__':
    main()
