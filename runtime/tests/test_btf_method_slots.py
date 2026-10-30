"""Resolve real BTF storage paths without interface names or owner hooks."""
from pathlib import Path
import subprocess

from tests.toolchain import libbpf

ROOT = Path(__file__).resolve().parents[2]


def test_native_function_lookup_uses_its_owning_image(tmp_path):
    header=(ROOT/'kernel/kernel/ebpfos/function_native.h').read_text()
    start=header.index('struct ebpfos_core_symbol')
    end=header.index('static unsigned long ebpfos_native_function(',start)
    lookup=header[start:header.index('\n}\n',end)+3]
    source=tmp_path/'native.c'
    source.write_text(r'''#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <assert.h>
#include <string.h>
typedef unsigned u32;
#define btf_type_by_id btf__type_by_id
#define btf_type_is_func btf_is_func
#define btf_name_by_offset btf__name_by_offset
#define btf_nr_types btf__type_cnt
struct module { unsigned long address; };
static struct btf *base;
static struct btf *bpf_get_btf_vmlinux(void) { return base; }
static int duplicate;
static int core_kernel_text(unsigned long address) { return address==0x1000||address==0x1001; }
static int kallsyms_on_each_match_symbol(int (*visit)(void *,unsigned long),const char *name,void *data)
{
 if (strcmp(name,"shared")) return 0;
 int result=visit(data,0x1000);
 if (!result&&duplicate) result=visit(data,duplicate==1?0x1001:0x1000);
 return result;
}
static unsigned long ebpfos_module_function(struct module *module,const char *name)
{ return !strcmp(name,"shared") ? module->address : 0; }
'''+lookup+r'''
int main(void) {
 base=btf__new_empty();assert(!libbpf_get_error(base));
 int word=btf__add_int(base,"long",8,BTF_INT_SIGNED);
 int proto=btf__add_func_proto(base,word);
 int core=btf__add_func(base,"shared",BTF_FUNC_GLOBAL,proto);
 struct btf *first=btf__new_empty_split(base),*second=btf__new_empty_split(base);
 assert(!libbpf_get_error(first)&&!libbpf_get_error(second));
 int a=btf__add_func(first,"shared",BTF_FUNC_GLOBAL,proto);
 int b=btf__add_func(second,"shared",BTF_FUNC_GLOBAL,proto);
 struct module x={0x9000},y={0xa000};
 assert(a>0&&a==b&&(unsigned)a>=btf_nr_types(base));
 assert(ebpfos_native_function(first,a,&x)==0x9000);
 assert(ebpfos_native_function(second,b,&y)==0xa000);
 assert(ebpfos_native_function(base,core,NULL)==0x1000);
 duplicate=1;assert(!ebpfos_native_function(base,core,NULL));
 duplicate=2;assert(ebpfos_native_function(base,core,NULL)==0x1000);
 assert(!ebpfos_native_function(first,core,&x));
 assert(!ebpfos_native_function(first,word,&x));
 assert(!ebpfos_native_function(first,0,&x));
 btf__free(first);btf__free(second);btf__free(base);return 0;
}
''')
    library=libbpf();binary=tmp_path/'native'
    subprocess.run(['clang-18','-O2','-Wall','-Wextra','-Werror',source,
        '-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(library.parent.parent/'uapi'),
        library,'-lelf','-lz','-lzstd','-o',binary],check=True)
    subprocess.run([binary],check=True)


