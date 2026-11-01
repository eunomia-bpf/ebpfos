"""Only observed JIT failure selects native; other failures are pipeline bugs."""
import json
import subprocess
import errno

import pytest

from tests.toolchain import ROOT, WORK, libbpf


@pytest.mark.parametrize("refusal", [errno.EOPNOTSUPP, errno.EPROTOTYPE])
def test_failed_component_and_receipt(tmp_path, refusal):
    libbpf()
    uapi = tmp_path/'uapi/linux'
    uapi.mkdir(parents=True)
    subprocess.run(['sh', 'scripts/headers_install.sh',
                    'include/uapi/linux/bpf_kernel_rule.h',
                    str(uapi/'bpf_kernel_rule.h')], cwd=ROOT/'kernel', check=True)
    source = tmp_path/'check.c'
    source.write_text(r'''#define main image_link_main
#include "runtime/link/image_link.c"
#undef main
#include <assert.h>
int main(int argc, char **argv) {
 assert(argc == 3);
 int refusal=-atoi(argv[2]);
 struct object failed = {}, independent = {};
 struct entry set[] = {
  {.object=&failed,.target="first",.program="a",.fd=-1},
  {.object=&failed,.target="second",.program="b",.fd=44},
  {.object=&independent,.target="third",.program="c",.fd=55},
 };
 entries=set;count=3;
 failed.log="unsupported native call";
 failed.loading=&set[0];
 /* A plan error before a real load and resource exhaustion remain fatal. */
 assert(!retain_native_object(&failed,-ENOENT));
 assert(!retain_native_object(&failed,-ENOMEM));
 assert(!failed.native_error && set[1].fd==44);
 failed.loading=NULL;
 assert(!retain_native_object(&failed,-EINVAL));
 /* A libbpf relocation failure is a pipeline bug, not a JIT decision. */
 failed.load_error=refusal;
 assert(!retain_native_object(&failed,refusal));
 assert(!failed.native_error && set[1].fd==44);
 /* An actual missing JIT image is the only loader native outcome. */
 failed.native_error=refusal;
 assert(retain_native_object(&failed,refusal));
 assert(set[0].fd==-1 && set[1].fd==-1 && set[2].fd==55);
 assert(failed.native_error==refusal);
 assert(!strcmp(failed.native_rejection,failed.log));
 assert(!append_member("first",&set[0],"",NULL));
 assert(!append_member("second",&set[1],"",NULL));
 assert(!append_member("third",&set[2],"",NULL));
 /* A native private copy keeps the source function's aggregate native. */
 assert(!append_member("shared",&set[0],"",NULL));
 assert(!append_member("shared",&set[2],"",NULL));
 qsort(function_members,nfunction_members,sizeof(*function_members),compare_members);
 assert(!write_tier_result(argv[1],0,true,true,"entry_link"));
 /* A prepared table field publishes the callable without a text target. */
 set[2].table_only=true;
 struct image_method method={.entry=&set[2]};
 struct image_table table={.fd=77,.methods=&method,.count=1};tables=&table;
 char *path=NULL;assert(asprintf(&path,"%s-table",argv[1])>=0);
 assert(!write_tier_result(path,0,true,true,"entry_link"));free(path);
 table.fd=-1;assert(asprintf(&path,"%s-unbound",argv[1])>=0);
 assert(!write_tier_result(path,0,true,true,"entry_link"));free(path);
 free_function_members();free(failed.native_rejection);
}
''')
    binary = tmp_path/'check'
    subprocess.run(['clang-18', '-O2', '-ffunction-sections', '-fdata-sections',
                    '-Wl,--gc-sections', '-I'+str(ROOT), '-I'+str(tmp_path/'uapi'),
                    '-I'+str(WORK/'uapi'), '-I'+str(ROOT/'kernel/tools/lib'),
                    source, '-o', binary], check=True)
    receipt = tmp_path/'receipt.json'
    subprocess.run([binary, receipt, str(refusal)], check=True)
    result = json.loads(receipt.read_text())
    assert result['linked_entries'] == result['restored_entries'] == 1
    assert result['loaded_programs'] == dict(verified=1, trusted=0)
    assert result['function_counts'] == dict(verified=1, trusted=0, native=3)
    for suffix, bound in [('-table', True), ('-unbound', False)]:
        rows=json.loads(receipt.with_name(receipt.name+suffix).read_text())['functions']
        publication=next(row for row in rows if row['function']=='third')['copies'][0]['load']['publication']
        assert publication==(dict(mechanism='entry_link',published=True,restored=True) if bound else None)
    for row in result['functions']:
        if row['function'] in ('first', 'second'):
            load = row['copies'][0]['load']
            assert load['tier'] == 'native' and load['native_error'] < 0
            assert load['native_rejection'] == 'unsupported native call'
            assert load['publication'] == dict(mechanism='entry_link', published=False, restored=False)
        elif row['function'] == 'third':
            assert row['copies'][0]['load']['publication'] == dict(
                mechanism='entry_link', published=True, restored=True)


