/* SPDX-License-Identifier: GPL-2.0-only */
#define _GNU_SOURCE
#include <linux/bpf.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#include <stdlib.h>
#include <sched.h>
#ifndef AT_HANDLE_FID
#define AT_HANDLE_FID 0x200
#endif
#define I(c,d,s,o,v) ((struct bpf_insn){.code=c,.dst_reg=d,.src_reg=s,.off=o,.imm=v})
static int bpf(enum bpf_cmd command,union bpf_attr *a){return syscall(SYS_bpf,command,a,sizeof(*a));}
static int maps(void){
 int fds[2];unsigned loaded=0;
 for(unsigned kind=0;kind<2;kind++){
  union bpf_attr a={0};a.map_type=kind?BPF_MAP_TYPE_ARRAY_OF_MAPS:BPF_MAP_TYPE_ARRAY;
  a.key_size=4;a.value_size=kind?4:8;a.max_entries=4;if(kind)a.inner_map_fd=fds[0];
  fds[kind]=bpf(BPF_MAP_CREATE,&a);if(fds[kind]<0){perror("map create");return 1;}
 }
 for(unsigned repeat=0;repeat<64;repeat++)for(unsigned kind=0;kind<2;kind++){
  struct bpf_insn program[]={I(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_MAP_FD,0,fds[kind]),I(0,0,0,0,0),
   I(BPF_ST|BPF_W|BPF_MEM,10,0,-4,0),I(BPF_ALU64|BPF_MOV|BPF_X,2,10,0,0),I(BPF_ALU64|BPF_ADD|BPF_K,2,0,0,-4),
   I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_map_lookup_elem),I(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0),I(BPF_JMP|BPF_EXIT,0,0,0,0)};
  char log[16384]={0};union bpf_attr a={0};a.prog_type=BPF_PROG_TYPE_SYSCALL;a.prog_flags=BPF_F_SLEEPABLE;
  a.insn_cnt=sizeof(program)/sizeof(program[0]);a.insns=(uintptr_t)program;a.license=(uintptr_t)"GPL";
  a.log_buf=(uintptr_t)log;a.log_size=sizeof(log);a.log_level=1;
  int fd=bpf(BPF_PROG_LOAD,&a);if(fd<0){fprintf(stderr,"program load: %s %s\n",strerror(errno),log);return 2;}
  close(fd);loaded++;
 }
 close(fds[1]);close(fds[0]);printf("map programs=%u\n",loaded);return 0;
}
struct handle_buffer {unsigned bytes;int type;unsigned char value[64];uint64_t guard;};
static int handles(void){
 int fds[]={open("/sys/devices/system/cpu/online",O_RDONLY|O_CLOEXEC),open("/proc/self/ns/mnt",O_RDONLY|O_CLOEXEC),syscall(SYS_pidfd_open,getpid(),0)};
 unsigned calls=0,success=0,overflow=0,other=0;const unsigned sizes[]={0,4,8,16,32,64};
 for(unsigned file=0;file<3;file++){
  if(fds[file]<0){perror("handle descriptor");return 3;}
  for(unsigned repeat=0;repeat<32;repeat++)for(unsigned mode=0;mode<2;mode++)for(unsigned n=0;n<6;n++){
   struct handle_buffer h[2];int results[2],errors[2],mounts[2];
   for(unsigned pair=0;pair<2;pair++){
    memset(&h[pair],0xa5,sizeof(h[pair]));h[pair].bytes=sizes[n];h[pair].guard=UINT64_C(0x123456789abcdef0);
    errno=0;results[pair]=name_to_handle_at(fds[file],"",(struct file_handle*)&h[pair],&mounts[pair],AT_EMPTY_PATH|(mode?AT_HANDLE_FID:0));errors[pair]=errno;calls++;
    if(h[pair].guard!=UINT64_C(0x123456789abcdef0))return 4;
    if(!results[pair]){if(h[pair].bytes>sizes[n])return 5;success++;}
    else if(errors[pair]==EOVERFLOW)overflow++;else other++;
   }
   if(results[0]!=results[1]||errors[0]!=errors[1]||h[0].bytes!=h[1].bytes)return 6;
   if(!results[0]&&(mounts[0]!=mounts[1]||h[0].type!=h[1].type||memcmp(h[0].value,h[1].value,h[0].bytes)))return 7;
  }
  close(fds[file]);
 }
 printf("handle calls=%u success=%u overflow=%u other=%u\n",calls,success,overflow,other);return 0;
}
int main(void){
 unsigned sum=0;const int policies[]={SCHED_OTHER,SCHED_FIFO,SCHED_RR};
 for(unsigned i=0;i<512;i++){int priority=sched_get_priority_max(policies[i%3]);if(priority<0)return 8;sum+=priority;}
 printf("priority control calls=512 sum=%u\n",sum);
 int rc=maps();return rc?rc:handles();
}
