#!/usr/bin/env python3
"""Scoped control-register MC/ABI checks; one KVM family owns execution."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(); out = args.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    rows = []
    cases = [('cr0', 'movq $0,%cr0', 'i64', True, True, True),
             ('cr4', 'movq $0,%cr4', 'i64', True, True, True),
             ('cr3', 'movq $0,%cr3', 'i64', True, True, False),
             ('cr2', 'movq $0,%cr2', 'i64', True, True, False),
             ('cr8', 'movq $0,%cr8', 'i64', True, True, False),
             ('narrow', 'movq $0,%cr4', 'i32', True, True, False),
             ('prefix', '.byte 0x66;movq $0,%cr4', 'i64', True, True, True),
             ('missing', 'movq $0,%cr4', 'i64', True, False, False),
             ('nonvolatile', 'movq $0,%cr4', 'i64', False, True, False)]
    for name, body, width, sideeffect, binding, expected in cases:
        source = f'''target triple="x86_64-pc-linux-gnu"
define {width} @probe({width} %v) {{
 %x=call {width} asm {'sideeffect ' if sideeffect else ''}"{body}",
 "=r,0,~{{memory}},~{{dirflag}},~{{fpsr}},~{{flags}}"({width} %v)
 ret {width} %x
}}
'''
        if binding:
            source += '!ebpfos.koperation.bindings=!{!0,!1}\n!0=!{!"write_cr0",i32 101}\n!1=!{!"write_cr4",i32 102}\n'
        inp = out / (name + '.ll'); lowered = out / (name + '.out.ll'); inp.write_text(source)
        argv = ['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()),
                '-passes=p-x86-lower,verify', '-S', str(inp), '-o', str(lowered)]
        run = subprocess.run(argv, capture_output=True)
        (out / (name + '.log.gz')).write_bytes(gzip.compress(run.stdout + run.stderr))
        assert run.returncode == 0, (name, run.stderr.decode())
        text = lowered.read_text(); actual = '!ebpfos.koperation.func' in text
        assert actual == expected, (name, text)
        if actual:
            assert 'asm_exc_general_protection' in text and 'exc_general_protection' in text
            assert 'exc_invalid_op' not in text and 'unreachable' not in text
            assert 'ret i64 %v' in text, text
        else:
            assert body in text and 'asm_exc_general_protection' not in text, text
        rows.append(dict(control=name, lowered=actual, expected=expected, argv=argv))
    (out / 'rows.json').write_text(json.dumps(rows, indent=2) + '\n')
    print('PASS nine control-write MC/ABI checks; placeholder descriptors never loaded')


if __name__ == '__main__':
    main()