def test_image_targets_share_one_program_loading_policy(tmp_path):
    libbpf()
    uapi=tmp_path/'uapi/linux';uapi.mkdir(parents=True)
    subprocess.run(['sh','scripts/headers_install.sh','include/uapi/linux/bpf_kernel_rule.h',
                    str(uapi/'bpf_kernel_rule.h')],cwd=ROOT/'kernel',check=True)
    source=tmp_path/'targets.c'
    source.write_text(r'''#define _GNU_SOURCE
#include <stdio.h>
#include <sys/resource.h>
#include <assert.h>
#include <string.h>
static struct rlimit requested;
static int real_limits;
static int model_getrlimit(__rlimit_resource_t resource,struct rlimit *limit)
{if(real_limits)return getrlimit(resource,limit);assert(resource==RLIMIT_NOFILE);*limit=(struct rlimit){128,256};return 0;}
static int model_setrlimit(__rlimit_resource_t resource,const struct rlimit *limit)
{if(real_limits)return setrlimit(resource,limit);assert(resource==RLIMIT_NOFILE);requested=*limit;return 0;}
static FILE *model_fopen(const char *path,const char *mode)
{return !real_limits&&!strcmp(path,"/proc/sys/fs/nr_open")?NULL:fopen(path,mode);}
#define getrlimit model_getrlimit
#define setrlimit model_setrlimit
#define fopen model_fopen
#define main image_link_main
#include "runtime/link/image_link.c"
#undef main
#include <assert.h>
int main(int argc, char **argv) {
 assert(argc==3);
 int rc=read_plan(argv[1]);
 if (atoi(argv[2])==1) {assert(rc==-EINVAL);return 0;}
 if (atoi(argv[2])==2) {
  struct rlimit original;assert(!rc);real_limits=1;
  assert(reserve_file_descriptors(&original));
  for(size_t i=0;i<count;++i)assert(open("/dev/null",O_RDONLY|O_CLOEXEC)>=0);
  puts("descriptor_budget_pass");return 0;
 }
 assert(!rc && count==3);
 assert(entries[0].load_index==0 && entries[1].load_index==0);
 assert(entries[2].load_index==2);
 assert(!strcmp(entries[0].target,"native_primary"));
 assert(!strcmp(entries[1].target,"native_peer"));
 assert(entries[0].object==entries[1].object);
 struct rlimit original;
 assert(reserve_file_descriptors(&original));
 assert(original.rlim_cur==128 && original.rlim_max==256);
 assert(requested.rlim_cur==256+count && requested.rlim_max==256+count);
}
''')
    binary=tmp_path/'targets'
    subprocess.run(['clang-18','-O2','-static','-ffunction-sections','-fdata-sections','-Wl,--gc-sections',
                    '-I'+str(ROOT),'-I'+str(tmp_path/'uapi'),'-I'+str(WORK/'uapi'),
                    '-I'+str(ROOT/'kernel/tools/lib'),source,'-o',binary],check=True)
    first='one.o\troot\tnative_primary\tauto\t-\n'
    peer='one.o\troot\tnative_peer\tauto\t-\n'
    other='one.o\tother\tother\tauto\t-\n'
    plan=tmp_path/'image.tsv';plan.write_text(first+peer+other)
    subprocess.run([binary,plan,'0'],check=True)
    for invalid in (peer.replace('auto','trusted'),peer.replace('native_peer','native_primary'),
                    peer.replace('\t-\n','\tother-frames.tsv\n')):
        plan.write_text(first+invalid+other)
        subprocess.run([binary,plan,'1'],check=True)