def test_nested_method_paths(tmp_path):
    types = tmp_path / 'types.h'
    types.write_text('''
typedef long (*method)(long);
struct nested { method callbacks[2][3]; };
union alternatives { method first; void (*second)(void); };
struct root {
 unsigned flags;
 struct nested nested[2];
 union alternatives choice;
 const struct nested *table;
};
struct anonymous { union { method cb; long number; }; };
struct __attribute__((packed)) packed { char prefix; method cb; };
''')
    source = tmp_path / 'types.c'
    source.write_text('#include "types.h"\nstruct root root, roots[2];\n'
                      'method global_callback;struct anonymous anon;struct packed packed;\n')
    image = tmp_path / 'types.o'
    subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O2', '-c', source,
                    '-o', image], check=True)
    check = tmp_path / 'check.c'
    check.write_text(r'''
#include <assert.h>
#include <stddef.h>
#include <bpf/libbpf.h>
#include "btf_slots.h"
#include "types.h"
static struct btf *types;
static unsigned variable(const char *name) {
 int id = btf__find_by_name_kind(types, name, BTF_KIND_VAR);assert(id > 0);
 return btf__type_by_id(types, id)->type;
}
static void slot(unsigned root, const char *path, unsigned expected) {
 unsigned at = ~0U, prototype = 0;assert(!rt_btf_method_slot(types, root, path, &at, &prototype));
 assert(at == expected);
 assert(prototype && btf_is_func_proto(btf__type_by_id(types, prototype)));
}
int main(int argc, char **argv) {
 assert(argc == 2);types = btf__parse(argv[1], 0);assert(!libbpf_get_error(types));
 unsigned root = variable("root"), ignored;
 slot(root, "nested[1].callbacks[1][2]", offsetof(struct root, nested[1].callbacks[1][2]));
 slot(root, "nested.1.callbacks.1.2", offsetof(struct root, nested[1].callbacks[1][2]));
 slot(root, "1[1].0[1][2]", offsetof(struct root, nested[1].callbacks[1][2]));
 slot(root, "choice.first", offsetof(struct root, choice.first));
 slot(root, "choice.second", offsetof(struct root, choice.second));
 slot(variable("roots"), "[1].nested[0].callbacks[0][1]",
      sizeof(struct root) + offsetof(struct root, nested[0].callbacks[0][1]));
 slot(variable("global_callback"), "", 0);
 slot(variable("anon"), "@0.cb", offsetof(struct anonymous, cb));
 slot(variable("packed"), "cb", offsetof(struct packed, cb));
 assert(rt_btf_method_slot(types, root, "nested[2].callbacks[0][0]", &ignored, NULL) == -ERANGE);
 assert(rt_btf_method_slot(types, root, "nested[0].callbacks[2][0]", &ignored, NULL) == -ERANGE);
 assert(rt_btf_method_slot(types, root, "nested[4294967296].callbacks[0][0]", &ignored, NULL) == -EINVAL);
 const char *bad[] = {"flags", "table.callbacks[0][0]", "missing", "nested[]",
  "nested[-1]", "nested[1", "nested[1]callbacks[0][0]", "choice.", ".choice.first",
  "nested.1].callbacks[0][0]", "nested[1]].callbacks[0][0]"};
 for (unsigned i = 0; i < sizeof(bad)/sizeof(*bad); ++i)
  assert(rt_btf_method_slot(types, root, bad[i], &ignored, NULL) < 0);
 btf__free(types);return 0;
}
''')
    executable = tmp_path / 'check'
    library = libbpf()
    subprocess.run(['clang-18', '-O2', '-Wall', '-Wextra', '-Werror', check,
                    '-I' + str(ROOT / 'runtime/link'),
                    '-I' + str(ROOT / 'kernel/tools/lib'),
                    '-I' + str(library.parent.parent / 'uapi'), library,
                    '-lelf', '-lz', '-lzstd', '-o', executable], check=True)
    subprocess.run([executable, image], check=True)


