"""Resolve real BTF storage paths without interface names or owner hooks."""
from pathlib import Path
import subprocess

from tests.toolchain import libbpf

ROOT = Path(__file__).resolve().parents[2]


def test_native_function_lookup_uses_its_owning_image(tmp_path):
    header=(ROOT/'kernel/kernel/ebpfos/function_native.h').read_text()
    start=header.index('struct ebpfos_core_symbol')
    end=header.index('static inline unsigned long ebpfos_native_function(',start)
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
 assert(!strcmp(rt_component_source("component/source_method"),"source_method"));
 assert(!strcmp(rt_component_source("component.s/source_method"),"source_method"));
 assert(!rt_component_source("component.native/source_method/module:name"));
 assert(!rt_component_source(NULL));
 uint32_t chosen=rt_btf_prefer_method(native,0,wrong,program,"source_method");
 assert(chosen==(uint32_t)wrong);
 chosen=rt_btf_prefer_method(native,chosen,native_prototype,program,"source_method");
 assert(chosen==(uint32_t)native_prototype);
 assert(rt_btf_prefer_method(native,chosen,wrong,program,"source_method")==chosen);
 assert(rt_btf_prefer_method(native,chosen,chosen,program,"source_method")==chosen);
 assert(rt_btf_prefer_method(native,wrong,chosen,program,"missing")== (uint32_t)wrong);
 int exact=btf__add_func(native,"source_method",BTF_FUNC_GLOBAL,native_prototype);
 assert(exact>0&&rt_btf_callable_target(native,program,"source_method")==target);
 struct btf *split=btf__new_empty_split(native);assert(!libbpf_get_error(split));
 int local=btf__add_func(split,"module_method",BTF_FUNC_GLOBAL,native_prototype);
 assert(rt_btf_callable_source(native,0,target)==0);
 assert(rt_btf_callable_source(split,77,target)==0);
 assert(rt_btf_callable_source(split,77,local)==77);
 assert(rt_btf_callable_source(split,77,native_prototype)==77);
 assert(rt_btf_callable_source(split,77,0)==77);
 btf__free(split);btf__free(program);btf__free(native);return 0;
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


