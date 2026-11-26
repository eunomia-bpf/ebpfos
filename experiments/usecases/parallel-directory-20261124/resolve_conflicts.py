import json
import pathlib
import sys


def closure_port(plan_path, tree, output, *, dry_run=False):
    """Restore retained proposal data and apply a reviewed participant port.

    The manifest names complete upstream definitions and literal declaration
    fragments. The existing scanner and input-port adapter do the work; no
    kernel tree, compiler, verifier or publication path is changed here.
    """
    import difflib
    import gzip
    import importlib
    import zipfile

    root = pathlib.Path(__file__).resolve().parents[3]
    sys.path.insert(0, str(root))
    stream = importlib.import_module('experiments.usecases.component-composition.update_stream')
    scan = importlib.import_module('experiments.usecases.component-composition.alternate').scan

    def read(path):
        path = pathlib.Path(path)
        opener = gzip.open if path.suffix == '.gz' else open
        with opener(path, 'rt') as source:
            return json.load(source)

    plan = read(plan_path)
    result = dict(research_questions=['RQ2'], plan=str(plan_path),
                  focused_sources=plan['focused_sources'],
                  definition_groups=plan['functions'],
                  image_build=False, compiler=False, guest=False,
                  CC=0, LD=0, AR=0, dry_run=dry_run)
    if dry_run:
        return result
    output.mkdir(parents=True, exist_ok=True)
    original = read(plan['projection'])
    donor = read(plan['donor_projection'])
    with zipfile.ZipFile(plan['input_archive']) as archive:
        inventory = json.loads(archive.read('manifest.json'))
        archive.extractall(output / 'retained')
    restored = {row['original_path']: str((output / 'retained' / row['archive_path']).resolve())
                for row in inventory}
    sources = {name: restored[path] for name, path in original['source_inputs'].items()}
    for row in inventory:
        if row['kind'] == 'effective_overlay':
            logical = row['logical'].split('/kernel/', 1)[1]
            sources[logical] = restored[row['original_path']]
    baseline = output / 'baseline' / 'stage-110'
    baseline.mkdir(parents=True, exist_ok=True)
    overlay = stream.write_source_overlay(tree, sources, baseline)
    projection = dict(original, source_inputs=sources, overlay=str(overlay.resolve()),
                      retained_archive=plan['input_archive'])
    baseline_projection = baseline / 'projection.json'
    baseline_projection.write_text(json.dumps(projection, indent=2) + '\n')

    edited, records = {}, []
    paths = sorted(set(plan['functions']) | {row['path'] for row in plan['fragments']})
    for logical in paths:
        text = pathlib.Path(sources[logical]).read_text()
        proposed = pathlib.Path(donor['source_inputs'][logical]).read_text()
        edits = []
        for order, row in enumerate(plan['functions'].get(logical, [])):
            upstream = [(a, b) for name, a, b in scan(proposed) if name == row['name']]
            if len(upstream) != 1:
                raise ValueError('upstream definition is not unique: ' + row['name'])
            a, b = upstream[0]
            replacement = proposed[a:b] + row.get('suffix', '')
            if row.get('before'):
                spans = [(a, b) for name, a, b in scan(text) if name == row['before']]
                if len(spans) != 1:
                    raise ValueError('insertion anchor is not unique: ' + row['before'])
                begin = end = spans[0][0]
                replacement += '\n'
            else:
                spans = [(a, b) for name, a, b in scan(text) if name == row['name']]
                if len(spans) != 1:
                    raise ValueError('input definition is not unique: ' + row['name'])
                begin, end = spans[0]
            edits.append((begin, end, order, replacement))
            records.append(dict(path=logical, function=row['name'],
                                action='insert' if row.get('before') else 'replace',
                                donor_source=donor['source_inputs'][logical],
                                donor_lines=[proposed.count('\n', 0, a) + 1,
                                             proposed.count('\n', 0, b) + 1]))
        changed = text
        for a, b, order, replacement in sorted(edits, reverse=True):
            changed = changed[:a] + replacement + changed[b:]
        for row in plan['fragments']:
            if row['path'] == logical:
                if changed.count(row['old']) != 1:
                    raise ValueError('input fragment is not unique: ' + row['description'])
                changed = changed.replace(row['old'], row['new'], 1)
                records.append(dict(path=logical, fragment=row['description']))
        edited[logical] = changed
    aliases = {logical: f'{index:04d}-{pathlib.Path(logical).name}'
               for index, logical in enumerate(paths)}
    patch = ''.join(''.join(difflib.unified_diff(
        pathlib.Path(sources[logical]).read_text().splitlines(True),
        edited[logical].splitlines(True), fromfile='a/' + aliases[logical],
        tofile='b/' + aliases[logical])) for logical in paths)
    (output / 'closure.patch').write_text(patch)
    manifest = output / 'input-port.json'
    manifest.write_text(json.dumps(dict(files=aliases, patch='closure.patch'), indent=2) + '\n')
    applied = stream.adapt_source_projection(tree, baseline_projection, manifest,
                                              output / 'ported')
    full_path = pathlib.Path(applied['projection'])
    focused = read(full_path)
    focused['source_inputs'] = {name: path for name, path in focused['source_inputs'].items()
                               if not name.endswith('.c') or name in plan['focused_sources']}
    focused['focused_sources'] = plan['focused_sources']
    focus = output / 'focused' / 'stage-110'
    focus.mkdir(parents=True, exist_ok=True)
    (focus / 'projection.json').write_text(json.dumps(focused, indent=2) + '\n')
    result.update(status=applied['status'], participant_records=records,
                  restored_inputs=len(restored), full_projection=str(full_path),
                  focused_projection=str(focus / 'projection.json'))
    (output / 'closure-result.json').write_text(json.dumps(result, indent=2) + '\n')
    return result

