#!/usr/bin/env python3
"""Check used-field layout proofs against real native ELF BTF."""
import argparse
import ctypes
import gzip
import json
import os
import re
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--before', type=Path)
    parser.add_argument('--plugin', type=Path)
    parser.add_argument('--register', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    def run(label, command, expected=0, env=None):
        command = list(map(str, command))
        result = subprocess.run(command, capture_output=True, env=env)
        (out / (label + '.json.gz')).write_bytes(gzip.compress(json.dumps(dict(
            argv=command, rc=result.returncode, stdout=result.stdout.decode(),
            stderr=result.stderr.decode())).encode()))
        assert result.returncode == expected, (label, result.stderr.decode())

    native = '''struct child {long stable;char flag;};
struct object {long value;struct child child;char tail;};
int root(struct object *o,int index){return o?o->value+index:0;}
int root_const(const struct object *o,int index){return o?o->value+index:0;}
int main(void){return 0;}
'''
    (out / 'native.c').write_text(native)
    run('native', ['clang-18', '-g', '-O1', '-fno-eliminate-unused-debug-types',
                   '-fno-pie', '-no-pie', out / 'native.c', '-o', out / 'native'])
    run('btf', ['pahole', '-J', out / 'native'])
    source = '''struct child {long stable;char flag;char added;};
struct object {long value;struct child child;char tail;};
extern void unknown(struct object *);extern int unknown_bits(unsigned long);extern void *escape;
__attribute__((noinline)) long read_field(const long *p){return *p;}
__attribute__((noinline)) int read_byte(const char *p){return *p;}
__attribute__((noinline)) long read_next(const long *p){return p[1];}
__attribute__((noinline)) int escape_field(void *p){escape=p;return 0;}
int root(struct object *o,int index){BODY}
'''
    cases = [
        ('scalar-read', 'return o->value;', True),
        ('nested-read', 'return o->child.stable;', True),
        ('nested-byte', 'return o->child.flag;', True),
        ('scalar-write', 'o->value=index;return index;', True),
        ('nested-write', 'o->child.flag=index;return index;', True),
        ('nullable', 'if(!o)return -1;return o->child.stable;', True),
        ('volatile-read', 'return *(volatile long*)&o->child.stable;', True),
        ('added-field', 'return o->child.added;', False),
        ('added-field-write', 'o->child.added=index;return index;', False),
        ('dynamic-offset', 'return ((volatile char*)o)[index];', False),
        ('out-of-object', 'return ((volatile char*)o)[sizeof(*o)];', False),
        ('bulk-read', 'return __builtin_memcmp(o,o+1,sizeof(*o));', False),
        ('bulk-write', '__builtin_memset(o,0,sizeof(*o));return 0;', False),
        ('pointer-escape', 'escape=o;return o->value;', False),
        ('unknown-call', 'unknown(o);return o->value;', False),
        ('integer-address', 'return (unsigned long)o+o->value;', True),
        ('integer-address-only', 'return (unsigned long)o;', True),
        ('interior-address', 'return (unsigned long)&o->child.flag;', False),
        ('integer-rebuild', 'return *(volatile long*)((unsigned long)o+index);', False),
        ('integer-unknown-call', 'return unknown_bits((unsigned long)o);', False),
        ('renamed-field', 'return o->renamed;', False),
        ('changed-signedness', 'return o->value;', False),
        ('changed-offset', 'return o->value;', False),
        ('changed-extent', 'return o->value;', True),
        ('grown-tail-write', 'o->value=index;return index;', True),
        ('grown-tail-access', 'return o->more;', False),
        ('shrunk-tail-read', 'return o->value;', True),
        ('shrunk-tail-write', 'o->value=index;return index;', True),
        ('shrunk-source-overrun', 'return ((volatile char*)o)[sizeof(*o)];', False),
        ('cross-field-store', '*(volatile __int128*)o=index;return index;', False),
        ('bitfield-storage', 'return o->child.flag;', False),
        ('union-storage', 'return o->child.flag;', False),
        ('pointer-load', 'return *(volatile long**)&o->value!=0;', False),
        ('const-read', 'return o->child.stable;', True),
        ('const-added-field', 'return o->child.added;', False),
        ('const-qualifier-mismatch', 'return o->child.stable;', False),
        ('defined-reader', 'return read_field(&o->child.stable);', True),
        ('defined-byte-reader', 'return read_byte(&o->child.flag);', True),
        ('defined-two-fields', 'return read_field(&o->value)+read_field(&o->child.stable);', True),
        ('defined-added-field', 'return read_byte(&o->child.added);', False),
        ('defined-other-field', 'return read_next(&o->child.stable);', False),
        ('defined-escape', 'return escape_field(o)+o->value;', False),
    ]
    (out / 'members').write_text('root\n')
    checks = []
    host_pairs = 0
    for name, body, accepted in cases:
        text = source.replace('BODY', body)
        function = 'root_const' if name.startswith('const-') else 'root'
        if function == 'root_const':
            text = text.replace('int root(struct object *o', 'int root_const(const struct object *o')
            if name == 'const-qualifier-mismatch':
                text = text.replace('const struct object *o', 'volatile struct object *o')
        (out / 'members').write_text(function + '\n')
        if name == 'renamed-field':
            text = text.replace('long value;', 'long renamed;')
        elif name == 'changed-signedness':
            text = text.replace('long value;', 'unsigned long value;')
        elif name == 'changed-offset':
            text = text.replace('long value;struct child child;', 'struct child child;long value;')
        elif name in ['changed-extent', 'grown-tail-write', 'grown-tail-access']:
            text = text.replace('char tail;', 'char tail;long more;')
        elif name.startswith('shrunk-'):
            text = text.replace('char tail;', '')
        elif name == 'bitfield-storage':
            text = text.replace('char flag;char added;', 'unsigned char flag:1;unsigned char added:1;')
        elif name == 'union-storage':
            text = text.replace('struct child', 'union child')
        path = out / (name + '.c')
        path.write_text(text)
        run(name + '-compile', ['clang-18', '-g', '-O1', '-fPIC', '-fno-eliminate-unused-debug-types',
                               '-emit-llvm', '-c', path, '-o', out / (name + '.bc')])
        original = (out / (name + '.bc')).read_bytes()
        arms = [('after', args.tool, accepted)]
        if args.before:
            arms.insert(0, ('before', args.before, False))
        for arm, tool, expected in arms:
            report = out / (name + '-' + arm + '.json')
            run(name + '-' + arm, [tool.resolve(), out / (name + '.bc'), out / 'native',
                                  out / 'members', report], 0 if expected else 6)
            value = json.loads(report.read_text())
            checks.append(dict(control=name, arm=arm, compatible=value['compatible'],
                               expected=int(expected), status=value['functions'][0]['status']))
        if args.plugin:
            run(name + '-object-contract', ['opt-18', '-load-pass-plugin', args.plugin.resolve(),
                 '-passes=ebpfos-btf-native-object-arguments', out / (name + '.bc'),
                 '-S', '-o', out / (name + '-contract.ll')],
                env=dict(os.environ, EBPFOS_TYPE_BTF=str(out / 'native')))
            definition = next(line for line in (out / (name + '-contract.ll')).read_text().splitlines()
                              if re.match(r'define .*@' + function + r'\(', line))
            typed = '"ebpfos.typed.object"' in definition
            expected = accepted and name not in ['scalar-write', 'nested-write', 'volatile-read',
                'integer-address', 'integer-address-only', 'changed-extent',
                'grown-tail-write', 'shrunk-tail-read', 'shrunk-tail-write']
            assert typed == expected, (name, definition, expected)
            checks.append(dict(control=name, arm='object-contract', compatible=int(typed),
                               expected=int(expected), status='typed' if typed else 'unchanged'))
        assert (out / (name + '.bc')).read_bytes() == original
        if args.register:
            # Preserve the logical source prototype while reconciling only
            # its physical pointer description; executable IR must stay exact.
            ir = subprocess.check_output(['llvm-dis-18', out / (name + '.bc'), '-o', '-'], text=True)
            header = next(line for line in ir.splitlines()
                          if line.startswith('define ') and '@' + function + '(' in line)
            scope = re.search(r'!dbg !(\d+)', header)[1]
            node = next(line for line in ir.splitlines() if line.startswith('!' + scope + ' ='))
            signature = re.search(r'type: !(\d+)', node)[1]
            ir = ir.replace(header, header.replace(' {', ' !ebpfos.source.value-abi !99999 {'))
            ir += '\n!99999 = !{!' + signature + '}\n'
            (out / (name + '-source.ll')).write_text(ir)
            run(name + '-source', ['llvm-as-18', out / (name + '-source.ll'), '-o',
                                   out / (name + '-source.bc')])
            run(name + '-register', [args.register.resolve(), out / (name + '-source.bc'),
                 out / 'native', out / 'members', out / (name + '-register.bc'),
                 out / (name + '-register.json')])
            run(name + '-unchanged-body', ['llvm-diff-18', out / (name + '-source.bc'),
                                           out / (name + '-register.bc')])
            result = json.loads((out / (name + '-register.json')).read_text())[0]
            assert bool(result['native_pointees_restored']) == accepted, (name, result)
            run(name + '-register-abi', [args.tool.resolve(), out / (name + '-register.bc'),
                 out / 'native', out / 'members', out / (name + '-register-abi.json')],
                0 if accepted else 6)
            checks.append(dict(control=name, arm='physical-pointer', compatible=int(accepted),
                               expected=int(accepted), status=result['status']))
        if name in ['integer-address', 'integer-address-only']:
            oracle = out / (name + '-oracle.c')
            oracle.write_text(native.split('int root(')[0] +
                              'int root(struct object *o,int index){' + body + '}\n')
            support = out / 'host-support.c'
            support.write_text('void *escape;void unknown(void *p){}'
                               'int unknown_bits(unsigned long v){return v;}\n')
            run(name + '-oracle', ['clang-18', '-O1', '-shared', '-fPIC',
                                  oracle, '-o', out / (name + '-oracle.so')])
            run(name + '-host', ['clang-18', '-O1', '-shared', '-fPIC',
                                out / (name + '.bc'), support, '-o', out / (name + '-host.so')])
            functions = [ctypes.CDLL(str(out / (name + suffix))).root
                         for suffix in ['-oracle.so', '-host.so']]
            for function in functions:
                function.argtypes = [ctypes.c_void_p, ctypes.c_int]
                function.restype = ctypes.c_int
            for seed in range(32):
                memory = (ctypes.c_uint64 * 4)(*(seed * 71 + i * 0x101010101010101
                                               for i in range(4)))
                for index in [-2147483648, -2, -1, 0, 1, 7, 31, 2147483647]:
                    before = bytes(memory)
                    assert functions[0](memory, index) == functions[1](memory, index)
                    assert bytes(memory) == before
                    host_pairs += 1
            if name == 'integer-address-only':
                assert functions[0](None, 0) == functions[1](None, 0) == 0
                host_pairs += 1
    (out / 'summary.json.gz').write_bytes(gzip.compress(json.dumps(checks).encode()))
    (out / 'host-differential.json.gz').write_bytes(gzip.compress(json.dumps(dict(
        pairs=host_pairs, differences=0, writes=0, execution='host native ABI only')).encode()))
    print(f'used fields: {len(checks)} CLI controls pass; input bitcode unchanged')
    print(f'host native ABI: {host_pairs} result/state pairs match; not BPF execution')


if __name__ == '__main__':
    main()
