"""Source-closure provider order, rejections and private BPF definitions."""
import argparse
from pathlib import Path
import subprocess

from tools.aot.elf import btf_types

SOURCES = {
    'root': 'extern long a(long);\n'
            '__attribute__((section("component/root"))) long root(long x){return a(x);}\n',
    'a': 'extern long b(long);\n'
         '__attribute__((section("component/a"))) long a(long x){return b(x)+1;}\n',
    'b': 'long b(long x){return x*2;}\n',
    'cycle': 'extern long a(long);\nlong b(long x){return a(x-1)*2;}\n',
    'other': 'long b(long x){return x*3;}\n',
    'direct': 'extern long b(long);\nlong direct(long x){return b(x);}\n',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--imports', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    work = args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    for name, text in SOURCES.items():
        (work/(name+'.c')).write_text(text)
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-S',
                        '-c', work/(name+'.c'), '-o', work/(name+'.ll')], check=True)

    def link(name, *inputs, options=('--source-closure',), accepted=True):
        output = work/(name+'-linked.bc')
        result = subprocess.run([args.imports, *options, work/(inputs[0]+'.ll'), output,
                                 *(work/(i+'.ll') for i in inputs[1:])],
                                capture_output=True, text=True)
        assert (result.returncode == 0) == accepted, (name, result.returncode, result.stderr)
        if not accepted:
            return result.stderr
        return subprocess.run(['llvm-dis-18', output, '-o', '-'], check=True,
                              capture_output=True, text=True).stdout

    # A imports B, and B is given first: B's body must still be linked.
    linked = link('order', 'root', 'b', 'a')
    assert 'define internal i64 @b(' in linked, linked
    assert not any(line.startswith('declare') and '@b(' in line for line in linked.splitlines()), linked
    print('transitive_order: b linked after a')
    # An internalized provider body leaves its entry section; the root keeps its own.
    assert any(line.startswith('define internal i64 @a(') and 'section ".text"' in line
               for line in linked.splitlines()), linked
    assert 'section "component/root"' in linked, linked
    obj = work/'order.o'
    subprocess.run(['llc-18', '-filetype=obj', work/'order-linked.bc', '-o', obj], check=True)
    linkage = {t['name']: t['count'] for t in btf_types(obj).values() if t['kind'] == 12}
    assert linkage == {'root': 1, 'a': 0, 'b': 0}, linkage
    print('component_section: a moved to .text')
    assert 'cyclic source provider dependencies' in link('cycle', 'root', 'a', 'cycle', accepted=False)
    print('provider_cycle: rejected')
    # Only the intermediate provider a imports b; the root never names it.
    assert 'ambiguous compiled provider: b' in link('ambiguous', 'root', 'a', 'b', 'other', accepted=False)
    print('intermediate_ambiguity: rejected')

    # A direct C call may bind a private fastcc BPF definition only with both
    # flags, and only while the definition's address does not escape.
    ir = (work/'b.ll').read_text()
    signature = ir.split('distinct !DISubprogram(name: "b"', 1)[1].split('type: ', 1)[1].split(',', 1)[0]
    fast = ir.replace('define dso_local i64 @b(', 'define dso_local fastcc i64 @b(', 1)
    fast = fast.replace(' {\n', ' !ebpfos.source.value-abi !900 {\n', 1) + '!900 = !{' + signature + '}\n'
    (work/'fast.ll').write_text(fast)
    (work/'escape.ll').write_text(fast.replace('define dso_local fastcc', '@escape = global ptr @b\n'
                                               'define dso_local fastcc', 1))
    caller = (work/'direct.ll').read_text()
    declaration = caller.split('declare !dbg ', 1)[1].split(' ', 1)[0]
    callee = caller.split(declaration + ' = !DISubprogram(name: "b"', 1)[1].split('type: ', 1)[1].split(',', 1)[0]
    caller = caller.replace('declare !dbg ' + declaration,
                            'declare !dbg ' + declaration + ' !ebpfos.source.value-abi !900', 1)
    (work/'direct.ll').write_text(caller + '!900 = !{' + callee + '}\n')
    flags = ('--source-closure', '--replace-native')
    linked = link('private', 'direct', 'fast', options=flags)
    assert 'define internal fastcc i64 @b(' in linked and 'call fastcc i64 @b(' in linked, linked
    message = link('escaped', 'direct', 'escape', options=flags, accepted=False)
    assert 'incompatible logical source prototype: b' in message, message
    print('private_fastcc: accepted, rejected after escape')


if __name__ == '__main__':
    main()
