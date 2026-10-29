// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define I(C,D,S,O,V) { .code=(C),.dst_reg=(D),.src_reg=(S),.off=(O),.imm=(V) }
#define COMPONENT (BPF_F_SLEEPABLE | BPF_F_EBPFOS_COMPONENT)
static FILE *records;
static void check(const char *name, int yes) {
 fprintf(records,"%s,%d\n",name,!!yes);fflush(records);
 if(!yes)exit(1);
}
static int module_fd(void) {
 uint32_t id=0;
 while(!bpf_btf_get_next_id(id,&id)) {
  int fd=bpf_btf_get_fd_by_id(id);char name[128]={};
  struct bpf_btf_info info={.name=(uintptr_t)name,.name_len=sizeof(name)};
  uint32_t size=sizeof(info);
  if(fd<0)continue;
  if(!bpf_btf_get_info_by_fd(fd,&info,&size)&&!strcmp(name,"aot_varargs"))return fd;
  close(fd);
 }
 return -1;
}
static int load(struct bpf_insn *body, size_t count, int btf_fd, int trusted, const char *label) {
 char log[65536]={};uint32_t frame=0;int fds[]={btf_fd,btf_fd};
 struct bpf_prog_load_opts options={.sz=sizeof(options),.prog_flags=COMPONENT,
  .log_level=2,.log_buf=log,.log_size=sizeof(log),.fd_array=fds,.fd_array_cnt=2};
 if(trusted){options.prog_flags|=BPF_F_TRUSTED_KERNEL;options.trusted_stack_sizes=&frame;options.trusted_stack_size_cnt=1;}
 int fd=bpf_prog_load(BPF_PROG_TYPE_SYSCALL,"aot_varargs","GPL",body,count,&options);
 char path[128];snprintf(path,sizeof(path),"/output/%s.log",label);
 FILE *out=fopen(path,"w");
 if(out){fputs(log,out);fclose(out);}
 if(!trusted)check("ordinary_variadic_refusal",fd<0&&strstr(log,"variable args is unsupported"));
 return fd;
}
static unsigned run(int fd,uint64_t input[4]) {
 struct bpf_test_run_opts options={.sz=sizeof(options),.ctx_in=input,.ctx_size_in=32};
 check("run",!bpf_prog_test_run_opts(fd,&options));return options.retval;
}
int main(void) {
 records=fopen("/output/varargs.csv","w");if(!records)return 1;
 fputs("check,passed\n",records);
 struct btf *base=btf__load_vmlinux_btf();check("base",base&&!libbpf_get_error(base));
 struct btf *types=btf__parse_split("/sys/kernel/btf/aot_varargs",base);
 check("module_types",types&&!libbpf_get_error(types));
 int variadic=btf__find_by_name_kind(types,"aot_variadic_sum",BTF_KIND_FUNC);
 int oracle=btf__find_by_name_kind(types,"aot_variadic_oracle",BTF_KIND_FUNC);
 int btf_fd=module_fd();check("native_targets",variadic>0&&oracle>0&&btf_fd>=0);
 struct bpf_insn body[]={
  I(BPF_LDX|BPF_DW|BPF_MEM,2,1,0,0),I(BPF_LDX|BPF_DW|BPF_MEM,3,1,8,0),
  I(BPF_LDX|BPF_DW|BPF_MEM,4,1,16,0),I(BPF_LDX|BPF_DW|BPF_MEM,5,1,24,0),
  I(BPF_ALU64|BPF_MOV|BPF_K,1,0,0,4),I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,1,0),
  I(BPF_ALU64|BPF_MOV|BPF_X,2,0,0,0),I(BPF_ALU64|BPF_RSH|BPF_K,2,0,0,32),
  I(BPF_ALU64|BPF_XOR|BPF_X,0,2,0,0),I(BPF_JMP|BPF_EXIT,0,0,0,0)};
 body[5].imm=variadic;
 check("normal_load",load(body,10,btf_fd,0,"verified")<0);
 int tested=load(body,10,btf_fd,1,"trusted");check("trusted_variadic_load",tested>=0);
 struct bpf_prog_info info={};uint32_t size=sizeof(info);
 check("trusted_tier",!bpf_prog_get_info_by_fd(tested,&info,&size)&&info.tier==BPF_PROG_TIER_TRUSTED&&!info.verified_insns);
 struct bpf_insn native[]={
  I(BPF_ALU64|BPF_MOV|BPF_X,6,1,0,0),I(BPF_LDX|BPF_DW|BPF_MEM,1,6,0,0),
  I(BPF_LDX|BPF_DW|BPF_MEM,2,6,8,0),I(BPF_LDX|BPF_DW|BPF_MEM,3,6,16,0),
  I(BPF_LDX|BPF_DW|BPF_MEM,4,6,24,0),I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,1,0),
  I(BPF_ALU64|BPF_MOV|BPF_X,2,0,0,0),I(BPF_ALU64|BPF_RSH|BPF_K,2,0,0,32),
  I(BPF_ALU64|BPF_XOR|BPF_X,0,2,0,0),I(BPF_JMP|BPF_EXIT,0,0,0,0)};
 native[5].imm=oracle;int reference=load(native,10,btf_fd,1,"oracle");check("native_oracle_load",reference>=0);
 uint64_t state=0x123456789abcdef0;
 for(unsigned i=0;i<256;i++) {
  uint64_t input[4],sum=0;
  for(unsigned j=0;j<4;j++){state^=state<<13;state^=state>>7;state^=state<<17;input[j]=state;sum+=state;}
  unsigned expected=(unsigned)(sum^(sum>>32));
  check("source_values_match",run(tested,input)==expected&&run(reference,input)==expected);
 }
 close(tested);close(reference);close(btf_fd);btf__free(types);btf__free(base);fclose(records);return 0;
}
