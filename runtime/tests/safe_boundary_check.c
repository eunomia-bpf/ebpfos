// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include "../link/component_version.c"
#include <assert.h>

/* Exercise the relocated call walk without any host kernel operations. */
static void calls(const char *path)
{
 struct btf *types = btf__new_empty();
 int word = btf__add_int(types,"int",4,BTF_INT_SIGNED);
 int proto = btf__add_func_proto(types,word);
 int leaf = btf__add_func(types,"leaf",BTF_FUNC_STATIC,proto);
 int outside = btf__add_func(types,"outside",BTF_FUNC_EXTERN,proto);
 assert(leaf > 0 && outside > 0);
 struct member member = {.name="leaf",.kind=2};
 struct rt_component_version v = {.members=&member,.count=1};
 struct bpf_func_info info[] = {{0,0},{2,leaf}};
 struct bpf_insn code[] = {
  {.code=BPF_JMP|BPF_CALL,.src_reg=BPF_PSEUDO_CALL,.imm=1},
  {.code=BPF_JMP|BPF_EXIT},
  {.code=BPF_JMP|BPF_EXIT},
  {.code=BPF_JMP|BPF_CALL,.src_reg=BPF_PSEUDO_KFUNC_CALL,.off=BPF_BTF_SOURCE,.imm=outside},
  {.code=BPF_JMP|BPF_CALL,.src_reg=BPF_PSEUDO_KFUNC_CALL,.imm=outside},
  {.code=BPF_JMP|BPF_CALL|BPF_X},
  {.code=BPF_JMP|BPF_CALL,.imm=BPF_FUNC_ktime_get_ns},
  {.code=BPF_JMP|BPF_CALL,.imm=BPF_FUNC_tail_call},
  {.code=BPF_LD|BPF_DW|BPF_IMM,.src_reg=BPF_PSEUDO_FUNC,.imm=-7},
  {},
 };
 safe_calls(&v,stdout,"root",types,info,2,code,3);
 struct bpf_object *object = bpf_object__open_file(path,NULL);
 assert(object);
 member.program = bpf_object__next_program(object,NULL);
 assert(member.program && !bpf_program__set_flags(member.program,BPF_F_TRUSTED_KERNEL));
 safe_calls(&v,stdout,"root",types,info,2,code,3);
 bpf_object__close(object);
 v.count = 0;
 safe_calls(&v,stdout,"root",types,info,2,code,sizeof(code)/sizeof(*code));
 btf__free(types);
}

/* Exercise the native load entry directly, without publisher metadata.
 * Only the safety flag changes between the two loads. Neither fd is bound. */
static void native_policy(void)
{
 struct btf *base = btf__load_vmlinux_btf();
 assert(base && !libbpf_get_error(base));
 int target = btf__find_by_name_kind(base,"__x64_sys_getpgid",BTF_KIND_FUNC);
 assert(target > 0);
 btf__free(base);
 union bpf_attr attr = {.prog_type=BPF_PROG_TYPE_NATIVE,.expected_attach_type=BPF_TRACE_ENTRY,
                        .attach_btf_id=target};
 int fd = syscall(SYS_bpf,BPF_PROG_LOAD,&attr,sizeof(attr));
 uint32_t id, type, tier;
 assert(fd >= 0 && !rt_component_program_info_with_tier(fd,&id,&type,&tier));
 assert(type == BPF_PROG_TYPE_NATIVE && tier == BPF_PROG_TIER_NATIVE);
 close(fd);
 attr.prog_flags = BPF_F_SAFETY_POLICY;
 fd = syscall(SYS_bpf,BPF_PROG_LOAD,&attr,sizeof(attr));
 int error = fd < 0 ? -errno : 0;
 if (fd >= 0) close(fd);
 printf("livepatch=native safe=%d\n",error);
}

/* Keep the predicate and verified entries fixed. A regular array cannot
 * serve as an operations table, even for an inactive version. */
