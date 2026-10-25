#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check object requirements first exposed by linked compiled consumers."""
import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv, env=None):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, env=env)
        commands.append(dict(label=label, argv=argv, rc=result.returncode))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        (out / (label + '.log')).write_bytes(result.stdout + result.stderr)
        result.check_returncode()
        return result.stdout.decode()

    shapes = '''struct item { long value; struct item *next; };
struct enclosing { long prefix; struct item member; };
struct scalar { long value; };
'''
    (out / 'image.c').write_text(shapes + '''
long item_type(struct item *p) { return p->value; }
long enclosing_type(struct enclosing *p) { return p->prefix; }
long scalar_type(struct scalar *p) { return p->value; }
''')
    run('image', ['clang-18', '-target', 'bpf', '-O1', '-g', '-c',
                  out / 'image.c', '-o', out / 'image.o'])
    nonnull = '__attribute__((btf_decl_tag("arg:nonnull")))'
    untrusted = '__attribute__((btf_decl_tag("arg:untrusted")))'
    consumer = '''__attribute__((noinline)) long consume(struct item *p
__attribute__((btf_decl_tag("arg:trusted")))) { return p->value; }
'''
    cases = [
        ('direct', f'long root(struct item *p {nonnull}) {{ return consume(p); }}', True),
        ('guarded', 'long root(struct item *p) { return p ? consume(p) : 0; }', True),
        ('member', f'long root(struct enclosing *p {nonnull}) {{ return consume(&p->member); }}', True),
        ('guarded-member', 'long root(struct enclosing *p) { return p ? consume(&p->member) : 0; }', True),
        ('transitive', f'''__attribute__((noinline)) long middle(struct item *p {nonnull}) {{ return consume(p); }}
long root(struct item *p {nonnull}) {{ return middle(p); }}''', True),
        ('loaded', f'''long root(struct item *p {nonnull}) {{
struct item *next=p->next; return next ? consume(next) : 0; }}''', False),
        ('explicit', f'long root(struct item *p {nonnull} {untrusted}) {{ return consume(p); }}', False),
        ('dynamic', f'long root(struct item *p {nonnull},long n) {{ return consume(p+n); }}', False),
        ('unknown-contract', f'long root(struct item *p {nonnull}) {{ return consume(p); }}', False),
        ('different-layout', f'long root(struct item *p {nonnull}) {{ return consume(p); }}', False),
    ]
    rows = []
    env = dict(os.environ, EBPFOS_TYPE_BTF=str(out / 'image.o'))
    env.pop('EBPFOS_NATIVE_SET', None)
    plugin = '-load-pass-plugin=' + str(args.plugin.resolve())
    for name, body, expected in cases:
        folder = out / name
        folder.mkdir(exist_ok=True)
        source = shapes + consumer + body + '\n'
        if name == 'unknown-contract':
            source = source.replace('btf_decl_tag("arg:trusted")',
                                    'btf_decl_tag("arg:trusted"),btf_decl_tag("arg:ctx")')
        if name == 'different-layout':
            source = source.replace('long value; struct item *next;',
                                    'long value; struct item *next; long extra;')
        (folder / 'source.c').write_text(source)
        run(name + '-source', ['clang-18', '-target', 'bpf', '-O1', '-fno-inline',
                              '-g', '-emit-llvm', '-c', folder / 'source.c',
                              '-o', folder / 'before.bc'])
        run(name + '-pass', ['opt-18', plugin,
                            '-passes=ebpfos-component-subprograms,verify',
                            folder / 'before.bc', '-o', folder / 'after.bc'], env)
        run(name + '-codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v4', '-filetype=obj',
                               folder / 'after.bc', '-o', folder / 'after.o'])
        types = btf_types(folder / 'after.o')

        def function_name(value):
            if value.startswith('__wk_btf_'):
                return bytes.fromhex(value[len('__wk_btf_'):]).decode()
            return value

        names = {i: function_name(t['name']) for i, t in types.items() if t['kind'] == 12}
        tags = {(names.get(t['target']), t['name'], struct.unpack('<i', t['payload'])[0])
                for t in types.values() if t['kind'] == 17}
        actual = ('root', 'arg:trusted', 0) in tags
        assert actual == expected, (name, tags)
        if name.startswith('guarded'):
            assert ('root', 'arg:nullable', 0) in tags, (name, tags)
        if name in {'direct', 'member', 'transitive'}:
            assert ('root', 'arg:nullable', 0) not in tags, (name, tags)
        if name == 'explicit':
            assert ('root', 'arg:untrusted', 0) in tags
            assert ('root', 'arg:nonnull', 0) in tags
        if name == 'transitive':
            assert ('middle', 'arg:trusted', 0) in tags
        run(name + '-instructions', ['llvm-diff-18', folder / 'before.bc', folder / 'after.bc'])
        run(name + '-repeat', ['opt-18', plugin,
                              '-passes=ebpfos-component-subprograms,verify',
                              folder / 'after.bc', '-o', folder / 'repeat.bc'], env)
        run(name + '-repeat-diff', ['llvm-diff-18', folder / 'after.bc', folder / 'repeat.bc'])
        rows.append(dict(case=name, expected_trusted=expected, actual_trusted=actual,
                         original_instructions_equal=True))
    (out / 'controls.json').write_text(json.dumps(rows, indent=2) + '\n')
    print(json.dumps(dict(controls=len(rows), passed=len(rows))))


if __name__ == '__main__':
    main()
