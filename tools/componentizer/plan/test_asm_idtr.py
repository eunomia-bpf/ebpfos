#!/usr/bin/env python3
"""IDTR MC, fixed memory-span and hardware-dependency host controls."""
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
    cases = [('load', 'lidt $0', False, True, True, True),
             ('store', 'sidt $0', True, True, True, True),
             ('load-prefix', '.byte 0x66;lidt $0', False, True, True, True),
             ('store-prefix', '.byte 0x66;sidt $0', True, True, True, True),
             ('missing', 'lidt $0', False, True, False, False),
             ('nonvolatile', 'lidt $0', False, False, True, False),
             ('lock', '.byte 0xf0;lidt $0', False, True, True, False),
             ('address-size', '.byte 0x67;sidt $0', True, True, True, False)]
    cases += [('gdtr-store', 'sgdt $0', True, True, True, True),
              ('gdtr-prefix', '.byte 0x66;sgdt $0', True, True, True, True),
              ('gdtr-missing', 'sgdt $0', True, True, False, False),
              ('gdtr-lock', '.byte 0xf0;sgdt $0', True, True, True, False),
              ('gdtr-address-size', '.byte 0x67;sgdt $0', True, True, True, False)]
    cases += [('gdtr-load', 'lgdt $0', False, True, True, True),
              ('gdtr-load-prefix', '.byte 0x66;lgdt $0', False, True, True, True),
              ('gdtr-load-missing', 'lgdt $0', False, True, False, False),
              ('gdtr-load-nonvolatile', 'lgdt $0', False, False, True, False),
              ('gdtr-load-lock', '.byte 0xf0;lgdt $0', False, True, True, False),
              ('gdtr-load-address-size', '.byte 0x67;lgdt $0', False, True, True, False)]
    for name, body, storing, sideeffect, binding, expected in cases:
        source = f'''target triple="x86_64-pc-linux-gnu"
define void @probe(ptr %p) {{
 call void asm {'sideeffect ' if sideeffect else ''}"{body}",
 "{'=' if storing else ''}*m,~{{memory}},~{{dirflag}},~{{fpsr}},~{{flags}}"(ptr elementtype([10 x i8]) %p)
 ret void
}}
'''
        if binding:
            source += '!ebpfos.koperation.bindings=!{!0,!1,!2,!3}\n!0=!{!"lidt64",i32 101}\n!1=!{!"sidt64",i32 102}\n!2=!{!"sgdt64",i32 103}\n!3=!{!"lgdt64",i32 104}\n'
        inp = out / (name + '.ll'); lowered = out / (name + '.out.ll'); inp.write_text(source)
        argv = ['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()),
                '-passes=p-x86-lower,verify', '-S', str(inp), '-o', str(lowered)]
        run = subprocess.run(argv, capture_output=True)
        (out / (name + '.log.gz')).write_bytes(gzip.compress(run.stdout + run.stderr))
        assert run.returncode == 0, (name, run.stderr.decode())
        text = lowered.read_text(); actual = '!ebpfos.koperation.func' in text
        assert actual == expected, (name, text)
        if actual:
            assert '!ebpfos.koperation.memory' in text and 'i32 10' in text, text
            assert 'i1 ' + str(storing).lower() in text, text
            for handler in ('asm_exc_general_protection', 'exc_general_protection',
                            'asm_exc_page_fault', 'exc_page_fault'):
                assert handler in text, (name, handler)
            assert 'unreachable' not in text and 'exc_invalid_op' not in text
        else:
            assert body in text and 'exc_general_protection' not in text, text
        rows.append(dict(control=name, lowered=actual, expected=expected, writes_memory=storing))
    (out / 'rows.json').write_text(json.dumps(rows, indent=2) + '\n')
    print('PASS',len(rows),'descriptor MC/span/event controls; placeholder descriptors never loaded')


if __name__ == '__main__':
    main()
