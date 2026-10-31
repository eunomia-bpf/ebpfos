"""Prepare an AOT export batch from the retained whole-image source inputs."""
import argparse
import json
from pathlib import Path


def pool_labels(files, pools, *, source_files=None):
    """Bind sidecars by object identity, then assign the destination plan labels."""
    source_files = source_files if source_files is not None else files
    objects = {str(Path(name).resolve()): path for name, path in pools.items()
               if not name.startswith('entry-')}
    for index, line in enumerate(Path(source_files['image.tsv']).read_text().splitlines()):
        path = pools.get(f'entry-{index}')
        if path is not None:
            obj = line.split('\t', 1)[0]
            objects[str(Path(source_files[obj]).resolve())] = path
    result = {}
    for index, line in enumerate(Path(files['image.tsv']).read_text().splitlines()):
        obj = line.split('\t', 1)[0]
        path = objects.get(str(Path(files[obj]).resolve()))
        if path is not None:
            result[f'entry-{index}'] = path
    return result


def prepare(source, output):
    source, output = Path(source).resolve(), Path(output).resolve()
    entries = json.loads((source/'entries.json').read_text())
    rows = [line.split('\t') for line in (source/'image.tsv').read_text().splitlines()]
    if len(rows) != len(entries):
        raise ValueError('Prepared source entries and load plan differ')
    output.mkdir(parents=True, exist_ok=True)
    files, plan = {}, []
    for entry, row in zip(entries, rows):
        obj, program, function, _, frames, *binding = row
        if (program, function) != (entry['program'], entry['target']):
            raise ValueError('Prepared source entry differs from its load plan')
        paths = {obj: str(Path(entry['object']).resolve()), frames: str(source/frames)}
        for name, path in paths.items():
            if name in files and files[name] != path:
                raise ValueError('Guest input name has two source files: '+name)
            files[name] = path
        # The production loader tries verification before its trusted path.
        plan.append('\t'.join((obj, program, function, 'auto', frames, *binding)))
    (output/'image.tsv').write_text(''.join(row+'\n' for row in plan))
    files['image.tsv'] = str(output/'image.tsv')
    (output/'files.json').write_text(json.dumps(files, indent=2)+'\n')
    pools = {str(Path(entry['object']).resolve()): entry['constant_pool']
             for entry in entries if entry.get('constant_pool')}
    (output/'pools.json').write_text(json.dumps(pool_labels(files, pools), indent=2)+'\n')
    return len(plan)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(dict(entries=prepare(args.source, args.output))))


if __name__ == '__main__':
    main()
