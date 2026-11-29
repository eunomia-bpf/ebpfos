"""Compare the compiled function section of the component versions.

The claim the control arm rests on: republishing the image's own body puts the
same machine code in place as the retained view already publishes. This reads
the one function section out of each ELF object and compares the bytes, so the
claim is `cmp` equality rather than "the source text looks the same".

    compare_body.py --retained <plan-000 files.json entry> \
                    --frozen <frozen package object> --fixed <fixed package object>
"""
import argparse
import gzip
import json
import subprocess
import tempfile
from pathlib import Path

SECTION = 'component/timestamp_truncate'


def text_section(object_file):
    with tempfile.TemporaryDirectory() as scratch:
        out = Path(scratch)/'section.bin'
        subprocess.run(['llvm-objcopy', '-O', 'binary', '--only-section', SECTION,
                        str(object_file), str(out)], check=True)
        return out.read_bytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--retained', type=Path, required=True,
                        help='object the retained view publishes (files.json path)')
    parser.add_argument('--frozen', type=Path, required=True,
                        help='frozen-body package object (.o.gz)')
    parser.add_argument('--fixed', type=Path, required=True,
                        help='post-v7.1.8 package object (.o.gz)')
    args = parser.parse_args()
    sizes = {}
    bodies = {}
    for name, path in (('retained', args.retained), ('frozen', args.frozen),
                       ('fixed', args.fixed)):
        data = path.read_bytes()
        with tempfile.TemporaryDirectory() as scratch:
            plain = Path(scratch)/'object.o'
            plain.write_bytes(gzip.decompress(data) if path.suffix == '.gz' else data)
            bodies[name] = text_section(plain)
        sizes[name] = len(bodies[name])
    differing = sum(1 for a, b in zip(bodies['retained'], bodies['fixed']) if a != b)
    print(json.dumps(dict(section=SECTION, sizes=sizes,
                          frozen_equals_retained=bodies['frozen'] == bodies['retained'],
                          fixed_differs_from_retained=bodies['fixed'] != bodies['retained'],
                          fixed_differing_bytes=differing), indent=1))


if __name__ == '__main__':
    main()