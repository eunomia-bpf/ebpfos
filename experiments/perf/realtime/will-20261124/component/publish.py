"""Publish the fixed per-mm view functions into the case 3 package.

The loop package carries 1,483 ordinary kernel-function entries and no entry for
free_mapping, ebpfos_ptview_bind or ebpfos_ptview_mm_free, so the defect lives
in the image's own code. This writes a candidate package that is the loop
package plus those three entries, taken from the compiled fixed version
(component/prepare.py), with the same frames. image-link then publishes the
fixed definitions in the same run, before the package's other entries.
"""
import argparse
import gzip
import json
from pathlib import Path

ENTRIES = ('free_mapping', 'ebpfos_ptview_bind', 'ebpfos_ptview_mm_free')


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
    rows = [line for line in (loop / 'image.tsv').read_text().splitlines() if line]
    files = json.loads((loop / 'files.json').read_text())
    held = {line.split('\t')[1] for line in rows if len(line.split('\t')) > 1}
    clash = sorted(set(ENTRIES) & held)
    if clash:
        raise SystemExit('loop package already holds ' + ', '.join(clash))

    added, new_rows, new_files = [], [], dict(files)
    for index, name in enumerate(ENTRIES):
        mark = 'object-%d.o' % index
        row = next(line for line in (package / 'image.tsv').read_text().splitlines()
                   if line.split('\t')[0] == mark)
        fields = row.split('\t')
        fields[0] = mark + '.gz'
        fields[4] = mark + '.frames.tsv'
        new_rows.append('\t'.join(fields))
        new_files[fields[0]] = str(out / fields[0])
        new_files[fields[4]] = str(out / fields[4])
        added.append((fields[1], fields[0]))

    print(json.dumps(dict(added=[name for name, _ in added],
                          loop_entries=len(rows), total=len(rows) + len(new_rows),
                          out=str(out), image_tsv=str(out / 'image.tsv')), indent=1))
    if args.dry_run:
        return

    out.mkdir(parents=True, exist_ok=True)
    for index, name in enumerate(ENTRIES):
        mark = 'object-%d.o' % index
        (out / (mark + '.gz')).write_bytes(gzip.compress((package / mark).read_bytes(), 1))
        (out / (mark + '.frames.tsv')).write_bytes((package / ('frames-%d.tsv' % index)).read_bytes())
    (out / 'image.tsv').write_text('\n'.join(new_rows + rows) + '\n')
    new_files['image.tsv'] = str(out / 'image.tsv')
    (out / 'files.json').write_text(json.dumps(new_files, indent=1) + '\n')
    print('wrote %s' % out)


if __name__ == '__main__':
    main()