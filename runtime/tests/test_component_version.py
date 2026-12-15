"""Real ELF/skeleton controls; kernel execution is in the KVM companion."""
import errno
from pathlib import Path
import subprocess

import pytest

from tools import toolchain
from runtime.link.component_version import ComponentVersion, build_library

ROOT = Path(__file__).resolve().parents[2]
KERNEL = ROOT/'kernel'
COMPONENT = dict(id='operations:test', members=['rt_component_a', 'rt_component_b'],
                 entry_points=['rt_component_a', 'rt_component_b'])


@pytest.fixture(scope='module')
def artifacts(tmp_path_factory):
    work = tmp_path_factory.mktemp('component-objects')
    library = build_library(work/'library', kernel_source=KERNEL)
    generated_headers = toolchain.path('libbpf', kernel_source=KERNEL).parent
    for name, flags in [('same', []), ('missing', ['-DMISSING_MEMBER']),
                        ('second', ['-DREVERSE_ROOTS', '-DROOT_A=second_a', '-DROOT_B=second_b'])]:
        subprocess.run(['clang-18', '-O2', '-g', '-fno-strict-overflow', '-target', 'bpf',
                        '-I'+str(KERNEL/'tools/include/uapi'), '-I'+str(KERNEL/'tools/lib'),
                        '-I'+str(generated_headers), '-I/usr/include/x86_64-linux-gnu', *flags,
                        ROOT/'runtime/tests/component_versions.bpf.c', '-c', '-o', work/(name+'.o')], check=True)
    return work, library


def test_open_is_read_only_and_root_names_do_not_define_members(artifacts):
    work, library = artifacts
    for name in ['same', 'second']:
        with ComponentVersion(COMPONENT, work/(name+'.o'), library=library) as version:
            assert version.programs() == [dict(member='rt_component_a', fd=-1),
                                          dict(member='rt_component_b', fd=-1)]
            assert version.libbpf_version
        assert not version.handle.value


def test_field_requests_require_safe_and_a_readable_table(artifacts, tmp_path):
    work, library = artifacts
    table = tmp_path/'fields.tsv'
    with ComponentVersion(COMPONENT, work/'same.o', library=library) as version:
        with pytest.raises(OSError) as failure:
            version.load(field_requests=table)
        assert failure.value.errno == errno.EINVAL
    with ComponentVersion(COMPONENT, work/'same.o', library=library, policy='safe') as version:
        with pytest.raises(FileNotFoundError):
            version.load(field_requests=table)
        table.write_text('writer 12 8\n')
        with pytest.raises(OSError) as failure:
            version.load(field_requests=table)
        assert failure.value.errno == errno.EINVAL
        assert all(p['fd'] == -1 for p in version.programs())


def test_epoch_requires_global_scope(artifacts):
    work, library = artifacts
    with ComponentVersion(COMPONENT, work/'same.o', library=library) as version:
        for scope in ('pid', 'cgroup', 'object'):
            with pytest.raises(OSError) as failure:
                version.bind(scope=scope, pid=1, cgroup='/unused', epoch=True)
            assert failure.value.errno == errno.EOPNOTSUPP


def test_missing_program_cannot_be_opened(artifacts):
    work, library = artifacts
    with pytest.raises(OSError) as missing:
        ComponentVersion(COMPONENT, work/'missing.o', library=library)
    assert missing.value.errno == errno.ENOENT




def test_rebuilding_library_preserves_open_object_mapping(artifacts):
    work, library = artifacts
    with ComponentVersion(COMPONENT, work/'same.o', library=library) as version:
        inode = library.stat().st_ino
        build_library(library.parent, kernel_source=KERNEL)
        assert library.stat().st_ino == inode
        assert len(version.programs()) == 2


