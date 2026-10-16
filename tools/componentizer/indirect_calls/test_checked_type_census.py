#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check witness namespaces on a borrowed status-only provider image; no KVM."""
import argparse
import csv
import io
import json
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('tool', 'source-btf', 'image', 'requests'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    request = json.loads(args.requests.read_text())

    def run(path):
        result = subprocess.run([args.tool, args.source_btf, args.image, path],
                                capture_output=True, text=True, check=True)
        return list(csv.DictReader(io.StringIO(result.stdout)))

    with tempfile.TemporaryDirectory(prefix='checked-type-census-') as directory:
        path = Path(directory) / 'requests.json'
        request['checked_status'] = True
        path.write_text(json.dumps(request))
        status = run(path)
        assert status and all(int(row['image_witness_prototype']) for row in status)
        request['checked_status'] = False
        path.write_text(json.dumps(request))
        legacy = run(path)
        # This control deliberately uses an image with status providers only.
        assert legacy and all(not int(row['image_witness_prototype']) for row in legacy)
        keys = ('call_prototype', 'symbol', 'reference_prototype', 'image_target_prototype')
        assert [[row[key] for key in keys] for row in status] == [
            [row[key] for key in keys] for row in legacy]
        del request['checked_status']
        path.write_text(json.dumps(request))
        assert run(path) == legacy, 'omitted mode retains the legacy namespace'
    print(json.dumps(dict(controls=3, source_compatible_pairs=len(status),
                          status_witnesses=len(status), legacy_witnesses=0,
                          kvm=False, admitted=0)))


if __name__ == '__main__':
    main()