# Resolve a `git merge-file --diff3` output to its `series-head` side.
#
# `update_stream.py` runs `git merge-file --stdout --diff3 -L image
# -L series-base -L series-head <image> <ancestor> <series>`, which writes:
#
#   <<<<<<< image
#   ...image side...
#   ||||||| series-base
#   ...ancestor...
#   =======
#   ...series-head side...
#   >>>>>>> series-head
#
# `series-head` is the pdirops branch, and its own .c files were written
# against its own headers (two-argument d_alloc_parallel, DCACHE_LOCK_WAITERS,
# dget_alias_ilocked). So the head side is the one the branch's sources need.
DIFF3 = ('<<<<<<< ', '||||||| ', '=======', '>>>>>>> ')


def resolve(text):
    lines = text.splitlines(keepends=True)
    if not any(line.startswith(DIFF3[0]) for line in lines):
        return text, 0
    out, i, n = [], 0, 0
    while i < len(lines):
        if not lines[i].startswith(DIFF3[0]):
            out.append(lines[i])
            i += 1
            continue
        i += 1
        while i < len(lines) and not lines[i].startswith(DIFF3[1]):
            i += 1
        i += 1
        while i < len(lines) and not lines[i].startswith(DIFF3[2]):
            i += 1
        i += 1
        while i < len(lines) and not lines[i].startswith(DIFF3[3]):
            out.append(lines[i])
            i += 1
        i += 1
        n += 1
    return ''.join(out), n


def main():
    if '--closure-plan' in sys.argv:
        import argparse
        parser = argparse.ArgumentParser(description=closure_port.__doc__)
        parser.add_argument('--closure-plan', type=pathlib.Path, required=True)
        parser.add_argument('--tree', type=pathlib.Path, required=True)
        parser.add_argument('--out', type=pathlib.Path, required=True)
        parser.add_argument('--dry-run', action='store_true')
        args = parser.parse_args()
        print(json.dumps(closure_port(args.closure_plan.resolve(), args.tree.resolve(),
                                     args.out.resolve(), dry_run=args.dry_run)))
        return
    stage = pathlib.Path(sys.argv[1])
    projection = json.loads((stage / 'projection.json').read_text())
    changed = 0
    for record in projection['source_rebase']['records']:
        if record['status'] != 'merge_conflict':
            continue
        path = pathlib.Path(record['source'])
        text, n = resolve(path.read_bytes().decode('utf-8', 'surrogateescape'))
        if n:
            path.write_bytes(text.encode('utf-8', 'surrogateescape'))
            changed += 1
            print(f'{path.name}: {n} conflict(s) resolved to series-head')
    print(f'resolved {changed} of '
          f'{sum(r["status"] == "merge_conflict" for r in projection["source_rebase"]["records"])}')


if __name__ == '__main__':
    main()
