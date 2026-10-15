#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Complete compiler products retain local helpers and their distinct identities."""
import argparse
import ctypes
from pathlib import Path
import subprocess
import tempfile


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--linker',type=Path,required=True)
    a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='compiled-unit-helpers-') as tmp:
        w=Path(tmp)
        (w/'provider.c').write_text('static const long identity=5;\nstatic __attribute__((used,noinline)) long unused_helper(long x){return x+7;}\nconst void *provider_address(void){return &identity;}\nstatic __attribute__((noinline)) long helper(long x){return 3*x;}\nlong provider(long x){return helper(x)+1;}\n')
        (w/'caller.c').write_text('extern long provider(long);\nextern const void *provider_address(void);\nstatic const long identity=5;\nstatic __attribute__((noinline)) long helper(long x,long y){return x^y^309;}\nlong root(long x){return provider(x)+helper(x,x>>1)+(provider_address()==&identity);}\n')
        for name in ['provider','caller']:
            subprocess.run(['clang-18','-g','-O1','-fPIC','-emit-llvm','-c',w/(name+'.c'),'-o',w/(name+'.bc')],check=True)
        (w/'members').write_text('provider\nroot\n')
        (w/'units.tsv').write_text('function\tunit\nprovider\tprovider.bc\nroot\tcaller.bc\n')
        common=[a.linker.resolve(),'--units',w/'units.tsv','--members',w/'members','--out',w/'linked.bc','--graph',w/'graph.tsv']
        legacy=subprocess.run(common,capture_output=True,text=True)
        assert legacy.returncode and 'component unit ABI mismatch: helper' in legacy.stderr
        subprocess.run([*common,'--compiled-units'],check=True,capture_output=True)
        text=subprocess.check_output(['llvm-dis-18',w/'linked.bc','-o','-'],text=True)
        helpers=[line for line in text.splitlines() if line.startswith('define internal') and '@helper' in line]
        assert len(helpers)==2,helpers
        assert not any(line.startswith('define ') and '@unused_helper(' in line for line in text.splitlines())
        subprocess.run(['clang-18','-shared','-fPIC',w/'provider.c',w/'caller.c','-o',w/'native.so'],check=True)
        subprocess.run(['clang-18','-shared','-fPIC',w/'linked.bc','-o',w/'linked.so'],check=True)
        functions=[ctypes.CDLL(str(w/n)).root for n in ['native.so','linked.so']]
        for function in functions:function.argtypes=[ctypes.c_long];function.restype=ctypes.c_long
        for value in range(-1024,1025):assert functions[0](value)==functions[1](value)
        # Shared mutable state still needs one owner, even in product mode.
        for name in ['provider','caller']:
            source=w/(name+'.c');source.write_text(source.read_text()+'\nlong shared_state;\n')
            subprocess.run(['clang-18','-g','-O1','-fPIC','-emit-llvm','-c',source,'-o',w/(name+'.bc')],check=True)
        refused=subprocess.run([*common,'--compiled-units'],capture_output=True,text=True)
        assert refused.returncode and 'duplicate state needs binding: shared_state' in refused.stderr
        print('2049 host pairs match; private helper ABI/address identities retained; shared mutable state refused; default mode unchanged PASS')


if __name__=='__main__':main()