def test_native_variable_offsets_preserve_duplicate_storage_names(tmp_path):
    native=(ROOT/'kernel/kernel/ebpfos/function_native.h').read_text()
    start=native.index('struct ebpfos_core_symbol')
    lookup=native[start:native.index('/* Resolve one resident definition',start)]
    operations=(ROOT/'kernel/kernel/ebpfos/operations.c').read_text()
    start=operations.index('static bool operations_storage_range(')
    storage=operations[start:operations.index('static int operations_alloc_check(',start)]
    sysfs=(ROOT/'kernel/kernel/module/sysfs.c').read_text()
    section_start=sysfs.index('unsigned long module_section_address(')
    section=sysfs[section_start:sysfs.index('\n}\n',section_start)+3]
    source=tmp_path/'storage.c'
    source.write_text(r'''
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include <elf.h>
typedef unsigned u32;
#define CONFIG_MODULES 1
#define ELF_ST_TYPE ELF64_ST_TYPE
typedef Elf64_Sym Elf_Sym;
struct mod_kallsyms {unsigned num_symtab;Elf_Sym *symtab;char *strtab;};
struct attribute {const char *name;};
struct bin_attribute {struct attribute attr;void *private;};
struct attribute_group {const struct bin_attribute *const *bin_attrs;};
struct module_sect_attrs {struct attribute_group grp;};
enum mod_mem_type {MOD_TEXT,MOD_DATA,MOD_RODATA,MOD_RO_AFTER_INIT};
struct module {struct module_sect_attrs *sect_attrs;struct mod_kallsyms *kallsyms;
 struct {void *base;unsigned long size;} mem[4];};
static bool within_module_mem_type(unsigned long address,struct module *module,enum mod_mem_type type)
{return address>=(unsigned long)module->mem[type].base &&
 address-(unsigned long)module->mem[type].base<module->mem[type].size;}
#define rcu_read_lock() ((void)0)
#define rcu_read_unlock() ((void)0)
#define rcu_dereference(value) (value)
#define kallsyms_symbol_value(symbol) ((symbol)->st_value)
#define btf_nr_types btf__type_cnt
#define btf_type_by_id btf__type_by_id
#define btf_type_is_var btf_is_var
#define btf_type_vlen btf_vlen
#define btf_type_var_secinfo btf_var_secinfos
#define btf_name_by_offset btf__name_by_offset
#define __start_rodata ((void *)0x1000UL)
#define __end_rodata ((void *)0x2000UL)
#define _sdata ((void *)0x3000UL)
#define _edata ((void *)0x4000UL)
#define __bss_start ((void *)0x5000UL)
#define __bss_stop ((void *)0x6000UL)
static int anchor_available=1;
static int core_kernel_text(unsigned long address) {return address>=0x9000&&address<0xa000;}
static int kallsyms_on_each_match_symbol(int (*visit)(void *,unsigned long),const char *name,void *data)
{
 if(!strcmp(name,"same")) {if(visit(data,0x1020))return 0;visit(data,0x1080);}
 else if(!strcmp(name,"anchor")&&anchor_available)visit(data,0x1010);
 else if(!strcmp(name,"legacy")) {if(visit(data,0x1200))return 0;visit(data,0x1200);}
 else if(!strcmp(name,"zero")) {if(visit(data,0))return 0;visit(data,0x1300);}
 return 0;
}
static int kallsyms_lookup_size_offset(unsigned long address,unsigned long *bytes,unsigned long *offset)
{
 *offset=0;*bytes=address==0x1010?4:16;
 return address==0x1010||address==0x1020||address==0x1080||address==0x1200;
}
'''+section+lookup+storage+r'''
int main(void)
{
 struct btf *btf=btf__new_empty();assert(!libbpf_get_error(btf));
 int word=btf__add_int(btf,"word",4,BTF_INT_SIGNED);
 int record=btf__add_struct(btf,"callbacks",16);assert(record>0);
 assert(btf__add_field(btf,"first",word,0,0)==0);
 int anchor=btf__add_var(btf,"anchor",BTF_VAR_STATIC,word);
 int first=btf__add_var(btf,"same",BTF_VAR_STATIC,record);
 int second=btf__add_var(btf,"same",BTF_VAR_STATIC,record);
 int legacy=btf__add_var(btf,"legacy",BTF_VAR_STATIC,record);
 int missing=btf__add_var(btf,"same",BTF_VAR_STATIC,record);
 assert(btf__add_datasec(btf,".arbitrary.native.section",256)>0);
 assert(!btf__add_datasec_var_info(btf,anchor,16,4));
 assert(!btf__add_datasec_var_info(btf,first,32,16));
 assert(!btf__add_datasec_var_info(btf,second,128,16));
 assert(!ebpfos_core_symbol_address("same",false));
 assert(!ebpfos_core_symbol_address("zero",false));
 assert(operations_storage(btf,first,NULL,16)==0x1020);
 assert(operations_storage(btf,second,NULL,16)==0x1080);
 assert(!operations_storage(btf,first,NULL,17));
 assert(operations_storage(btf,legacy,NULL,16)==0x1200);
 assert(!operations_storage(btf,missing,NULL,16));
 anchor_available=0;assert(!operations_storage(btf,first,NULL,16));
 struct bin_attribute actual={{".arbitrary.native.section"},(void *)0x7000};
 const struct bin_attribute *attributes[]={&actual,NULL};
 struct module_sect_attrs sections={.grp={.bin_attrs=attributes}};
 char names[]="\0same\0";
 Elf_Sym native[]={ {.st_name=1,.st_info=STT_OBJECT,.st_value=0x7020,.st_size=16},
                    {.st_name=1,.st_info=STT_OBJECT,.st_value=0x7080,.st_size=16} };
 struct mod_kallsyms symbols={2,native,names};
 struct module module={.sect_attrs=&sections,.kallsyms=&symbols,
                       .mem={[MOD_RODATA]={.base=(void *)0x7000,.size=256}}};
 assert(module_section_address(&module,".arbitrary.native.section")==0x7000);
 assert(!module_section_address(&module,"missing"));
 assert(!operations_storage_symbol(&module,"same",16));
 assert(operations_storage(btf,first,&module,16)==0x7020);
 assert(operations_storage(btf,second,&module,16)==0x7080);
 assert(!operations_storage(btf,first,&module,17));
 module.mem[MOD_RODATA].size=128;assert(!operations_storage(btf,second,&module,16));
 module.sect_attrs=NULL;assert(!operations_storage(btf,first,&module,16));
 btf__free(btf);return 0;
}
''')
    library=libbpf();binary=tmp_path/'storage'
    subprocess.run(['clang-18','-O2','-Wall','-Wextra','-Werror',source,
        '-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(library.parent.parent/'uapi'),
        library,'-lelf','-lz','-lzstd','-o',binary],check=True)
    subprocess.run([binary],check=True)


