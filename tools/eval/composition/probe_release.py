"""Which release's text the image's own headers accept, per source file.

A whole-closure version splices a release's text for every definition of the
closure, and one refusal in a file stops that file's other definitions from
compiling. This probes each file's candidate text with the image's own
compile command and reports, per file, the releases whose text compiles.

It compiles nothing into the pipeline: clang is run with -fsyntax-only on the
spliced file, using the recipe's own flags, so the verdict is the image's
headers and nothing else.

usage: probe_release.py --tree T --holder ID --releases v6.16 v7.0 [--scope components-view] --out DIR
"""
import argparse
import csv
import difflib
import gzip
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.eval.composition.alternate import release_text, scan, splice  # noqa: E402
from tools.componentizer.native_set.compile_original_unit import frontend_command  # noqa: E402
from tools.common import thread_map  # noqa: E402


def subsystem_sources(tree, prefixes):
    sources = {}
    for inventory in sorted((tree/'inputs/inventory').glob('*/functions.tsv')):
        for row in csv.DictReader(inventory.open(), delimiter='\t'):
            path = row['source'].removeprefix('/ebpfos/').removeprefix('source/')
            if path.endswith('.c') and any(p in '/'+path for p in prefixes):
                sources.setdefault(path, set()).add(row['function'])
    return {path: sorted(names) for path, names in sources.items()}


def source_versions(kernel, image_release, path, releases):
    """The widened pool keeps image declarations and data layouts in place."""
    original = release_text(kernel, image_release, path)
    names = sorted({name for name, _, _ in scan(original)})
    for release in releases:
        try:
            other = release_text(kernel, release, path)
        except SystemExit as error:
            yield release, original, None, [], names, str(error)
            continue
        updated, replaced, missing = splice(original, other, names, whole=True, preserve_lines=True)
        yield release, original, updated, replaced, missing, ''


def probe_sources(tree, kernel, sources, releases, out, *, image_release='HEAD', jobs=2,
                  source_only=False):
    """Retain every source diff and the real Clang result, in preference order."""
    out.mkdir(parents=True, exist_ok=True)
    def one(path):
        records = []
        recipe = Path(path).parent/('.'+Path(path).with_suffix('.o').name+'.cmd')
        for release, original, updated, replaced, missing, error in source_versions(
                kernel, image_release, path, releases):
            folder = out/release/path
            folder.mkdir(parents=True, exist_ok=True)
            if updated is None:
                records.append(dict(source_file=path, release=release, compiles='release-missing',
                    spliced=0, missing=missing, source_changed=False, source='', diff='', errors=error))
                continue
            candidate = folder/'candidate.c'
            candidate.write_text(updated)
            diff = ''.join(difflib.unified_diff(original.splitlines(True), updated.splitlines(True),
                fromfile=image_release+'/'+path, tofile=release+'/'+path))
            (folder/'source.diff').write_text(diff)
            record = dict(source_file=path, release=release, compiles='unobserved',
                spliced=len(replaced), missing=missing, source_changed=bool(diff),
                source=str(candidate), diff=str(folder/'source.diff'), errors='')
            if not source_only and (tree/'build'/recipe).is_file():
                argv = frontend_command(tree/'build', recipe, folder/'unused.bc', source=candidate)
                cleaned, skip = [], False
                for arg in argv:
                    if skip:
                        skip = False
                    elif arg == '-o':
                        skip = True
                    elif arg not in ('-c', '-emit-llvm'):
                        cleaned.append(arg)
                argv = cleaned+['-fsyntax-only']
                (folder/'command.json').write_text(json.dumps(argv, indent=2)+'\n')
                result = subprocess.run(argv, cwd=tree/'build', capture_output=True, text=True)
                diagnostic = result.stdout+result.stderr
                (folder/'clang.log').write_text(diagnostic)
                record.update(compiles='yes' if result.returncode == 0 else 'no',
                    returncode=result.returncode, errors='; '.join(
                        line for line in diagnostic.splitlines() if 'error:' in line)[:800])
            elif not source_only:
                record['compiles'] = 'no-recipe'
            records.append(record)
        return records
    with thread_map(one, sorted(sources), jobs=jobs) as mapped:
        rows = [row for group in mapped for row in group]
    (out/'probe.json').write_text(json.dumps(rows, indent=2)+'\n')
    accepted = {path: [r['release'] for r in rows if r['source_file'] == path and r['compiles'] == 'yes']
                for path in sorted(sources)}
    (out/'accepted.json').write_text(json.dumps(accepted, indent=2)+'\n')
    return rows, accepted


def closure_sources(tree, holder, scope):
    catalog = json.load(gzip.open(tree/'inputs'/scope/'selection'/'catalog.json.gz', 'rt'))
    members = {name for component in catalog['components'] for name in component['members']}
    sources = {row['function']: row['file'].replace('/ebpfos/source/', '')
               for row in csv.DictReader((tree/'inputs'/scope/'function-sources.csv').open())}
    holder_row = next(row for row in csv.DictReader((tree/'inputs'/scope/'components.csv').open())
                      if row['id'] == holder)
    members |= set(json.loads(holder_row['holder_functions']))
    return {name: sources[name] for name in members
            if sources.get(name) and sources[name].endswith('.c')}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--holder')
    parser.add_argument('--source-prefix', action='append')
    parser.add_argument('--source-file', action='append')
    parser.add_argument('--source-only', action='store_true', help='retain diffs without reading build inputs')
    parser.add_argument('--image-release', default='HEAD')
    parser.add_argument('--releases', nargs='+', required=True)
    parser.add_argument('--scope', default='components-view')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--kernel', type=Path, default=ROOT/'kernel')
    parser.add_argument('--jobs', type=int, default=2)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if args.dry_run:
        print(json.dumps(dict(source_file=args.source_file, source_prefix=args.source_prefix,
            releases=args.releases, source_only=args.source_only, image_build=False,
            compiler='image Clang -fsyntax-only; image headers and data declarations unchanged')))
        return 0
    tree = args.tree.resolve()
    if args.source_file:
        sources = {path: [] for path in args.source_file}
    elif args.source_prefix:
        sources = subsystem_sources(tree, args.source_prefix)
    else:
        members = closure_sources(tree, args.holder, args.scope)
        sources = {path: [name for name, file in members.items() if file == path]
                   for path in sorted(set(members.values()))}
    rows, accepted = probe_sources(tree, args.kernel, sources, args.releases, args.out.resolve(),
        image_release=args.image_release, jobs=args.jobs, source_only=args.source_only)
    print(json.dumps(dict(files=len(sources), accepted=accepted,
                         results=str(args.out/'probe.json'))))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
