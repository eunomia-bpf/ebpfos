#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Generic optimized-body C export controls; no Linux entry execution."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    args = parser.parse_args()
    tool = args.tool.resolve()
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        source = '''struct box { unsigned long value; };
static __attribute__((noinline)) unsigned long helper(unsigned long unused, struct box *b) {
    b->value = b->value * 13 + 17; return b->value;
}
unsigned long original(struct box *b) { return helper(42, b); }
'''
        def compile_body(text=source):
            (work / 'body.c').write_text(text)
            subprocess.run(['clang-18', '-O2', '-g', '-emit-llvm', '-c', work / 'body.c',
                            '-o', work / 'body.bc'], check=True, capture_output=True)
        compile_body()
        text = subprocess.check_output(['llvm-dis-18', work / 'body.bc', '-o', '-']).decode()
        base = 'NATIVE_FUNCTION(helper, helper, KF_DESTRUCTIVE)\n'
        checks = []
        def check(label, body=text, definition=base, requested='helper', exported=False, fail=False):
            (work / 'input.ll').write_text(body)
            (work / 'native.def').write_text(definition)
            (work / 'requests').write_text(requested + '\n')
            result = subprocess.run([tool, work / 'input.ll', work / 'native.def', work / 'requests',
                                     work / 'output.bc', work / 'fragment.def'], capture_output=True, text=True)
            if fail:
                assert result.returncode, (label, result.stdout, result.stderr)
            else:
                assert result.returncode == 0, (label, result.stderr)
                report = json.loads(result.stdout)
                assert report['exported'] == int(exported), (label, report)
                subprocess.run(['opt-18', '-passes=verify', '-disable-output', work / 'output.bc'],
                               check=True, capture_output=True)
            checks.append(label)
        check('C export of actual optimized one-argument body', exported=True)
        output = subprocess.check_output(['llvm-dis-18', work / 'output.bc', '-o', '-']).decode()
        def original_body(ir):
            start = ir.index('define internal fastcc')
            end = ir.index('\n}', start) + 2
            # Debug node numbering is serialization-dependent; compare code after stripping debug.
            return ir[start:end]
        for name in ('input.ll', 'output.bc'):
            subprocess.run(['opt-18', '-passes=strip', '-S', work / name, '-o', work / (name + '.stripped')],
                           check=True, capture_output=True)
        assert original_body((work / 'input.ll.stripped').read_text()) == original_body((work / 'output.bc.stripped').read_text())
        checks.append('original native body instructions unchanged')
        (work / 'driver.c').write_text('''struct box { unsigned long value; };
extern unsigned long original(struct box *);
extern unsigned long __ebpfos_native_abi_helper(struct box *);
int main(void) { for (unsigned long i=0;i<4096;i++) { struct box a={i},b={i};
 if (original(&a)!=__ebpfos_native_abi_helper(&b) || a.value!=b.value) return 1; } return 0; }
''')
        subprocess.run(['clang-18', work / 'output.bc', work / 'driver.c', '-o', work / 'differential'],
                       check=True, capture_output=True)
        subprocess.run([work / 'differential'], check=True)
        checks.append('4096 generic host result-and-store comparisons')
        check('live source argument contract remapped', definition=base+'NATIVE_ARG(helper, 1, "__nonnull")\n', exported=True)
        assert 'NATIVE_ARG(__ebpfos_native_abi_helper, 0, "__nonnull")' in (work / 'fragment.def').read_text()
        check('erased contracted formal refuses', definition=base+'NATIVE_ARG(helper, 0, "__scalar")\n')
        check('undeclared request refuses', requested='absent')
        check('missing member body refuses', definition=base+'NATIVE_FUNCTION(absent, absent, KF_DESTRUCTIVE)\n', requested='absent')
        check('missing debug formal refuses', body='\n'.join(line for line in text.splitlines() if '@llvm.dbg.value(' not in line or line.startswith('declare ')))
        check('ambiguous formal refuses', body=text.replace('arg: 2,', 'arg: 1,'))
        check('C body without optimized signature refuses', body=text.replace('fastcc', 'ccc'))
        check('retained integer width must match physical return', body=text.replace('size: 64, encoding: DW_ATE_unsigned', 'size: 32, encoding: DW_ATE_unsigned'))
        check('symbol collision refuses', body=text+'\ndeclare i64 @__ebpfos_native_abi_helper(ptr)\n', fail=True)
        compile_body(source.replace('unsigned long unused', 'struct box *unused').replace('helper(42, b)', 'helper(0, b)'))
        pointer = subprocess.check_output(['llvm-dis-18', work / 'body.bc', '-o', '-']).decode()
        check('erased pointer capability refuses', body=pointer)
        print(json.dumps({'controls': len(checks), 'host_cases': 4096, 'status': 'PASS', 'checks': checks}, indent=2))


if __name__ == '__main__':
    main()
