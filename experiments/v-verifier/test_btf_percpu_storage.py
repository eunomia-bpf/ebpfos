#!/usr/bin/env python3
"""Check helper storage provenance and read-only consumer exclusions using LLVM APIs."""
import argparse,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/componentizer'))
from test_btf_globals import run
SOURCE='''
struct child { unsigned long value; struct child *next; };
struct child *native_pointer;
struct child native_child;
void *bpf_rdonly_cast(const void *obj__ign,unsigned int btf_id__k) { return (void *)obj__ign; }
'''
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--build',type=Path,required=True);args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='percpu-storage-',dir=args.build.resolve()) as tmp:
        work=Path(tmp);(work/'fixture.c').write_text(SOURCE)
        run('clang','-O1','-g','-target','bpf','-c',work/'fixture.c','-o',work/'native.o')
        flags=run('llvm-config','--cxxflags','--ldflags','--system-libs','--libs','core','passes','irreader','bitwriter').stdout.split()
        lib=args.build.resolve()
        run('clang++','-O1','-std=c++17',ROOT/'experiments/v-verifier/test_btf_percpu_storage.cpp',
            '-I',ROOT/'kernel/tools/lib','-L',lib,'-lbpf','-Wl,-rpath,'+str(lib),'-o',work/'inspect',*flags)
        for mode in ['positive','helper','marker','section','defined','narrow','vararg','returnspace']:
            print(run(work/'inspect',work/'native.o',mode).stdout,flush=True)
if __name__=='__main__':main()
