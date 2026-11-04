"""Prepare an AOT export batch from the retained whole-image source inputs."""
import argparse
import json
from pathlib import Path


def pool_labels(pools, indices=None, *, source_files=None):
    """Bind object-key sidecars to a plan, or rebase prepared entry labels."""
    if isinstance(indices, dict):
        files, pools = pools, indices
        source = source_files if source_files is not None else files
        objects = {str(Path(source.get(name, name)).resolve()): path
                   for name, path in pools.items() if not name.startswith('entry-')}
        entries = {}
        for index, line in enumerate(Path(source['image.tsv']).read_text().splitlines()):
            row = line.split('\t')
            path = pools.get(f'entry-{index}')
            if path is not None:
                entries[(str(Path(source[row[0]]).resolve()), *row[1:3])] = path
        result = {}
        same_plan = source_files is None or source_files is files
        for index, line in enumerate(Path(files['image.tsv']).read_text().splitlines()):
            row = line.split('\t')
            obj = str(Path(files[row[0]]).resolve())
            path = pools.get(f'entry-{index}') if same_plan else entries.get((obj, *row[1:3]))
            if path is None:
                path = objects.get(obj)
            if path is not None:
                result[f'entry-{index}'] = path
        return result
    if indices is None:
        return dict(pools)
    return {f'entry-{local}': pools[f'entry-{source}']
            for local, source in enumerate(indices) if f'entry-{source}' in pools}


def prepare(source, output):
    source, output = Path(source).resolve(), Path(output).resolve()
    entries = json.loads((source/'entries.json').read_text())
    rows = [line.split('\t') for line in (source/'image.tsv').read_text().splitlines()]
    if len(rows) != len(entries):
        raise ValueError('Prepared source entries and load plan differ')
    output.mkdir(parents=True, exist_ok=True)
    files, plan, pools = {}, [], {}
    for index, (entry, row) in enumerate(zip(entries, rows)):
        obj, program, function, _, frames, *binding = row
        if (program, function) != (entry['program'], entry['target']):
            raise ValueError('Prepared source entry differs from its load plan')
        # The plan's staged object is the frozen load input. Its producer can
        # be re-emitted or retired after preparation without changing it.
        staged = source/obj
        object_path = staged if staged.is_file() else Path(entry['object'])
        paths = {obj: str(object_path.resolve())}
        if frames != '-':
            paths[frames] = str(source/frames)
        for name, path in paths.items():
            if name in files and files[name] != path:
                raise ValueError('Guest input name has two source files: '+name)
            files[name] = path
        # The production loader tries verification before its trusted path.
        plan.append('\t'.join((obj, program, function, 'auto', frames, *binding)))
        if entry.get('constant_pool'):
            pools[f'entry-{index}'] = entry['constant_pool']
    authority = source/'field-authority.tsv'
    if authority.is_file():
        files[authority.name] = str(authority)
    (output/'image.tsv').write_text(''.join(row+'\n' for row in plan))
    files['image.tsv'] = str(output/'image.tsv')
    (output/'files.json').write_text(json.dumps(files, indent=2)+'\n')
    (output/'pools.json').write_text(json.dumps(pools, indent=2)+'\n')
    return len(plan)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(dict(entries=prepare(args.source, args.output))))


if __name__ == '__main__':
    main()
