// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include "../link/component_version.c"
#include <assert.h>

/* Exercise the relocated call walk without any host kernel operations. */
static void calls(void)
{
 struct btf *types = btf__new_empty(), *base = NULL;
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
  {.code=BPF_JMP|BPF_CALL|BPF_X},
  {.code=BPF_JMP|BPF_CALL,.imm=BPF_FUNC_tail_call},
 };
 safe_calls(&v,stdout,"root",types,info,2,code,3,&base);
 v.count = 0;
 safe_calls(&v,stdout,"root",types,info,2,code,6,&base);
 btf__free(types);
}

int main(int argc, char **argv)
{
 if (argc == 1) { calls();return 0; }
 const char *names[] = {"__x64_sys_getpgid","__x64_sys_getsid","nested"};
 struct rt_component_version *v = NULL;
 int safe = !strcmp(argv[1],"safe");
 int error = rt_component_version_open("/version.o",names,atoi(argv[2]),names,2,&v);
 if (!error && safe) error = rt_component_version_set_policy(v,BPF_POLICY_SAFE);
 if (!error) error = rt_component_version_load(v,argv[3],NULL);
 const char *report = v ? rt_component_version_boundary_report(v) : NULL;
 printf("load=%d\n%s",error,report ?: "");
 if (!error) {
  long before = syscall(SYS_getpgid,0);
  int fd = rt_component_version_link(v,NULL);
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