def test_storage_variable_uses_section_offsets_and_live_ids(tmp_path):
    source=tmp_path/'storage.c'
    source.write_text(r'''
#include <assert.h>
#include <bpf/btf.h>
#include "btf_slots.h"
int main(void) {
 struct btf *base=btf__new_empty();assert(!libbpf_get_error(base));
 int word=btf__add_int(base,"long",8,BTF_INT_SIGNED);
 int left=btf__add_var(base,"methods",BTF_VAR_STATIC,word);
 int right=btf__add_var(base,"methods",BTF_VAR_STATIC,word);
 assert(btf__add_datasec(base,"arbitrary",64)>0);
 assert(!btf__add_datasec_var_info(base,left,0,8));
 assert(!btf__add_datasec_var_info(base,right,32,8));
 assert(rt_btf_storage_variable(base,"methods",NULL,0)==-ENOTUNIQ);
 assert(rt_btf_storage_variable(base,"methods","arbitrary",0)==left);
 assert(rt_btf_storage_variable(base,"methods","arbitrary",32)==right);
 assert(rt_btf_storage_variable(base,"methods","arbitrary",16)==-ENOENT);
 assert(rt_btf_storage_variable(base,"methods","arbitrary",UINT64_C(1)<<32)==-ENOENT);
 assert(rt_btf_storage_variable(base,"wrong","arbitrary",0)==-ENOENT);
 assert(rt_btf_storage_variable(base,"methods","wrong",0)==-ENOENT);
 int global=btf__add_var(base,"global",BTF_VAR_GLOBAL_ALLOCATED,word);
 assert(btf__add_datasec(base,"final",64)>0);
 assert(!btf__add_datasec_var_info(base,global,8,8));
 assert(rt_btf_storage_variable(base,"global","final",8)==global);
 assert(rt_btf_storage_variable(base,"global","final",40)==global);
 assert(rt_btf_storage_variable(base,"global","wrong",40)==-ENOENT);
 assert(btf__add_var(base,"global",BTF_VAR_GLOBAL_EXTERN,word)>0);
 assert(rt_btf_storage_variable(base,"global","final",40)==global);
 struct btf *split=btf__new_empty_split(base);assert(!libbpf_get_error(split));
 int local=btf__add_var(split,"methods",BTF_VAR_STATIC,word);
 assert(btf__add_datasec(split,"module_data",32)>0);
 assert(!btf__add_datasec_var_info(split,local,8,8));
 assert(rt_btf_storage_variable(split,"methods","module_data",8)==local);
 assert(rt_btf_storage_variable(split,"methods","arbitrary",32)==right);
 assert(rt_btf_storage_variable(split,"methods",NULL,0)==-ENOTUNIQ);
 int shadow=btf__add_var(split,"global",BTF_VAR_STATIC,word);
 assert(btf__add_datasec(split,"shadow",32)>0);
 assert(!btf__add_datasec_var_info(split,shadow,16,8));
 assert(rt_btf_storage_variable(split,"global","final",8)==global);
 assert(rt_btf_storage_variable(split,"global","final",40)==-ENOTUNIQ);
 assert(rt_btf_storage_variable(split,"global","shadow",16)==shadow);
 btf__free(split);btf__free(base);return 0;
}
''')
    library=libbpf();binary=tmp_path/'storage'
    subprocess.run(['clang-18','-O2','-Wall','-Wextra','-Werror',source,
        '-I'+str(ROOT/'runtime/link'),'-I'+str(ROOT/'kernel/tools/lib'),
        '-I'+str(library.parent.parent/'uapi'),library,'-lelf','-lz','-lzstd','-o',binary],check=True)
    subprocess.run([binary],check=True)


