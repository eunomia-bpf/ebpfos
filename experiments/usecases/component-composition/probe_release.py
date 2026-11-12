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
import gzip
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from alternate import release_text, splice  # noqa: E402
from tools.componentizer.native_set.compile_original_unit import configured_command  # noqa: E402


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
    parser.add_argument('--holder', required=True)
    parser.add_argument('--releases', nargs='+', required=True)
    parser.add_argument('--scope', default='components-view')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--kernel', type=Path, default=ROOT/'kernel')
    args = parser.parse_args()
    tree, out = args.tree.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    build = tree/'build'
    members = closure_sources(tree, args.holder, args.scope)
    rows = []
    for path in sorted(set(members.values())):
        names = sorted(name for name, file in members.items() if file == path)
        recipe = Path(path).parent/('.'+Path(path).with_suffix('.o').name+'.cmd')
        if not (build/recipe).is_file():
            rows.append(dict(source_file=path, release='', compiles='no-recipe', error=''))
            continue
        argv = configured_command(build, recipe)
        # Drop the output option with its value and the compile mode; the
        # probe only asks for a syntax check of the spliced source.
        cleaned, skip = [], False
        for argument in argv:
            if skip:
                skip = False
                continue
            if argument == '-o':
                skip = True
                continue
            if argument == '-c':
                continue
            cleaned.append(argument)
        argv = cleaned
        candidate = out/'source'/path
        for release in args.releases:
            updated, replaced, missing = splice((tree/'kernel'/path).read_text(),
                                                release_text(args.kernel, release, path), names,
                                                whole=True)
            candidate.parent.mkdir(parents=True, exist_ok=True)
            candidate.write_text(updated)
            argv[-1] = str(candidate)
            result = subprocess.run(argv+['-fsyntax-only'], cwd=build, capture_output=True, text=True)
            errors = [line.split(': error: ')[-1][:110]
                      for line in (result.stdout+result.stderr).splitlines() if ': error: ' in line]
            rows.append(dict(source_file=path, release=release,
                             compiles='yes' if not result.returncode else 'no',
                             spliced=len(replaced), errors='; '.join(errors[:2])))
    with (out/'probe.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    ok = {}
    for row in rows:
        if row['compiles'] == 'yes':
            ok.setdefault(row['source_file'], []).append(row['release'])
    (out/'accepted.json').write_text(json.dumps(ok, indent=2)+chr(10))
    print(json.dumps({path: len(tags) for path, tags in sorted(ok.items())}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
