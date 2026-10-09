#!/usr/bin/env python3
"""Load-only KVM controls for the MC fault-MOV family's exact source widths.

Uses the unmodified Linux load macros and WK's stock loader. This is a family
check, not a whole-image admission measurement or a fault-recovery test.
"""
import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('kernel-build', 'admission-build', 'plugin', 'bindings',
                 'loader', 'build', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    args = argparse.Namespace(**{k: v.resolve() for k, v in vars(args).items()})
    args.build.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(ROOT/'experiments/wk-whole-kernel'))
    import run as wk
    wk.KERNEL_BUILD = args.admission_build
    commands = []

    def command(name, argv):
        argv = list(map(str, argv))
        commands.append(dict(name=name, argv=argv, cwd=str(args.kernel_build)))
        (args.out/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
        with (args.out/(name+'.log')).open('wb') as log:
            subprocess.run(argv, cwd=args.kernel_build, env=dict(os.environ,
                EBPFOS_TYPE_BTF=str(args.admission_build/'vmlinux')),
                stdout=log, stderr=subprocess.STDOUT, check=True)

    saved = (args.kernel_build/'kernel/ebpfos/.fault_loads.o.cmd').read_text().splitlines()[0]
    flags = shlex.split(saved.split(':=', 1)[1])
    shutil.copyfile(args.loader, args.build/'loader')
    cases = []
    for width in (8, 16, 32, 64):
        for exact in (True, False):
            size = width//8 if exact else width//8-1
            index = len(cases)
            name = f'mov{width}-'+('exact' if exact else 'short' if size else 'null')
            storage = (f'unsigned char source[{size}] SEC(".data.source")={{1}};'
                       if size else 'static void *const source=(void *)0;')
            source = f'''#include <linux/uaccess.h>
#define SEC(name) __attribute__((section(name),used))
{storage}
unsigned long result SEC(".bss.result");
SEC("syscall") int test_driver(void *context) {{
 unsigned long value=0;
 __get_kernel_nofault(&value,source,u{width},bad);
 result=value; return 0;
bad: return 0;
}}
char test_license[] SEC("license")="GPL";
'''
            input = args.out/(name+'.c')
            input.write_text(source)
            before, after, object = (args.build/(name+suffix)
                                     for suffix in ('.bc', '-lifted.bc', '.o'))
            compile = flags.copy()
            compile[compile.index('-o')+1] = str(before)
            compile[-1] = str(input)
            command(name+'-compile', compile)
            command(name+'-lift', ['opt-18', '-load-pass-plugin='+str(args.bindings),
                '-load-pass-plugin='+str(args.plugin),
                '-passes=ebpfos-koperation-bindings,p-x86-lower,default<O2>,p-x86-memory-lower,p-x86-require-lowered,verify',
                before, '-o', after])
            command(name+'-ir', ['opt-18', '-S', after, '-o', args.out/(name+'.ll')])
            command(name+'-codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3',
                '-filetype=obj', after, '-o', object])
            wk.packed(args.out/'load-objects'/f'{index}.o.gz', object.read_bytes())
            cases.append(dict(id=index, name=name, width=width, source_bytes=size,
                              expected_admitted=exact))
    results = wk.guest(args.build, args.out, [c['id'] for c in cases], 0, 2)
    for case in cases:
        row = results[case['id']]
        for kind in ('verifier', 'libbpf'):
            (args.out/(case['name']+'-'+kind+'.log')).write_text(row.pop(kind+'_log'))
        case.update(row)
    (args.out/'summary.json').write_text(json.dumps(dict(
        scope='Eight load-only instruction-family controls; no image admission delta',
        cases=cases), indent=2)+'\n')
    for case in cases:
        if (case['rc']==0) != case['expected_admitted']:
            raise RuntimeError('unexpected stock verdict: '+json.dumps(case))
        if not case['expected_admitted']:
            log = (args.out/(case['name']+'-verifier.log')).read_text()
            reason = ('invalid access to map value' if case['source_bytes'] else
                      'Possibly NULL pointer passed to trusted arg0')
            if reason not in log:
                raise RuntimeError('rejection did not check the source footprint: '+case['name'])
    print(json.dumps(dict(exact_admitted=4, invalid_rejected=4,
                         executed=False, image_admission_delta='unmeasured')))


if __name__ == '__main__':
    main()
