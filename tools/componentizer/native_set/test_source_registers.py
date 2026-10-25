#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Complete native source-register exports and unchanged-body controls."""
import argparse
import json
from pathlib import Path
import re
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    work = args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    source = '''struct box { unsigned long value; };
static __attribute__((noinline)) unsigned long helper(void *unused, unsigned long pad,
    struct box *b, unsigned long x, unsigned long dead) {
 b->value = b->value * 13 + x; return b->value ^ (x >> 11);
}
unsigned long original(struct box *b, unsigned long x) { return helper(0, 47, b, x, 91); }
'''
    (work/'body.c').write_text(source)
    subprocess.run(['clang-18', '-O2', '-g', '-emit-llvm', '-c', work/'body.c',
                    '-o', work/'body.bc'], check=True, capture_output=True)
    ir = subprocess.check_output(['llvm-dis-18', work/'body.bc', '-o', '-'], text=True)
    base = 'NATIVE_FUNCTION(helper, helper, KF_DESTRUCTIVE)\n'
    checks = []
    def check(label, text=ir, catalog=base, exported=False, fail=False):
        (work/'input.ll').write_text(text)
        (work/'catalog.def').write_text(catalog)
        (work/'requests').write_text('helper\n')
        result = subprocess.run([args.tool.resolve(), work/'input.ll', work/'catalog.def',
            '--source-interfaces='+str(work/'requests'), work/'output.bc', work/'output.def'],
            capture_output=True, text=True)
        if fail:
            assert result.returncode, label
        else:
            assert result.returncode == 0, (label, result.stderr)
            assert json.loads(result.stdout)['exported'] == int(exported), (label, result.stdout)
            subprocess.run(['opt-18', '-passes=verify', '-disable-output', work/'output.bc'],
                           check=True, capture_output=True)
        checks.append(label)

    check('all five source slots restored without missing-value operands', exported=True)
    (work/'complete.bc').write_bytes((work/'output.bc').read_bytes())
    subprocess.run(['llvm-diff-18', work/'body.bc', work/'complete.bc', 'helper', 'original'],
                   check=True, capture_output=True)
    checks.append('original body and original caller instructions unchanged')
    complete = subprocess.check_output(['llvm-dis-18', work/'complete.bc', '-o', '-'], text=True)
    entry = next(line for line in complete.splitlines()
                 if line.startswith('define ') and '@__ebpfos_native_source_abi_helper(' in line)
    assert len(entry.split('(', 1)[1].split(')', 1)[0].split(',')) == 5, entry
    check('explicit argument contract refuses', catalog=base+'NATIVE_ARG(helper, 2, "arg:trusted")\n')
    check('erased argument contract refuses', catalog=base+'NATIVE_ARG(helper, 0, "arg:nullable")\n')
    check('erased pointer lifetime flags refuse', catalog=base.replace('KF_DESTRUCTIVE', 'KF_RELEASE'))
    check('implicit kfunc formal-name contract refuses translation',
          text=ir.replace('!DILocalVariable(name: "b",', '!DILocalVariable(name: "b__ign",'))
    check('non-Linux target refuses', text=ir.replace('x86_64-pc-linux-gnu', 'x86_64-pc-windows-msvc'))
    check('non-x86 target refuses', text=ir.replace('x86_64-pc-linux-gnu', 'aarch64-unknown-linux-gnu'))
    check('missing live-formal mapping refuses', text='\n'.join(line for line in ir.splitlines()
          if '@llvm.dbg.value(' not in line or line.startswith('declare ')))
    check('special live argument ABI refuses', text=re.sub(
        r'(define internal fastcc i64 @helper\()ptr', r'\1ptr inreg', ir))
    scope = next(line for line in ir.splitlines() if 'distinct !DISubprogram(name: "helper",' in line)
    annotated = ir.replace(scope, scope[:-1]+', annotations: !99991)')
    annotated += '\n!99990 = !{!"btf_decl_tag", !"context_require:lock"}\n!99991 = !{!99990}\n'
    check('source context contracts refuse reindexing', text=annotated)
    check('expiring native text refuses', text=re.sub(
        r'(^define [^\n]*@helper\([^\n]*)( !dbg)', r'\1 section ".init.text"\2', ir, flags=re.M))
    check('helper name collision refuses', text=ir+'\ndeclare i64 @__ebpfos_native_source_abi_helper()\n', fail=True)
    driver = '''#include <stdio.h>
struct box { unsigned long value; };
extern unsigned long original(struct box *, unsigned long);
extern unsigned long __ebpfos_native_source_abi_helper(void *, unsigned long, struct box *, unsigned long, unsigned long);
int main(void) { unsigned long mismatches=0;
 for(unsigned long i=0;i<8192;i++) {
  unsigned long x=i*0x9e3779b97f4a7c15UL; struct box a={x^i},b=a,marker={~x};
  unsigned long left=original(&a,x),right=__ebpfos_native_source_abi_helper(&marker,x^47,&b,x,~x);
  mismatches += left!=right || a.value!=b.value || marker.value!=~x;
 }
 printf("cases,mismatches\\n8192,%lu\\n",mismatches); return !!mismatches;
}
'''
    (work/'driver.c').write_text(driver)
    binary = work/'compare'
    subprocess.run(['clang-18', '-O2', '-static', work/'complete.bc', work/'driver.c', '-o', binary],
                   check=True, capture_output=True)
    result = subprocess.run([binary], check=True, capture_output=True, text=True)
    (work/'host.csv').write_text(result.stdout)
    checks.append('8192 host return and complete-state comparisons')
    print(json.dumps(dict(status='PASS', controls=len(checks), checks=checks,
                          host_cases=8192, binary=str(binary))))


if __name__ == '__main__':
    main()
