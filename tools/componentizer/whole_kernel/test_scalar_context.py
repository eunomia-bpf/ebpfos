from tools import toolchain
"""Only an original mandatory scalar output access supplies a source assumption."""
import subprocess
from tests.toolchain import build

SOURCE=r'''
void scalar(unsigned long *p) { *p=17; }
void two(int n,unsigned *p,unsigned char *q) { *p=n;*q=n; }
void increment(unsigned long *p) { ++*p; }
void tagged(unsigned long *p __attribute__((btf_decl_tag("arg:nonnull")))) { *p=17; }
void optional(unsigned long *p) { if(p)*p=17; }
void conditional(unsigned long *p,int n) { if(n)*p=17; }
unsigned long read_then_conditional(unsigned long *p,int n) { unsigned long value=*p;if(n)*p=17;return value; }
void partial(unsigned long *p) { *(unsigned char *)p=17; }
void unused(unsigned long *p) { }
void attributes(unsigned long *p __attribute__((nonnull))) { }
void wider(unsigned char *p) { p[1]=17; }
void escape(unsigned long *p) { extern void consume(void *);consume(p);*p=17; }
void const_cast(const unsigned long *p) { *(unsigned long *)p=17; }
struct record {unsigned long field;};
void record(struct record *p) { p->field=17; }
void pointer(unsigned long **p) { *p=0; }
unsigned long reader(unsigned long *p) { return *p; }
void forward(unsigned long *p) { scalar(p); }
'''

def test_scalar_context(tmp_path):
    source=tmp_path/'source.c';source.write_text(SOURCE);bc=tmp_path/'source.bc'
    subprocess.run(['clang-18','-target','bpf','-O1','-g','-fno-inline',
                    '-fno-delete-null-pointer-checks','-emit-llvm','-c',source,'-o',bc],check=True)
    run=subprocess.run([toolchain.path('test-whole_kernel-test_scalar_context'),bc],
                       capture_output=True,text=True,check=True)
    assert set(run.stdout.splitlines())=={
        'scalar,ctx:scalar_rw:0:8','two,ctx:scalar_rw:8:4',
        'two,ctx:scalar_rw:16:1','increment,ctx:scalar_rw:0:8',
        'tagged,ctx:scalar_rw:0:8'}