def test_callable_names_use_their_own_btf_tags(tmp_path):
    source=tmp_path/'callables.c'
    source.write_text(r'''#include "btf_slots.h"
#include <assert.h>
int main(void) {
 struct btf *native=btf__new_empty(),*program=btf__new_empty();
 assert(!libbpf_get_error(native)&&!libbpf_get_error(program));
 int integer=btf__add_int(native,"long",8,BTF_INT_SIGNED);
 int prototype=btf__add_func_proto(native,integer);
 int native_prototype=prototype;
 int target=btf__add_func(native,"native_method",BTF_FUNC_GLOBAL,prototype);
 assert(target>0);
 integer=btf__add_int(program,"long",8,BTF_INT_SIGNED);
 prototype=btf__add_func_proto(program,integer);
 int function=btf__add_func(program,"source_method",BTF_FUNC_GLOBAL,prototype);
 int peer=btf__add_func(program,"peer",BTF_FUNC_GLOBAL,prototype);
 assert(function>0&&peer>0);
 assert(rt_btf_callable_target(native,program,"source_method")==-ENOENT);
 /* Another method's name or same prototype cannot redirect this method. */
 assert(btf__add_decl_tag(program,"component.target/native_method",peer,-1)>0);
 assert(rt_btf_callable_target(native,program,"source_method")==-ENOENT);
 assert(btf__add_decl_tag(program,"component.target/absent",function,-1)>0);
 assert(rt_btf_callable_target(native,program,"source_method")==-ENOENT);
 assert(btf__add_decl_tag(program,"component.target/native_method",function,-1)>0);
 assert(rt_btf_callable_target(native,program,"source_method")==target);
 assert(rt_btf_callable_target(native,program,"missing")==-ENOENT);
 assert(rt_btf_callable_target(native,NULL,"native_method")==target);
 int wrong=btf__add_func_proto(native,0);
 assert(rt_btf_method_matches_source(native,native_prototype,program,"source_method"));
 assert(!rt_btf_method_matches_source(native,wrong,program,"source_method"));
 assert(!rt_btf_method_matches_source(native,native_prototype,program,"missing"));
 assert(!rt_btf_method_matches_source(native,native_prototype,NULL,"source_method"));
 int exact=btf__add_func(native,"source_method",BTF_FUNC_GLOBAL,native_prototype);
 assert(exact>0&&rt_btf_callable_target(native,program,"source_method")==target);
 btf__free(program);btf__free(native);return 0;
}
''')
    binary=tmp_path/'callables';library=libbpf()
    subprocess.run(['clang-18','-O2','-Wall','-Wextra','-Werror',source,
                    '-I'+str(ROOT/'runtime/link'),'-I'+str(ROOT/'kernel/tools/lib'),
                    '-I'+str(library.parent.parent/'uapi'),library,
                    '-lelf','-lz','-lzstd','-o',binary],check=True)
    subprocess.run([binary],check=True)


def test_source_callable_identity_does_not_follow_native_aliases(tmp_path):
    # Exercise the real cold matcher: a source entry name and a resident
    # native symbol are different identity domains, even with equal prototypes.
    contract=(ROOT/'kernel/kernel/ebpfos/function_contract.h').read_text()
    start=contract.index('static bool cell_export_name(')
    matcher=contract[start:contract.index('\n}\n',start)+3]
    source=tmp_path/'names.c'
    source.write_text(r'''#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <assert.h>
#include <string.h>
typedef unsigned u32;
#define btf_type_by_id btf__type_by_id
#define btf_type_is_func btf_is_func
#define btf_name_by_offset btf__name_by_offset
'''+matcher+r'''
int main(void) {
 struct btf *types=btf__new_empty();assert(!libbpf_get_error(types));
 int word=btf__add_int(types,"long",8,BTF_INT_SIGNED),proto=btf__add_func_proto(types,word);
 int entry=btf__add_func(types,"source",BTF_FUNC_GLOBAL,proto);
 int peer=btf__add_func(types,"peer",BTF_FUNC_GLOBAL,proto);
 assert(entry>0&&peer>0);
 assert(btf__add_decl_tag(types,"component.target/source",peer,-1)>0);
 assert(cell_export_name("source",types,entry,false));
 assert(!cell_export_name("source",types,peer,false));
 assert(cell_export_name("source",types,peer,true));
 assert(!cell_export_name("missing",types,entry,false));
 btf__free(types);return 0;
}
''')
    binary=tmp_path/'names';library=libbpf()
    subprocess.run(['clang-18','-O2','-Wall','-Wextra','-Werror',source,
                    '-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(library.parent.parent/'uapi'),
                    library,'-lelf','-lz','-lzstd','-o',binary],check=True)
    subprocess.run([binary],check=True)
