#!/usr/bin/env python3
"""The pre-lowering load entry must own the physical SRet output extent."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--driver', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, help='optional pre-fix driver to reproduce the entry-storage refusal')
    parser.add_argument('--btf', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='wk-load-driver-sret-') as tmp:
        work = Path(tmp)
        # Native C debug signatures omit the leading physical SRet pointer.
        source = work/'source.c'
        source.write_text('''
struct output { int words[9]; };
__attribute__((noinline)) void callee(struct output *p, long n) {
  for (int i = 0; i < 9; ++i) p->words[i] = n + i;
}
__attribute__((noinline)) struct output hidden_output(long n) {
  struct output p; callee(&p, n); return p;
}
__attribute__((noinline)) void ordinary_output(struct output *p, long n) {
  callee(p, n);
}
''')
        subprocess.run(['clang-18','-O2','-g','-emit-llvm','-c',source,'-o',work/'source.bc'],check=True)
        for name in ('hidden_output','ordinary_output'):
            printed = {}
            for label, driver in ([('baseline',args.baseline)] if args.baseline else [])+[('fixed',args.driver)]:
                target=work/(name+'-'+label+'.bc')
                subprocess.run([driver,'--input',work/'source.bc','--entry',name,
                                '--btf',args.btf,'--out',target],check=True)
                subprocess.run(['opt-18','-passes=verify',target,'-disable-output'],check=True)
                printed[label]='\n'.join(line for line in subprocess.check_output(['llvm-dis-18',target,'-o','-'],text=True).splitlines() if not line.startswith('; ModuleID ='))
            if name=='hidden_output':
                assert re.search(r'@__wk_arg_0 = .*\[36 x i8\]',printed['fixed'])
                # The storage fix must not change Linux code or native ABI.
                normalize=lambda text: re.sub(r'(@__wk_arg_0 = .*?)\[\d+ x i8\]',r'\1[SIZE x i8]',text)
                if args.baseline:
                    assert re.search(r'@__wk_arg_0 = .*\[1 x i8\]',printed['baseline'])
                    assert normalize(printed['baseline'])==normalize(printed['fixed'])
                assert 'sret(%struct.output)' in printed['fixed']
            else:
                assert re.search(r'@__wk_arg_0 = .*\[36 x i8\]',printed['fixed'])
                if args.baseline:assert printed['baseline']==printed['fixed']
    print('SRet and ordinary pointer entries own 36 bytes; optional baseline preserves source bodies/ABI')


if __name__=='__main__':main()
