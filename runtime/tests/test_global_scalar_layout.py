"""Native byte stores cannot erase record field or pointer obligations."""
from pathlib import Path
import subprocess
from tests.toolchain import libbpf

ROOT=Path(__file__).resolve().parents[2]


def test_global_scalar_layout(tmp_path):
    source=(ROOT/'kernel/kernel/bpf/btf_global_access.h').read_text()
    start=source.index('static bool btf_plain_scalar_global(')
    implementation=source[start:source.index('\n}\n',start)+3]
    fixture=r'''
#include <bpf/btf.h>
#include <assert.h>
#include <stdbool.h>
typedef __u32 u32;
#define btf_type_by_id btf__type_by_id
'''+implementation+r'''
int main(void) {
 struct btf *btf=btf__new_empty();assert(btf);
 int integer=btf__add_int(btf,"word",4,0);assert(integer>0);
 int index=integer;
 int array=btf__add_array(btf,index,integer,4);assert(array>0);
 int nested=btf__add_array(btf,index,array,2);assert(nested>0);
 int alias=btf__add_typedef(btf,"words",nested);assert(alias>0);
 int vol=btf__add_volatile(btf,alias);assert(vol>0);
 assert(btf_plain_scalar_global(btf,integer));
 assert(btf_plain_scalar_global(btf,array));
 assert(btf_plain_scalar_global(btf,vol));
 int constant=btf__add_const(btf,integer);assert(constant>0);
 int constant_array=btf__add_array(btf,index,constant,4);assert(constant_array>0);
 assert(!btf_plain_scalar_global(btf,constant_array));
 int pointer=btf__add_ptr(btf,integer);assert(pointer>0);
 int pointers=btf__add_array(btf,index,pointer,4);assert(pointers>0);
 assert(!btf_plain_scalar_global(btf,pointers));
 int record=btf__add_struct(btf,"bounded_field",4);assert(record>0);
 assert(!btf__add_field(btf,"count",integer,0,0));
 assert(btf__add_decl_tag(btf,"field:umax:7",record,0)>0);
 assert(!btf_plain_scalar_global(btf,record));
 int records=btf__add_array(btf,index,record,4);assert(records>0);
 assert(!btf_plain_scalar_global(btf,records));
 assert(!btf_plain_scalar_global(btf,0));
 assert(!btf_plain_scalar_global(btf,0x7fffffff));
 btf__free(btf);return 0;
}
'''
    c=tmp_path/'check.c';c.write_text(fixture);binary=tmp_path/'check'
    subprocess.run(['cc','-O2','-I'+str(ROOT/'kernel/tools/lib'),
                    '-I'+str(ROOT/'kernel/tools/include/uapi'),c,libbpf(),
                    '-lelf','-lz','-lzstd','-o',binary],check=True)
    subprocess.run([binary],check=True)