static void check_rule_scope(struct bpf_kernel_rule_function entries[2])
{
 const char *path = "/sys/fs/cgroup/entry-pair";
 assert(!mkdir(path,0755));
 int scope = open(path,O_RDONLY|O_DIRECTORY);
 int rule = rt_cgroup_rule_program(scope,0,NULL,0);
 int array = bpf_map_create(BPF_MAP_TYPE_ARRAY,"ordinary",4,8,1,NULL);
 assert(scope >= 0 && rule >= 0 && array >= 0);
 struct bpf_kernel_rule_version version = {
  .function_count=2, .function_btf_ids=(uintptr_t)entries,
  .operations_count=1, .operations_fds=(uintptr_t)&array,
 };
 errno = 0;
 assert(rt_kernel_rule_link(rule,&version,1,scope) < 0 && errno == EINVAL);
 close(array);
 version.operations_count = 0;
 version.operations_fds = 0;
 int link = rt_kernel_rule_link(rule,&version,1,scope);
 uint64_t epoch;
 uint32_t count, detached, program;
 assert(link >= 0);
 assert(!rt_component_rule_info(link,&epoch,&count,&detached,&program));
 assert(count == 1 && program && !detached);
 assert(!rmdir(path));
 assert(!rt_component_rule_info(link,&epoch,&count,&detached,&program));
 assert(detached);
 close(link);
 close(rule);
 close(scope);
 puts("array refused, scoped pair attached then detached on removal");
}

static uint32_t check_program(int fd, uint32_t target, enum bpf_safety_policy policy,
                              struct btf *base)
{
 struct bpf_prog_info info = {};
 struct btf *provider = NULL;
 uint32_t size = sizeof(info);

 assert(!bpf_prog_get_info_by_fd(fd,&info,&size));
 assert(size >= offsetof(struct bpf_prog_info,safety_policy) + sizeof(info.safety_policy));
 assert(info.type == BPF_PROG_TYPE_TRACING && info.tier == BPF_PROG_TIER_VERIFIED);
 assert(info.safety_policy == policy);
 assert(!rt_btf_source_load(info.attach_btf_obj_id,base,&provider) && !provider);
 assert(info.attach_btf_id == target && info.id);
 return info.id;
}

/* Selection zero keeps the prepared entry inactive. Only the destination
 * changes between the two binding attempts on this verified program.
 */
static void check_binding(const char *path, const char *name, const char *other_name)
{
 struct rt_component_version *v = NULL;
 struct btf *base = btf__load_vmlinux_btf();
 assert(base && !libbpf_get_error(base));
 int target = btf__find_by_name_kind(base,name,BTF_KIND_FUNC);
 int other = btf__find_by_name_kind(base,other_name,BTF_KIND_FUNC);
 assert(target > 0 && other > 0 && target != other);
 assert(!rt_component_version_open(path,&name,1,&name,1,&v));
 assert(!rt_component_version_set_policy(v,BPF_POLICY_SAFE));
 assert(!rt_component_version_load(v,NULL,NULL));
 int fd = find_member(v,name)->fd;
 check_program(fd,target,BPF_POLICY_SAFE,base);
 struct bpf_kernel_rule_function entry = {.btf_id=target,.prog_fd=fd};
 struct bpf_kernel_rule_version version = {
  .function_count=1, .function_btf_ids=(uintptr_t)&entry,
 };
 int rule = rt_kernel_rule_query_program(NULL,0,0,NULL,0);
 assert(rule >= 0);
 int link = rt_kernel_rule_link(rule,&version,1,0);
 assert(link >= 0);
 close(link);
 entry.btf_id = other;
 errno = 0;
 assert(rt_kernel_rule_link(rule,&version,1,0) < 0 && errno == EACCES);
 close(rule);
 rt_component_version_close(v);
 btf__free(base);
 printf("inactive %s matched, %s refused\n",name,other_name);
}

/* After the publisher exits, resolve the programs from the live link alone. */
static void check_publication(const char *pin, enum bpf_safety_policy policy)
{
 struct btf *base = btf__load_vmlinux_btf();
 uint32_t targets[2] = {}, programs[2] = {};
 struct bpf_link_info info = {};
 uint32_t size = sizeof(info);
 int link = bpf_obj_get(pin);

 assert(link >= 0 && base && !libbpf_get_error(base));
 info.entry.count = 2;
 info.entry.target_btf_ids = (uintptr_t)targets;
 info.entry.prog_ids = (uintptr_t)programs;
 assert(!bpf_link_get_info_by_fd(link,&info,&size));
 assert(info.type == BPF_LINK_TYPE_ENTRY && !info.entry.detached && info.entry.count == 2);
 assert(programs[0] != programs[1]);
 for (int i = 0; i < 2; ++i) {
  const struct btf_type *type = btf__type_by_id(base,targets[i]);
  int fd = bpf_prog_get_fd_by_id(programs[i]);

  assert(type && btf_is_func(type) && fd >= 0);
  assert(check_program(fd,targets[i],policy,base) == programs[i]);
  printf("%s %u %u\n",btf__name_by_offset(base,type->name_off),targets[i],programs[i]);
  close(fd);
 }
 close(link);
 btf__free(base);
}