def test_resident_storage_is_its_own_relocation_anchor(tmp_path):
    header=(ROOT/'kernel/kernel/ebpfos/operations.c').read_text()
    start=header.index('static unsigned long operations_storage(struct btf')
    lookup=header[start:header.index('\n}\n',start)+3]
    source=tmp_path/'resident.c'
    source.write_text(r'''
#include <assert.h>
#include <stdbool.h>
#include <string.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
typedef unsigned u32;
#define btf_type_by_id btf__type_by_id
#define btf_name_by_offset btf__name_by_offset
#define btf_nr_types btf__type_cnt
#define btf_type_vlen btf_vlen
#define btf_type_is_var btf_is_var
#define btf_type_var_secinfo btf_var_secinfos
struct module { int unused; };
static bool duplicate;
static unsigned long operations_storage_symbol(struct module *module,const char *name,u32 size)
{ (void)module;(void)size;return !strcmp(name,"target") ? (duplicate?0:0x2000) : !strcmp(name,"anchor")?0x1000:0; }
static bool operations_storage_range(struct module *module,unsigned long address,u32 size)
{ (void)module;return address>=0x1000&&address+size<=0x3000; }
static unsigned long module_section_address(struct module *module,const char *name)
{ (void)module;(void)name;return 0; }
'''+lookup+r'''
int main(void) {
 struct btf *types=btf__new_empty();assert(!libbpf_get_error(types));
 int word=btf__add_int(types,"long",8,BTF_INT_SIGNED);
 int anchor=btf__add_var(types,"anchor",BTF_VAR_GLOBAL_ALLOCATED,word);
 int target=btf__add_var(types,"target",BTF_VAR_GLOBAL_ALLOCATED,word);
 assert(btf__add_datasec(types,".rodata",64)>0);
 assert(!btf__add_datasec_var_info(types,anchor,0,8));
 assert(!btf__add_datasec_var_info(types,target,16,8));
 /* Another valid symbol at the stale offset cannot replace the target. */
 assert(operations_storage(types,target,NULL,8)==0x2000);
 struct module module={};
 assert(operations_storage(types,target,&module,8)==0x2000);
 /* Duplicate names retain their existing section-relative resolution. */
 duplicate=true;assert(operations_storage(types,target,NULL,8)==0x1010);
 btf__free(types);return 0;
}
''')
    library=libbpf();binary=tmp_path/'resident'
    subprocess.run(['clang-18','-O2','-Wall','-Wextra','-Werror',source,
        '-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(library.parent.parent/'uapi'),
        library,'-lelf','-lz','-lzstd','-o',binary],check=True)
    subprocess.run([binary],check=True)


