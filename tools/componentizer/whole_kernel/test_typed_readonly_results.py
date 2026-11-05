from tools import toolchain
"""Typed permanent results describe source storage without rewriting its uses."""
import csv
import io
import subprocess
from tests.toolchain import build

SOURCE=r'''
struct mixed { unsigned flags; const unsigned *pointer; };
extern const struct mixed kernel_object __attribute__((section(".ksyms")));
extern struct mixed mutable_object __attribute__((section(".ksyms")));
const struct mixed local_object={0,0};
const struct mixed *forward(unsigned n);
const struct mixed *root(void){return &kernel_object;}
const struct mixed *maybe(unsigned n){return n ? &kernel_object : 0;}
const struct mixed *forward(unsigned n){return maybe(n);}
const struct mixed *join(unsigned n){return n ? root() : maybe(n);}
const struct mixed *unknown(const struct mixed *p){return p;}
const struct mixed *private_result(void){return &local_object;}
const struct mixed *mutable_result(void){return &mutable_object;}
const struct mixed *mixed_lifetime(unsigned n){return n ? &kernel_object : &local_object;}
const struct mixed *loaded_pointer(void){return (const struct mixed *)kernel_object.pointer;}
const struct mixed *offset(void){return &kernel_object+1;}
const struct mixed *nonconstant(unsigned n){return &kernel_object+n;}
const struct mixed *forged(void){return (const struct mixed *)8;}
__attribute__((btf_decl_tag("ret:ro_mem:1")))
const struct mixed *explicit_result(void){return &kernel_object;}
const void *erased(void){return &kernel_object;}
const struct mixed *null_only(void){return 0;}
void write_use(unsigned n){((struct mixed *)maybe(n))->flags=7;}
'''

def test_typed_readonly_results(tmp_path):
    source=tmp_path/'source.c';source.write_text(SOURCE)
    bc=tmp_path/'source.bc'
    subprocess.run(['clang-18','-target','bpf','-O2','-g','-fno-inline','-emit-llvm','-c',source,'-o',bc],check=True)
    result=subprocess.run([toolchain.path('test-whole_kernel-test_typed_readonly_results'),bc],check=True,capture_output=True,text=True)
    tags={name:tag for phase,name,tag in csv.reader(io.StringIO(result.stdout))}
    for name in ('root','maybe','forward','join','null_only'):
        assert tags[name]=='ret:ro_kernel_btf'
    assert tags['explicit_result']=='ret:ro_mem:1'
    for name in ('unknown','private_result','mutable_result','mixed_lifetime','loaded_pointer','offset','nonconstant','forged','erased'):
        assert name not in tags
