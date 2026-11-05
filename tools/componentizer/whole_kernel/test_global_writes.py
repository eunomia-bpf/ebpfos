from tools import toolchain
"""Native symbol write facts stay local to actual source stores."""
import subprocess
from tests.toolchain import build

SOURCE = r'''
extern int scalar __attribute__((section(".ksyms")));
extern unsigned char bytes[16] __attribute__((section(".ksyms")));
extern int readonly __attribute__((section(".ksyms")));
static int local;
__attribute__((btf_decl_tag("unrelated")))
void writer(int value) { scalar=value; bytes[7]=value; local=value; }
int reader(void) { return scalar+bytes[7]+local+readonly; }
void variable(unsigned offset) { bytes[offset&15]=1; }
void forwarded(int *pointer) { *pointer=1; }
void caller(void) { forwarded(&scalar); }
'''


def test_global_writes(tmp_path):
    source=tmp_path/'source.c';source.write_text(SOURCE)
    bc=tmp_path/'source.bc'
    subprocess.run(['clang-18','-target','bpf','-O1','-g','-fno-inline',
                    '-emit-llvm','-c',source,'-o',bc],check=True)
    run=subprocess.run([toolchain.path('test-whole_kernel-test_global_writes'),bc],
                       check=True,capture_output=True,text=True)
    assert set(run.stdout.splitlines()) == {
        'writer,unrelated', 'writer,write:kernel_global:scalar:0:4',
        'writer,write:kernel_global:bytes:7:1'}
