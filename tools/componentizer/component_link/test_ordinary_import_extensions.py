#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Ordinary compiled imports reuse the checked one-way input ABI rule."""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path
from test_compiled_argument_extensions import source


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool', type=Path, required=True)
    p.add_argument('--previous-tool', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    checks = []
    with tempfile.TemporaryDirectory(prefix='ordinary-import-extensions-') as tmp:
        w = Path(tmp)

        def run(argv):
            q = subprocess.run(list(map(str, argv)), capture_output=True, text=True)
            assert q.returncode == 0, (argv, q.stdout, q.stderr)
            assert 'ignoring invalid debug info' not in q.stderr
            return q

        def check(name, caller, provider, accepted, previous=False):
            d = w / name
            d.mkdir()
            for kind, text in [('caller', caller), ('provider', provider)]:
                (d / (kind + '.ll')).write_text(text)
                run(['llvm-as-18', d / (kind + '.ll'), '-o', d / (kind + '.bc')])
            tool = a.previous_tool if previous else a.tool
            q = subprocess.run(list(map(str, [tool.resolve(), '--replace-native', '--link', d / 'caller.bc',
                                              d / 'linked.bc', d / 'provider.bc'])),
                               capture_output=True, text=True)
            assert (q.returncode == 0) == accepted, (name, q.stdout, q.stderr)
            row = dict(case=name, accepted=accepted, diagnostic=(q.stdout + q.stderr).strip())
            if accepted:
                run(['opt-18', '-passes=verify', d / 'linked.bc', '-disable-output'])
                run(['llvm-diff-18', d / 'provider.bc', d / 'linked.bc', 'provider'])
                linked = run(['llvm-dis-18', d / 'linked.bc', '-o', '-']).stdout
                before_call = next(line.strip() for line in caller.splitlines() if 'call i64 @provider(' in line)
                assert before_call in linked, (name, 'caller operands or attributes changed')
                row['provider_body_equal'] = True
                row['caller_call_equal'] = True
            checks.append(row)

        for width in [1, 8, 16, 32, 63]:
            for ext in ['zeroext', 'signext']:
                c, b = source(width, ext)
                check(f'{width}-{ext}-before', c, b, False, True)
                check(f'{width}-{ext}', c, b, True)
        c, b = source(8, 'zeroext')
        # --replace-native resolves this declaration to the supplied real BPF
        # definition; it does not modify a retained native ABI or kfunc call.
        check('replace-native-import', c.replace('i8 zeroext)\n', 'i8 zeroext) section ".ksyms"\n'), b, True)
        cases = [
            ('opposite-extension', c, b.replace('i8 %value', 'i8 signext %value', 1)),
            ('provider-adds-precondition', c.replace('i8 zeroext', 'i8'), b.replace('i8 %value', 'i8 zeroext %value', 1)),
            ('result-contract', c.replace('i64 @provider', 'zeroext i64 @provider'), b),
            ('inreg', c.replace('i8 zeroext', 'i8 inreg zeroext'), b),
            ('pointer-contract', c.replace('@provider(ptr,', '@provider(ptr byref(i64),'), b),
            ('source-layout', c, b.replace('name: "payload", file: !1, size: 64', 'name: "payload", file: !1, size: 128')),
            ('source-width', c, b.replace('name: "value", size: 8', 'name: "value", size: 16')),
            ('missing-source', c.replace(' !dbg !14 !ebpfos.source.value-abi !13', ''), b),
            ('native-target', c.replace('"bpf"', '"x86_64-pc-linux-gnu"'), b.replace('"bpf"', '"x86_64-pc-linux-gnu"')),
            ('native-provider', c, b.replace('!dbg !15', 'section ".ksyms" !dbg !15')),
        ]
        for name, caller, provider in cases:
            check(name, caller, provider, False)
        full_c = c.replace('i8 zeroext', 'i64 zeroext').replace(' %narrow = trunc i64 %raw to i8', ' %narrow = add i64 %raw, 0').replace('name: "value", size: 8', 'name: "value", size: 64')
        full_b = b.replace('i8 %value', 'i64 %value').replace('%wide = zext i64 %value to i64', '%wide = add i64 %value, 0').replace('name: "value", size: 8', 'name: "value", size: 64')
        check('full-width-word', full_c, full_b, False)
    result = dict(controls=len(checks), kvm=False, failures=0, checks=checks)
    (a.out / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'checks'}))


if __name__ == '__main__':
    main()