def test_pin_failure_removes_only_the_new_directory(artifacts, tmp_path):
    work, library = artifacts
    existing = tmp_path/'existing'
    existing.mkdir()
    marker = existing/'keep'
    marker.write_text('owned by caller')
    with ComponentVersion(COMPONENT, work/'same.o', library=library) as version:
        with pytest.raises(OSError) as failure:
            version.pin(existing)
        assert failure.value.errno == errno.EEXIST
        assert marker.read_text() == 'owned by caller'
        new = tmp_path/'new'
        with pytest.raises(OSError):
            version.pin(new)
        assert not new.exists()


def test_scoped_targets_keep_each_programs_actual_provider(tmp_path, artifacts):
    """Loaded and reopened versions must not resolve module IDs in Core BTF."""
    work, _ = artifacts
    source = (ROOT/'runtime/link/component_version.c').read_text()
    entry = source[source.index('static int entry_programs('):source.index('int rt_component_version_link(')]
    types = source[source.index('static int compare_member('):source.index('void rt_component_version_close(')]
    harness = r'''
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include "runtime/link/cgroup_rule.h"
static int program_info(int,struct bpf_prog_info *,__u32 *);
static struct btf *jit_types(__u32);
static int map_update(int,const void *,const void *,__u64);
#define bpf_map_update_elem map_update
#define bpf_prog_get_info_by_fd program_info
#define btf__load_from_kernel_by_id jit_types
#include "runtime/link/btf_slots.h"
#undef bpf_prog_get_info_by_fd
#undef btf__load_from_kernel_by_id
#undef bpf_map_update_elem
static int map_update(int map,const void *key,const void *value,__u64 flags) {
 assert(map==77 && !*(const uint32_t *)key && flags==BPF_ANY);
 uint64_t first,last;memcpy(&first,value,sizeof(first));
 memcpy(&last,(const char *)value+32,sizeof(last));
 assert(first==9 && last==11);errno=EPERM;return -1;
}
struct member {char *name;int fd,entry,table_only,kind;char *target;char **bindings;size_t binding_count;};
struct operations_table {int fd;};
struct rt_component_version {struct member *members;size_t count,table_count;struct operations_table *tables;};
static struct btf *core;
static unsigned opened,closed,published;
static int local_id;
static struct btf *fixture_base(void) {
 core=btf__new_empty();assert(!libbpf_get_error(core));
 assert(btf__add_int(core,"long",8,BTF_INT_SIGNED)>0);
 int proto=btf__add_func_proto(core,1);assert(proto>0);
 assert(btf__add_func(core,"core",BTF_FUNC_GLOBAL,proto)>0);return core;
}
static int program_info(int fd,struct bpf_prog_info *info,__u32 *size) {
 (void)size;
 if(fd>=20) {
  info->id=fd;info->jited_prog_len=300;
  if(fd==22)return 0;
  if(info->jited_ksyms) {
   uint64_t *addresses=(void *)(uintptr_t)info->jited_ksyms;
   uint32_t *lengths=(void *)(uintptr_t)info->jited_func_lens;
   struct bpf_func_info *functions=(void *)(uintptr_t)info->func_info;
   addresses[0]=0x1000;addresses[1]=0x2000;lengths[0]=100;lengths[1]=200;
   functions[0].type_id=3;functions[1].type_id=4;
  } else {
   info->nr_jited_ksyms=info->nr_jited_func_lens=info->nr_func_info=2;
   info->btf_id=fd==21?0:900;
  }
  return 0;
 }
 info->attach_btf_obj_id=fd==10?100:fd==11?101:102;
 info->attach_btf_id=fd==10?3:4;return 0;
}
static struct btf *jit_types(__u32 id) {
 assert(id==900);struct btf *types=btf__new_empty();assert(!libbpf_get_error(types));
 int word=btf__add_int(types,"long",8,BTF_INT_SIGNED);
 int prototype=btf__add_func_proto(types,word);assert(word==1&&prototype==2);
 assert(btf__add_func(types,"shared_function_alpha",BTF_FUNC_GLOBAL,prototype)==3);
 assert(btf__add_func(types,"shared_function_beta",BTF_FUNC_GLOBAL,prototype)==4);
 return types;
}
static int release_fd(int fd) {if(fd>=301&&fd<=302)++closed;return 0;}
static int source_load(uint32_t id,struct btf *base,struct btf **out) {
 *out=NULL;if(id==100)return 0;
 *out=btf__new_empty_split(base);assert(!libbpf_get_error(*out));
 local_id=btf__add_func(*out,"local",BTF_FUNC_GLOBAL,2);assert(local_id>0);
 ++opened;return id==101?301:302;
}
static int source_open(const char *name,struct btf *base,struct btf **out)
 {assert(!name);return source_load(100,base,out);}
static size_t target_count(const struct rt_component_version *v) {
 size_t n=0;for(size_t i=0;i<v->count;++i) {
  if(v->members[i].entry&&!v->members[i].table_only)
   n+=v->members[i].binding_count?v->members[i].binding_count:1;
 }
 return n;
}
static int publish(int cgroup,const struct bpf_kernel_rule_version *versions,
 uint32_t count,char *log,uint32_t size) {
 (void)log;(void)size;assert(cgroup==8&&count==1);
 assert(!versions->function_flags&&!versions->function_prog_fds);
 assert(versions->function_count==3);
 const struct bpf_kernel_rule_function *f=(void *)(uintptr_t)versions->function_btf_ids;
 assert(f[0].btf_obj_fd==0&&f[0].btf_id==3&&f[0].prog_fd==10);
 assert(f[1].btf_obj_fd==301&&f[1].btf_id==(unsigned)local_id&&f[1].prog_fd==11);
 assert(f[2].btf_obj_fd==302&&f[2].btf_id==f[1].btf_id&&f[2].prog_fd==12);
 ++published;return 99;
}
static int process_publish(uint64_t process,const struct bpf_kernel_rule_version *versions,
 uint32_t count,int cgroup,char *log,uint32_t size) {
 assert(process==77&&!cgroup);
 return publish(8,versions,count,log,size);
}
static int global_publish(int program,int target,enum bpf_attach_type kind,
 const struct bpf_link_create_opts *options) {
 assert(!program&&!target&&kind==BPF_TRACE_ENTRY&&options->entry.count==1);
 assert(options->entry.target_btf_ids[0]==3&&options->entry.prog_fds[0]==10);
 ++published;return 88;
}
#define btf__load_vmlinux_btf fixture_base
#define bpf_prog_get_info_by_fd program_info
#define rt_btf_source_open source_open
#define rt_btf_source_load source_load
#define rt_cgroup_rule_create publish
#define rt_process_rule_create process_publish
#define bpf_link_create global_publish
#define close release_fd
'''
    harness += types + entry + r'''
int main(void) {
 struct btf *external=btf__new_empty();assert(!libbpf_get_error(external));
 int external_int=btf__add_int(external,"int",4,BTF_INT_SIGNED);
 int external_proto=btf__add_func_proto(external,external_int);
 assert(btf__add_func(external,"imported",BTF_FUNC_EXTERN,external_proto)>0);
 struct member imported={.name="imported"};
 struct rt_component_version external_version={.members=&imported,.count=1};
 assert(!member_types(&external_version,external) && imported.kind==1);
 btf__free(external);
 /* Resolve coordinates from real BTF without turning source extents into an
  * admission rule. These metadata-only calls neither read nor publish data. */
 struct btf *methods=btf__new_empty();assert(!libbpf_get_error(methods));
 int method_int=btf__add_int(methods,"int",4,BTF_INT_SIGNED);
 int method_proto=btf__add_func_proto(methods,method_int);
 int method_pointer=btf__add_ptr(methods,method_proto);
 int method_array=btf__add_array(methods,method_int,method_pointer,2);
 int method_record=btf__add_struct(methods,"methods",16);
 assert(!btf__add_field(methods,"methods",method_array,0,0));
 uint32_t method_offset,method_type;
 assert(!rt_btf_path_index("4294967297",10,&method_offset) && method_offset==1);
 assert(!rt_btf_method_slot(methods,method_record,"methods[1]",&method_offset,&method_type));
 assert(method_offset==8 && method_type==(unsigned)method_proto);
 assert(!rt_btf_method_slot(methods,method_record,"methods[4]",&method_offset,&method_type));
 assert(method_offset==32 && method_type==(unsigned)method_proto);
 btf__free(methods);
 /* Local buffer sizing follows all requested stores; the backend's error
  * remains visible. This stub is not a kernel map-publication test. */
 const struct rt_btf_method updates[]={{.offset=0,.fd=9},{.offset=32,.fd=11}};
 assert(rt_btf_operations_populate(77,16,updates,2)==-EPERM);
 struct btf *storage=btf__new_empty();assert(!libbpf_get_error(storage));
 int integer=btf__add_int(storage,"int",4,BTF_INT_SIGNED);
 int unique=btf__add_var(storage,"unique_local",BTF_VAR_STATIC,integer);
 int local_first=btf__add_var(storage,"duplicate_local",BTF_VAR_STATIC,integer);
 int local_second=btf__add_var(storage,"duplicate_local",BTF_VAR_STATIC,integer);
 assert(btf__add_datasec(storage,".rodata",4096)>0);
 assert(!btf__add_datasec_var_info(storage,unique,32,4));
 assert(!btf__add_datasec_var_info(storage,local_first,64,4));
 assert(!btf__add_datasec_var_info(storage,local_second,96,4));
 assert(rt_btf_storage_variable(storage,"unique_local",".rodata",1024)==unique);
 assert(rt_btf_storage_variable(storage,"duplicate_local",".rodata",1024)==local_second);
 assert(rt_btf_storage_variable(storage,"duplicate_local",".rodata",96)==local_second);
 btf__free(storage);
 struct rt_bpf_jit_location location;
 assert(!rt_bpf_jit_metadata(20,"shared_function_beta",&location));
 assert(location.id==20&&location.address==0x2000&&location.length==200);
 assert(!strcmp(location.identity,"btf_function"));
 assert(!rt_bpf_jit_metadata(20,"shared_function_alpha",&location));
 assert(location.address==0x1000&&location.length==100);
 assert(!strcmp(location.identity,"btf_function"));
 assert(!rt_bpf_jit_metadata(20,"unmatched",&location));
 assert(location.address==0x1000&&!strcmp(location.identity,"program_name"));
 assert(!rt_bpf_jit_metadata(21,"shared_function_beta",&location));
 assert(location.address==0x1000&&!strcmp(location.identity,"program_name"));
 assert(rt_bpf_jit_metadata(22,"shared_function_beta",&location)==-ENODATA);
 assert(!location.address&&!location.length&&!location.identity);
 struct btf *native=fixture_base(),*aliases=btf__new_empty();assert(aliases);
 int first=btf__add_func(native,"first",BTF_FUNC_GLOBAL,2);
 int second=btf__add_func(native,"second",BTF_FUNC_GLOBAL,2);
 int fallback=btf__add_func(native,"source",BTF_FUNC_GLOBAL,2);
 int word=btf__add_int(aliases,"word",8,0),prototype=btf__add_func_proto(aliases,word);
 assert(!btf__add_func_param(aliases,"value",word));
 int function=btf__add_func(aliases,"source",BTF_FUNC_GLOBAL,prototype);
 int other=btf__add_func(aliases,"other",BTF_FUNC_GLOBAL,prototype);
 assert(first>0&&second>0&&fallback>0&&function>0&&other>0);
 assert(btf__add_decl_tag(aliases,"component.target/second",function,0)>0);
 assert(btf__add_decl_tag(aliases,"unrelated",function,-1)>0);
 assert(btf__add_decl_tag(aliases,"component.target/missing",function,-1)>0);
 assert(btf__add_decl_tag(aliases,"component.target/first",function,-1)>0);
 assert(btf__add_decl_tag(aliases,"component.target/second",function,-1)>0);
 assert(btf__add_decl_tag(aliases,"component.target/second",other,-1)>0);
 const struct btf_type *owner=btf__type_by_id(aliases,function);
 unsigned int cursor=0;const char *tag;
 const char *expected[]={"unrelated","component.target/missing","component.target/first","component.target/second"};
 for(unsigned int i=0;i<sizeof(expected)/sizeof(*expected);++i) {
  tag=cell_next_decl_tag(aliases,owner,-1,&cursor);assert(tag&&!strcmp(tag,expected[i]));
 }
 assert(!cell_next_decl_tag(aliases,owner,-1,&cursor));
 assert(rt_btf_callable_target(native,aliases,"source")==first);
 assert(rt_btf_callable_target(native,aliases,"other")==second);
 assert(rt_btf_callable_target(native,NULL,"source")==fallback);
 assert(rt_btf_callable_target(native,aliases,"unbound")==-ENOENT);
 const char bytes[]="component.target/first\0suffix";
 const char *value=cell_component_target(bytes,sizeof(bytes)-1);
 assert(value&&!memcmp(value,"first\0suffix",12));
 assert(!cell_component_target(bytes,strlen("component.target")-1));
 assert(!cell_component_target("component.other/first",strlen("component.other/first")));
 assert(btf__add_decl_tag(native,"component.target/base",first,-1)>0);
 struct btf *split=btf__new_empty_split(native);assert(split);
 int split_function=btf__add_func(split,"split_source",BTF_FUNC_GLOBAL,2);
 assert(btf__add_decl_tag(split,"component.target/local",split_function,-1)>0);
 cursor=0;tag=cell_next_decl_tag(split,btf__type_by_id(split,first),-1,&cursor);
 assert(tag&&!strcmp(tag,"component.target/base"));
 assert(!cell_next_decl_tag(split,btf__type_by_id(split,first),-1,&cursor));
 cursor=0;tag=cell_next_decl_tag(split,btf__type_by_id(split,split_function),-1,&cursor);
 assert(tag&&!strcmp(tag,"component.target/local"));
 assert(!cell_next_decl_tag(split,btf__type_by_id(split,split_function),-1,&cursor));
 btf__free(split);btf__free(aliases);btf__free(native);
 char *bindings[]={"local"};
 struct member members[]={ {.name="source_core",.fd=10,.entry=1},
  {.name="one",.fd=11,.entry=1,.bindings=bindings,.binding_count=1},
  {.name="two",.fd=12,.entry=1,.bindings=bindings,.binding_count=1} };
 struct rt_component_version v={.members=members,.count=3};
 assert(create_link(&v,NULL,8,0,0,0)==99&&published==1&&opened==closed);
 members[1].binding_count=members[2].binding_count=0;
 assert(create_link(&v,NULL,8,0,0,0)==99&&published==2&&opened==closed);
 assert(create_link(&v,NULL,-1,0,0,77)==99&&published==3&&opened==closed);
 v.count=1;
 assert(create_link(&v,NULL,-1,0,0,0)==88&&published==4&&opened==closed);
 v.count=3;
 members[1].binding_count=members[2].binding_count=1;
 bindings[0]="missing";
 assert(create_link(&v,NULL,8,0,0,0)==-ENOENT&&published==4&&opened==closed);
 return 0;
}
'''
    path = tmp_path/'provider.c';path.write_text(harness)
    binary = tmp_path/'provider'
    subprocess.run(['clang-18','-std=gnu11','-Wall','-Wextra','-Werror',
        '-I'+str(ROOT),'-I'+str(KERNEL/'tools/include/uapi'),'-I'+str(KERNEL/'include/uapi'),'-I'+str(KERNEL/'tools/lib'),
        path,toolchain.path('libbpf', kernel_source=KERNEL),
        '-lelf','-lz','-lzstd','-o',binary],check=True)
    subprocess.run([binary],check=True)
