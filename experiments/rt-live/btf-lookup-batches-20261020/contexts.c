// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/btf.h>
struct bpf_ebpfos_field_access;
#include <bpf/libbpf.h>
#include <errno.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>
int main(void)
{
 struct btf*btf=btf__load_vmlinux_btf();if(libbpf_get_error(btf))return 1;
 unsigned target=0;
 /* Walk by ID: appended image types need not keep the names sorted. */
 for(unsigned id=1;id<btf__type_cnt(btf);id++){
  const struct btf_type*t=btf__type_by_id(btf,id);
  if(BTF_INFO_KIND(t->info)==BTF_KIND_FUNC&&!strcmp(btf__name_by_offset(btf,t->name_off),"__x64_sys_getuid")){target=id;break;}
 }
 btf__free(btf);if(!target)return 2;
 puts("case,offset,accepted,errno");
 for(unsigned i=0;i<128;i++){
  int offsets[]={0,8,4,-8},offset=offsets[i%4];
  struct bpf_insn insns[]={
   {.code=BPF_LDX|BPF_MEM|BPF_DW,.dst_reg=BPF_REG_2,.src_reg=BPF_REG_1,.off=offset},
   {.code=BPF_ALU64|BPF_MOV|BPF_K,.dst_reg=BPF_REG_0,.imm=0},
   {.code=BPF_JMP|BPF_EXIT}
  };
  char log[16384]={0};static const char license[]="GPL";
  union bpf_attr attr={.prog_type=BPF_PROG_TYPE_TRACING,.expected_attach_type=BPF_TRACE_FENTRY,
   .attach_btf_id=target,.insn_cnt=sizeof(insns)/sizeof(insns[0]),.insns=(uintptr_t)insns,
   .license=(uintptr_t)license,.log_buf=(uintptr_t)log,.log_size=sizeof(log),.log_level=1};
  errno=0;int fd=syscall(SYS_bpf,BPF_PROG_LOAD,&attr,sizeof(attr)),error=errno;
  if((offset==0&&fd<0)||(offset!=0&&(fd>=0||(error!=EACCES&&error!=EINVAL)))){
   fprintf(stderr,"case %u offset %d fd %d errno %d\n%s\n",i,offset,fd,error,log);return 3;
  }
  printf("%u,%d,%d,%d\n",i,offset,fd>=0,fd<0?error:0);if(fd>=0&&close(fd))return 4;
 }
 return 0;
}
