// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <errno.h>
#include <err.h>
int main(int argc, char **argv){
 unsigned id=0, found=0;
 for(;;){
  union bpf_attr a={.start_id=id};
  if(syscall(SYS_bpf,BPF_PROG_GET_NEXT_ID,&a,sizeof a)){
   if(errno==ENOENT)break;
   err(1,"next");
  }
  id=a.next_id;
  a=(union bpf_attr){.prog_id=id};
  int fd=syscall(SYS_bpf,BPF_PROG_GET_FD_BY_ID,&a,sizeof a);
  if(fd<0)err(1,"fd");
  unsigned char code[8192]={};
  unsigned long long addr[2]={};
  unsigned lengths[2]={};
  struct bpf_prog_info info={.jited_prog_insns=(uintptr_t)code,.jited_prog_len=sizeof code,
    .nr_jited_ksyms=2,.jited_ksyms=(uintptr_t)addr,
    .nr_jited_func_lens=2,.jited_func_lens=(uintptr_t)lengths};
  a=(union bpf_attr){.info={.bpf_fd=fd,.info_len=sizeof info,.info=(uintptr_t)&info}};
  if(syscall(SYS_bpf,BPF_OBJ_GET_INFO_BY_FD,&a,sizeof a))err(1,"info");
  close(fd);
  fprintf(stderr,"%u %s %llx %u %u ",id,info.name,addr[0],info.jited_prog_len,info.verified_insns);
  for(int i=0;i<8;i++)fprintf(stderr,"%02x",info.tag[i]);
  fprintf(stderr," %u %llx %u\n",lengths[0],addr[1],lengths[1]);
  if(argc==1 ? !strcmp(info.name,"cubictcp_state") : !strcmp(info.name,argv[1])){
   if(!info.jited_prog_len||info.jited_prog_len>sizeof code||!info.verified_insns||found++)return 2;
   if(!addr[0] || lengths[0]+lengths[1]!=info.jited_prog_len)return 4;
   if(!strcmp(info.name,"retransmits_tim")){
    int32_t delta;
    /* Match the sole local call to its separate runtime address. */
    if(info.nr_jited_ksyms!=2 || info.nr_jited_func_lens!=2 || !addr[1] ||
       lengths[0]!=336 || lengths[1]!=187 || code[146]!=0xe8 ||
       memcmp(code+151,"\xbf\xff\xff\xff\xff",5) ||
       memcmp(code+lengths[0]+29,"\x81\xff\x00\x00\x01\x00",6))return 5;
    memcpy(&delta,code+147,sizeof(delta));
    if(addr[0]+151+delta!=addr[1])return 6;
   }
   if(fwrite(code,1,info.jited_prog_len,stdout)!=info.jited_prog_len)return 3;
  }
 }
 return found!=1;
}