/* These entries have the same prototype. Check the kernel's actual target
 * and policy, including after closing the original object and reopening pins.
 */
static void check_entries(struct rt_component_version *v, const char **names,
                          enum bpf_safety_policy policy, struct btf *base,
                          uint32_t ids[2], int reopened)
{
 struct bpf_kernel_rule_function entries[2] = {};
 for (int i = 0; i < 2; ++i) {
  struct member *member = find_member(v,names[i]);
  int target = btf__find_by_name_kind(base,names[i],BTF_KIND_FUNC);

  assert(member && member->entry && target > 0);
  uint32_t id = check_program(member->fd,target,policy,base);
  assert(!reopened || id == ids[i]);
  ids[i] = id;
  entries[i].btf_id = target;
  entries[i].prog_fd = member->fd;
 }
 assert(ids[0] != ids[1]);
 if (!reopened) check_rule_scope(entries);
}

static int publish_pair(struct rt_component_version *v, const char *stage)
{
 long pgid = syscall(SYS_getpgid,0), sid = syscall(SYS_getsid,0);
 int fd = rt_component_version_bind_process(v,getpid());
 if (fd < 0) return fd;
 long first = syscall(SYS_getpgid,0), second = syscall(SYS_getsid,0);
 int error = rt_component_link_detach(fd);
 close(fd);
 printf("%s published=%ld,%ld restored=%d,%d\n",stage,first,second,
        syscall(SYS_getpgid,0)==pgid,syscall(SYS_getsid,0)==sid);
 return error;
}

int main(int argc, char **argv)
{
 if (argc == 5 && !strcmp(argv[1],"--binding")) {
  check_binding(argv[2],argv[3],argv[4]);return 0;
 }
 if (argc == 4 && !strcmp(argv[1],"--published")) {
  assert(!strcmp(argv[2],"safe") || !strcmp(argv[2],"livepatch"));
  check_publication(argv[3],!strcmp(argv[2],"safe") ? BPF_POLICY_SAFE : BPF_POLICY_LIVEPATCH);
  return 0;
 }
 if (argc == 2 && !strcmp(argv[1],"--native")) { native_policy();return 0; }
 if (argc == 2) { calls(argv[1]);return 0; }
 assert(argc == 5 || argc == 6);
 const char *names[] = {"__x64_sys_getpgid","__x64_sys_getsid","nested","check_sid"};
 struct rt_component_version *v = NULL;
 int safe = !strcmp(argv[1],"safe");
 int error = rt_component_version_open(argv[4],names,atoi(argv[2]),names,2,&v);
 if (!error && argc == 6) {
  struct member *target = find_member(v,argv[5]);
  assert(target && target->program);
  error = bpf_program__set_flags(target->program,
                                 bpf_program__flags(target->program) | BPF_F_TRUSTED_KERNEL);
 }
 if (!error && safe) error = rt_component_version_set_policy(v,BPF_POLICY_SAFE);
 if (!error) error = rt_component_version_load(v,argv[3],NULL);
 const char *report = v ? rt_component_version_boundary_report(v) : NULL;
 printf("load=%d\n%s",error,report ?: "");
 if (!error) {
  const char *pin = "/sys/fs/bpf/entry-pair";
  enum bpf_safety_policy policy = safe ? BPF_POLICY_SAFE : BPF_POLICY_LIVEPATCH;
  struct btf *base = btf__load_vmlinux_btf();
  uint32_t ids[2] = {};
  assert(base && !libbpf_get_error(base));
  check_entries(v,names,policy,base,ids,0);
  error = publish_pair(v,"loaded");
  if (!error) error = rt_component_version_pin(v,pin);
  if (!error) {
   rt_component_version_close(v);
   error = rt_component_version_reopen(pin,names,atoi(argv[2]),names,2,&v);
   if (!error) {
    check_entries(v,names,policy,base,ids,1);
    error = rt_component_version_unpin(v,pin);
    if (!error) error = publish_pair(v,"reopened");
   }
  }
  btf__free(base);
 }
 printf("result=%d\n",error);
 rt_component_version_close(v);
 return 0;
}
