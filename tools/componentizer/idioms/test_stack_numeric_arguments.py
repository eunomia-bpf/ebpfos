#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Stack integer observations change value transport, never memory authority."""
import argparse
import json
from pathlib import Path
import re
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['before', 'after', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    commands = []
    def run(label, argv):
        argv = list(map(str, argv))
        p = subprocess.run(argv, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, rc=p.returncode,
                             stdout=p.stdout, stderr=p.stderr))
        (args.out/'commands.json').write_text(json.dumps(commands, indent=2))
        p.check_returncode()
        return p.stdout
    cases = []
    for bits, kind in [(8, 'unsigned char'), (16, 'unsigned short'),
                       (32, 'unsigned'), (64, 'unsigned long')]:
        for volatile in ['', 'volatile ']:
            cases.append((f'word{bits}'+('_volatile' if volatile else ''),
                f'struct local {{ void *other; {kind} flags; }};',
                f'{volatile}struct local s; s.flags=({kind})(unsigned long)p;'
                ' return observe((const void *)&s);', True))
    cases += [
        ('nested', 'struct inner {unsigned flags;};struct local {void *other;struct inner value;};',
         'struct local s; s.value.flags=(unsigned)(unsigned long)p;return observe(&s);', True),
        ('array', 'struct local {void *other;unsigned flags[2];};',
         'struct local s;s.flags[1]=(unsigned)(unsigned long)p;return observe(&s);', True),
        ('dynamic', 'struct local {unsigned flags[2];};extern unsigned dynamic_index;',
         'struct local s;s.flags[dynamic_index&1]=(unsigned)(unsigned long)p;return observe(&s);', False),
        ('pointer_field', 'struct local {unsigned flags;void *other;};',
         'struct local s;*(unsigned long *)&s.other=(unsigned long)p;return observe(&s);', False),
        ('partial_field', 'struct local {unsigned long flags;};',
         'struct local s;*(unsigned *)&s.flags=(unsigned)(unsigned long)p;return observe(&s);', False),
        ('padding', 'struct local {unsigned char flags;unsigned long tail;};',
         'struct local s;*(unsigned *)((char *)&s+4)=(unsigned)(unsigned long)p;return observe(&s);', False),
        ('const_field', 'struct local {const unsigned flags;};',
         'struct local s;*(unsigned *)&s.flags=(unsigned)(unsigned long)p;return observe(&s);', False),
        ('tagged_field', 'struct local {unsigned flags __attribute__((btf_decl_tag("owner")));};',
         'struct local s;s.flags=(unsigned)(unsigned long)p;return observe(&s);', False),
        ('bitfield', 'struct local {unsigned flags:3;};',
         'struct local s;s.flags=(unsigned)(unsigned long)p;return observe(&s);', False),
        ('union', 'union local {unsigned flags;void *other;};',
         'union local s;s.flags=(unsigned)(unsigned long)p;return observe(&s);', False),
        ('atomic', 'struct local {unsigned flags;};',
         'struct local s;__atomic_store_n(&s.flags,(unsigned)(unsigned long)p,0);return observe(&s);', False),
        ('outside', 'struct local {unsigned flags;};',
         'struct local s;*(unsigned *)((char *)&s+sizeof(s))=(unsigned)(unsigned long)p;return observe(&s);', False),
        ('direct_read', 'struct local {unsigned flags;};',
         'struct local s;s.flags=(unsigned)(unsigned long)p;return observe(&s)+*(unsigned *)p;', False),
    ]
    for name, declaration, body, expected in cases:
        source = args.out/(name+'.c')
        source.write_text(declaration+'\nextern unsigned long observe(const void *);\n'
                          'unsigned long worker(const void *p){'+body+'}\n')
        bc = args.out/(name+'.bc')
        run(name+'-source', ['clang-18', '-target', 'bpf', '-O1', '-g',
                             '-emit-llvm', '-c', source, '-o', bc])
        for arm, plugin in [('before', args.before), ('after', args.after)]:
            target = args.out/(name+'-'+arm+'.ll')
            run(name+'-'+arm, ['opt-18', '-load-pass-plugin='+str(plugin.resolve()),
                '-passes=ebpfos-scalar-arg-packets,verify', bc, '-S', '-o', target])
            ir = target.read_text()
            header = next(l for l in ir.splitlines() if l.startswith('define ') and '@worker(' in l)
            assert ('%scalar_tail' in header) == (expected and arm == 'after'), (name, arm, header)
            assert '__ebpfos_read_' not in ir, name
        # Missing source descriptions must not turn integer IR into evidence
        # that the source field is numeric or even part of the allocation.
        if expected:
            stripped = args.out/(name+'-stripped.bc')
            run(name+'-strip', ['opt-18', '-strip-debug', bc, '-o', stripped])
            ir = run(name+'-untyped', ['opt-18', '-load-pass-plugin='+str(args.after.resolve()),
                '-passes=ebpfos-scalar-arg-packets,verify', stripped, '-S', '-o', '-'])
            assert '%scalar_tail' not in ir
            original = run(name+'-ir', ['llvm-dis-18', bc, '-o', '-'])
            mutations = {
                'missing-local-layout': '\n'.join(line for line in original.splitlines()
                    if not ('call ' in line and ('@llvm.dbg.declare(' in line or '@llvm.dbg.assign(' in line))),
                'allocation-size-conflict': re.sub(r'alloca (%struct\.[^, ]+),',
                    r'alloca [2 x \1],', original, count=1),
                'partial-local-description': re.sub(
                    r'(@llvm.dbg.(?:declare|assign)\(metadata [^,]+, metadata ![0-9]+, metadata )!DIExpression\(\)',
                    r'\1!DIExpression(DW_OP_LLVM_fragment, 64, 8)', original),
            }
            for label, text in mutations.items():
                assert text != original, (name, label)
                path = args.out/(name+'-'+label+'.ll')
                path.write_text(text)
                ir = run(name+'-'+label, ['opt-18', '-load-pass-plugin='+str(args.after.resolve()),
                    '-passes=ebpfos-scalar-arg-packets,verify', path, '-S', '-o', '-'])
                assert '%scalar_tail' not in ir, (name, label)
    print(json.dumps(dict(status='PASS', source_cases=len(cases),
                          missing_source_controls=4*sum(c[-1] for c in cases),
                          no_pointer_authority=True)))


if __name__ == '__main__':
    main()
