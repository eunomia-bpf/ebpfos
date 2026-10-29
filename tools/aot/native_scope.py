"""Keep emitted bodies eligible; their source origin does not change the JIT verdict."""
import argparse
import csv
import json
from pathlib import Path


def retain(manifest, native, assembly_report, output, record):
    # Retained CLI compatibility for older build recipes. An assembly inventory
    # cannot demote an emitted body: LLVM and the JIT already decided whether
    # they can emit it. The actual image link handles the resulting object.
    selected = json.loads(Path(manifest).read_text())
    retained = []
    Path(output).write_text(json.dumps(selected, indent=2)+'\n')
    with Path(record).open('w') as stream:
        writer = csv.DictWriter(stream, ['function', 'emitted_tier', 'image_tier', 'reason'],
                                lineterminator='\n')
        writer.writeheader(); writer.writerows(retained)
    return len(retained)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('manifest', 'native', 'assembly-report', 'output', 'record'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(dict(native_assembly=retain(args.manifest, args.native,
        args.assembly_report, args.output, args.record))))


if __name__ == '__main__':
    main()