def test_trusted_source_context_defers_target_binding_to_publication(tmp_path):
    library = libbpf()
    uapi = tmp_path/'uapi/linux';uapi.mkdir(parents=True)
    subprocess.run(['sh', 'scripts/headers_install.sh', 'include/uapi/linux/bpf_kernel_rule.h',
                    str(uapi/'bpf_kernel_rule.h')], cwd=ROOT/'kernel', check=True)
    program = tmp_path/'source.c';obj = tmp_path/'source.o'
    program.write_text('__attribute__((noinline)) long source(long x){return x+1;}\n'
                       '__attribute__((section("component/source"))) '
                       'int load(unsigned long *ctx){return source(ctx[0]);}\n')
    subprocess.run(['clang-18','-target','bpf','-g','-O2','-c',program,'-o',obj],check=True)
    source = tmp_path/'check.c'
    source.write_text(r'''#include <bpf/libbpf.h>
static int selected_target(struct bpf_program *,int,const char *);
static int load_attempt(struct bpf_object *);
#define bpf_program__set_attach_target selected_target
#define bpf_object__load load_attempt
#define main image_link_main
#include "runtime/link/image_link.c"
#undef main
#undef bpf_object__load
#undef bpf_program__set_attach_target
#include <assert.h>
static int attached;
static unsigned source_target;
static int selected_target(struct bpf_program *p,int fd,const char *name) {
 assert(!strcmp(name,"native_source"));++attached;return 0;
}
static int load_attempt(struct bpf_object *object) {
 struct bpf_program *program=bpf_object__find_program_by_name(object,"load");
 struct bpf_prog_load_opts opts={.sz=sizeof(opts),.expected_attach_type=BPF_TRACE_REPLACE};
 assert(!prepare_program(program,&opts,(long)&entries[0]));
 bool unbound=entries[0].tier==BPF_PROG_TIER_TRUSTED;
 assert(attached==!unbound);
 assert(opts.attach_btf_id==(unbound?0:source_target));
 assert(opts.attach_btf_obj_fd==(unbound?0:31));
 assert(bpf_program__type(program)==BPF_PROG_TYPE_TRACING);
 assert(opts.expected_attach_type==BPF_TRACE_REPLACE);
 return -ECANCELED;
}
int main(int argc,char **argv) {
 assert(argc==2);source_fd=31;
 struct btf *types=btf__new_empty();assert(!libbpf_get_error(types));
 int word=btf__add_int(types,"long",8,BTF_INT_SIGNED);
 int proto=btf__add_func_proto(types,word);
 assert(word>0&&proto>0);
 assert(!btf__add_func_param(types,"value",word));
 int function=btf__add_func(types,"native_source",BTF_FUNC_GLOBAL,proto);
 assert(function>0);source_target=function;source_types=types;
 for(unsigned mode=0;mode<2;++mode) {
  attached=0;
  char log[1]={0};struct object object={.path=argv[1],.log=log};
  struct entry entry={.object=&object,.program="load",.target="native_source",
   .target_id=source_target,.tier=mode?BPF_PROG_TIER_TRUSTED:BPF_PROG_TIER_VERIFIED};
  entries=&entry;count=1;
  assert(load_object_attempt(&object)==-ECANCELED);
  bpf_object__close(object.bpf);
 }
 btf__free(types);
}
''')
    binary = tmp_path/'check'
    subprocess.run(['clang-18','-O2','-ffunction-sections','-fdata-sections','-Wl,--gc-sections',
                    '-I'+str(ROOT),'-I'+str(tmp_path/'uapi'),'-I'+str(WORK/'uapi'),
                    '-I'+str(ROOT/'kernel/tools/lib'),source,ROOT/'runtime/link/entry_bpf.c',library,'-lelf','-lz','-lzstd',
                    '-o',binary],check=True)
    subprocess.run([binary,obj],check=True)


