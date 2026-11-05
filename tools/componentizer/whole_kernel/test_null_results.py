from tools import toolchain
"""NULL contracts preserve source instructions and do not erase other results."""
import csv
import io
import subprocess
from tests.toolchain import build

def test_null_results(tmp_path):
    source=tmp_path/'source.c';source.write_text('''
struct object { unsigned value; };
struct object *leaf(void);
struct object *forward(void){return leaf();}
struct object *leaf(void){return 0;}
void *opaque(unsigned n){__asm__ volatile(""::"r"(n));return 0;}
struct object *mixed(unsigned n,struct object *p){return n ? p : 0;}
struct object *bad_bits(void){return (struct object *)1;}
unsigned scalar(void){return 0;}
void *writing(unsigned *value){*value+=1;return 0;}
struct wrapper { void *pointer; };
struct wrapper record(void){return (struct wrapper){0};}
__attribute__((btf_decl_tag("ret:ro_mem:1")))
char *explicit_other(void){return 0;}
__attribute__((btf_decl_tag("ret:null")))
void *explicit_null(void){return 0;}
''')
    bc=tmp_path/'source.bc'
    subprocess.run(['clang-18','-target','bpf','-O2','-g','-fno-inline','-emit-llvm','-c',source,'-o',bc],check=True)
    result=subprocess.run([toolchain.path('test-whole_kernel-test_null_results'),bc],check=True,capture_output=True,text=True)
    tags=dict(csv.reader(io.StringIO(result.stdout)))
    assert tags==dict(leaf='ret:null',forward='ret:null',opaque='ret:null',writing='ret:null',
                     explicit_other='ret:ro_mem:1',explicit_null='ret:null')
