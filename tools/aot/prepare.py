"""Prepare an AOT export batch from the retained whole-image source inputs."""
import argparse
import json
from pathlib import Path


def plan_inputs(lines):
    """Object and frame-input names, in plan order; '-' carries no file."""
    for line in lines:
        fields = line.split('\t')
        for name in (fields[0], fields[4]):
            if name != '-':
                yield name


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
    output.mkdir(parents=True, exist_ok=True)
    files, plan, pools = {}, [], {}
    for index, (entry, row) in enumerate(zip(entries, rows)):
        obj, program, function, _, frames, *binding = row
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


def combine(sources, output):
    """Join independent prepared components using the existing image packager.

    Preserve each producer's staged object, including retained versions, rather
    than following an object path its producer may since have re-emitted.
    No component source is compiled or rewritten here.
    """
    from runtime.link.image import prepare as prepare_image
    from tools.aot.frames import frames
    output = Path(output).resolve()
    package = output/'package'
    package.mkdir(parents=True, exist_ok=True)
    entries = []
    for source in map(lambda path: Path(path).resolve(),sources):
        original = json.loads((source/'entries.json').read_text())
        plan = [line.split('\t') for line in (source/'image.tsv').read_text().splitlines()]
        for entry,row in zip(original,plan):
            staged = source/row[0]
            record = dict(entry,object=str(staged if staged.is_file() else Path(entry['object']).resolve()))
            authority = source/'field-authority.tsv'
            if authority.is_file():
                record['field_authority'] = str(authority)
            entries.append(record)
    (package/'entries.json').write_text(json.dumps(entries,indent=2)+'\n')
    prepare_image(entries,package,frame_reader=frames)
    return prepare(package,output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, action='append', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    count = (prepare(args.source[0],args.output) if len(args.source)==1 else
             combine(args.source,args.output))
    print(json.dumps(dict(entries=count)))


if __name__ == '__main__':
    main()