@pytest.mark.parametrize('section',['source_method','legacy_adapter'])
@pytest.mark.parametrize('table_only',[False,True])
def test_table_load_context_preserves_program_source_identity(tmp_path,section,table_only):
    library=libbpf()
    uapi=tmp_path/'uapi/linux';uapi.mkdir(parents=True)
    subprocess.run(['sh','scripts/headers_install.sh','include/uapi/linux/bpf_kernel_rule.h',
                    str(uapi/'bpf_kernel_rule.h')],cwd=ROOT/'kernel',check=True)
    program=tmp_path/'method.c'
    program.write_text('__attribute__((noinline,btf_decl_tag("component.target/native_method"))) '
                       'long source_method(long x){return x+1;}\n'
                       '__attribute__((section("component/'+section+'"))) '
                       'int load(unsigned long *ctx){return source_method(ctx[0]);}\n')
    obj=tmp_path/'method.o'
    subprocess.run(['clang-18','-target','bpf','-O2','-g','-c',program,'-o',obj],check=True)
    source=tmp_path/'context.c'
    source.write_text(r'''#include <bpf/libbpf.h>
static int selected_target(struct bpf_program *, int, const char *);
#define bpf_program__set_attach_target selected_target
#define main image_link_main
#include "runtime/link/image_link.c"
#undef main
#undef bpf_program__set_attach_target
#include <assert.h>
static int actual,wanted_id;
static const char *wanted;
static int selected_target(struct bpf_program *program, int fd, const char *name) {
 (void)program;(void)fd;
 assert(!strcmp(name,wanted));
 assert(entries[0].target_id==(uint32_t)wanted_id);
 return -ECANCELED; /* Stop before any kernel load; KVM checks execution. */
}
int main(int argc,char **argv) {
 assert(argc==4);
 struct btf *native=btf__new_empty();assert(!libbpf_get_error(native));
 int integer=btf__add_int(native,"long",8,BTF_INT_SIGNED);
 int prototype=btf__add_func_proto(native,integer);
 actual=btf__add_func(native,"native_method",BTF_FUNC_GLOBAL,prototype);
 int peer=btf__add_func(native,"peer",BTF_FUNC_GLOBAL,prototype);
 assert(actual>0&&peer>0);source_types=native;
 const char *names[]={"peer","source_method","peer"};
 for(unsigned i=0;i<3;++i) {
  struct object object={.path=argv[1]};
  struct entry entry={.object=&object,.program="load",.target=(char*)names[i],
      .table_only=true,.target_id=i?peer:0};
  if(atoi(argv[2])) {entry.target="native_method";entry.target_id=actual;}
  wanted="native_method";wanted_id=actual;
  if(!atoi(argv[3])) {
   entry.table_only=false;entry.target="peer";
   wanted="peer";wanted_id=entry.target_id;
  }
  entries=&entry;count=1;
  assert(load_object_attempt(&object)==-ECANCELED);
  bpf_object__close(object.bpf);
 }
 btf__free(native);return 0;
}
''')
    binary=tmp_path/'context'
    subprocess.run(['clang-18','-O2','-ffunction-sections','-fdata-sections','-Wl,--gc-sections',
                    '-I'+str(ROOT),'-I'+str(tmp_path/'uapi'),'-I'+str(WORK/'uapi'),
                    '-I'+str(ROOT/'kernel/tools/lib'),source,ROOT/'runtime/link/entry_bpf.c',library,'-lelf','-lz','-lzstd',
                    '-o',binary],check=True)
    subprocess.run([binary,obj,str(int(section=='legacy_adapter')),str(int(table_only))],check=True)


