from tools import toolchain
"""Original primitive reader contracts remain read-only and preserve source roles."""
import subprocess
from tests.toolchain import build

SOURCE=r'''
unsigned byte(const unsigned char *p) { return *p; }
unsigned word(const volatile unsigned *p) { return *p; }
unsigned offset(const unsigned char *p,unsigned n) { return p[n]; }
unsigned forward(const unsigned char *p) { return byte(p); }
unsigned nullable(const unsigned char *p) { return p ? *p : 0; }
void writer(unsigned *p) { *p=17; }
unsigned mixed(unsigned *p) { unsigned n=*p;*p=17;return n; }
void escape(const unsigned *p) { extern void save(const unsigned *);save(p); }
const unsigned *return_pointer(const volatile unsigned *p) { (void)*p;return (const unsigned *)p; }
unsigned pointer_load(unsigned **p) { return **p; }
struct record {unsigned field;};
unsigned record(const struct record *p) { return p->field; }
unsigned explicit_role(const unsigned *p __attribute__((btf_decl_tag("arg:nonnull")))) {return *p;}
unsigned unused(const unsigned *p) {return 17;}
'''

def test_primitive_readers(tmp_path):
    source=tmp_path/'source.c';source.write_text(SOURCE);bc=tmp_path/'source.bc'
    subprocess.run(['clang-18','-target','bpf','-O1','-g','-fno-inline',
                    '-fno-delete-null-pointer-checks','-emit-llvm','-c',source,'-o',bc],check=True)
    run=subprocess.run([toolchain.path('test-whole_kernel-test_primitive_readers'),bc],
                       capture_output=True,text=True,check=True)
    assert set(run.stdout.splitlines())=={
        'byte,1,arg:untrusted','word,1,arg:untrusted','offset,1,arg:untrusted',
        'forward,1,arg:untrusted','nullable,1,arg:untrusted',
        'explicit_role,1,arg:nonnull'}
