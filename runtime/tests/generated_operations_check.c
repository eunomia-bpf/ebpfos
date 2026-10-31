// SPDX-License-Identifier: GPL-2.0-only
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include "../link/component_version.h"
#include "../link/cgroup_rule.h"
#include "../link/btf_slots.h"
#include "../link/entry_bpf.h"
#include "workqueue_trace.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <errno.h>
#include <elf.h>
#include <fcntl.h>
#include <limits.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/wait.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <sys/syscall.h>
#include <unistd.h>
static int table_only;
static FILE *checks;
static void check(const char *name,int pass) {
 fprintf(checks,"%s,%d\n",name,!!pass);fflush(checks);
 if(!pass){perror(name);exit(1);}
}
static int object_with_flags(int flags) {int fd=open("/dev/v-operations",O_RDWR|flags);check("open_object",fd>=0);return fd;}
static int object(void) {return object_with_flags(0);}
static void observe(const char *phase,int fd,long expected,long expected_other) {
 long step=ioctl(fd,0x400,0),other=ioctl(fd,0x401,0);
 printf("%s,%ld,%ld\n",phase,step,other);check(phase,step==expected&&other==expected_other);
 if(getenv("RT_FUNCTION_VIEW_CONTROLS")) {
  check("function_direct_call",ioctl(fd,0x415,0)==expected);
  check("function_observed_mapping",ioctl(fd,0x413,0)==(expected!=37));
  check("function_observed_native_bytes",ioctl(fd,0x414,0)==1);
 }
 if(getenv("RT_TABLE_VIEW_CONTROLS"))
  check("table_observed_mapping",ioctl(fd,0x41c,0)==(expected!=37));
 if(getenv("RT_NULL_METHODS"))check("null_method_storage",ioctl(fd,0x406,0)==(expected==337?3:0));
}
static struct rt_component_version *version(const char *path,const char *member,const char *field,const char *module) {
 struct rt_component_version *v=NULL;const char *names[]={member},*fields[]={field};
 check("open_version",!rt_component_version_open(path,names,1,names,1,&v));
 if(field&&table_only)check("table_only_entry",!rt_component_version_add_target(v,member,NULL));
 if(field)check("generated_table_field",!rt_component_version_add_table_fields(v,"v_ops_callbacks",fields,names,1));
 check("load_version",!rt_component_version_load(v,NULL,module?module:"operations_entry_fixture"));return v;
}
static void group(const char *path) {
 char value[32];snprintf(value,sizeof(value),"%d",getpid());
 int fd=open(path,O_WRONLY);check("group_open",fd>=0);
 check("group_move",write(fd,value,strlen(value))==(ssize_t)strlen(value));close(fd);
}
static struct rt_component_version *prepare_image(const char *path,const char *table,
 const char *const *members,const char *const *fields,const char *manifest_path)
{
 struct rt_component_version *v=NULL;
  check("component_open",!rt_component_version_open(path,members,2,members,2,&v));
  for(unsigned i=0;i<2;++i)check("component_table_only",!rt_component_version_add_target(v,members[i],NULL));
  if(manifest_path) {
   FILE *manifest=fopen(manifest_path,"r");check("component_binding_manifest",!!manifest);
   char **all_fields=NULL,**all_members=NULL,*line=NULL;size_t size=0,count=0;
   while(getline(&line,&size,manifest)>=0) {
    line[strcspn(line,"\r\n")]=0;char *tab=strchr(line,'\t');check("component_binding_row",!!tab);*tab++=0;
    all_fields=realloc(all_fields,(count+1)*sizeof(*all_fields));
    all_members=realloc(all_members,(count+1)*sizeof(*all_members));
    check("component_binding_storage",all_fields&&all_members);
    all_members[count]=strdup(line);all_fields[count]=strdup(tab);
    check("component_binding_names",all_members[count]&&all_fields[count]);++count;
   }
   check("component_binding_read",!ferror(manifest));free(line);fclose(manifest);
   check("component_fields",!rt_component_version_add_table_fields(v,table,
    (const char *const *)all_fields,(const char *const *)all_members,count));
   for(size_t i=0;i<count;++i){free(all_fields[i]);free(all_members[i]);}
   free(all_fields);free(all_members);
  } else
   check("component_fields",!rt_component_version_add_table_fields(v,table,fields,members,2));
  check("component_load",!rt_component_version_load(v,NULL,"operations_entry_fixture"));
 return v;
}
static struct rt_component_version *prepare_syscalls(const char *path,
 const char *const *names,size_t count,const char *const *fields,int table_only)
{
 struct rt_component_version *v=NULL;
 check("initializer_syscall_open",!rt_component_version_open(path,names,count,names,count,&v));
 if(table_only)for(size_t i=0;i<count;++i)check("syscall_data_only",!rt_component_version_add_target(v,names[i],NULL));
 if(fields)check("syscall_table_fields",!rt_component_version_add_table_fields(v,"sys_call_table",fields,names,count));
 check("initializer_syscall_load",!rt_component_version_load(v,NULL,NULL));
 return v;
}
static void component_scopes(const char *path,const char *const *members,const char *logs)
{
 struct rt_component_version *v=NULL;
 check("scoped_component_open",!rt_component_version_open(path,members,3,members,3,&v));
 check("scoped_component_load",!rt_component_version_load(v,logs,"operations_entry_fixture"));
 uint32_t providers[3];
 for(size_t i=0;i<3;++i) {
  struct bpf_prog_info info={};uint32_t size=sizeof(info);
  check("scoped_component_info",!bpf_prog_get_info_by_fd(rt_component_version_program(v,i),&info,&size));
  check("scoped_component_verified",info.tier==BPF_PROG_TIER_VERIFIED);
  providers[i]=info.attach_btf_obj_id;
 }
 check("scoped_component_distinct_providers",providers[0]&&providers[1]&&providers[0]!=providers[1]&&providers[1]==providers[2]);
 long original=syscall(SYS_getpgid,0);
 check("scoped_component_pin",!rt_component_version_pin(v,"/sys/fs/bpf/scoped-component"));
 for(unsigned reopened=0;reopened<2;++reopened) {
  int link=rt_component_version_bind_cgroup(v,"/sys/fs/cgroup/first-module");
  check(reopened?"scoped_reopened_bind":"scoped_component_bind",link>=0);
  if(reopened) {
   check("scoped_component_unpin",!rt_component_version_unpin(v,"/sys/fs/bpf/scoped-component"));
   rt_component_version_close(v);v=NULL;errno=0;
   check("scoped_component_module_retained",syscall(SYS_delete_module,"operations_entry_fixture",O_NONBLOCK)==-1&&errno==EWOULDBLOCK);
  }
  group("/sys/fs/cgroup/first-module/cgroup.procs");
  check("scoped_component_selected",syscall(SYS_getpgid,0)==63001);
  fflush(checks);pid_t peer=fork();check("scoped_component_peer",peer>=0);
  if(!peer) {
   group("/sys/fs/cgroup/peer-module/cgroup.procs");
   check("scoped_component_peer_native",syscall(SYS_getpgid,0)==original);
   fclose(checks);_exit(0);
  }
  int status;check("scoped_component_peer_exit",waitpid(peer,&status,0)==peer&&WIFEXITED(status)&&!WEXITSTATUS(status));
  check("scoped_component_detach",!rt_component_link_detach(link));close(link);
  check("scoped_component_restored",syscall(SYS_getpgid,0)==original);
  group("/sys/fs/cgroup/cgroup.procs");
  rt_component_version_close(v);v=NULL;
  if(!reopened)check("scoped_component_reopen",!rt_component_version_reopen("/sys/fs/bpf/scoped-component",members,3,members,3,&v));
 }
}
static void renamed_global_callable(void)
{
 const char *members[]={"c_source_step"};
 const char *modules[]={"operations_entry_fixture","operations_peer_fixture"};
 struct rt_component_version *v=version("/renamed-step.o",members[0],NULL,"operations_entry_fixture");
 int original=object();observe("renamed_global_native",original,37,49);
 int peer=open("/dev/v-operations-peer",O_RDWR);check("renamed_global_peer",peer>=0);
 check("renamed_global_pin",!rt_component_version_pin(v,"/sys/fs/bpf/renamed-global"));
 for(unsigned reopened=0;reopened<2;++reopened) {
  for(unsigned provider=0;provider<2;++provider) {
  int link=rt_component_version_link(v,modules[provider]);
  check(reopened?"renamed_global_reopened_link":"renamed_global_link",link>=0);
  observe("renamed_global_selected",provider?peer:original,337,49);
  observe("renamed_global_other_provider_native",provider?original:peer,37,49);
  check("renamed_global_detach",!rt_component_link_detach(link));close(link);
  observe("renamed_global_restored",original,37,49);
  observe("renamed_global_peer_restored",peer,37,49);
  }
  if(reopened)check("renamed_global_unpin",!rt_component_version_unpin(v,"/sys/fs/bpf/renamed-global"));
  rt_component_version_close(v);v=NULL;
  if(!reopened)check("renamed_global_reopen",!rt_component_version_reopen("/sys/fs/bpf/renamed-global",members,1,members,1,&v));
 }
 close(peer);close(original);
}
/* Exercise inherited storage through the same raw operations API used by
 * component maps. Program loading remains in the existing component loader. */
