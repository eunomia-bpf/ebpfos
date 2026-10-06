#!/usr/bin/env python3
"""Check native parameters across a changed internal return ABI with LLVM APIs."""
import argparse,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/componentizer'))
from test_btf_globals import run
SOURCE=r'''
#ifdef NATIVE_BTF
struct hidden { unsigned long value; };
#endif
struct hidden;
struct leaf { unsigned long value; struct hidden *hidden; };
struct bank { struct leaf *pointer; unsigned long count; };
struct leaf native_leaf;
#ifdef WRONG_LAYOUT
struct wrong { unsigned long count; struct leaf *pointer; };
#endif
#ifdef SCALAR_ABI
unsigned long read(unsigned long value) { struct bank *p=(void *)value;
#elif defined(WRONG_LAYOUT)
unsigned long read(struct wrong *p) {
#else
unsigned long read(struct bank *p) {
#endif
struct leaf *q=p->pointer;return q ? q->value : 123;
}
#ifdef NATIVE_BTF
void *bpf_rdonly_cast(const void *obj__ign,unsigned int btf_id__k) { return (void *)obj__ign; }
#endif
'''
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--build',type=Path,required=True);args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='definition-params-',dir=args.build.resolve()) as tmp:
        work=Path(tmp);(work/'fixture.c').write_text(SOURCE)
        run('clang','-O1','-g','-target','bpf','-DNATIVE_BTF','-c',work/'fixture.c','-o',work/'native.o')
        flags=run('llvm-config','--cxxflags','--ldflags','--system-libs','--libs','core','passes','irreader','transformutils').stdout.split()
        lib=args.build.resolve()
        run('clang++','-O1','-std=c++17',ROOT/'experiments/v-verifier/test_definition_parameters.cpp',
            '-I',ROOT/'kernel/tools/lib','-L',lib,'-lbpf','-Wl,-rpath,'+str(lib),'-o',work/'inspect',*flags)
        for mode in ['contract','ambiguous']:
            run(work/'inspect','--mutate',work/'native.o',work/(mode+'.btf'),mode)
        for mode,defines in [('positive',[]),('adapter',[]),('missing',[]),('declaration',[]),('vararg',[]),('layout',['-DWRONG_LAYOUT']),('scalar',['-DSCALAR_ABI']),('contract',[]),('ambiguous',[])]:
            run('clang','-O1','-g','-emit-llvm',*defines,'-c',work/'fixture.c','-o',work/'source.bc')
            native=work/(mode+'.btf') if mode in ['contract','ambiguous'] else work/'native.o'
            print(run(work/'inspect',work/'source.bc',native,mode).stdout,flush=True)
if __name__=='__main__':main()