def test_source_load_retains_actual_btf_object_id(tmp_path):
    header=(ROOT/'runtime/link/btf_slots.h').read_text()
    start=header.index('static inline int rt_btf_source_load(')
    helper=header[start:header.index('\n}\n',start)+3]
    source=tmp_path/'source-provider.c'
    source.write_text(r'''
#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
static unsigned requested,loads,released;
static int fail;
static int source_fd(__u32 id) {requested=id;return id==10?-ENOENT:id==7?80:81;}
static int source_info(int fd,struct bpf_btf_info *info,__u32 *size) {
 (void)size;info->kernel_btf=1;
 strcpy((char *)(uintptr_t)info->name,fd==80?"vmlinux":"same_module_name");return 0;
}
static struct btf *source_types(__u32 id,struct btf *base) {
 assert(id==9);++loads;return fail?(struct btf *)(intptr_t)-EIO:btf__new_empty_split(base);
}
static int release(int fd) {assert(fd==80||fd==81);++released;return 0;}
#define bpf_btf_get_fd_by_id source_fd
#define bpf_btf_get_info_by_fd source_info
#define btf__load_from_kernel_by_id_split source_types
#define close release
'''+helper+r'''
int main(void) {
 struct btf *base=btf__new_empty(),*types=(void *)1;
 assert(!rt_btf_source_load(7,base,&types)&&!types&&requested==7&&!loads&&released==1);
 assert(rt_btf_source_load(9,base,&types)==81&&requested==9&&loads==1&&released==1);
 assert(types&&btf__base_btf(types)==base);btf__free(types);
 fail=1;assert(rt_btf_source_load(9,base,&types)==-EIO&&!types&&released==2);
 assert(rt_btf_source_load(10,base,&types)==-ENOENT&&!types&&loads==2&&released==2);
 btf__free(base);return 0;
}
''')
    library=libbpf();binary=tmp_path/'source-provider'
    subprocess.run(['clang-18','-O2','-Wall','-Wextra','-Werror',source,
        '-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(library.parent.parent/'uapi'),
        library,'-lelf','-lz','-lzstd','-o',binary],check=True)
    subprocess.run([binary],check=True)


def test_flexible_method_paths_use_variable_allocations(tmp_path):
    source=tmp_path/'flexible.c'
    source.write_text(r'''#include <assert.h>
#include "btf_slots.h"
int main(void) {
 struct btf *types=btf__new_empty();assert(!libbpf_get_error(types));
 int word=btf__add_int(types,"long",8,BTF_INT_SIGNED);
 int prototype=btf__add_func_proto(types,word);
 int callback=btf__add_ptr(types,prototype);
 int pair=btf__add_struct(types,"pair",16);
 assert(!btf__add_field(types,"first",callback,0,0));
 assert(!btf__add_field(types,"second",callback,64,0));
 int array=btf__add_array(types,word,pair,0);
 int holder=btf__add_struct(types,"holder",8);
 assert(!btf__add_field(types,"tag",word,0,0));
 assert(!btf__add_field(types,"methods",array,64,0));
 int variable=btf__add_var(types,"methods",BTF_VAR_STATIC,holder);
 assert(btf__add_datasec(types,".rodata",48)>0);
 assert(!btf__add_datasec_var_info(types,variable,8,40));
 unsigned at=~0U,proto=0;
 assert(!rt_btf_method_slot(types,variable,"methods[1].second",&at,&proto));
 assert(at==32 && proto==(unsigned)prototype);
 assert(rt_btf_method_slot(types,holder,"methods[0].first",&at,NULL)==-ERANGE);
 assert(rt_btf_method_slot(types,variable,"methods[2].first",&at,NULL)==-ERANGE);
 int outer=btf__add_struct(types,"outer",16);
 assert(!btf__add_field(types,"embedded",holder,0,0));
 assert(!btf__add_field(types,"trailing",callback,64,0));
 int embedded=btf__add_var(types,"embedded",BTF_VAR_STATIC,outer);
 assert(btf__add_datasec(types,".data",16)>0);
 assert(!btf__add_datasec_var_info(types,embedded,0,16));
 assert(!rt_btf_method_slot(types,embedded,"trailing",&at,NULL) && at==8);
 assert(rt_btf_method_slot(types,embedded,"embedded.methods[0].first",&at,NULL)==-ERANGE);
 struct btf *split=btf__new_empty_split(types);assert(!libbpf_get_error(split));
 int local=btf__add_var(split,"methods",BTF_VAR_STATIC,holder);
 assert(btf__add_datasec(split,"module_data",56)>0);
 assert(!btf__add_datasec_var_info(split,local,0,56));
 assert(!rt_btf_method_slot(split,local,"methods[2].second",&at,NULL) && at==48);
 assert(rt_btf_method_slot(split,variable,"methods[2].second",&at,NULL)==-ERANGE);
 btf__free(split);
 int pointers=btf__add_array(types,word,callback,0);
 int padded=btf__add_struct(types,"padded",16);
 assert(!btf__add_field(types,"tag",word,0,0));
 assert(!btf__add_field(types,"callbacks",pointers,64,0));
 int padded_var=btf__add_var(types,"padded",BTF_VAR_STATIC,padded);
 int absent=btf__add_var(types,"absent",BTF_VAR_GLOBAL_EXTERN,padded);
 assert(btf__add_datasec(types,"padded_data",16)>0);
 assert(!btf__add_datasec_var_info(types,padded_var,0,16));
 assert(!rt_btf_method_slot(types,padded_var,"callbacks[0]",&at,NULL) && at==8);
 assert(rt_btf_method_slot(types,padded,"callbacks[0]",&at,NULL)==-ERANGE);
 assert(rt_btf_method_slot(types,absent,"callbacks[0]",&at,NULL)==-ERANGE);
 btf__free(types);return 0;
}
''')
    library=libbpf();binary=tmp_path/'flexible'
    subprocess.run(['clang-18','-O2','-Wall','-Wextra','-Werror',source,
        '-I'+str(ROOT/'runtime/link'),'-I'+str(ROOT/'kernel/tools/lib'),
        '-I'+str(library.parent.parent/'uapi'),library,'-lelf','-lz','-lzstd','-o',binary],check=True)
    subprocess.run([binary],check=True)


