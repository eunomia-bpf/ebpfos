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

int main(int argc, char **argv)
{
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
  long before = syscall(SYS_getpgid,0);
  int fd = rt_component_version_bind_process(v,getpid());
  if (fd < 0) error = fd;
  else {
   long value = syscall(SYS_getpgid,0);
   error = rt_component_link_detach(fd);
   close(fd);
   printf("published=%ld restored=%d\n",value,syscall(SYS_getpgid,0)==before);
  }
 }
 printf("result=%d\n",error);
 rt_component_version_close(v);
 return 0;
}
