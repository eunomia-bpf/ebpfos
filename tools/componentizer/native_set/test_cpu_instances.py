#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One address-selection family test, including source-proof refusals."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--pahole', type=Path, required=True)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    temporary = None if args.out else tempfile.TemporaryDirectory()
    w = args.out.resolve() if args.out else Path(temporary.name)
    w.mkdir(exist_ok=True, parents=True)
    source = '''#include <stdint.h>
struct lock { unsigned long state; };
struct record { struct lock lock; unsigned long value; };
struct record object __attribute__((section(".data..percpu"))) = {{7}, 19};
unsigned long __per_cpu_offset[8];
unsigned int nr_cpu_ids = 8;
struct record instances[8];
struct record *original(unsigned int cpu) {
 if (cpu >= 8 || cpu >= nr_cpu_ids) return 0;
 return (struct record *)((uintptr_t)&object + __per_cpu_offset[cpu]);
}
'''
    (w/'source.c').write_text(source)
    def run(argv):
        return subprocess.run(list(map(str, argv)), capture_output=True, check=True)
    run(['clang-18', '-O2', '-g', '-fno-pic', '-fno-pie', '-emit-llvm', '-c', w/'source.c', '-o', w/'source.bc'])
    run(['clang-18', '-O2', '-g', '-fno-pic', '-fno-pie', '-c', w/'source.c', '-o', w/'source.o'])
    run([args.pahole, '-J', '--btf_features=var,global_var', w/'source.o'])
    ir = run(['llvm-dis-18', w/'source.bc', '-o', '-']).stdout.decode()
    controls = []
    def check(name, body=ir, expected=1, failure=False):
        (w/'input.ll').write_text(body)
        result = subprocess.run(list(map(str, [args.tool, w/'input.ll', w/'source.o', w/'output.bc', w/'fragment.def'])), capture_output=True)
        if failure:
            assert result.returncode, (name, result.stdout, result.stderr)
        else:
            assert not result.returncode, (name, result.stdout, result.stderr)
            assert json.loads(result.stdout)['exported'] == expected, (name, result.stdout)
            run(['opt-18', '-passes=verify', '-disable-output', w/'output.bc'])
        controls.append(name)
    check('complete permanent native struct')
    output = run(['llvm-dis-18', w/'output.bc', '-o', '-']).stdout.decode()
    symbol = '__ebpfos_cpu_instance_' + b'object'.hex()
    assert (w/'fragment.def').read_text() == f'NATIVE_FUNCTION({symbol}, {symbol}, KF_RET_NULL)\n'
    body = re.search(r'^define [^\n]*@' + symbol + r'\(.*?^}', output, re.M | re.S).group()
    assert 'freeze i32' in body and body.count('icmp ult') == 2
    assert 'getelementptr i8' in body and 'getelementptr inbounds i8' not in body
    controls.append('nullable checked producer keeps allocation-neutral address arithmetic')
    (w/'driver.c').write_text('''#include <stdint.h>
#include <stdio.h>
struct lock { unsigned long state; };
struct record { struct lock lock; unsigned long value; };
extern struct record object, instances[8];
extern unsigned long __per_cpu_offset[8];
extern unsigned int nr_cpu_ids;
extern struct record *original(unsigned int);
extern struct record *''' + symbol + '''(unsigned int);
int main(void) {
 for(unsigned int i=0; i<8; ++i)
  __per_cpu_offset[i]=(uintptr_t)&instances[i]-(uintptr_t)&object;
 unsigned int cases=0;
 for(unsigned int n=0;n<=10;n++) {
  nr_cpu_ids=n;
  for(unsigned int i=0;i<65536;i++,cases++) {
   unsigned int cpu=i<16?i:(i*2654435761U);
   struct record *a=original(cpu), *b=''' + symbol + '''(cpu);
   if(a!=b || (b && (cpu>=8 || cpu>=n || b!=&instances[cpu])))return 1;
  }
 }
 printf("CPU_INSTANCE_FAMILY pairs=%u mismatches=0\\n",cases);return 0;
}
''')
    run(['clang-18', '-static', '-no-pie', w/'output.bc', w/'driver.c', '-o', w/'family'])
    diagnostic = run([w/'family']).stdout.decode().strip()
    controls.append(diagnostic)
    check('weak source refuses', ir.replace('@object = dso_local global', '@object = weak dso_local global'), expected=0)
    check('constant source refuses', ir.replace('@object = dso_local global', '@object = dso_local constant'), expected=0)
    check('externally initialized source refuses', ir.replace('@object = dso_local global', '@object = dso_local externally_initialized global'), expected=0)
    check('missing source description refuses', re.sub(r', !dbg !\d+(?=\n)', '', ir), expected=0)
    check('different nominal record refuses', ir.replace('DICompositeType(tag: DW_TAG_structure_type, name: "record"', 'DICompositeType(tag: DW_TAG_structure_type, name: "other"'), expected=0)
    check('different storage extent refuses', ir.replace('size: 128, elements:', 'size: 192, elements:'), expected=0)
    check('missing native CPU count refuses', ir.replace('@nr_cpu_ids', '@renamed_cpu_ids'), failure=True)
    check('weak native offset array refuses', ir.replace('@__per_cpu_offset = dso_local', '@__per_cpu_offset = weak dso_local'), failure=True)
    check('retired native offset storage refuses', re.sub(r'(@__per_cpu_offset = [^\n]*), align', r'\1, section ".init.data", align', ir), failure=True)
    check('symbol collision refuses', ir+'\ndeclare ptr @'+symbol+'(i32)\n', failure=True)
    # Leave the successful family IR and registration for independent replay.
    check('complete permanent native struct replay')
    result = dict(status='PASS', host_pairs=720896, controls=len(controls), checks=controls)
    (w/'checks.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