static int inherited_syscall_table(struct rt_component_version *version,
 const char *const *fields,size_t count)
{
 struct btf *base=btf__load_vmlinux_btf(),*types=NULL;
 check("inherited_base_btf",!libbpf_get_error(base));
 int source=rt_btf_source_open("operations_entry_fixture",base,&types);
 check("inherited_module_btf",source>0);
 int variable=btf__find_by_name_kind(types,"v_ops_files",BTF_KIND_VAR);
 check("module_owns_table_variable",variable>0&&(unsigned)variable>=btf__type_cnt(base));
 int type=btf__resolve_type(types,btf__type_by_id(types,variable)->type);
 check("module_uses_shared_record",type>0&&(unsigned)type<btf__type_cnt(base));
 int local=rt_operations_map_create(source,type,variable,btf__resolve_size(types,type),"module_storage");
 check("module_storage_prepared",local>=0);
 uint32_t id,provider,record,storage;struct bpf_btf_info btf_info={};uint32_t bytes=sizeof(btf_info);
 check("module_provider_info",!bpf_btf_get_info_by_fd(source,&btf_info,&bytes));
 check("module_storage_owner",!rt_component_map_info(local,&id,&provider,&record,&storage)&&
  provider==btf_info.id&&storage==(unsigned)variable);close(local);
 variable=btf__find_by_name_kind(types,"sys_call_table",BTF_KIND_VAR);
 check("inherited_core_variable",variable>0&&(unsigned)variable<btf__type_cnt(base));
 type=btf__resolve_type(types,btf__type_by_id(types,variable)->type);
 int map=rt_operations_map_create(source,type,variable,btf__resolve_size(types,type),"inherited_table");
 check("inherited_storage_prepared",map>=0);
 uint32_t root_provider;int root_map=rt_component_version_table_fd(version,0);
 check("core_provider_info",!rt_component_map_info(root_map,&id,&root_provider,&record,&storage));
 check("inherited_actual_owner",!rt_component_map_info(map,&id,&provider,&record,&storage)&&
  provider==root_provider&&provider!=btf_info.id&&storage==(unsigned)variable);
 int core=bpf_btf_get_fd_by_id(root_provider);check("core_provider_fd",core>=0);
 int direct=rt_operations_map_create(core,type,variable,btf__resolve_size(types,type),"core_storage");
 check("core_fd_storage_prepared",direct>=0);
 check("core_fd_storage_owner",!rt_component_map_info(direct,&id,&provider,&record,&storage)&&
  provider==root_provider&&storage==(unsigned)variable);close(direct);close(core);
 struct rt_btf_method *methods=calloc(count,sizeof(*methods));check("inherited_methods",!!methods);
 for(size_t i=0;i<count;++i) {
  check("inherited_field",!rt_btf_method_slot(types,type,fields[i],&methods[i].offset,NULL));
  methods[i].fd=rt_component_version_program(version,i);
 }
 check("inherited_table_populated",!rt_btf_operations_populate(map,btf__resolve_size(types,type),methods,count));
 free(methods);close(source);btf__free(types);btf__free(base);return map;
}
static int inherited_syscall_functions(struct rt_component_version *version,
 const char *const *names,size_t count,const char *group_path)
{
 struct btf *base=btf__load_vmlinux_btf(),*types=NULL;
 check("inherited_function_base",!libbpf_get_error(base));
 int source=rt_btf_source_open("operations_entry_fixture",base,&types);
 check("inherited_function_source",source>0);
 struct bpf_kernel_rule_function *targets=calloc(count,sizeof(*targets));
 check("inherited_function_targets",!!targets);
 for(size_t i=0;i<count;++i) {
  int id=btf__find_by_name_kind(types,names[i],BTF_KIND_FUNC);
  check("inherited_function_id",id>0&&(unsigned)id<btf__type_cnt(base));
  targets[i]=(struct bpf_kernel_rule_function){.btf_obj_fd=source,.btf_id=id,
   .prog_fd=rt_component_version_program(version,i)};
 }
 int group=open(group_path,O_RDONLY|O_DIRECTORY);check("inherited_function_group",group>=0);
 struct bpf_kernel_rule_version selected={.function_count=count,
  .function_flags=BPF_KERNEL_RULE_SCOPED_FUNCTIONS,.function_btf_ids=(uintptr_t)targets};
 struct bpf_prog_info info={};uint32_t bytes=sizeof(info);
 check("function_provider_info",!bpf_prog_get_info_by_fd(targets[0].prog_fd,&info,&bytes));
 int core=bpf_btf_get_fd_by_id(info.attach_btf_obj_id);check("function_core_fd",core>=0);
 for(size_t i=0;i<count;++i)targets[i].btf_obj_fd=core;
 long native_pgid=syscall(SYS_getpgid,0);
 int direct=rt_cgroup_rule_create(group,&selected,1,NULL,0);
 check("explicit_core_function_publication",direct>=0);
 check("explicit_core_function_selected",syscall(SYS_getpgid,0)==63001);
 check("explicit_core_function_detach",!bpf_link_detach(direct));close(direct);close(core);
 check("explicit_core_function_restored",syscall(SYS_getpgid,0)==native_pgid);
 for(size_t i=0;i<count;++i)targets[i].btf_obj_fd=source;
 int link=rt_cgroup_rule_create(group,&selected,1,NULL,0);
 check("inherited_function_publication",link>=0);
 check("inherited_function_alias_refused",rt_component_version_bind_cgroup(version,group_path)==-EBUSY);
 close(group);free(targets);close(source);btf__free(types);btf__free(base);return link;
}
static void profile_event(const char *path,const char *event)
{
 int fd=open(path,O_WRONLY);check("profile_event_file",fd>=0);
 check("profile_event_write",write(fd,event,strlen(event))==(ssize_t)strlen(event));close(fd);
}
static ssize_t profile_read(const char *name)
{
 char path[PATH_MAX],buffer[4096];snprintf(path,sizeof(path),"/sys/kernel/tracing/%s",name);
 int fd=open(path,O_RDONLY);check("profile_open",fd>=0);
 errno=0;ssize_t bytes=read(fd,buffer,sizeof(buffer));int error=errno;close(fd);
 return bytes<0?-error:bytes;
}
static const char *profile_storage(const struct btf *btf,unsigned variable,unsigned *offset)
{
 for(unsigned id=1;id<btf__type_cnt(btf);++id) {
  const struct btf_type *section=btf__type_by_id(btf,id);
  if(!section||!btf_is_datasec(section))continue;
  const struct btf_var_secinfo *vars=btf_var_secinfos(section);
  for(unsigned i=0;i<btf_vlen(section);++i)if(vars[i].type==variable) {
   *offset=vars[i].offset;return btf__name_by_offset(btf,section->name_off);
  }
 }
 return NULL;
}
static void linux_work(void)
{
 int compiled=getenv("RT_LINUX_WORK_COMPILED")!=NULL;
 if(compiled&&getenv("RT_LINUX_WORK_VIEW")) {
  const char *members[]={"INIT_LIST_HEAD","flush_work","work_for_cpu_fn","work_on_cpu_key"};
  const char *root="work_on_cpu_key",*field="run";struct rt_component_version *v=NULL;
  check("linux_core_context_open",!rt_component_version_open("/image/object-0.o",members,4,&root,1,&v));
  check("linux_core_context_callable",!rt_component_version_add_target(v,root,NULL));
  check("linux_core_context_table",!rt_component_version_add_table_fields(v,"v_linux_work_factory",&field,&root,1));
  int result=rt_component_version_load(v,"/output/core-context","operations_entry_fixture");
  if(result) {
   size_t index=0;
   while(index<rt_component_version_count(v)&&strcmp(rt_component_version_member(v,index),root))++index;
   char path[PATH_MAX];snprintf(path,sizeof(path),"/output/core-context/%zu",index);
   FILE *log=fopen(path,"r");check("linux_core_context_log",!!log);
   char *line=NULL;size_t size=0;int contract=0,wrong_owner=0;
   while(getline(&line,&size,log)>=0) {
    contract|=strstr(line,"requires a complete memory contract")!=NULL;
    wrong_owner|=strstr(line,"cannot be found")!=NULL;
   }
   free(line);fclose(log);check("linux_core_function_context",contract&&!wrong_owner);
  } else check("linux_core_function_context",1);
  rt_component_version_close(v);
 }
 const char *phase=compiled?"selected":getenv("RT_LINUX_WORK_PHASE");
 if(!phase)phase="native";
 check("linux_work_namespaces",!unshare(CLONE_NEWNS|CLONE_NEWUTS|CLONE_NEWNET));
 check("linux_work_private_mounts",!mount(NULL,"/",NULL,MS_REC|MS_PRIVATE,NULL));
 check("linux_work_hostname",!sethostname(phase,strlen(phase)));
 check("linux_work_trace_begin",!rt_workqueue_trace_begin(profile_event));
 int fd=object();check("linux_work_result",ioctl(fd,0x412,0)==24);close(fd);
 char path[PATH_MAX];snprintf(path,sizeof(path),"/output/linux-work-%s.trace",phase);
 check("linux_work_callback_identity",rt_workqueue_trace_end(profile_event,path,"work_for_cpu_fn",compiled)==1);
 if(compiled&&getenv("RT_LINUX_WORK_VIEW")) {
  pid_t peer=fork();check("linux_work_native_peer",peer>=0);
  if(!peer) {
   group("/sys/fs/cgroup/linux-work-peer/cgroup.procs");
   unsetenv("RT_LINUX_WORK_COMPILED");setenv("RT_LINUX_WORK_PHASE","peer",1);
   execl("/controller","/controller","--linux-work",NULL);_exit(127);
  }
  int status;check("linux_work_peer_exit",waitpid(peer,&status,0)==peer&&WIFEXITED(status)&&!WEXITSTATUS(status));
 }
}
static void native_returns(void)
{
 struct btf *base=btf__load_vmlinux_btf(),*source=NULL,*provider=NULL;
 check("return_base",!libbpf_get_error(base));
 int target_source=rt_btf_source_open("operations_entry_fixture",base,&source);
 int version_source=rt_btf_source_open("operations_peer_fixture",base,&provider);
 check("return_providers",target_source>=0&&version_source>=0);
 const char *names[]={"v_ops_make_callback","v_ops_step"};
 uint32_t targets[2],ids[2];int programs[2];
 for(unsigned i=0;i<2;++i) {
  int target=btf__find_by_name_kind(source,names[i],BTF_KIND_FUNC);
  int version=btf__find_by_name_kind(provider,names[i],BTF_KIND_FUNC);
  check("return_function",target>0&&version>0);targets[i]=target;
  programs[i]=rt_native_program_load(version_source,version,"return_version");
  check("return_native_load",programs[i]>=0);
  struct bpf_prog_info info={};uint32_t size=sizeof(info);
  check("return_native_info",!bpf_prog_get_info_by_fd(programs[i],&info,&size));ids[i]=info.id;
 }
 close(version_source);btf__free(provider);btf__free(source);btf__free(base);
 int object_fd=object();check("return_native_baseline",ioctl(object_fd,0x419,0)==37);
 long original=ioctl(object_fd,0x41a,0);check("return_original_address",original!=0);
 int links[2];
 for(unsigned i=0;i<2;++i) {
  links[i]=rt_entry_link_create(target_source,&targets[i],&programs[i],1);
  check("return_publication",links[i]>=0);
 }
 close(target_source);
 check("return_selected_callback",ioctl(object_fd,0x419,0)==337);
 long escaped=ioctl(object_fd,0x41a,0);check("return_private_address",escaped&&escaped!=original);
 for(unsigned i=0;i<2;++i) {check("return_detach",!bpf_link_detach(links[i]));close(links[i]);}
 close(programs[0]);close(programs[1]);
 int scalar=-1;
 for(unsigned attempt=0;attempt<200;++attempt) {
  scalar=bpf_prog_get_fd_by_id(ids[1]);
  if(scalar<0&&errno==ENOENT)break;
  if(scalar>=0)close(scalar);
  usleep(10000);
 }
 check("return_scalar_retired",scalar<0&&errno==ENOENT);
 int retained=bpf_prog_get_fd_by_id(ids[0]);
 int before=getenv("RT_NATIVE_RETURN_EXPECT_RETIRED")!=NULL;
 check(before?"return_before_retired":"return_callback_retained",before?retained<0:retained>=0);
 if(!before)check("return_after_detach_callable",ioctl(object_fd,0x41b,0)==337);
 if(retained>=0)close(retained);
 check("return_pointer_still_stored",ioctl(object_fd,0x41a,0)==escaped);
 int fresh=object();check("return_new_native",ioctl(fresh,0x419,0)==37);close(fresh);
 int removed=syscall(SYS_delete_module,"operations_peer_fixture",O_NONBLOCK);
 check(before?"return_before_provider_unloaded":"return_provider_retained",
  before?removed==0:removed<0&&(errno==EWOULDBLOCK||errno==EBUSY));
 /* Never invoke that pointer after the old kernel may have freed its code. */
 close(object_fd);
}
static void section_observe(int fd,long left,long right)
{
 long observed_left=ioctl(fd,0x410,0),observed_right=ioctl(fd,0x411,0);
 printf("section_values,%ld,%ld\n",observed_left,observed_right);
 check("section_left",observed_left==left);
 check("section_right",observed_right==right);
}
static void section_storage(int automatic_only)
{
 int original=object();section_observe(original,37,37);
 check("section_no_patchable_entry",ioctl(original,0x403,0)==0);
 check("section_cgroups",!mount("cgroup2","/sys/fs/cgroup","cgroup2",0,NULL));
 check("section_group",!mkdir("/sys/fs/cgroup/sections",0755));
 check("section_peer_group",!mkdir("/sys/fs/cgroup/section-peer",0755));
 group("/sys/fs/cgroup/sections/cgroup.procs");
 if(!automatic_only) {
 struct rt_component_version *v=version("/first.o","v_ops_step",NULL,"operations_entry_fixture");
 int program=rt_component_version_program(v,0);
 struct bpf_prog_info info={};unsigned length=sizeof(info);
 check("section_program_info",!bpf_prog_get_info_by_fd(program,&info,&length));
 check("section_program_verified",info.tier==BPF_PROG_TIER_VERIFIED);
 struct btf *base=btf__load_vmlinux_btf(),*types=NULL;
 check("section_base_btf",!libbpf_get_error(base));
 int source=rt_btf_source_open("operations_entry_fixture",base,&types);
 check("section_module_btf",source>0&&types);
 int scope=open("/sys/fs/cgroup/sections",O_RDONLY|O_DIRECTORY);check("section_scope",scope>=0);
 int left_seen=0,right_seen=0;
 struct section_choice {int fd;bool left;};
 struct section_choice *choices=NULL;size_t choice_count=0;
 for(unsigned id=1;id<btf__type_cnt(types);++id) {
  const struct btf_type *section=btf__type_by_id(types,id);
  if(!btf_is_datasec(section)||strcmp(btf__name_by_offset(types,section->name_off),".binding_methods"))continue;
  const struct btf_var_secinfo *vars=btf_var_secinfos(section);
  for(unsigned i=0;i<btf_vlen(section);++i) {
   const struct btf_type *var=btf__type_by_id(types,vars[i].type);
   check("section_only_duplicate_names",btf_is_var(var)&&!strcmp(btf__name_by_offset(types,var->name_off),"methods"));
   unsigned type=btf__resolve_type(types,var->type);long long bytes=btf__resolve_size(types,type);
   int map=rt_operations_map_create(source,type,vars[i].type,bytes,"section_table");
   check("section_without_symbol_anchor",map>=0);
   struct rt_btf_method method={.fd=program};
   check("section_method",!rt_btf_method_slot(types,type,"step",&method.offset,NULL));
   check("section_populate",!rt_btf_operations_populate(map,bytes,&method,1));
   struct bpf_kernel_rule_version selected={.operations_count=1,.operations_fds=(uintptr_t)&map};
   int link=rt_cgroup_rule_create(scope,&selected,1,NULL,0);check("section_publication",link>=0);
   long left=ioctl(original,0x410,0),right=ioctl(original,0x411,0);
   check("section_independent_storage",(left==337&&right==37)||(left==37&&right==337));
   left_seen|=left==337;right_seen|=right==337;
   struct section_choice *grown=reallocarray(choices,choice_count+1,sizeof(*choices));
   check("section_choices",!!grown);choices=grown;
   choices[choice_count++]=(struct section_choice){map,left==337};
   pid_t peer=fork();check("section_peer",peer>=0);
   if(!peer) {
    group("/sys/fs/cgroup/section-peer/cgroup.procs");section_observe(original,37,37);
    fclose(checks);_exit(0);
   }
   int status;check("section_peer_exit",waitpid(peer,&status,0)==peer&&WIFEXITED(status)&&!WEXITSTATUS(status));
   check("section_detach",!bpf_link_detach(link));close(link);section_observe(original,37,37);
  }
 }
 check("section_distinct_variables",left_seen&&right_seen);
 int left_map=-1,right_map=-1;
 for(size_t i=0;i<choice_count;++i) {
  if(choices[i].left)left_map=choices[i].fd;else right_map=choices[i].fd;
 }
 int peer_scope=open("/sys/fs/cgroup/section-peer",O_RDONLY|O_DIRECTORY);check("section_peer_scope",peer_scope>=0);
 struct bpf_kernel_rule_version left_rule={.operations_count=1,.operations_fds=(uintptr_t)&left_map};
 struct bpf_kernel_rule_version right_rule={.operations_count=1,.operations_fds=(uintptr_t)&right_map};
 int left_link=rt_cgroup_rule_create(scope,&left_rule,1,NULL,0);
 int right_link=rt_cgroup_rule_create(peer_scope,&right_rule,1,NULL,0);
 check("section_simultaneous_rules",left_link>=0&&right_link>=0);section_observe(original,337,37);
 for(unsigned phase=0;phase<2;++phase) {
  pid_t peer=fork();check("section_other_rule_peer",peer>=0);
  if(!peer) {
   group("/sys/fs/cgroup/section-peer/cgroup.procs");section_observe(original,37,337);
   fclose(checks);_exit(0);
  }
  int status;check("section_other_rule_survives",waitpid(peer,&status,0)==peer&&WIFEXITED(status)&&!WEXITSTATUS(status));
  if(!phase) {
   check("section_independent_detach",!bpf_link_detach(left_link));close(left_link);
   section_observe(original,37,37);
  }
 }
 check("section_peer_detach",!bpf_link_detach(right_link));close(right_link);close(peer_scope);
 for(size_t i=0;i<choice_count;++i)close(choices[i].fd);free(choices);
 close(scope);close(source);btf__free(types);btf__free(base);rt_component_version_close(v);
 }
 pid_t publisher=fork();check("section_image_fork",publisher>=0);
 if(!publisher) {
  execl("/image-link","/image-link","--result","/output/section-image.json","--module","operations_entry_fixture",
        "--cgroup","/sys/fs/cgroup/sections","/image/image.tsv","--","/controller","--section-observe",NULL);
  _exit(127);
 }
 int status;check("section_image_publication",waitpid(publisher,&status,0)==publisher&&WIFEXITED(status)&&!WEXITSTATUS(status));
 check("section_image_rollback",ioctl(original,0x410,0)==37&&ioctl(original,0x411,0)==37);
 close(original);
}
static void storage_identity(void)
{
 check("profile_tracefs",!mount("tracefs","/sys/kernel/tracing","tracefs",0,NULL));
 int input=open("/controller",O_RDONLY),output=open("/lower/uprobe",O_WRONLY|O_CREAT|O_TRUNC,0755);
 check("uprobe_file",input>=0&&output>=0);
 char buffer[8192];ssize_t bytes;
 while((bytes=read(input,buffer,sizeof(buffer)))>0)check("uprobe_copy",write(output,buffer,bytes)==bytes);
 check("uprobe_copy_complete",!bytes);close(output);
 Elf64_Ehdr header;check("uprobe_elf",pread(input,&header,sizeof(header),0)==sizeof(header));
 unsigned long offset=0;
 for(unsigned i=0;i<header.e_phnum;++i) {
  Elf64_Phdr segment;check("uprobe_segment",pread(input,&segment,sizeof(segment),header.e_phoff+i*header.e_phentsize)==sizeof(segment));
  if(segment.p_type==PT_LOAD&&(segment.p_flags&PF_X)&&header.e_entry>=segment.p_vaddr&&
     header.e_entry-segment.p_vaddr<segment.p_filesz)offset=segment.p_offset+header.e_entry-segment.p_vaddr;
 }
 close(input);check("uprobe_entry",offset>0);
 profile_event("/sys/kernel/tracing/kprobe_events","p:l9_kernel __x64_sys_getpid\n");
 char event[128];snprintf(event,sizeof(event),"p:l9_user /lower/uprobe:0x%lx\n",offset);
 profile_event("/sys/kernel/tracing/uprobe_events",event);
 check("native_kprobe_profile",profile_read("kprobe_profile")>0);
 check("native_uprobe_profile",profile_read("uprobe_profile")>0);
 struct btf *btf=btf__load_vmlinux_btf();check("profile_btf",!libbpf_get_error(btf));
 unsigned first=btf__find_by_name_kind(btf,"profile_seq_op",BTF_KIND_VAR),first_offset;
 const char *first_section=profile_storage(btf,first,&first_offset);check("profile_storage",!!first_section);
 check("ambiguous_profile_name",rt_btf_storage_variable(btf,"profile_seq_op",NULL,0)==-ENOTUNIQ);
 struct rt_component_version *version=NULL;const char *name="probes_profile_seq_show";
 check("profile_version",!rt_component_version_open("/profile.o",&name,1,&name,1,&version));
 check("profile_callable",!rt_component_version_add_target(version,name,NULL));
 const char *field="show";
 check("profile_field_context",!rt_component_version_add_table_storage(version,"profile_seq_op","profile_seq_op",first_section,first_offset,&field,&name,1));
 check("profile_load",!rt_component_version_load(version,NULL,NULL));
 struct bpf_prog_info info={};unsigned size=sizeof(info);
 check("profile_program_info",!bpf_prog_get_info_by_fd(rt_component_version_program(version,0),&info,&size));
 check("profile_verified",info.tier==BPF_PROG_TIER_VERIFIED);
 check("profile_cgroup",!mount("cgroup2","/sys/fs/cgroup","cgroup2",0,NULL));
 check("profile_group",!mkdir("/sys/fs/cgroup/profiles",0755));
 check("profile_peer_group",!mkdir("/sys/fs/cgroup/profile-peer",0755));
 group("/sys/fs/cgroup/profiles/cgroup.procs");
 int scope=open("/sys/fs/cgroup/profiles",O_RDONLY|O_DIRECTORY);check("profile_scope",scope>=0);
 int saw_kernel=0,saw_user=0;
 FILE *image=fopen("/profile-image/image.tsv","w"),*tables=fopen("/profile-image/operations.tsv","w");
 check("profile_manifest_files",image&&tables);
 FILE *frames=fopen("/profile-image/frames.tsv","w");check("profile_manifest_frames",!!frames);fclose(frames);
 unsigned object_index=0;
 for(unsigned id=1;id<btf__type_cnt(btf);++id) {
  const struct btf_type *variable=btf__type_by_id(btf,id);
  if(!btf_is_var(variable)||strcmp(btf__name_by_offset(btf,variable->name_off),"profile_seq_op"))continue;
  unsigned offset;const char *section=profile_storage(btf,id,&offset);check("profile_variable_section",!!section);
  check("profile_live_variable",rt_btf_storage_variable(btf,"profile_seq_op",section,offset)==(int)id);
  fprintf(image,"object-%u.o\t__wk_load_test_0\tprobes_profile_seq_show\tauto\tframes.tsv\t0\ttable\n",object_index);
  fprintf(tables,"object-%u.o\tprofile_seq_op\tshow\t__wk_load_test_0\tprofile_seq_op\t%s\t%u\n",object_index++,section,offset);
  struct rt_component_version *scoped=NULL;
  check("profile_scoped_version",!rt_component_version_open("/profile.o",&name,1,&name,1,&scoped));
  check("profile_scoped_callable",!rt_component_version_add_target(scoped,name,NULL));
  check("profile_scoped_storage",!rt_component_version_add_table_storage(scoped,"profile_seq_op",
        "profile_seq_op",section,offset,&field,&name,1));
  check("profile_scoped_load",!rt_component_version_load(scoped,NULL,NULL));
  uint32_t map_id,source_id,type_id,variable_id;
  check("profile_map_identity",!rt_component_map_info(rt_component_version_table_fd(scoped,0),
        &map_id,&source_id,&type_id,&variable_id)&&variable_id==id);
  int link=rt_component_version_bind_cgroup(scoped,"/sys/fs/cgroup/profiles");check("profile_publish",link>=0);
  rt_component_version_close(scoped);
  ssize_t kernel=profile_read("kprobe_profile"),user=profile_read("uprobe_profile");
  printf("profile_variable,%u,%zd,%zd\n",id,kernel,user);
  check("one_profile_selected",(kernel==-EACCES&&user>0)||(user==-EACCES&&kernel>0));
  saw_kernel|=kernel==-EACCES;saw_user|=user==-EACCES;
  pid_t peer=fork();check("profile_peer_fork",peer>=0);
  if(!peer) {
   group("/sys/fs/cgroup/profile-peer/cgroup.procs");
   check("peer_profiles_native",profile_read("kprobe_profile")>0&&profile_read("uprobe_profile")>0);
   fclose(checks);_exit(0);
  }
  int status;check("profile_peer_exit",waitpid(peer,&status,0)==peer&&WIFEXITED(status)&&!WEXITSTATUS(status));
  check("profile_detach",!bpf_link_detach(link));close(link);
  check("profile_rollback",profile_read("kprobe_profile")>0&&profile_read("uprobe_profile")>0);
 }
 check("distinct_btf_variables_select_distinct_storage",saw_kernel&&saw_user);
 fclose(image);fclose(tables);
 pid_t publisher=fork();check("profile_image_fork",publisher>=0);
 if(!publisher) {
  execl("/image-link","/image-link","--result","/output/profile-image.json","--cgroup",
        "/sys/fs/cgroup/profiles","/profile-image/image.tsv","--","/controller","--profile-observe",NULL);
  _exit(127);
 }
 int published;check("profile_image_publication",waitpid(publisher,&published,0)==publisher&&WIFEXITED(published)&&!WEXITSTATUS(published));
 check("profile_image_rollback",profile_read("kprobe_profile")>0&&profile_read("uprobe_profile")>0);
 close(scope);btf__free(btf);rt_component_version_close(version);
 profile_event("/sys/kernel/tracing/kprobe_events","-:l9_kernel\n");
 profile_event("/sys/kernel/tracing/uprobe_events","-:l9_user\n");
}
static void function_views(int scoped)
{
 check("function_controls",!setenv("RT_FUNCTION_VIEW_CONTROLS","1",1));
 const char *paths[]={"/sys/fs/cgroup/function-first","/sys/fs/cgroup/function-second"};
 int saved_table_only=table_only;table_only=0;
 /* Load each complete component's table map too. These rules publish only
  * function roots; their operations_count remains zero. */
 struct rt_component_version *versions[]={version("/first.o","v_ops_step","step",NULL),
  version("/next.o","v_ops_step","step",NULL)};
 table_only=saved_table_only;
 struct btf *base=btf__load_vmlinux_btf(),*types=NULL;
 check("function_base_btf",!libbpf_get_error(base));
 int source=rt_btf_source_open("operations_entry_fixture",base,&types);
 check("function_source_btf",source>=0);
 int id=btf__find_by_name_kind(types,"v_ops_step",BTF_KIND_FUNC);
 int query=btf__find_by_name_kind(base,"bpf_kernel_rule_cgroup_under",BTF_KIND_FUNC);
 check("function_btf_entries",id>0&&query>0);
 check("function_cgroup_mount",!mount("cgroup2","/sys/fs/cgroup","cgroup2",0,NULL));
 struct stat groups[2];
 int tables[2];
 struct bpf_kernel_rule_function targets[2];
 struct bpf_kernel_rule_version choices[2]={};
 for(unsigned i=0;i<2;++i) {
  check("function_group",!mkdir(paths[i],0755)&&!stat(paths[i],&groups[i]));
  struct bpf_prog_info info={};unsigned size=sizeof(info);
  int program=rt_component_version_program(versions[i],0);
  check("function_program_verified",!bpf_prog_get_info_by_fd(program,&info,&size)&&info.tier==BPF_PROG_TIER_VERIFIED);
  targets[i]=(struct bpf_kernel_rule_function){.btf_obj_fd=source,.btf_id=id,.prog_fd=program};
  choices[i]=(struct bpf_kernel_rule_version){.function_count=1,.function_flags=BPF_KERNEL_RULE_SCOPED_FUNCTIONS,
   .function_btf_ids=(uintptr_t)&targets[i]};
  if(scoped) {
   tables[i]=rt_component_version_table_fd(versions[i],0);check("function_scope_table",tables[i]>=0);
   choices[i].operations_count=1;choices[i].operations_fds=(uintptr_t)&tables[i];
  }
 }
 int original=object();observe("function_native",original,37,49);
 check("function_stock_entry",ioctl(original,0x403,0)==1);
 check("function_original_mapping",ioctl(original,0x413,0)==0);
 group("/sys/fs/cgroup/function-first/cgroup.procs");
 int link=-1,previous=-1,scoped_links[2]={-1,-1},scoped_programs[2]={-1,-1},scopes[2]={-1,-1};
 if(scoped)for(unsigned i=0;i<2;++i) {
  scopes[i]=open(paths[i],O_RDONLY|O_DIRECTORY);check("function_scope_fd",scopes[i]>=0);
 }
 if(scoped)check("function_descendant_group",!mkdir("/sys/fs/cgroup/function-first/child",0755));
 for(unsigned phase=0;phase<2;++phase) {
  struct bpf_insn policy[]={
   {.code=BPF_ALU64|BPF_MOV|BPF_X,.dst_reg=BPF_REG_6,.src_reg=BPF_REG_1},
   {.code=BPF_LD|BPF_IMM|BPF_DW,.dst_reg=BPF_REG_2,.imm=(uint32_t)groups[0].st_ino},
   {.imm=(uint64_t)groups[0].st_ino>>32},
   {.code=BPF_JMP|BPF_CALL,.src_reg=BPF_PSEUDO_KFUNC_CALL,.imm=query},
   {.code=BPF_JMP|BPF_JEQ|BPF_K,.dst_reg=BPF_REG_0,.off=2},
   {.code=BPF_ALU64|BPF_MOV|BPF_K,.dst_reg=BPF_REG_0,.imm=phase?2:1},
   {.code=BPF_JMP|BPF_EXIT},
   {.code=BPF_ALU64|BPF_MOV|BPF_X,.dst_reg=BPF_REG_1,.src_reg=BPF_REG_6},
   {.code=BPF_LD|BPF_IMM|BPF_DW,.dst_reg=BPF_REG_2,.imm=(uint32_t)groups[1].st_ino},
   {.imm=(uint64_t)groups[1].st_ino>>32},
   {.code=BPF_JMP|BPF_CALL,.src_reg=BPF_PSEUDO_KFUNC_CALL,.imm=query},
   {.code=BPF_ALU64|BPF_MUL|BPF_K,.dst_reg=BPF_REG_0,.imm=phase?1:2},
   {.code=BPF_JMP|BPF_EXIT},
  };
  char log[65536]={};
  if(scoped) {
   for(unsigned i=0;i<2;++i) {
    struct bpf_insn constant[]={
     {.code=BPF_ALU64|BPF_MOV|BPF_K,.dst_reg=BPF_REG_0,.imm=(i^phase)+1},
     {.code=BPF_JMP|BPF_EXIT},
    };
    int program=rt_kernel_rule_load(constant,2,log,sizeof(log),"scoped_functions");
    if(program<0)fprintf(stderr,"%s",log);
    check("function_scope_policy_verified",program>=0);
    if(!phase) {
     scoped_links[i]=rt_kernel_rule_link(program,choices,2,scopes[i]);
     check("function_independent_scope",scoped_links[i]>=0);
    } else {
     check("function_scope_policy_update",!rt_kernel_rule_update(scoped_links[i],program,scoped_programs[i]));
     close(scoped_programs[i]);
    }
    scoped_programs[i]=program;
   }
   if(!phase) {
    int ancestor=open("/sys/fs/cgroup",O_RDONLY|O_DIRECTORY);check("function_ancestor_scope",ancestor>=0);
    errno=0;check("function_same_scope_conflict",rt_kernel_rule_link(scoped_programs[0],choices,2,scopes[0])<0&&errno==EBUSY);
    errno=0;check("function_ancestor_scope_conflict",rt_kernel_rule_link(scoped_programs[0],choices,2,ancestor)<0&&errno==EBUSY);
    errno=0;check("function_global_scope_conflict",rt_kernel_rule_link(scoped_programs[0],choices,2,0)<0&&errno==EBUSY);
    int invalid=open("/dev/null",O_RDONLY);check("function_bad_scope_fd",invalid>=0);
    errno=0;check("function_bad_scope_refused",rt_kernel_rule_link(scoped_programs[0],choices,2,invalid)<0);
    close(invalid);close(ancestor);
    for(unsigned i=0;i<2;++i)close(scopes[i]);
   }
  } else {
  int program=rt_kernel_rule_load(policy,sizeof(policy)/sizeof(policy[0]),log,sizeof(log),"function_views");
  if(program<0)fprintf(stderr,"%s",log);
  check("function_policy_verified",program>=0);
  if(!phase) {
   link=rt_kernel_rule_link(program,choices,2, 0);check("function_publication",link>=0);
  } else {
   check("function_policy_update",!rt_kernel_rule_update(link,program,previous));close(previous);
  }
  previous=program;
  }
  if(!phase)for(unsigned i=0;i<2;++i)rt_component_version_close(versions[i]);
  observe(phase?"function_updated_first":"function_first_view",original,phase?3337:337,49);
  check("function_private_mapping",ioctl(original,0x413,0)==1);
  check("function_original_bytes",ioctl(original,0x414,0)==1);
  check("function_unchanged_holder",ioctl(original,0x402,0)==1);
  fflush(checks);pid_t peer=fork();check("function_peer",peer>=0);
  if(!peer) {
   group("/sys/fs/cgroup/function-second/cgroup.procs");
   observe(phase?"function_updated_second":"function_second_view",original,phase?337:3337,49);
   check("function_peer_private_mapping",ioctl(original,0x413,0)==1);
   check("function_peer_original_bytes",ioctl(original,0x414,0)==1);
   fclose(checks);_exit(0);
  }
  int status;check("function_peer_exit",waitpid(peer,&status,0)==peer&&WIFEXITED(status)&&!WEXITSTATUS(status));
  if(scoped) {
   const char *move[]={"/sys/fs/cgroup/cgroup.procs","/sys/fs/cgroup/function-first/child/cgroup.procs"};
   for(unsigned i=0;i<2;++i) {
    fflush(checks);peer=fork();check("function_scope_child",peer>=0);
    if(!peer) {
     group(move[i]);
     observe(i?"function_descendant_selected":"function_scope_outside_native",original,i?(phase?3337:337):37,49);
     fclose(checks);_exit(0);
    }
    check("function_scope_child_exit",waitpid(peer,&status,0)==peer&&WIFEXITED(status)&&!WEXITSTATUS(status));
   }
  }
 }
 if(scoped) {
  check("function_first_scope_detach",!bpf_link_detach(scoped_links[0]));close(scoped_links[0]);close(scoped_programs[0]);
  observe("function_first_scope_native",original,37,49);
  fflush(checks);pid_t peer=fork();check("function_remaining_peer",peer>=0);
  if(!peer) {
   group("/sys/fs/cgroup/function-second/cgroup.procs");observe("function_remaining_scope",original,337,49);
   fclose(checks);_exit(0);
  }
  int status;check("function_remaining_peer_exit",waitpid(peer,&status,0)==peer&&WIFEXITED(status)&&!WEXITSTATUS(status));
  check("function_last_scope_detach",!bpf_link_detach(scoped_links[1]));close(scoped_links[1]);close(scoped_programs[1]);
 } else {check("function_detach",!bpf_link_detach(link));close(link);close(previous);}
 observe("function_restored",original,37,49);
 check("function_mapping_restored",ioctl(original,0x413,0)==0);
 check("function_bytes_restored",ioctl(original,0x414,0)==1);
 close(source);btf__free(types);btf__free(base);
 pid_t publisher=fork();check("function_image_fork",publisher>=0);
 if(!publisher) {
  execl("/image-link","/image-link","--result","/output/function-image.json","--module","operations_entry_fixture",
   "--cgroup",paths[0],"/image/image.tsv","--","/controller","--observe","337","49","function-image-checks.csv",NULL);
  _exit(127);
 }
 int status;check("function_image_publication",waitpid(publisher,&status,0)==publisher&&WIFEXITED(status)&&!WEXITSTATUS(status));
 observe("function_image_rollback",original,37,49);close(original);
}

