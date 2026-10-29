"""Prepare an AOT export batch from the retained whole-image source inputs."""
import argparse
import json
from pathlib import Path


def prepare(source, output, limit=None):
    source, output = Path(source).resolve(), Path(output).resolve()
    entries = json.loads((source/'entries.json').read_text())
    rows = [line.split('\t') for line in (source/'image.tsv').read_text().splitlines()]
    if len(rows) != len(entries):
        raise ValueError('Prepared source entries and load plan differ')
    output.mkdir(parents=True, exist_ok=True)
    files, plan = {}, []
    for entry, row in list(zip(entries, rows))[:limit]:
        obj, program, function, _, frames, *_ = row
        if (program, function) != (entry['program'], entry['target']):
            raise ValueError('Prepared source entry differs from its load plan')
        paths = {obj: str(Path(entry['object']).resolve()), frames: str(source/frames)}
        for name, path in paths.items():
            if name in files and files[name] != path:
                raise ValueError('Guest input name has two source files: '+name)
            files[name] = path
        # The production loader tries verification before its trusted path.
        plan.append('\t'.join((obj, program, function, 'auto', frames)))
    (output/'image.tsv').write_text('\n'.join(plan)+'\n')
    files['image.tsv'] = str(output/'image.tsv')
    (output/'files.json').write_text(json.dumps(files, indent=2)+'\n')
    return len(plan)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--limit', type=int)
    args = parser.parse_args()
    print(json.dumps(dict(entries=prepare(args.source, args.output, args.limit))))


if __name__ == '__main__':
    main()
