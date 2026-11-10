"""Find two different implementations of one component that both fit the image.

Step 3 needs the same component to run as two different implementations in one
boot. The image's own definition is one of them. The others come from the
release report: for one holder, each release that alters its own definitions
is a candidate, and a candidate counts only if `versions.py` compiles it
against the image's headers and its emitted code differs.

Releases are deduplicated by definition text, so v7.0.8 and v7.0.9 carrying
the same body are one version, not two. Nothing is chosen by function name:
the holder comes from the report's ranking and the versions are whatever the
compiler and the backend accepted.

usage: pair.py --tree T --out DIR [--want 2]
"""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
HERE = Path(__file__).resolve().parent


def definition_text(tree, kernel, holder, release, scope):
    """The holder's own definition text in one release, for deduplication."""
    from alternate import release_text, scan
    sources = {line['function']: line['file'].replace('/ebpfos/source/', '')
               for line in csv.DictReader((tree/'inputs'/scope/'function-sources.csv').open())}
    row = next(row for row in csv.DictReader((tree/'inputs'/scope/'components.csv').open())
               if row['id'] == holder)
    names = json.loads(row['holder_functions'])
    texts = {}
    for path in sorted({sources[name] for name in names if name in sources}):
        source = release_text(kernel, release, path)
        spans = scan(source)
        for name in names:
            if sources.get(name) != path:
                continue
            mine = [span for span in spans if span[0] == name]
            texts[name] = ' '.join(source[start:end].strip() for _, start, end in mine)
    return json.dumps(sorted(texts.items()))


def ranked(relatives, family):
    order, seen = [], set()
    for row in csv.DictReader(relatives.open()):
        if row['family'] != family or row['holder'] in seen:
            continue
        seen.add(row['holder'])
        order.append(dict(holder=row['holder'], members=int(row['members'])))
    return order


def releases_for(relatives, holder):
    return sorted({row['release'] for row in csv.DictReader(relatives.open())
                   if row['holder'] == holder})


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--want', type=int, default=2)
    parser.add_argument('--scope', default='components-view')
    parser.add_argument('--family', default='file_systems')
    parser.add_argument('--image-release', default='v7.1.8')
    parser.add_argument('--max-holders', type=int, default=6)
    parser.add_argument('--kernel', type=Path, default=ROOT/'kernel')
    args = parser.parse_args()
    tree, out = args.tree.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    relatives = out/'relatives.csv'
    if not relatives.is_file():
        tags = subprocess.run(['git', '-C', str(args.kernel), 'tag', '--list', 'v7*'],
                              capture_output=True, text=True, check=True).stdout.split()
        subprocess.run([sys.executable, str(HERE/'relatives.py'), '--tree', str(tree),
                        '--scope', args.scope, '--releases', *tags,
                        '--out', str(out), '--kernel', str(args.kernel)], check=True)
    rows, accepted = [], []
    for ordinal, item in enumerate(ranked(relatives, args.family)[:args.max_holders]):
        texts = {definition_text(tree, args.kernel, item['holder'], args.image_release, args.scope):
                 dict(release=args.image_release, folder='', functions=[])}
        built = []
        for release in releases_for(relatives, item['holder']):
            if len(texts) + len(built) >= args.want + 1:
                break
            text = definition_text(tree, args.kernel, item['holder'], release, args.scope)
            if text in texts or text in {row['text'] for row in built}:
                rows.append(dict(holder=item['holder'], release=release, outcome='same-text'))
                continue
            folder = out/'built'/f'holder-{ordinal}'/release
            command = [sys.executable, str(HERE/'versions.py'), '--tree', str(tree),
                       '--holder', item['holder'], '--release', release,
                       '--scope', args.scope, '--out', str(folder), '--kernel', str(args.kernel)]
            result = subprocess.run(command, capture_output=True, text=True)
            folder.mkdir(parents=True, exist_ok=True)
            (folder/'run.log').write_text(result.stdout+result.stderr)
            packaged = (folder/'versions.json').is_file()
            summary = json.loads((folder/'versions.json').read_text()) if packaged else {}
            changed = summary.get('code_changed', [])
            errors = [line.split(': error: ')[-1][:120] for line in
                      (folder/'run.log').read_text().splitlines() if ': error: ' in line]
            rows.append(dict(holder=item['holder'], release=release,
                             outcome=('built' if changed else
                                      'compiled-without-change' if packaged else 'refused'),
                             functions=';'.join(changed),
                             cause='; '.join(errors[:2])))
            if changed:
                built.append(dict(text=text, release=release, folder=str(folder),
                                  functions=changed,
                                  baseline=str(folder/'baseline'),
                                  candidate=str(folder/'candidate')))
        if len(built) + 1 >= args.want:
            # The image's own implementation is the first version; each
            # accepted release body is another. All three bodies compiled
            # against the image's headers.
            accepted = [dict(release=args.image_release, functions=[],
                             candidate=built[0]['baseline'])]
            accepted += [dict(release=row['release'], functions=row['functions'],
                              candidate=row['candidate']) for row in built]
            break
    with (out/'attempts.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]) if rows else ['holder'])
        writer.writeheader()
        writer.writerows(rows)
    result = dict(holder=item['holder'] if accepted else '', family=args.family,
                  scope=args.scope, want=args.want, versions=accepted)
    (out/'pair.json').write_text(json.dumps(result, indent=2)+chr(10))
    print(json.dumps(result))
    return 0 if len(accepted) >= args.want else 1


if __name__ == '__main__':
    raise SystemExit(main())