def test_kernel_callback_walk_respects_flexible_allocation_boundaries(tmp_path):
    text=(ROOT/'kernel/kernel/ebpfos/operations.c').read_text()
    start=text.index('static int operations_fields(')
    walk=text[start:text.index('\n}\n',start)+3]
    source=tmp_path/'fields.c'
    source.write_text(r'''#include <assert.h>
#include <stdbool.h>
#include "btf_slots.h"
typedef unsigned u32;
typedef unsigned long long u64;
#define U32_MAX UINT32_MAX
#define btf_type_vlen btf_vlen
#define btf_type_is_ptr btf_is_ptr
#define btf_type_is_array btf_is_array
#define btf_type_is_func_proto btf_is_func_proto
#define btf_type_is_struct(t) (btf_is_struct(t) || btf_is_union(t))
#define min_t(t,a,b) ((t)(a)<(t)(b)?(t)(a):(t)(b))
static const struct btf_type *btf_type_skip_modifiers(const struct btf *btf,u32 id,u32 *out) {
 int resolved=btf__resolve_type(btf,id);
 if(resolved<0)return NULL;
 if(out)*out=resolved;
 return btf__type_by_id(btf,resolved);
}
static const struct btf_type *btf_resolve_size(const struct btf *btf,const struct btf_type *type,u32 *size) {
 for(u32 id=1;id<btf__type_cnt(btf);++id)if(btf__type_by_id(btf,id)==type) {
  long long bytes=btf__resolve_size(btf,id);
  if(bytes<0 || (unsigned long long)bytes>UINT32_MAX)return NULL;
  *size=bytes;return type;
 }
 return NULL;
}
struct operations_field {u32 offset,pointer_type;};
'''+walk+r'''
int main(void) {
 struct btf *types=btf__new_empty();assert(!libbpf_get_error(types));
 int word=btf__add_int(types,"long",8,BTF_INT_SIGNED);
 int prototype=btf__add_func_proto(types,word);
 int callback=btf__add_ptr(types,prototype);
 int pair=btf__add_struct(types,"pair",16);
 assert(!btf__add_field(types,"first",callback,0,0));
 assert(!btf__add_field(types,"second",callback,64,0));
 int array=btf__add_array(types,word,pair,0);
 int holder=btf__add_struct(types,"holder",8);
 assert(!btf__add_field(types,"tag",word,0,0));
 assert(!btf__add_field(types,"methods",array,64,0));
 struct operations_field fields[4]={};u32 count=0;
 assert(!operations_fields(types,holder,0,40,NULL,&count,true) && count==4);
 count=0;assert(!operations_fields(types,holder,0,40,fields,&count,true));
 assert(count==4);
 for(u32 i=0;i<count;++i)assert(fields[i].offset==8+i*8 && fields[i].pointer_type==(u32)callback);
 count=0;assert(!operations_fields(types,holder,0,8,NULL,&count,true) && !count);
 int outer=btf__add_struct(types,"outer",16);
 assert(!btf__add_field(types,"embedded",holder,0,0));
 assert(!btf__add_field(types,"trailing",callback,64,0));
 count=0;assert(!operations_fields(types,outer,0,16,fields,&count,true));
 assert(count==1 && fields[0].offset==8);
 int fixed_array=btf__add_array(types,word,pair,1);
 int fixed=btf__add_struct(types,"fixed",16);
 assert(!btf__add_field(types,"methods",fixed_array,0,0));
 count=0;assert(!operations_fields(types,fixed,0,40,fields,&count,true));
 assert(count==2 && fields[0].offset==0 && fields[1].offset==8);
 btf__free(types);return 0;
}
''')
    library=libbpf();binary=tmp_path/'fields'
    subprocess.run(['clang-18','-O2','-Wall','-Wextra','-Werror',source,
        '-I'+str(ROOT/'runtime/link'),'-I'+str(ROOT/'kernel/tools/lib'),
        '-I'+str(library.parent.parent/'uapi'),library,'-lelf','-lz','-lzstd','-o',binary],check=True)
    subprocess.run([binary],check=True)


