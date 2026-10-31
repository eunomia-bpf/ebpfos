"""Actual verifier helper keeps ABI mappings and cached proof facts distinct."""
from pathlib import Path
import subprocess
from tests.toolchain import libbpf, kernel_headers
from runtime.tests.test_verifier_stack_masks import definition
ROOT=Path(__file__).resolve().parents[2]

def test_unused_argument_predicate(tmp_path):
    text=(ROOT/'kernel/kernel/bpf/btf.c').read_text()
    helper=definition(text,'static bool btf_type_is_modifier(')
    helper+=definition((ROOT/'kernel/include/linux/filter.h').read_text(),'static inline u32 bpf_arg_regno(')
    helper+=definition(text,'static bool btf_global_pointer_arg_unused(')
    (tmp_path/'unused_functions.h').write_text(helper)
    library=libbpf();executable=tmp_path/'unused'
    include=kernel_headers(tmp_path/'include', 'linux/bpf_native_abi.h')
    subprocess.run(['cc','-std=gnu11','-O2','-Wall','-Werror',
        '-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
        '-I'+str(include),'-I'+str(tmp_path),ROOT/'runtime/tests/unused_arguments_unit.c',library,
        '-lelf','-lz','-lzstd','-o',executable],check=True,capture_output=True,text=True)
    subprocess.run([executable],check=True)


def test_native_function_pointer_identity(tmp_path):
    """A symbol retains its FUNC; a field prototype cannot acquire that identity."""
    helper=definition((ROOT/'kernel/kernel/bpf/verifier.c').read_text(),
                      'static const struct btf_type *native_callable_proto(')
    source=tmp_path/'callable.c'
    source.write_text(r'''
#include <linux/btf.h>
#include <bpf/btf.h>
#include <assert.h>
#include <stdbool.h>
typedef __u32 u32;
#define btf_type_by_id btf__type_by_id
#define btf_type_is_func btf_is_func
#define btf_type_is_func_proto btf_is_func_proto
'''+helper+r'''
int main(void) {
 struct btf *btf=btf__new_empty();assert(btf);
 int word=btf__add_int(btf,"unsigned long",8,0);
 int proto=btf__add_func_proto(btf,word);btf__add_func_param(btf,"x",word);
 int first=btf__add_func(btf,"first",BTF_FUNC_GLOBAL,proto);
 int second=btf__add_func(btf,"second",BTF_FUNC_GLOBAL,proto);
 const struct btf_type *declaration,*type;
 type=native_callable_proto(btf,first,&declaration);
 assert(type==btf__type_by_id(btf,proto)&&declaration==btf__type_by_id(btf,first));
 type=native_callable_proto(btf,second,&declaration);
 assert(type==btf__type_by_id(btf,proto)&&declaration==btf__type_by_id(btf,second));
 type=native_callable_proto(btf,proto,&declaration);
 assert(type==btf__type_by_id(btf,proto)&&!declaration);
 assert(!native_callable_proto(btf,word,&declaration)&&!declaration);
 assert(!native_callable_proto(btf,9999,&declaration)&&!declaration);
 btf__free(btf);return 0;
}
''')
    library=libbpf();executable=tmp_path/'callable'
    subprocess.run(['clang-18','-O2','-Wall','-Werror',
                    '-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
                    source,library,'-lelf','-lz','-lzstd','-o',executable],check=True)
    subprocess.run([executable],check=True)
