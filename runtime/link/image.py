"""Prepare one entry-link transaction from compiler-produced BPF objects.

The input lists object, program, target and tier for each component entry.
Source, closure and component checks precede this operation. LLVM's stack-size
records supply trusted frames; no bound is guessed from BPF instructions.
"""
import argparse
import json
from pathlib import Path
import subprocess


def prepare(entries, out, *, readelf='llvm-readelf-18'):
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    objects = {}
    targets = set()
    for entry in entries:
        if entry['tier'] not in ('verified', 'trusted'):
            raise ValueError('image entries must be compiled eBPF')
        target = (entry['target'], entry.get('target_btf_id', 0))
        if target in targets:
            raise ValueError('duplicate target: ' + entry['target'])
        targets.add(target)
        path = Path(entry['object']).resolve(strict=True)
        objects.setdefault(path, []).append(entry)
    if not targets:
        raise ValueError('empty image transaction')
    lines = []
    for index, (path, group) in enumerate(objects.items()):
        obj = f'object-{index}.o'
        destination = out / obj
        if destination.is_symlink() and destination.resolve() == path:
            pass
        else:
            destination.symlink_to(path)
        frames = '-'
        if any(e['tier'] == 'trusted' for e in group):
            result = subprocess.run([readelf, '--elf-output-style=JSON', '--stack-sizes', path],
                                    check=True, capture_output=True, text=True)
            records = json.loads(result.stdout)[0]['StackSizes']
            sizes = {}
            for record in records:
                value = record['Entry']
                for name in value['Functions']:
                    size = value['Size']
                    if not isinstance(size, int) or not 0 <= size <= 0xffffffff:
                        raise ValueError('invalid compiler stack size: ' + name)
                    if name in sizes and sizes[name] != size:
                        raise ValueError('ambiguous compiler stack size: ' + name)
                    sizes[name] = size
            if not sizes:
                raise ValueError('trusted object lacks compiler stack sizes: ' + str(path))
            frames = f'frames-{index}.tsv'
            (out / frames).write_text(''.join(f'{name}\t{size}\n' for name, size in sorted(sizes.items())))
        for entry in group:
            fields = [obj, entry['program'], entry['target'], entry['tier'], frames]
            if entry.get('target_btf_id'):
                fields.append(str(entry['target_btf_id']))
            if any(not field or any(c in field for c in '\t\r\n') for field in fields):
                raise ValueError('invalid entry manifest field')
            lines.append('\t'.join(fields) + '\n')
    plan = out / 'image.tsv'
    plan.write_text(''.join(lines))
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('entries', type=Path, help='JSON array: object, program, target, tier')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--readelf', default='llvm-readelf-18')
    args = parser.parse_args()
    print(prepare(json.loads(args.entries.read_text()), args.out, readelf=args.readelf))


if __name__ == '__main__':
    main()
