#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Metadata controls on the requested provider set and borrowed real image."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser()
    for name in ('tool', 'requests', 'source-btf', 'native-set', 'image'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    tool, requests, source, native, image = (
        path.resolve() for path in (args.tool, args.requests, args.source_btf,
                                   args.native_set, args.image))

    def run(request_file=requests, definition=native, success=True):
        result = subprocess.run([tool, request_file, source, definition, image],
                                capture_output=True, text=True)
        if success:
            result.check_returncode()
            return json.loads(result.stdout)
        assert result.returncode, result.stdout

    current = run()
    assert current == run(), 'inventory must be repeatable'
    assert not current['abi_checked'] and not current['admission_measured']
    with tempfile.TemporaryDirectory(prefix='checked-provider-') as directory:
        work = Path(directory)
        empty = work / 'empty.def'
        empty.write_text('')
        assert run(definition=empty)['counts'] == {
            'unregistered': len(current['entries'])}
        missing = next(row for row in current['entries']
                       if row['status'] == 'unregistered' and not row['image_functions'])
        unbuilt = work / 'unbuilt.def'
        name = missing['entry']
        unbuilt.write_text(native.read_text() +
                           f'\nNATIVE_FUNCTION({name}, {name}, 0)\n')
        changed = [(left, right) for left, right in
                   zip(current['entries'], run(definition=unbuilt)['entries'])
                   if left != right]
        assert len(changed) == 1
        assert changed[0][1]['status'] == 'missing_or_ambiguous_image_func'
        assert not changed[0][1]['image_functions']
        shared = next(row for row in current['entries']
                      if row['registered'] and row['equivalent_present_entries'])
        name = shared['entry']
        lines = native.read_text().splitlines(keepends=True)
        def owns(line):
            if not line.lstrip().startswith(('NATIVE_FUNCTION(', 'NATIVE_INLINE_FUNCTION(',
                                            'NATIVE_STATIC_CALL(', 'NATIVE_ALIAS(')):
                return False
            fields = [field.strip().strip('"') for field in line.split('(', 1)[1].split(',')[:2]]
            return fields == [name, name]
        retained = [line for line in lines if not owns(line)]
        assert len(retained) < len(lines)
        aliases = work / 'equivalent.def'
        aliases.write_text(''.join(retained))
        equivalent = next(row for row in run(definition=aliases)['entries'] if row['entry'] == name)
        assert not equivalent['registered']
        assert equivalent['status'] == 'equivalent_present_abi_unchecked'
        assert equivalent['equivalent_present_entries'] == shared['equivalent_present_entries']
        bad = work / 'bad.json'
        bad.write_text(json.dumps(dict(checked_status=False, dispatch=[], references=[])))
        run(request_file=bad, success=False)
        bad.write_text(json.dumps(dict(checked_status=True, references=[],
                                       dispatch=[dict(prototype=1)] * 2)))
        run(request_file=bad, success=False)
    print(json.dumps(dict(controls=7, requests=len(current['entries']),
                          counts=current['counts'], admitted=0)))


if __name__ == '__main__':
    main()
