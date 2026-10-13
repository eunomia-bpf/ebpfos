#!/usr/bin/env python3
"""Scoped host controls using the actual configured source-prototype capture.

No guest execution or original-body admission is claimed. Missing code and
array-decayed pointers must remain preparation failures.
"""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('selector', 'plan', 'base-def', 'inline-capture', 'image',
                 'inline-btf', 'source-btf'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        def select(source, elf):
            command = [args.selector, args.plan, args.base_def, args.inline_capture,
                       args.image, elf, args.inline_btf, Path(directory) / 'native.def']
            if source:
                command.append(args.source_btf)
            result = subprocess.run(list(map(str, command)), capture_output=True,
                                    text=True, check=True)
            return {row['function']: row for row in json.loads(result.stdout)['entries']}
        baseline = select(False, args.image)
        candidate = select(True, args.image)
        missing_body = select(True, args.source_btf)
        changed = {name for name in candidate if baseline[name]['status'] != candidate[name]['status']}
        assert changed == {'write_ibpb', 'clear_bhb_loop', 'nop_func'}, changed
        for name in changed:
            assert candidate[name]['source_prototype']
            assert missing_body[name]['status'] == 'failed'
            assert missing_body[name]['reason'] == 'missing original executable symbol'
        for name in ('rdmsr_safe_regs', 'wrmsr_safe_regs'):
            assert candidate[name]['status'] == 'failed'
            assert candidate[name]['reason'] == 'assembly pointer extent has no source contract'
        assert candidate['memcpy']['status'] == 'failed'
        assert 'extent' in candidate['memcpy']['reason']
        print('PASS: three source prototypes; missing bodies and array-decayed extents refuse')


if __name__ == '__main__':
    main()
