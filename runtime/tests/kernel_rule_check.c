// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include "../link/kernel_rule.h"
#include "../link/cgroup_rule.h"
#include "../link/component_version.h"
#include "../link/entry_bpf.h"
#include "kernel_rule_fixture.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <errno.h>
#include <fcntl.h>
#include <stddef.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/personality.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>

static FILE *checks;
static void check(const char *name, long actual, long expected)
{
 fprintf(checks, "%s,%ld,%ld,%d\n", name, expected, actual, actual == expected);fflush(checks);
 if (actual != expected) {fprintf(stderr, "%s: expected %ld got %ld errno=%d\n", name, expected, actual, errno);exit(1);}
}
static void write_text(const char *path, const char *value)
{
 int fd = open(path, O_WRONLY);check("write_open", fd >= 0, 1);
 check("write", write(fd, value, strlen(value)), strlen(value));close(fd);
}
static int wait_task_ready(void)
{
 for(int attempt=0;attempt<500;++attempt){
  FILE *input=fopen("/sys/module/kernel_rule_fixture/parameters/task_ready","r");
  int ready=0;if(input){if(fscanf(input,"%d",&ready)!=1)ready=0;fclose(input);}
  if(ready)return 1;
  usleep(10000);
 }
 return 0;
}
static int module_btf(void)
{
 __u32 id=0;
 while (!bpf_btf_get_next_id(id, &id)) {
  struct bpf_btf_info info={};char name[128];__u32 size=sizeof(info);
  int fd=bpf_btf_get_fd_by_id(id);if(fd<0)continue;
  info.name=(uintptr_t)name;info.name_len=sizeof(name);
  if(!bpf_btf_get_info_by_fd(fd,&info,&size)&&!strcmp(name,"kernel_rule_fixture"))return fd;
  close(fd);
 }
 return -1;
}
#define INS(code_,dst_,src_,off_,imm_) ((struct bpf_insn){.code=(code_),.dst_reg=(dst_),.src_reg=(src_),.off=(off_),.imm=(imm_)})
static int rule(int sampling, uint64_t group)
{
 struct bpf_insn insns[10];int n=0;
 insns[n++]=INS(BPF_LDX|BPF_MEM|BPF_DW,2,1,sampling?offsetof(struct bpf_kernel_rule_ctx,sample_hash):offsetof(struct bpf_kernel_rule_ctx,cgroup),0);
 if(sampling) {
  insns[n++]=INS(BPF_ALU64|BPF_MOD|BPF_K,2,0,0,100);
  insns[n++]=INS(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0);
  insns[n++]=INS(BPF_JMP|BPF_JNE|BPF_K,2,0,1,0);
 } else {
  insns[n++]=INS(BPF_LD|BPF_IMM|BPF_DW,3,0,0,(uint32_t)group);
  insns[n++]=INS(0,0,0,0,group>>32);
  insns[n++]=INS(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0);
  insns[n++]=INS(BPF_JMP|BPF_JNE|BPF_X,2,3,1,0);
 }
 insns[n++]=INS(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,1);
 insns[n++]=INS(BPF_JMP|BPF_EXIT,0,0,0,0);
 char log[65536]={};int fd=rt_kernel_rule_load(insns,n,log,sizeof(log),sampling?"sample_rule":"cgroup_rule");
 FILE *out=fopen(sampling?"/output/sample-verifier.log":"/output/cgroup-verifier.log","w");if(out){fputs(log,out);fclose(out);}
 check("verified_rule_load",fd>=0,1);return fd;
}
static int constant_rule(unsigned mask)
{
 struct bpf_insn insns[]={INS(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,mask),INS(BPF_JMP|BPF_EXIT,0,0,0,0)};
 int fd=rt_kernel_rule_load(insns,2,NULL,0,"version_set");check("constant_rule",fd>=0,1);return fd;
}
static struct bpf_link_info link_info(int link)
{
 struct bpf_link_info info={};__u32 size=sizeof(info);
 check("link_info",bpf_link_get_info_by_fd(link,&info,&size),0);
 check("rule_type",info.type,BPF_LINK_TYPE_KERNEL_RULE);return info;
}
static int object(void)
{int fd=open("/dev/l6-rules",O_RDWR);check("open",fd>=0,1);return fd;}
static uint32_t sampling_hash(uint64_t identity)
{return (identity * UINT64_C(0x61c8864680b583eb)) >> 32;}
#include "kernel_rule_context_check.h"
#include "kernel_rule_callbacks_check.h"
#include "kernel_rule_plt_check.h"
#include "kernel_rule_plt_cost.h"
#include "kernel_rule_plt_dispatch.h"
#include "kernel_rule_plt_retire.h"
#include "kernel_rule_plt_file.h"
#include "kernel_rule_plt_worker_check.h"
#include "kernel_rule_plt_request_check.h"
int main(void)
{
 if(getenv("L6_PLT_COST")||getenv("L6_PLT_DISPATCH_COST")) {
  int flags=personality(0xffffffffUL);
  if(flags<0){perror("cost personality");return 2;}
  if(!(flags&ADDR_NO_RANDOMIZE)) {
   if(personality(flags|ADDR_NO_RANDOMIZE)<0){perror("cost fixed layout");return 2;}
   execl("/proc/self/exe","/controller",(char *)NULL);perror("cost reexec");return 2;
  }
 }

 checks=fopen("/output/checks.csv","w");if(!checks)return 2;fputs("check,expected,actual,passed\n",checks);
 FILE *dev=fopen("/sys/class/misc/l6-rules/dev","r");unsigned major,minor;
 check("device_file",!!dev,1);check("device_numbers",fscanf(dev,"%u:%u",&major,&minor),2);fclose(dev);
 check("device_node",!mknod("/dev/l6-rules",S_IFCHR|0600,makedev(major,minor))||errno==EEXIST,1);
 if(getenv("L6_PLT_COST"))return plt_cost_checks();
 if(getenv("L6_PLT_DISPATCH_COST")&&!strcmp(getenv("L6_PLT_DISPATCH_COST"),"stock"))return plt_dispatch_checks(NULL,-1,1);
 struct btf *base=btf__parse("/sys/kernel/btf/vmlinux",NULL);
 check("vmlinux_btf",libbpf_get_error(base),0);
 if(getenv("L6_PLT_FILE_POC"))return plt_file_checks(base);
 if(getenv("L6_PLT_REQUESTS"))return plt_request_checks(base);
 struct btf *types=btf__parse_split("/sys/kernel/btf/kernel_rule_fixture",base);
 check("module_types",libbpf_get_error(types),0);
 int btf=module_btf();check("module_btf_fd",btf>=0,1);
 if(getenv("L6_PLT_TRACING"))return plt_tracing_checks(types,btf);
 if(getenv("L6_PLT_RETIRE"))return plt_retire_checks(types,btf);
 if(getenv("L6_PLT_WORKERS"))return plt_worker_checks(types,btf);
 if(getenv("L6_PLT_POC"))return plt_checks(types,btf);
 if(getenv("L6_PLT_DISPATCH_COST"))return plt_dispatch_checks(types,btf,0);
 if(getenv("L6_PLT_COMPOSITES"))return plt_composite_checks(types,btf);
 int type=btf__find_by_name_kind(types,"l6_methods",BTF_KIND_STRUCT),variable=btf__find_by_name_kind(types,"l6_original",BTF_KIND_VAR);
 check("methods_type",type>0,1);check("original_table",variable>0,1);
 const char *bodies[]={"l6_step_canary","l6_poll_canary"};uint64_t value[2];int programs[2];
 for(int i=0;i<2;++i){int id=btf__find_by_name_kind(types,bodies[i],BTF_KIND_FUNC);check("version_function",id>0,1);programs[i]=rt_native_program_load(btf,id,bodies[i]);check("native_version_load",programs[i]>=0,1);value[i]=programs[i];}
 int map=rt_operations_map_create(btf,type,variable,16,"l6_canary");check("version_table",map>=0,1);
 uint32_t key=0;check("populate_version_table",bpf_map_update_elem(map,&key,value,BPF_ANY),0);
 check("bpffs",mount("bpf","/sys/fs/bpf","bpf",0,NULL),0);
 check("bpftool_rule_load",system("/bpftool prog load /rule.o /sys/fs/bpf/elf_rule type kernel_rule > /output/bpftool-load.stdout 2> /output/bpftool-load.stderr"),0);
 check("cgroupfs",mount("none","/sys/fs/cgroup","cgroup2",0,NULL),0);
 check("canary_cgroup",mkdir("/sys/fs/cgroup/canary",0755),0);
 struct stat group;check("cgroup_identity",stat("/sys/fs/cgroup/canary",&group),0);
 int cg_rule=rule(0,group.st_ino),sample_rule=rule(1,0);
 struct bpf_kernel_rule_version version={.operations_count=1,.operations_fds=(uintptr_t)&map};
 int original=object();check("native_result",ioctl(original,L6_STEP,0),17);
 int link=rt_kernel_rule_link(cg_rule,&version,1, 0);check("create_rule",link>=0,1);
 uint64_t epoch=link_info(link).kernel_rule.epoch;
 check("same_table_rule_refused",rt_kernel_rule_link(sample_rule,&version,1, 0),-1);
 check("same_table_rule_errno",errno,EBUSY);
 check("same_table_refusal_preserves_epoch",link_info(link).kernel_rule.epoch,epoch);
 int other_var=btf__find_by_name_kind(types,"l6_other_original",BTF_KIND_VAR);
 check("other_table_variable",other_var>0,1);
 int other_map=rt_operations_map_create(btf,type,other_var,16,"l6_other");check("other_table_map",other_map>=0,1);
 check("populate_other_table",bpf_map_update_elem(other_map,&key,value,BPF_ANY),0);
 struct bpf_kernel_rule_version other_version={.operations_count=1,.operations_fds=(uintptr_t)&other_map};
 int other_rule=constant_rule(1),other_link=rt_kernel_rule_link(other_rule,&other_version,1, 0);
 check("disjoint_table_rule",other_link>=0,1);
 int other_object=open("/dev/l6-rules",O_RDWR|O_APPEND);check("other_object",other_object>=0,1);
 check("disjoint_table_selected",ioctl(other_object,L6_STEP,0),117);
 check("disjoint_prepare",ioctl(other_object,L6_PREPARE,0),0);
 check("disjoint_async",ioctl(other_object,L6_ASYNC,0),110);
 check("disjoint_remove",bpf_link_detach(other_link),0);close(other_link);close(other_rule);
 check("disjoint_quiescent",ioctl(other_object,L6_QUIESCENT,0),0);
 check("disjoint_rollback",ioctl(other_object,L6_STEP,0),17);close(other_object);
 epoch=link_info(link).kernel_rule.epoch;
 int external_id=btf__find_by_name_kind(types,"methods_type",BTF_KIND_VAR);
 check("external_variable_btf",external_id>0,1);
 struct bpf_insn external_insns[]={
  INS(BPF_LD|BPF_IMM|BPF_DW,2,BPF_PSEUDO_BTF_ID,0,external_id),
  INS(0,0,0,0,btf),INS(BPF_LDX|BPF_MEM|BPF_W,0,2,0,0),INS(BPF_JMP|BPF_EXIT,0,0,0,0)};
 char external_log[65536]={};
 int external=rt_kernel_rule_load(external_insns,4,external_log,sizeof(external_log),"external_input");
 FILE *external_output=fopen("/output/external-input-verifier.log","w");
 if(external_output){fputs(external_log,external_output);fclose(external_output);}
 check("external_program_verified",external>=0,1);
 check("external_rule_create_refused",rt_kernel_rule_link(external,&version,1, 0),-1);
 check("external_create_errno",errno,EINVAL);
 check("external_rule_update_refused",rt_kernel_rule_update(link,external,cg_rule),-1);
 check("external_update_errno",errno,EINVAL);
 check("external_refusal_preserves_epoch",link_info(link).kernel_rule.epoch,epoch);
 close(external);
 int rcu_lock=btf__find_by_name_kind(base,"bpf_rcu_read_lock",BTF_KIND_FUNC);
 int rcu_unlock=btf__find_by_name_kind(base,"bpf_rcu_read_unlock",BTF_KIND_FUNC);
 check("real_kfunc_ids",rcu_lock>0&&rcu_unlock>0,1);
 struct bpf_insn calls[]={INS(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,rcu_lock),
  INS(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,rcu_unlock),
  INS(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0),INS(BPF_JMP|BPF_EXIT,0,0,0,0)};
 memset(external_log,0,sizeof(external_log));
 check("rule_kfunc_refused",rt_kernel_rule_load(calls,4,external_log,sizeof(external_log),"kfunc_input"),-1);
 check("rule_kfunc_reason",strstr(external_log,"kernel rule programs cannot call kfuncs")!=NULL,1);
 external_output=fopen("/output/kfunc-input-verifier.log","w");
 if(external_output){fputs(external_log,external_output);fclose(external_output);}
 char pid[32];snprintf(pid,sizeof(pid),"%d",getpid());write_text("/sys/fs/cgroup/canary/cgroup.procs",pid);
 int deferred=object();
 write_text("/sys/fs/cgroup/cgroup.procs",pid);
 check("context_from_first_use",ioctl(deferred,L6_STEP,0),17);close(deferred);
 write_text("/sys/fs/cgroup/canary/cgroup.procs",pid);
 int canary=object();check("cgroup_canary",ioctl(canary,L6_STEP,0),117);
 check("cgroup_operations_current",ioctl(canary,L6_CURRENT,0),117);
 check("cgroup_operations_reserve",ioctl(canary,L6_RESERVED,0),117);
 check("prepare_canary_async",ioctl(canary,L6_PREPARE,0),0);
 write_text("/sys/fs/cgroup/cgroup.procs",pid);
 int peer=object();check("peer_native",ioctl(peer,L6_STEP,0),17);
 check("peer_operations_current",ioctl(peer,L6_CURRENT,0),17);
 check("peer_operations_reserve",ioctl(peer,L6_RESERVED,0),17);
 check("existing_object_cached",ioctl(original,L6_STEP,0),17);
 check("pin_rule",bpf_obj_pin(link,"/sys/fs/bpf/l6-rule"),0);close(link);
 link=bpf_obj_get("/sys/fs/bpf/l6-rule");check("reopen_rule",link>=0,1);
 check("list_rule",system("/bpftool -j link show > /output/links.json"),0);
 check("remove_rule",bpf_link_detach(link),0);
 check("detach_epoch",link_info(link).kernel_rule.epoch>epoch,1);
 check("queued_work_survives_removal",ioctl(canary,L6_ASYNC,0),110);
 check("old_cached_until_quiescent",ioctl(canary,L6_STEP,0),117);
 check("inner_inherits_removed_rule_decision",ioctl(canary,L6_INNER,0),117);
 check("canary_boundary",ioctl(canary,L6_QUIESCENT,0),0);
 check("rollback_existing_object",ioctl(canary,L6_STEP,0),17);
 check("rollback_pin_remove",unlink("/sys/fs/bpf/l6-rule"),0);close(link);
 link=rt_kernel_rule_link(sample_rule,&version,1, 0);check("sampling_rule",link>=0,1);
 int selected=-1,plain=-1;unsigned sampled=0;
 for(int i=0;i<1000;++i){int fd=object();long id=ioctl(fd,L6_ID,0);int expected=sampling_hash(id)%100==0;long got=ioctl(fd,L6_STEP,0);check("sample_matches_hash",got,expected?117:17);sampled+=expected;if(expected&&selected<0)selected=fd;else if(!expected&&plain<0)plain=fd;else close(fd);}
 check("sampling_both_populations",selected>=0&&plain>=0,1);
 FILE *counts=fopen("/output/sampling.csv","w");fprintf(counts,"objects,selected,predicate\n1000,%u,hash_mod_100_eq_0\n",sampled);fclose(counts);
 check("orphan_softirq_resolves_own_context",ioctl(selected,L6_ORPHAN,0),110);
 check("prepare_sample_async",ioctl(selected,L6_PREPARE,0),0);
 check("busy_object_boundary_refused",ioctl(selected,L6_QUIESCENT,0),-1);check("busy_errno",errno,EBUSY);
 epoch=link_info(link).kernel_rule.epoch;
 check("stale_update",rt_kernel_rule_update(link,cg_rule,cg_rule),-1);check("stale_errno",errno,EPERM);
 check("atomic_rule_update",rt_kernel_rule_update(link,cg_rule,sample_rule),0);
 check("update_epoch",link_info(link).kernel_rule.epoch>epoch,1);
 check("sample_async_inherits",ioctl(selected,L6_ASYNC,0),110);
 check("sample_boundary",ioctl(selected,L6_QUIESCENT,0),0);
 check("updated_rule_result",ioctl(selected,L6_STEP,0),17);
 check("sampling_remove",bpf_link_detach(link),0);close(link);
 check("sampling_peer_boundary",ioctl(plain,L6_QUIESCENT,0),0);
 check("sampling_peer_rollback",ioctl(plain,L6_STEP,0),17);
 const char *next_bodies[]={"l6_step_next","l6_poll_next"};int next_programs[2];
 for(int i=0;i<2;++i){next_programs[i]=rt_native_program_load(btf,btf__find_by_name_kind(types,next_bodies[i],BTF_KIND_FUNC),next_bodies[i]);check("next_native_version",next_programs[i]>=0,1);value[i]=next_programs[i];}
 int next_map=rt_operations_map_create(btf,type,variable,16,"l6_next");check("next_version_table",next_map>=0,1);
 check("populate_next_table",bpf_map_update_elem(next_map,&key,value,BPF_ANY),0);
 int joined_maps[]={map,other_map};
 struct bpf_kernel_rule_version versions[]={version,
  {.operations_count=1,.operations_fds=(uintptr_t)&next_map},
  {.operations_count=2,.operations_fds=(uintptr_t)joined_maps},{}};
 int second=constant_rule(2),joined=constant_rule(3),empty=constant_rule(4);
 link=rt_kernel_rule_link(second,versions,4, 0);check("version_set_link",link>=0,1);
 check("set_boundary",ioctl(plain,L6_QUIESCENT,0),0);check("second_set_selected",ioctl(plain,L6_STEP,0),217);
 check("second_set_prepare",ioctl(plain,L6_PREPARE,0),0);
 check("second_set_async",ioctl(plain,L6_ASYNC,0),210);
 check("select_joined_set",rt_kernel_rule_update(link,joined,second),0);
 check("joined_boundary",ioctl(plain,L6_QUIESCENT,0),0);check("joined_first_table",ioctl(plain,L6_STEP,0),117);
 other_object=open("/dev/l6-rules",O_RDWR|O_APPEND);check("joined_other_object",other_object>=0,1);
 check("joined_second_table",ioctl(other_object,L6_STEP,0),117);
 check("select_empty_set",rt_kernel_rule_update(link,empty,joined),0);
 check("empty_first_boundary",ioctl(plain,L6_QUIESCENT,0),0);check("empty_first_table",ioctl(plain,L6_STEP,0),17);
 check("empty_second_boundary",ioctl(other_object,L6_QUIESCENT,0),0);check("empty_second_table",ioctl(other_object,L6_STEP,0),17);
 close(other_object);
 check("restore_second_set",rt_kernel_rule_update(link,second,empty),0);
 check("restored_set_boundary",ioctl(plain,L6_QUIESCENT,0),0);check("restored_second_set",ioctl(plain,L6_STEP,0),217);
 close(link);check("last_close_boundary",ioctl(plain,L6_QUIESCENT,0),0);check("last_close_rollback",ioctl(plain,L6_STEP,0),17);
 close(second);close(joined);close(empty);close(other_map);close(next_map);close(next_programs[0]);close(next_programs[1]);
 /* The real x64 task table is a binding point too. No ioctl chooses its
  * version; rule publication and ordinary cgroup movement arm it. */
 int syscall_source=btf__find_by_name_kind(base,"__x64_sys_getpgid",BTF_KIND_FUNC);
 check("syscall_source",syscall_source>0,1);uint32_t syscall_id=syscall_source;
 int task_program=rt_native_program_load(btf,btf__find_by_name_kind(types,"l6_task_canary",BTF_KIND_FUNC),"l6_syscall");
 check("syscall_version",task_program>=0,1);
 struct bpf_kernel_rule_function task_target={.btf_id=syscall_id,.prog_fd=task_program};
 struct bpf_kernel_rule_version task_version=version;
 task_version.function_count=1;
 task_version.function_btf_ids=(uintptr_t)&task_target;
 struct bpf_kernel_rule_version bad_flags=task_version;bad_flags.function_flags=1;
 errno=0;int rejected_flags=rt_kernel_rule_link(cg_rule,&bad_flags,1,0);
 check("reserved_function_flags",rejected_flags<0&&errno==EINVAL,1);
 long native_group=syscall(SYS_getpgid,0);
 link=rt_kernel_rule_link(cg_rule,&task_version,1, 0);check("task_rule_create",link>=0,1);
 epoch=link_info(link).kernel_rule.epoch;
 struct bpf_kernel_rule_version function_only_version=task_version;
 function_only_version.operations_count=0;
 check("task_overlapping_rule_refused",rt_kernel_rule_link(cg_rule,&function_only_version,1, 0),-1);
 check("task_overlapping_rule_errno",errno,EBUSY);
 check("task_overlap_preserves_epoch",link_info(link).kernel_rule.epoch,epoch);
 int control_source=btf__find_by_name_kind(base,"__x64_sys_bpf",BTF_KIND_FUNC);
 check("task_control_source",control_source>0,1);uint32_t control_id=control_source;
 struct bpf_kernel_rule_function control_target=task_target;control_target.btf_id=control_id;
 struct bpf_kernel_rule_version control_version=task_version;
 control_version.operations_count=0;control_version.function_btf_ids=(uintptr_t)&control_target;
 check("task_control_replacement_refused",rt_kernel_rule_link(cg_rule,&control_version,1, 0),-1);
 check("task_control_replacement_errno",errno,EBUSY);
 check("task_peer_native",syscall(SYS_getpgid,0),native_group);
 if (getenv("L6_SHARED_POINTER_COUNTEREXAMPLE")) {
  /* Regression: two task decisions
   * reach one already cached object pointer during the same rule epoch. */
  int shared=object(), channel[2];
  check("shared_pointer_parent_native",ioctl(shared,L6_STEP,0),17);
  uint64_t shared_epoch=link_info(link).kernel_rule.epoch;
  char object_fd[32];snprintf(object_fd,sizeof(object_fd),"%d",shared);
  write_text("/sys/module/kernel_rule_fixture/parameters/task_object_fd",object_fd);
  check("shared_pointer_pipe",pipe(channel),0);
  int child=fork();check("shared_pointer_child",child>=0,1);
  if (!child) {
   close(channel[0]);char self[32];snprintf(self,sizeof(self),"%d",getpid());
   write_text("/sys/fs/cgroup/canary/cgroup.procs",self);
   long response[3]={syscall(SYS_getpgid,0),ioctl(shared,L6_STEP,0),0};
   ioctl(shared,L6_QUIESCENT,0);response[2]=ioctl(shared,L6_STEP,0);
   _exit(write(channel[1],response,sizeof(response))==sizeof(response)?0:5);
  }
  close(channel[1]);long response[3];
  check("shared_pointer_response",read(channel[0],response,sizeof(response)),sizeof(response));close(channel[0]);
  int status;check("shared_pointer_wait",waitpid(child,&status,0),child);check("shared_pointer_child_exit",status,0);
  check("shared_pointer_outer_version_entered",response[0]>=100000,1);
  fprintf(checks,"shared_pointer_within_outer_inherits,100117,%ld,%d\n",response[0],response[0]==100117);
  fprintf(checks,"shared_pointer_inner_inherits,117,%ld,%d\n",response[1],response[1]==117);
  fprintf(checks,"shared_pointer_after_boundary_inherits,117,%ld,%d\n",response[2],response[2]==117);
  check("shared_pointer_parent_restored",ioctl(shared,L6_STEP,0),17);
  int start[2];check("shared_pointer_parallel_pipe",pipe(start),0);
  pid_t contenders[4];
  for(int i=0;i<4;++i) {
   contenders[i]=fork();check("shared_pointer_parallel_fork",contenders[i]>=0,1);
   if (!contenders[i]) {
    close(start[1]);char self[32];snprintf(self,sizeof(self),"%d",getpid());
    if (i&1) write_text("/sys/fs/cgroup/canary/cgroup.procs",self);
    char token;if(read(start[0],&token,1)!=1)_exit(6);
    for(int round=0;round<64;++round) {
     long value=(i&1)?syscall(SYS_getpgid,0):ioctl(shared,L6_STEP,0);
     if(value!=((i&1)?100117:17))_exit(7);
     sched_yield();
    }
    _exit(0);
   }
  }
  close(start[0]);check("shared_pointer_parallel_start",write(start[1],"RRRR",4),4);close(start[1]);
  for(int i=0;i<4;++i){check("shared_pointer_parallel_wait",waitpid(contenders[i],&status,0),contenders[i]);check("shared_pointer_parallel_versions",status,0);}
  check("shared_pointer_same_epoch",link_info(link).kernel_rule.epoch,shared_epoch);
  write_text("/sys/module/kernel_rule_fixture/parameters/task_object_fd","-1");
  fprintf(stderr,"shared pointer: outer=%ld inner=%ld after boundary=%ld (inner requires 117)\n",response[0],response[1],response[2]);
  close(shared);bpf_link_detach(link);close(link);fclose(checks);return response[0]==100117&&response[1]==117&&response[2]==117?0:1;
 }
 write_text("/sys/fs/cgroup/canary/cgroup.procs",pid);
 check("task_cgroup_canary",syscall(SYS_getpgid,0),100001);
 int other_source=btf__find_by_name_kind(base,"__x64_sys_getsid",BTF_KIND_FUNC);
 check("task_disjoint_source",other_source>0,1);uint32_t other_syscall_id=other_source;
 long native_session=syscall(SYS_getsid,0);
 struct bpf_kernel_rule_function other_target=task_target;other_target.btf_id=other_syscall_id;
 struct bpf_kernel_rule_version other_task_version=task_version;
 other_task_version.operations_count=0;other_task_version.function_btf_ids=(uintptr_t)&other_target;
 int other_task_link=rt_kernel_rule_link(cg_rule,&other_task_version,1, 0);
 check("task_disjoint_rule",other_task_link>=0,1);
 check("task_disjoint_syscall",syscall(SYS_getsid,0),100001);
 check("task_composed_syscall",syscall(SYS_getpgid,0),100001);
 check("task_disjoint_remove",bpf_link_detach(other_task_link),0);close(other_task_link);
 check("task_disjoint_rollback",syscall(SYS_getsid,0),native_session);
 check("task_remaining_syscall",syscall(SYS_getpgid,0),100001);
 int task_object=object();check("task_inner_object",ioctl(task_object,L6_STEP,0),117);
 check("task_existing_operations_api",ioctl(task_object,L6_CURRENT,0),117);
 check("task_reserved_operations_api",ioctl(task_object,L6_RESERVED,0),117);
 check("task_prepare_async",ioctl(task_object,L6_PREPARE,0),0);
 int child=fork();check("task_fork",child>=0,1);
 if(!child)_exit(syscall(SYS_getpgid,0)==100001?0:3);
 int child_status;check("task_wait",waitpid(child,&child_status,0),child);
 check("task_child_inherits_rule",child_status,0);
 int legacy_group=open("/sys/fs/cgroup/canary",O_RDONLY|O_DIRECTORY);
 check("legacy_group_fd",legacy_group>=0,1);
 LIBBPF_OPTS(bpf_link_create_opts, legacy_options, .entry.count=1,
  .entry.target_btf_ids=&syscall_id, .entry.prog_fds=&task_program);
 check("task_conflicting_legacy_refused",bpf_link_create(0,legacy_group,BPF_CGROUP_ENTRY,&legacy_options),-EOPNOTSUPP);
 check("task_conflicting_legacy_errno",errno,EOPNOTSUPP);
 int none=constant_rule(0);
 write_text("/sys/module/kernel_rule_fixture/parameters/task_hold","1");
 child=fork();check("task_sleeping_fork",child>=0,1);
 if(!child){long old_result=syscall(SYS_getpgid,0),next_result=syscall(SYS_getpgid,0);_exit(old_result==100001&&next_result==native_group?0:4);}
 check("task_sleeping_frame_ready",wait_task_ready(),1);
 check("task_rule_update",rt_kernel_rule_update(link,none,cg_rule),0);
 check("task_update_native",syscall(SYS_getpgid,0),native_group);
 write_text("/sys/module/kernel_rule_fixture/parameters/task_hold","0");
 check("task_sleeping_wait",waitpid(child,&child_status,0),child);
 check("task_sleeping_operation_keeps_version",child_status,0);
 check("task_existing_operations_updated",ioctl(task_object,L6_CURRENT,0),17);
 check("task_reserved_operations_updated",ioctl(task_object,L6_RESERVED,0),17);
 check("task_async_keeps_operation",ioctl(task_object,L6_ASYNC,0),110);
 check("task_object_boundary",ioctl(task_object,L6_QUIESCENT,0),0);
 check("task_object_updated",ioctl(task_object,L6_STEP,0),17);
 check("task_rule_restore",rt_kernel_rule_update(link,cg_rule,none),0);
 check("task_restored_canary",syscall(SYS_getpgid,0),100001);
 write_text("/sys/fs/cgroup/cgroup.procs",pid);
 check("task_move_native",syscall(SYS_getpgid,0),native_group);
 write_text("/sys/fs/cgroup/canary/cgroup.procs",pid);
 check("task_move_canary",syscall(SYS_getpgid,0),100001);
 check("task_rule_remove",bpf_link_detach(link),0);
 check("task_rule_rollback",syscall(SYS_getpgid,0),native_group);close(link);
 check("legacy_removed",bpf_link_create(0,legacy_group,BPF_CGROUP_ENTRY,&legacy_options),-EOPNOTSUPP);
 check("legacy_removed_errno",errno,EOPNOTSUPP);
 char cgroup_log[65536]={};
 int replacement=rt_cgroup_rule_create(legacy_group,&task_version,1,cgroup_log,sizeof(cgroup_log));
 check("legacy_replacement_rule",replacement>=0,1);
 check("legacy_replacement_syscall",syscall(SYS_getpgid,0),100001);
 check("legacy_replacement_detach",bpf_link_detach(replacement),0);close(replacement);close(legacy_group);
 check("legacy_replacement_rollback",syscall(SYS_getpgid,0),native_group);
 link=rt_kernel_rule_link(cg_rule,&task_version,1, 0);check("task_after_legacy",link>=0,1);
 check("task_last_close_canary",syscall(SYS_getpgid,0),100001);close(link);
 check("task_last_close_rollback",syscall(SYS_getpgid,0),native_group);
 write_text("/sys/fs/cgroup/cgroup.procs",pid);
 close(none);close(task_object);close(task_program);
 context_checks(base,types,btf,&version,syscall_id);
 /* Exercise the component client's policy interface against real links. */
 int client_policy=constant_rule(1),client_empty=constant_rule(0);
 struct bpf_kernel_rule_version client_version={};
 int client_link=rt_kernel_rule_link(client_policy,&client_version,1, 0);
 check("client_rule_link",client_link>=0,1);
 uint64_t client_epoch;uint32_t client_versions,client_detached,client_program;
 check("client_rule_info",rt_component_rule_info(client_link,&client_epoch,&client_versions,&client_detached,&client_program),0);
 check("client_rule_versions",client_versions,1);check("client_rule_live",client_detached,0);
 check("client_rule_program",client_program>0,1);uint64_t client_before=client_epoch;
 check("client_rule_stale",rt_component_rule_update(client_link,client_empty,client_empty),-EPERM);
 check("client_rule_update",rt_component_rule_update(client_link,client_empty,client_policy),0);
 check("client_rule_updated_info",rt_component_rule_info(client_link,&client_epoch,&client_versions,&client_detached,&client_program),0);
 check("client_rule_epoch",client_epoch>client_before,1);
 check("client_rule_detach",bpf_link_detach(client_link),0);
 check("client_rule_removed_info",rt_component_rule_info(client_link,&client_epoch,&client_versions,&client_detached,&client_program),0);
 check("client_rule_removed",client_detached,1);
 close(client_link);close(client_policy);close(client_empty);
 callback_checks(types,btf,map,cg_rule,sample_rule);
 /* Select a different operations-map object containing the exact native
  * bodies. The timing comparison therefore exercises an actual selected
  * version with identical called code, rather than an empty selection. */
 const char *cost_bodies[]={"l6_step_original","l6_poll_original"};int cost_programs[2];
 for(int i=0;i<2;++i){cost_programs[i]=rt_native_program_load(btf,btf__find_by_name_kind(types,cost_bodies[i],BTF_KIND_FUNC),cost_bodies[i]);check("cost_native_version",cost_programs[i]>=0,1);value[i]=cost_programs[i];}
 int cost_map=rt_operations_map_create(btf,type,variable,16,"l6_cost");check("cost_version_table",cost_map>=0,1);
 check("populate_cost_table",bpf_map_update_elem(cost_map,&key,value,BPF_ANY),0);
 struct bpf_kernel_rule_version cost_version={.operations_count=1,.operations_fds=(uintptr_t)&cost_map};
 int cost_rule=constant_rule(1);link=rt_kernel_rule_link(cost_rule,&cost_version,1, 0);
 check("cost_rule_link",link>=0,1);check("cost_object_boundary",ioctl(plain,L6_QUIESCENT,0),0);
 struct l6_cost cost;FILE *timings=fopen("/output/cost.csv","w");
 fputs("trial,order,iterations,native_ns,cached_ns,native_cycles,cached_cycles,native_instructions,cached_instructions,native_enabled,native_running,cached_enabled,cached_running,result,bound_fields\n",timings);
 for(int i=0;i<32;++i){
  cost=(struct l6_cost){.iterations=100000,.order=i&1};
  check("cached_cost",ioctl(plain,L6_COST,&cost),0);
  check("native_counter_active",cost.native_cycles>0&&cost.native_instructions>0&&cost.native_running==cost.native_enabled,1);
  check("cached_counter_active",cost.cached_cycles>0&&cost.cached_instructions>0&&cost.cached_running==cost.cached_enabled,1);
  check("cost_result",cost.result,UINT64_C(5000950000));
  check("cost_selected_map",cost.bound_fields,2);
  fprintf(timings,"%d,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu\n",i,
   (unsigned long long)cost.order,(unsigned long long)cost.iterations,
   (unsigned long long)cost.native_ns,(unsigned long long)cost.cached_ns,
   (unsigned long long)cost.native_cycles,(unsigned long long)cost.cached_cycles,
   (unsigned long long)cost.native_instructions,(unsigned long long)cost.cached_instructions,
   (unsigned long long)cost.native_enabled,(unsigned long long)cost.native_running,
   (unsigned long long)cost.cached_enabled,(unsigned long long)cost.cached_running,
   (unsigned long long)cost.result,(unsigned long long)cost.bound_fields);
 }
 fclose(timings);
 check("cost_rule_remove",bpf_link_detach(link),0);close(link);close(cost_rule);close(cost_map);
 close(cost_programs[0]);close(cost_programs[1]);
 /* The upstream verifier must reject writes and out-of-context reads. */
 struct bpf_insn invalid[]={INS(BPF_ST|BPF_MEM|BPF_DW,1,0,0,1),INS(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0),INS(BPF_JMP|BPF_EXIT,0,0,0,0)};
 char log[65536]={};check("context_write_refused",rt_kernel_rule_load(invalid,3,log,sizeof(log),"bad_write"),-1);
 FILE *rejected=fopen("/output/rejected-write.log","w");if(rejected){fputs(log,rejected);fclose(rejected);}
 memset(log,0,sizeof(log));
 invalid[0]=INS(BPF_LDX|BPF_MEM|BPF_DW,0,1,sizeof(struct bpf_kernel_rule_ctx),0);
 check("context_overread_refused",rt_kernel_rule_load(invalid,3,log,sizeof(log),"bad_read"),-1);
 rejected=fopen("/output/rejected-read.log","w");if(rejected){fputs(log,rejected);fclose(rejected);}
 close(selected);close(plain);close(peer);close(canary);close(original);
 check("elf_rule_unpin",unlink("/sys/fs/bpf/elf_rule"),0);
 close(cg_rule);close(sample_rule);close(map);close(programs[0]);close(programs[1]);close(btf);
 btf__free(types);btf__free(base);fclose(checks);return 0;
}
