"""Native array binding accepts flattened dimensions, preserving storage types."""
from pathlib import Path
import subprocess

from tests.toolchain import libbpf


ROOT = Path(__file__).resolve().parents[2]


def test_native_array_storage(tmp_path):
    source = tmp_path/'arrays.c'
    source.write_text(r'''
#include <assert.h>
#include <bpf/native_types.h>
int main(void)
{
 struct btf *a=btf__new_empty(), *b=btf__new_empty();assert(a && b);
 assert(!btf__set_pointer_size(a,8));assert(!btf__set_pointer_size(b,8));
 int aw=btf__add_int(a,"unsigned int",4,0);
 int bw=btf__add_int(b,"unsigned int",4,0);
 int bi=btf__add_int(b,"int",4,BTF_INT_SIGNED);
 int ac=btf__add_const(a,aw),bc=btf__add_const(b,bw);
 int ap=btf__add_ptr(a,ac),bp=btf__add_ptr(b,bc);
 int aq=btf__add_const(a,ap),bq=btf__add_const(b,bp);
 int inner=btf__add_array(a,aw,aq,4);
 int nested=btf__add_array(a,aw,inner,32);
 int flat=btf__add_array(b,bi,bq,128);
 assert(btf_native_array_storage_match(a,nested,b,flat));
 assert(btf_native_array_storage_match(b,flat,a,nested));
 int short_array=btf__add_array(b,bi,bq,127);
 assert(!btf_native_array_storage_match(a,nested,b,short_array));
 int signed_pointer=btf__add_ptr(b,bi);
 int wrong_pointee=btf__add_array(b,bi,signed_pointer,128);
 assert(!btf_native_array_storage_match(a,nested,b,wrong_pointee));
 assert(!btf__set_pointer_size(b,4));
 assert(!btf_native_array_storage_match(a,nested,b,flat));
 assert(!btf__set_pointer_size(b,8));
 int empty=btf__add_array(a,aw,aq,0);
 assert(!btf_native_array_storage_match(a,empty,b,flat));
 int huge=btf__add_array(a,aw,aq,0xffffffffU);
 huge=btf__add_array(a,aw,huge,0xffffffffU);
 huge=btf__add_array(a,aw,huge,0xffffffffU);
 assert(!btf_native_array_storage_match(a,huge,b,flat));
 btf__free(a);btf__free(b);return 0;
}
''')
    binary = tmp_path/'arrays'
    subprocess.run(['cc', '-O2', '-Wall', '-Wextra', '-Werror',
                    '-I'+str(ROOT/'kernel/tools/lib'), '-I'+str(ROOT/'kernel/tools/include/uapi'),
                    source, libbpf(), '-lelf', '-lz', '-lzstd', '-o', binary], check=True)
    subprocess.run([binary], check=True)