def test_table_load_uses_field_prototype_before_cached_function_hint(tmp_path):
    library=libbpf()
    uapi=tmp_path/'uapi/linux';uapi.mkdir(parents=True)
    subprocess.run(['sh','scripts/headers_install.sh','include/uapi/linux/bpf_kernel_rule.h',
                    str(uapi/'bpf_kernel_rule.h')],cwd=ROOT/'kernel',check=True)
    source=tmp_path/'body.c';obj=tmp_path/'body.o'
    source.write_text('__attribute__((noinline)) long method(long x){return x+1;}\n'
                      '__attribute__((section("component/method"))) '
                      'int load(unsigned long *ctx){return method(ctx[0]);}\n')
    subprocess.run(['clang-18','-target','bpf','-O2','-g','-c',source,'-o',obj],check=True)
    check=tmp_path/'check.c'
    check.write_text(r'''#include <bpf/libbpf.h>
static int selected_target(struct bpf_program *,int,const char *);
static int load_attempt(struct bpf_object *);
#define bpf_program__set_attach_target selected_target
#define bpf_object__load load_attempt
#define main image_link_main
#include "runtime/link/image_link.c"
#undef main
#undef bpf_object__load
#undef bpf_program__set_attach_target
#include <assert.h>
static int selected_target(struct bpf_program *p,int fd,const char *name) {
 (void)p;(void)fd;(void)name;assert(0);return -EINVAL;
}
static int load_attempt(struct bpf_object *object) {
 struct bpf_program *program=bpf_object__find_program_by_name(object,"load");
 struct bpf_prog_load_opts opts={.sz=sizeof(opts)};
 assert(entries[0].field_proto);
 assert(!prepare_program(program,&opts,(long)&entries[0]));
 assert(opts.attach_btf_id==entries[0].target_id&&opts.attach_btf_obj_fd==23);
 assert(btf_is_func_proto(btf__type_by_id(source_types,opts.attach_btf_id)));
 return -ECANCELED;
}
int main(int argc,char **argv) {
 assert(argc==2);
 struct btf *native=btf__new_empty();assert(!libbpf_get_error(native));
 int word=btf__add_int(native,"long",8,BTF_INT_SIGNED);
 int proto=btf__add_func_proto(native,word);
 assert(!btf__add_func_param(native,"value",word));
 int peer=btf__add_func(native,"peer",BTF_FUNC_GLOBAL,proto);
 int pointer=btf__add_ptr(native,proto),wrong=btf__add_func_proto(native,0);
 int wrong_pointer=btf__add_ptr(native,wrong),record=btf__add_struct(native,"holder",16);
 assert(!btf__add_field(native,"wrong",wrong_pointer,0,0));
 assert(!btf__add_field(native,"callback",pointer,64,0));
 source_types=native;source_fd=23;
 char log[1]={0};struct object object={.path=argv[1],.log=log};
 struct entry entry={.object=&object,.program="load",.target="peer",.table_only=true,.target_id=peer};
 struct image_method methods[]={{.field="wrong",.entry=&entry},{.field="callback",.entry=&entry}};
 struct image_table table={.name="table",.fd=0,.root=record,.methods=methods,.count=2};
 entries=&entry;count=1;tables=&table;
 assert(load_object_attempt(&object)==-ECANCELED);
 assert(entry.target_id==(uint32_t)proto);
 bpf_object__close(object.bpf);
 btf__free(native);return 0;
}
''')
    binary=tmp_path/'check'
    subprocess.run(['clang-18','-O2','-ffunction-sections','-fdata-sections','-Wl,--gc-sections',
                    '-I'+str(ROOT),'-I'+str(tmp_path/'uapi'),'-I'+str(WORK/'uapi'),
                    '-I'+str(ROOT/'kernel/tools/lib'),check,ROOT/'runtime/link/entry_bpf.c',library,'-lelf','-lz','-lzstd',
                    '-o',binary],check=True)
    subprocess.run([binary,obj],check=True)
