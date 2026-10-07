#!/usr/bin/env python3
"""Exercise the production pass on the existing private bit-string controls."""
from pathlib import Path
import argparse
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--plugin', required=True, type=Path)
    args = parser.parse_args()
    plugin = args.plugin.resolve()
    with tempfile.TemporaryDirectory(prefix='u-production-bit-') as directory:
        work = Path(directory)
        (work/'opcodes.tsv').write_text('')
        env = dict(os.environ, P_X86_TABLE=str(work/'opcodes.tsv'))
        fixture = ROOT/'experiments/v-verifier/test_mc_bit_update.c'

        def run(*argv, **kwargs):
            return subprocess.run(list(map(str,argv)),check=True,env=env,**kwargs)

        run('clang-18','-O2','-DBIT64=original64','-DBIT32=original32',
            '-c',fixture,'-o',work/'original.o')
        run('clang-18','-O2','-DBIT64=lowered64','-DBIT32=lowered32',
            '-emit-llvm','-c',fixture,'-o',work/'source.bc')
        result=run('opt-18','-load-pass-plugin='+str(plugin),'-passes=p-x86-lower,verify',
            work/'source.bc','-o',work/'lowered.bc',capture_output=True,text=True)
        print(result.stderr,end='',flush=True)
        assert 'unmapped=0' in result.stderr
        text=subprocess.check_output(['llvm-dis-18',work/'lowered.bc','-o','-'],text=True)
        assert 'load volatile' in text and 'store volatile' in text
        run('clang-18','-O2','-c',work/'lowered.bc','-o',work/'lowered.o')
        run('clang-18','-O2','-DDRIVER',fixture,work/'original.o',work/'lowered.o',
            '-o',work/'compare')
        run(work/'compare')
        negative=ROOT/'experiments/v-verifier/test_mc_bit_update_reject.c'
        for mode in ('SHARED','ESCAPED','UNALIGNED','LOCKED','CHAIN_ESCAPE',
                     'CHAIN_CALL','ORIGINAL_VOLATILE'):
            run('clang-18','-O2','-DCASE_'+mode,'-emit-llvm','-c',negative,
                '-o',work/'negative.bc')
            result=run('opt-18','-load-pass-plugin='+str(plugin),'-passes=p-x86-lower,verify',
                work/'negative.bc','-o',work/'negative-output.bc',capture_output=True,text=True)
            text=subprocess.check_output(['llvm-dis-18',work/'negative-output.bc','-o','-'],text=True)
            assert 'asm sideeffect' in text and 'unmapped=1' in result.stderr,(mode,result.stderr)
            print('PRODUCTION_BIT_UNSUPPORTED',mode,flush=True)


if __name__=='__main__':
    main()
