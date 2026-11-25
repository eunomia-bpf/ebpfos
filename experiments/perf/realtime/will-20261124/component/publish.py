"""Publish the fixed per-mm view functions with the case 3 package.

The loop package carries 1,026 entries of ordinary kernel functions and no entry
for free_mapping, ebpfos_ptview_bind or ebpfos_ptview_mm_free, so the defect
lives in the image's own code. This writes a package that is the loop package
plus those three entries, taken from the compiled fixed version
(component/prepare.py), so image-link publishes the fixed definitions in the
same run, first.

Every new file key is prefixed `view-` because the loop package already owns
`object-0.o` and friends; reusing a key would replace that entry's bytes in
files.json and silently drop the entry it belonged to.

The new rows go at the END of image.tsv. image-link prepends each object to
its list while reading the plan and then loads from the list head
(runtime/link/image_link.c read_plan, main), so the plan's last row is the
first object loaded. The fixed functions must be that first object: they
replace native definitions the rest of the package then runs with.
"""
import argparse
import gzip
import json
from pathlib import Path

ENTRIES = ('free_mapping', 'ebpfos_ptview_bind', 'ebpfos_ptview_mm_free')


def rows(path):
    return [line.split('\t') for line in path.read_text().splitlines() if line]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, required=True,
                        help='the compiled fixed version (component/prepare.py --out)')
    parser.add_argument('--loop', type=Path, required=True,
                        help='an existing loop candidate package (image.tsv, files.json)')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()

    package, loop, out = args.package.resolve(), args.loop.resolve(), args.out.resolve()
    loop_rows = rows(loop / 'image.tsv')
    files = dict(json.loads((loop / 'files.json').read_text()))
    held = {row[1] for row in loop_rows}
    clash = sorted(set(ENTRIES) & held)
    if clash:
        raise SystemExit('loop package already holds ' + ', '.join(clash))

    new_rows, added = [], []
    for fields in rows(package / 'image.tsv'):
        program = fields[1]
        if program not in ENTRIES:
            continue
        stem = 'view-' + program
        object_key, frames_key = stem + '.o.gz', stem + '.frames.tsv'
        new_rows.append([object_key, program, fields[2], fields[3], frames_key])
        files[object_key] = str(out / object_key)
        files[frames_key] = str(out / frames_key)
        added.append((program, fields[0], fields[4], stem))

    files['image.tsv'] = str(out / 'image.tsv')
    total = len(loop_rows) + len(new_rows)
    print(json.dumps(dict(added=[p for p, *_ in added], loop_entries=len(loop_rows),
                          total=total, out=str(out), image_tsv=files['image.tsv']), indent=1))
    if args.dry_run:
        return

    out.mkdir(parents=True, exist_ok=True)
    for program, object_name, frames_name, stem in added:
        (out / (stem + '.o.gz')).write_bytes(
            gzip.compress((package / object_name).read_bytes(), 1))
        (out / (stem + '.frames.tsv')).write_bytes((package / frames_name).read_bytes())
    (out / 'image.tsv').write_text(
        '\n'.join('\t'.join(row) for row in loop_rows + new_rows) + '\n')
    (out / 'files.json').write_text(json.dumps(files, indent=1) + '\n')
    print('wrote %s (%d rows)' % (out, total))


if __name__ == '__main__':
    main()