int main(int argc,char **argv) {
 setvbuf(stdout,NULL,_IOLBF,0);
 if(argc==4&&!strcmp(argv[1],"--dynamic-notify")) {
  char byte='x';int ready=atoi(argv[2]),release=atoi(argv[3]);
  if(write(ready,&byte,1)!=1 || read(release,&byte,1)!=1)return 1;
  close(ready);close(release);return 0;
 }
 table_only=argc>1;
 int mapping=table_only&&!strcmp(argv[1],"--mapping-entry");
 char checks_path[PATH_MAX];
 snprintf(checks_path,sizeof(checks_path),"/output/%s",argc==5&&!strcmp(argv[1],"--observe")?argv[4]:argc==2&&!strcmp(argv[1],"--profile-observe")?"profile-image-checks.csv":argc==2&&!strcmp(argv[1],"--section-observe")?"section-image-checks.csv":argc==2&&!strcmp(argv[1],"--linux-work")?getenv("RT_LINUX_WORK_COMPILED")?"linux-work-selected.csv":getenv("RT_LINUX_WORK_PHASE")?"linux-work-restored.csv":"linux-work-native.csv":"checks.csv");
 if(argc==2&&!strcmp(argv[1],"--linux-work")) {
  const char *phase=getenv("RT_LINUX_WORK_COMPILED")?"selected":getenv("RT_LINUX_WORK_PHASE");
  snprintf(checks_path,sizeof(checks_path),"/output/linux-work-%s.csv",phase?phase:"native");
 }
 checks=fopen(checks_path,"w");if(!checks)return 1;fputs("check,passed\n",checks);
 FILE *dev=fopen("/sys/class/misc/v-operations/dev","r");unsigned major,minor;
 check("device_metadata",!!dev);check("device_numbers",fscanf(dev,"%u:%u",&major,&minor)==2);fclose(dev);
 check("device",!mknod("/dev/v-operations",S_IFCHR|0600,makedev(major,minor))||errno==EEXIST);
 if(argc==2&&!strcmp(argv[1],"--independent-functions")) {function_views(1);fclose(checks);return 0;}
 if(argc==2&&!strcmp(argv[1],"--function-views")) {function_views(0);fclose(checks);return 0;}
 if(argc==2&&!strcmp(argv[1],"--profile-observe")) {
  check("image_profiles_selected",profile_read("kprobe_profile")==-EACCES&&profile_read("uprobe_profile")==-EACCES);
  pid_t peer=fork();check("image_profile_peer",peer>=0);
  if(!peer) {
   group("/sys/fs/cgroup/profile-peer/cgroup.procs");
   check("image_peer_profiles_native",profile_read("kprobe_profile")>0&&profile_read("uprobe_profile")>0);
   fclose(checks);_exit(0);
  }
  int status;check("image_profile_peer_exit",waitpid(peer,&status,0)==peer&&WIFEXITED(status)&&!WEXITSTATUS(status));
  fclose(checks);return 0;
 }
 if(argc==2&&!strcmp(argv[1],"--linux-work")) {linux_work();fclose(checks);return 0;}
 if(argc==2&&!strcmp(argv[1],"--native-returns")) {native_returns();fclose(checks);return 0;}
 if(argc==2&&!strcmp(argv[1],"--section-observe")) {
  int fd=object();
#ifdef V_STORAGE_PRIVATE_METHOD
  section_observe(fd,337,3337);
#else
  section_observe(fd,337,337);
#endif
  close(fd);fclose(checks);return 0;
 }
 if(argc==2&&!strcmp(argv[1],"--section-image")) {section_storage(1);fclose(checks);return 0;}
 if(argc==2&&!strcmp(argv[1],"--section-storage")) {section_storage(0);fclose(checks);return 0;}
 if(argc==2&&!strcmp(argv[1],"--storage-identity")) {storage_identity();fclose(checks);return 0;}
 if(argc==2&&!strcmp(argv[1],"--module-rules")) {
  const char *modules[]={"operations_entry_fixture","operations_peer_fixture"};
  const char *members[]={"v_ops_step","v_ops_other"},*paths[]={"/first.o","/other.o"};
  struct rt_component_version *versions[2];
  uint32_t ids[2][2],programs[2];int links[2],groups[2],sources[2],roots[3];
  const char *syscalls[]={"__x64_sys_getpgid","__x64_sys_getpriority","__x64_sys_getsid"};
  struct bpf_kernel_rule_function targets[2][3],root_targets[3];
  struct btf *base=btf__load_vmlinux_btf();check("module_base_btf",!libbpf_get_error(base));
  for(unsigned i=0;i<3;++i) {
   int id=btf__find_by_name_kind(base,syscalls[i],BTF_KIND_FUNC);check("native_syscall_id",id>0);
   roots[i]=rt_native_program_load(0,id,"original_root");check("unchanged_native_root",roots[i]>=0);
   root_targets[i]=(struct bpf_kernel_rule_function){.btf_id=id,.prog_fd=roots[i]};
  }
  for(unsigned i=0;i<2;++i) {
   versions[i]=version(paths[i],members[i],NULL,modules[0]);
   programs[i]=rt_component_version_program(versions[i],0);
   struct bpf_prog_info info={};unsigned size=sizeof(info);
   check("module_program_info",!bpf_prog_get_info_by_fd(programs[i],&info,&size));
   check("module_program_verified",info.tier==BPF_PROG_TIER_VERIFIED);
  }
  for(unsigned m=0;m<2;++m) {
   struct btf *native=NULL;
   sources[m]=rt_btf_source_open(modules[m],base,&native);
   check("module_native_btf",sources[m]>0&&native);
   for(unsigned i=0;i<2;++i) {
    int id=btf__find_by_name_kind(native,members[i],BTF_KIND_FUNC);
    check("module_function_id",id>0);ids[m][i]=id;
    targets[m][i]=(struct bpf_kernel_rule_function){.btf_obj_fd=sources[m],.btf_id=id,.prog_fd=programs[i]};
   }
   int bad_id=btf__find_by_name_kind(native,"v_ops_bad",BTF_KIND_FUNC);
   check("module_bad_function_id",bad_id>0);btf__free(native);
   groups[m]=open(m?"/sys/fs/cgroup/peer-module":"/sys/fs/cgroup/first-module",O_RDONLY|O_DIRECTORY);
   check("module_group",groups[m]>=0);
   struct bpf_kernel_rule_version legacy={.function_count=2,
    .function_btf_ids=(uintptr_t)ids[m],.function_prog_fds=(uintptr_t)programs};
   errno=0;int unscoped=rt_cgroup_rule_create(groups[m],&legacy,1,NULL,0);
   check("legacy_does_not_guess_module",unscoped<0&&errno==EINVAL);
   uint32_t root_id=root_targets[m].btf_id,root_fd=roots[m];
   struct bpf_kernel_rule_version original_root={.function_count=1,
    .function_btf_ids=(uintptr_t)&root_id,.function_prog_fds=(uintptr_t)&root_fd};
   int legacy_link=rt_cgroup_rule_create(groups[m],&original_root,1,NULL,0);
   check("legacy_vmlinux_root",legacy_link>=0);
   check("legacy_root_detach",!bpf_link_detach(legacy_link));close(legacy_link);
   struct bpf_kernel_rule_function bad={.btf_obj_fd=sources[m],.btf_id=bad_id,.prog_fd=programs[0]};
   struct bpf_kernel_rule_version rejected={.function_count=1,
    .function_flags=BPF_KERNEL_RULE_SCOPED_FUNCTIONS,.function_btf_ids=(uintptr_t)&bad};
   errno=0;int refused=rt_cgroup_rule_create(groups[m],&rejected,1,NULL,0);
   check("module_wrong_export_rejected",refused<0&&errno==EPROTOTYPE);
   targets[m][2]=root_targets[m];
   struct bpf_kernel_rule_version set={.function_count=3,
    .function_flags=BPF_KERNEL_RULE_SCOPED_FUNCTIONS,.function_btf_ids=(uintptr_t)targets[m]};
   links[m]=rt_cgroup_rule_create(groups[m],&set,1,NULL,0);
   check(m?"independent_module_rule":"first_module_rule",links[m]>=0);
  }
  btf__free(base);
  check("colliding_module_btf_ordinals",ids[0][0]==ids[1][0]&&ids[0][1]==ids[1][1]);
  check("same_programs_reused",targets[0][0].prog_fd==targets[1][0].prog_fd&&
        targets[0][1].prog_fd==targets[1][1].prog_fd);
  struct bpf_kernel_rule_version duplicate={.function_count=3,
   .function_flags=BPF_KERNEL_RULE_SCOPED_FUNCTIONS,.function_btf_ids=(uintptr_t)targets[0]};
  errno=0;int conflict=rt_cgroup_rule_create(groups[0],&duplicate,1,NULL,0);
  check("same_native_address_conflicts",conflict<0&&errno==EBUSY);
  for(unsigned m=0;m<2;++m) {
   check("module_rule_detach",!bpf_link_detach(links[m]));close(links[m]);
  }
  struct bpf_kernel_rule_function mixed[]={targets[0][0],targets[1][1],root_targets[2]};
  struct bpf_kernel_rule_version combined={.function_count=3,
   .function_flags=BPF_KERNEL_RULE_SCOPED_FUNCTIONS,.function_btf_ids=(uintptr_t)mixed};
  int mixed_link=rt_cgroup_rule_create(groups[0],&combined,1,NULL,0);
  check("mixed_scopes_in_one_set",mixed_link>=0);
  for(unsigned i=0;i<2;++i)rt_component_version_close(versions[i]);
  for(unsigned i=0;i<3;++i)close(roots[i]);
  for(unsigned m=0;m<2;++m) {
   close(sources[m]);errno=0;
   check("source_module_retained",syscall(SYS_delete_module,modules[m],O_NONBLOCK)==-1&&errno==EWOULDBLOCK);
   close(groups[m]);
  }
  check("mixed_rule_detach",!bpf_link_detach(mixed_link));close(mixed_link);
  check("scoped_component_bpffs",!mount("bpf","/sys/fs/bpf","bpf",0,NULL));
  const char *scoped_members[]={"__x64_sys_getpgid","v_ops_other","v_ops_step"};
  component_scopes("/scoped.o",scoped_members,"/output/scoped-verifier");
  const char *renamed_members[]={"a_source_pgid","b_source_other","c_source_step"};
  component_scopes("/renamed-scoped.o",renamed_members,"/output/renamed-scoped-verifier");
  check("scoped_renamed_complete",1);
  renamed_global_callable();
  /* Neither empty cgroup is entered: this control checks cold module scope
   * and leases, without selecting the experimental Native entry pages. */
  int native=object();observe("unselected_native",native,37,49);close(native);
  fclose(checks);return 0;
 }
 if((argc==10||argc==11)&&!strcmp(argv[1],"--component-image")) {
  const char *members[]={argv[5],argv[7]},*fields[]={argv[4],argv[6]};
  struct rt_component_version *v=NULL;
  int original=object();observe("component_native",original,37,49);
  v=prepare_image(argv[2],argv[3],members,fields,argc==11?argv[10]:NULL);
  struct btf *base=btf__load_vmlinux_btf();check("component_base_btf",!libbpf_get_error(base));
  struct btf *native=btf__load_module_btf("operations_entry_fixture",base);
  check("component_native_btf",!libbpf_get_error(native));
  for(unsigned i=0;i<2;++i) {
   struct bpf_prog_info info={};unsigned size=sizeof(info);
   check("component_info",!bpf_prog_get_info_by_fd(rt_component_version_program(v,i),&info,&size));
   check("component_verified",info.tier==BPF_PROG_TIER_VERIFIED);
   const char *member=rt_component_version_member(v,i);
   const char *expected=!strcmp(member,members[0])?argv[8]:argv[9];
   const struct btf_type *function=btf__type_by_id(native,info.attach_btf_id);
   if (!strncmp(expected,"field:",6)) {
    int variable=btf__find_by_name_kind(native,argv[3],BTF_KIND_VAR);
    uint32_t offset,prototype;
    check("component_missing_native_func",btf__find_by_name_kind(native,expected+6,BTF_KIND_FUNC)<0);
    check("component_field_variable",variable>0);
    check("component_field_prototype",!rt_btf_method_slot(native,btf__type_by_id(native,variable)->type,
     fields[!strcmp(member,members[0])?0:1],&offset,&prototype));
    check("component_load_prototype",info.attach_btf_id==prototype&&function&&btf_is_func_proto(function));
    int invalid=bpf_link_create(rt_component_version_program(v,i),0,BPF_TRACE_REPLACE,NULL);
    check("component_no_prototype_trampoline",invalid<0);
    if (invalid>=0) close(invalid);
   } else
    check("component_load_prototype",function&&btf_is_func(function)&&
          !strcmp(expected,btf__name_by_offset(native,function->name_off)));
  }
  btf__free(native);btf__free(base);
  int link=rt_component_version_bind_cgroup(v,"/sys/fs/cgroup/image-table");
  check("component_bind",link>=0);group("/sys/fs/cgroup/image-table/cgroup.procs");
  observe("component_selected",original,337,449);
  check("component_original_address",ioctl(original,0x402,0)==1);
  check("component_no_patch_entry",ioctl(original,0x403,0)==0);
  if(getenv("RT_PREPARE_ACTIVE_VIEW")) {
   struct rt_component_version *next=prepare_image(argv[2],argv[3],members,fields,argc==11?argv[10]:NULL);
   for(unsigned i=0;i<2;++i) {
    struct bpf_prog_info before={},after={};unsigned size=sizeof(before);
    check("component_old_program",!bpf_prog_get_info_by_fd(rt_component_version_program(v,i),&before,&size));
    size=sizeof(after);
    check("component_prepared_program",!bpf_prog_get_info_by_fd(rt_component_version_program(next,i),&after,&size));
    check("component_prepared_verified",after.tier==BPF_PROG_TIER_VERIFIED);
    check("component_prepared_new_graph",after.id!=before.id);
   }
   errno=0;
   check("component_native_copy_fault",ioctl(original,0x407,0)==-1&&errno==EFAULT);
   observe("component_still_selected",original,337,449);
   rt_component_version_close(next);
  }
  check("component_detach",!rt_component_link_detach(link));close(link);
  observe("component_restored",original,37,49);
  close(original);rt_component_version_close(v);fclose(checks);return 0;
 }
 if(argc==5&&!strcmp(argv[1],"--observe")) {
  int fd=object();long step=ioctl(fd,0x400,0),other=ioctl(fd,0x401,0);
  printf("observed,%ld,%ld\n",step,other);
  check("observed_step",step==strtol(argv[2],NULL,10));
  check("observed_other",other==strtol(argv[3],NULL,10));
  if(getenv("RT_NULL_METHODS"))check("null_method_storage",ioctl(fd,0x406,0)==(step==337?3:0));
  if(getenv("RT_FUNCTION_VIEW_CONTROLS")) {
   check("function_stock_entry",ioctl(fd,0x403,0)==1);
   observe("function_image_direct",fd,strtol(argv[2],NULL,10),strtol(argv[3],NULL,10));
  } else if(!getenv("RT_PRIVATE_HOLDER_CONTROLS"))
   check("original_has_no_entry",ioctl(fd,0x403,0)==0);
  check("original_table_address",ioctl(fd,0x402,0)==1);
  close(fd);fclose(checks);return 0;
 }
 if(argc==2&&(!strcmp(argv[1],"--dynamic-lifetime")||!strcmp(argv[1],"--dynamic-bindings"))) {
  int bindings=!strcmp(argv[1],"--dynamic-bindings");
  int deferred=!!getenv("RT_DEFERRED_HOLDER");
  int syscall_holder=!!getenv("RT_SYSCALL_HOLDER");
  int view=!!getenv("RT_INITIALIZER_VIEW")||syscall_holder;
  struct rt_component_version *syscall_version=NULL;int syscall_link=-1;
  long native_pgid=syscall(SYS_getpgid,0);
  int original=object();observe("native",original,37,49);
  check("original_has_no_entry",ioctl(original,0x403,0)==0);
  check("holder_has_original_entry",ioctl(original,0x404,0)==!(getenv("RT_INITIALIZER_TABLE")||syscall_holder));
  if(bindings)check("peer_has_original_entry",ioctl(original,0x405,0)==1);
  long native_work=0,native_timer=0;
  if(deferred) {
   native_work=ioctl(original,0x40b,0);native_timer=ioctl(original,0x40c,0);
   check("native_deferred_addresses",native_work&&native_work!=-1&&native_timer&&native_timer!=-1);
  }
  else close(original);
  if(view) {
   check("initializer_cgroup_mount",!mount("cgroup2","/sys/fs/cgroup","cgroup2",0,NULL));
   check("initializer_target_group",!mkdir("/sys/fs/cgroup/initializer-target",0755));
   check("initializer_peer_group",!mkdir("/sys/fs/cgroup/initializer-peer",0755));
   group("/sys/fs/cgroup/initializer-target/cgroup.procs");
   if(!syscall_holder) {
    const char *names[]={"__x64_sys_getpgid","__x64_sys_getsid"};
    char pgid[32],sid[32];snprintf(pgid,sizeof(pgid),"[%d]",SYS_getpgid);snprintf(sid,sizeof(sid),"[%d]",SYS_getsid);
    const char *fields[]={pgid,sid};int table_root=!!getenv("RT_SYSCALL_TABLE_ROOT");
    syscall_version=prepare_syscalls("/syscall.o",names,2,table_root?fields:NULL,table_root);
    if(table_root) {
     struct rt_component_version *functions=prepare_syscalls("/function-syscall.o",names,2,NULL,0);
     int owner=rt_component_version_bind_cgroup(functions,"/sys/fs/cgroup/initializer-target");
     check("function_root_before_data",owner>=0);
     check("data_function_alias_refused",rt_component_version_bind_cgroup(syscall_version,"/sys/fs/cgroup/initializer-target")==-EBUSY);
     check("remove_function_root",!rt_component_link_detach(owner));close(owner);rt_component_version_close(functions);
     struct rt_component_version *mixed=prepare_syscalls("/syscall.o",names,2,fields,0);
     check("mixed_syscall_alias_refused",rt_component_version_bind_cgroup(mixed,"/sys/fs/cgroup/initializer-target")==-EBUSY);
     rt_component_version_close(mixed);
     char control_field[32];snprintf(control_field,sizeof(control_field),"[%d]",SYS_bpf);
     const char *control_names[]={"__x64_sys_bpf"},*control_fields[]={control_field};
     struct rt_component_version *control=prepare_syscalls("/control-syscall.o",control_names,1,control_fields,1);
     check("native_control_slot_retained",rt_component_version_bind_cgroup(control,"/sys/fs/cgroup/initializer-target")==-EBUSY);
     rt_component_version_close(control);
    }
    struct bpf_prog_info info={};unsigned info_size=sizeof(info);
    check("initializer_syscall_info",!bpf_prog_get_info_by_fd(rt_component_version_program(syscall_version,0),&info,&info_size));
    check("initializer_syscall_verified",info.tier==BPF_PROG_TIER_VERIFIED);
    if(getenv("RT_INHERITED_TABLE_PROVIDER")) {
     int map=inherited_syscall_table(syscall_version,fields,2);
     struct bpf_kernel_rule_version selected={.operations_count=1,.operations_fds=(uintptr_t)&map};
     int group=open("/sys/fs/cgroup/initializer-target",O_RDONLY|O_DIRECTORY);
     check("inherited_group",group>=0);
     syscall_link=rt_cgroup_rule_create(group,&selected,1,NULL,0);close(group);close(map);
    } else if(getenv("RT_INHERITED_FUNCTION_PROVIDER"))
     syscall_link=inherited_syscall_functions(syscall_version,names,2,"/sys/fs/cgroup/initializer-target");
    else syscall_link=rt_component_version_bind_cgroup(syscall_version,"/sys/fs/cgroup/initializer-target");
    check("initializer_syscall_bind",syscall_link>=0);
    check("initializer_syscall_selected",syscall(SYS_getpgid,0)==63001);
    if(table_root) {
     struct rt_component_version *functions=prepare_syscalls("/function-syscall.o",names,2,NULL,0);
     check("active_syscall_data_preparation",1);
     check("function_data_alias_refused",rt_component_version_bind_cgroup(functions,"/sys/fs/cgroup/initializer-target")==-EBUSY);
     rt_component_version_close(functions);
    }
   }
  }
  int ready[2],release[2];check("ready_pipe",!pipe(ready));check("release_pipe",!pipe(release));
  pid_t child=fork();check("owner_fork",child>=0);
  if(!child) {
   char send[32],receive[32];close(ready[0]);close(release[1]);
   snprintf(send,sizeof(send),"%d",ready[1]);snprintf(receive,sizeof(receive),"%d",release[0]);
   char *arguments[16]={"image-link"};unsigned at=1;
   if(!syscall_holder) {arguments[at++]="--module";arguments[at++]="operations_entry_fixture";}
   if(view) {arguments[at++]="--cgroup";arguments[at++]="/sys/fs/cgroup/initializer-target";}
   arguments[at++]="/image/image.tsv";arguments[at++]="--";arguments[at++]="/controller";
   arguments[at++]="--dynamic-notify";arguments[at++]=send;arguments[at++]=receive;
   arguments[at]=NULL;execv("/image-link",arguments);
   _exit(127);
  }
  close(ready[1]);close(release[0]);char byte;
  check("owner_published",read(ready[0],&byte,1)==1);close(ready[0]);
  int retained=object();
  if(syscall_holder)check("syscall_holder_initialized",syscall(SYS_getpgid,retained)==0);
  observe("selected_dynamic",retained,337,449);
  if(view) {
   if(!syscall_holder) {
    check("syscall_and_data_selected",syscall(SYS_getpgid,0)==63001);
    check("native_text_mapping_shared",ioctl(retained,0x40d,0)==1);
    if(getenv("RT_CALLER_CHAIN"))check("patchable_helper_stays_shared",ioctl(retained,0x40f,0)==1);
    check("initializer_data_mapping_private",ioctl(retained,0x40e,0)==1);
   }
   fflush(checks);pid_t peer=fork();check("independent_group_fork",peer>=0);
   if(!peer) {
    group("/sys/fs/cgroup/initializer-peer/cgroup.procs");
    int native=object();observe("independent_group_native",native,37,49);close(native);
    check("independent_group_syscall_native",syscall(SYS_getpgid,0)==native_pgid);
    fclose(checks);_exit(0);
   }
   int peer_status;check("independent_group_exit",waitpid(peer,&peer_status,0)==peer&&
    WIFEXITED(peer_status)&&!WEXITSTATUS(peer_status));
  }
  check("object_table_address",ioctl(retained,0x402,0)==1);
  if(deferred) {
   check("selected_deferred_addresses",ioctl(retained,0x40b,0)!=native_work&&
         ioctl(retained,0x40c,0)!=native_timer);
   check("queued_before_detach",ioctl(retained,0x408,0)==0);
   observe("retained_native_while_selected",original,37,49);
   check("native_queued_before_detach",ioctl(original,0x408,0)==0);
  }
  int peer=-1;
  if(bindings) {
   peer=object_with_flags(O_APPEND);observe("selected_peer",peer,337,449);
   check("peer_table_address",ioctl(peer,0x402,0)==1);
  }
  check("release_owner",write(release[1],&byte,1)==1);close(release[1]);
  int status;check("owner_exit",waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status));
  /* The object's original callback fields, not an active text entry, retain
   * these private addresses after the publication owner closes its link. */
  observe("retained_after_detach",retained,337,449);
  if(syscall_holder) {
   check("syscall_holder_restored",syscall(SYS_getpgid,0)==native_pgid);
   /* Let the old task-view frame retirement run before calling stored code. */
   usleep(300000);
  }
  if(view&&!syscall_holder) {
   check("restored_text_mapping_shared",ioctl(retained,0x40d,0)==1);
   check("restored_data_mapping_shared",ioctl(retained,0x40e,0)==0);
   check("syscall_survives_data_rollback",syscall(SYS_getpgid,0)==63001);
   check("initializer_syscall_detach",!rt_component_link_detach(syscall_link));close(syscall_link);
   rt_component_version_close(syscall_version);
   check("initializer_syscall_restored",syscall(SYS_getpgid,0)==native_pgid);
  }
  if(deferred) {
   long selected_work=ioctl(retained,0x409,0),selected_timer=ioctl(retained,0x40a,0);
   printf("selected_deferred,%ld,%ld\n",selected_work,selected_timer);
   check("work_after_detach",selected_work==337);
   check("timer_after_detach",selected_timer==449);
   long preinitialized_work=ioctl(original,0x409,0),preinitialized_timer=ioctl(original,0x40a,0);
   printf("preinitialized_deferred,%ld,%ld\n",preinitialized_work,preinitialized_timer);
   check("queued_native_work_after_detach",preinitialized_work==37);
   check("queued_native_timer_after_detach",preinitialized_timer==49);
   close(original);
  }
  int restored=object();observe("restored_dynamic",restored,37,49);
  if(deferred) {
   check("restored_deferred_addresses",ioctl(restored,0x40b,0)==native_work&&
         ioctl(restored,0x40c,0)==native_timer);
   check("native_queued_after_detach",ioctl(restored,0x408,0)==0);
   long restored_work=ioctl(restored,0x409,0),restored_timer=ioctl(restored,0x40a,0);
   printf("restored_deferred,%ld,%ld\n",restored_work,restored_timer);
   check("native_work_after_detach",restored_work==37);
   check("native_timer_after_detach",restored_timer==49);
  }
  close(restored);
  if(bindings) {
   observe("retained_peer_after_detach",peer,337,449);close(peer);
   restored=object_with_flags(O_APPEND);observe("restored_peer",restored,37,49);close(restored);
  }
  close(retained);fclose(checks);return 0;
 }
 check("bpffs",!mount("bpf","/sys/fs/bpf","bpf",0,NULL));
 struct rt_component_version *first=version("/first.o","v_ops_step","step",NULL),
  *next=version("/next.o","v_ops_step","step",NULL),*other=version("/other.o","v_ops_other","other",NULL);
 struct rt_component_version *bad=NULL;const char *names[]={"v_ops_step"},*absent[]={"absent"};
 check("open_bad_field",!rt_component_version_open("/first.o",names,1,names,1,&bad));
 check("name_recorded",!rt_component_version_add_table_fields(bad,"v_ops_callbacks",absent,names,1));
 check("missing_btf_field_refused",rt_component_version_load(bad,NULL,"operations_entry_fixture")==-ENOENT);
 rt_component_version_close(bad);
 int original=object();observe("native",original,37,49);
 if(table_only) {
  check("original_has_no_entry",ioctl(original,0x403,0)==0);
  int link;
  if(mapping) {
   check("cgroup_mount",!mount("cgroup2","/sys/fs/cgroup","cgroup2",0,NULL));
   check("cgroup_create",!mkdir("/sys/fs/cgroup/table-entry",0755));
   link=rt_component_version_bind_cgroup(first,"/sys/fs/cgroup/table-entry");
   if(getenv("RT_WRITABLE_BINDING")) {
    check("writable_binding_refused",link==-EOPNOTSUPP);
    observe("writable_binding_stays_native",original,37,49);close(original);
    rt_component_version_close(other);rt_component_version_close(next);rt_component_version_close(first);
    fclose(checks);return 0;
   }
   check("bind_table_only_rule",link>=0);
   group("/sys/fs/cgroup/table-entry/cgroup.procs");
   observe("selected_existing",original,337,49);
   check("original_table_address",ioctl(original,0x402,0)==1);
  } else {
   link=rt_component_version_link(first,"operations_entry_fixture");
   check("link_table_only",link>=0);
   uint32_t targets[1],programs[1],count=1,detached,btf;uint64_t revision,cgroup;
   check("no_text_targets",!rt_component_link_info(link,targets,programs,&count,&revision,&detached,&btf,&cgroup)&&!count);
  }
  int a=object();observe("selected_table_only",a,337,49);
  if(mapping) {
   int fd=open("/sys/fs/cgroup/table-entry",O_RDONLY);check("group_fd",fd>=0);
   int policy=rt_cgroup_rule_program(fd,0,NULL,0);check("rollback_policy",policy>=0);
   check("rollback_rule",!rt_component_rule_update(link,policy,-1));close(policy);close(fd);
   observe("rollback_existing",a,37,49);
  } else {
   check("update_table_only",!rt_component_version_update(next,link,first));
   int b=object();observe("updated_table_only",b,3337,49);close(b);
  }
  check("detach_table_only",!rt_component_link_detach(link));close(link);
  int restored=object();observe("restored_table_only",restored,37,49);close(restored);
  close(a);close(original);rt_component_version_close(other);rt_component_version_close(next);rt_component_version_close(first);
  fclose(checks);return 0;
 }
 int link=rt_component_version_bind_objects(first,NULL);check("bind_generated_table",link>=0);
 int a=object();observe("selected",a,337,49);observe("retained_native",original,37,49);
 int competing=rt_component_version_bind_objects(other,NULL);
 check("same_table_owner_refused",competing==-EBUSY);
 check("update",!rt_component_version_update(next,link,first));
 int b=object();observe("updated",b,3337,49);observe("retained_first",a,337,49);
 check("pin",!rt_component_link_pin(link,"/sys/fs/bpf/generated"));close(link);
 link=rt_component_link_open("/sys/fs/bpf/generated");check("reopen",link>=0);
 uint32_t maps[2],count=2;check("listed_map_ids",!rt_component_link_tables(link,maps,&count)&&count==1&&maps[0]);
 check("bpftool_listing",!system("/bpftool -j prog show > /output/prog.json && /bpftool -j link show > /output/link.json && /bpftool -j map show > /output/map.json"));
 check("detach",!rt_component_link_detach(link));check("unpin",!unlink("/sys/fs/bpf/generated"));close(link);
 int restored=object();observe("restored",restored,37,49);observe("retained_updated",b,3337,49);
 int second_link=rt_component_version_bind_objects(other,NULL);check("bind_other_component",second_link>=0);
 int c=object();check("other_component_selected",ioctl(c,0x400,0)==37&&ioctl(c,0x401,0)==449);
 observe("prior_component_object",b,3337,49);
 check("detach_other_component",!rt_component_link_detach(second_link));close(second_link);
 int d=object();observe("all_restored",d,37,49);
 check("retained_other_component",ioctl(c,0x401,0)==449);
 close(d);close(c);close(restored);close(b);close(a);close(original);
 rt_component_version_close(other);rt_component_version_close(next);rt_component_version_close(first);fclose(checks);return 0;
}