def test_operations_preparation_uses_shared_creator_and_keeps_errno(tmp_path):
    source = tmp_path/'prepare.c'
    source.write_text(r'''
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#define bpf_map__reuse_fd record_reuse
#include "runtime/link/btf_slots.h"
static unsigned want_type,want_var,want_size;
static int original_fd,fail_create,fail_reuse,created,reused;
int rt_operations_map_create(int source,unsigned type,unsigned variable,unsigned size,const char *name)
{
 assert(source==0 && type==want_type && variable==want_var && size==want_size && !name);
 ++created;
 if(fail_create){errno=EACCES;return -1;}
 return original_fd=open("/dev/null",O_RDONLY);
}
int record_reuse(struct bpf_map *map,int fd)
{assert(map==(void *)1 && fd==original_fd);++reused;return fail_reuse?-EINVAL:0;}
int main(void)
{
 struct btf *btf=btf__new_empty();assert(btf);
 int proto=btf__add_func_proto(btf,0);assert(proto>0);
 int pointer=btf__add_ptr(btf,proto);assert(pointer>0);
 int record=btf__add_struct(btf,"control_ops",sizeof(void *));assert(record>0);
 assert(!btf__add_field(btf,"callback",pointer,0,0));
 int variable=btf__add_var(btf,"control_table",BTF_VAR_GLOBAL_ALLOCATED,record);assert(variable>0);
 want_type=record;want_var=variable;want_size=sizeof(void *);
 unsigned root=0,size=0;
 assert(!rt_btf_operations_prepare(btf,0,"control_table",NULL,0,(void *)1,&root,&size));
 assert(root==want_var && size==want_size && created==1 && reused==1);
 assert(fcntl(original_fd,F_GETFD)==-1 && errno==EBADF);
 fail_create=1;
 assert(rt_btf_operations_prepare(btf,0,"control_table",NULL,0,(void *)1,&root,&size)==-EACCES);
 assert(created==2 && reused==1);
 fail_create=0;fail_reuse=1;
 assert(rt_btf_operations_prepare(btf,0,"control_table",NULL,0,(void *)1,&root,&size)==-EINVAL);
 assert(created==3 && reused==2);
 assert(fcntl(original_fd,F_GETFD)==-1 && errno==EBADF);
 btf__free(btf);return 0;
}
''')
    subprocess.run(['clang-18','-I'+str(ROOT),'-I'+str(ROOT/'kernel/tools/lib'),
        '-I'+str(ROOT/'kernel/tools/include/uapi'),source,libbpf(),'-lelf','-lz','-lzstd','-o',tmp_path/'check'],check=True)
    subprocess.run([tmp_path/'check'],check=True)
