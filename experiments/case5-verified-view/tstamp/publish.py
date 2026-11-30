"""Put the one component version in place of the fuzz embedded in the 1622 view.

An absent function is appended with a verified load request; the loader records
its actual tier. The retained view (view-20261123/prepared/plan-000) already publishes
timestamp_truncate from object-0_3286.o, whose body is the frozen one. Two
rows for one target would leave the winner to load order, so the retained row
is replaced by this component's row: the view then publishes the same function
set with the replaced body for that one function. Every other row, key, file
and tier is carried over unchanged.
"""
import argparse
import json
from pathlib import Path


def rows(path):
    return [line.split('\t') for line in path.read_text().splitlines() if line]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--package', type=Path, required=True, help='component package (prepare.py --out)')
    parser.add_argument('--view', type=Path, required=True, help='retained view plan-000')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--function', default='timestamp_truncate')
    args = parser.parse_args()
    package, view, out = args.package.resolve(), args.view.resolve(), args.out.resolve()
    retained = rows(view/'image.tsv')
    files = dict(json.loads((view/'files.json').read_text()))
    matches = [i for i, r in enumerate(retained) if r[1] == args.function]
    if len(matches) > 1:
        raise SystemExit('retained view has %d rows for %s' % (len(matches), args.function))
    component = [r for r in rows(package/'image.tsv') if r[1] == args.function]
    if len(component) != 1:
        raise SystemExit('component package has %d rows for %s' % (len(component), args.function))
    stem = 'tstamp-' + args.function
    new_object, new_frames = stem + '.o.gz', stem + '.frames.tsv'
    row = list(component[0])
    row[0], row[4] = new_object, new_frames
    old_object = None
    if matches:
        old = retained[matches[0]]
        old_object = old[0]
        row[3] = old[3]
        retained[matches[0]] = row
        files.pop(old[0], None)
        files.pop(old[4], None)
    else:
        row[3] = 'verified'
        retained.append(row)
    files[new_object] = str(out/new_object)
    files[new_frames] = str(out/new_frames)
    for key in ('image.tsv', 'files.json', 'operations.tsv', 'field-authority.tsv'):
        if (view/key).is_file() and key not in ('image.tsv', 'files.json'):
            files.setdefault(key, str(view/key))
    files['image.tsv'] = str(out/'image.tsv')
    record = dict(replaced=args.function if matches else None, added=None if matches else args.function, old_object=old_object, new_object=new_object,
                  rows=len(retained), component_tier=component[0][3], out=str(out))
    print(json.dumps(record, indent=1))
    out.mkdir(parents=True, exist_ok=True)
    import gzip
    (out/new_object).write_bytes(gzip.compress((package/component[0][0]).read_bytes(), 1))
    (out/new_frames).write_bytes((package/component[0][4]).read_bytes())
    (out/'image.tsv').write_text('\n'.join('\t'.join(r) for r in retained)+'\n')
    (out/'files.json').write_text(json.dumps(files, indent=1)+'\n')
    (out/'publish.json').write_text(json.dumps(record, indent=2)+'\n')


if __name__ == '__main__':
    main()
