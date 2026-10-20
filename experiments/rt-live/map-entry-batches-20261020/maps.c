// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>
static int call(enum bpf_cmd op,union bpf_attr*a){return syscall(SYS_bpf,op,a,sizeof(*a));}
static int permitted(unsigned c){return(c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='_'||c=='.'||(c>=0xc0&&c!=0xd7&&c!=0xf7);}
static int one(unsigned sequence,unsigned kind,unsigned form,unsigned byte,unsigned length)
{
 char name[16]={0},expected[16]={0};int valid;
 if(!form){name[0]='R';name[1]=byte;name[2]='x';valid=!byte||permitted(byte);}
 else{memset(name,'A',length);valid=length<16;}
 if(valid)memcpy(expected,name,strnlen(name,16));
 struct bpf_insn instructions[]={
  {.code=BPF_ALU64|BPF_MOV|BPF_K,.dst_reg=BPF_REG_0,.imm=0},
  {.code=BPF_JMP|BPF_EXIT}};
 union bpf_attr a={0};enum bpf_cmd op;
 if(!kind){a.map_type=BPF_MAP_TYPE_ARRAY;a.key_size=4;a.value_size=8;a.max_entries=4;memcpy(a.map_name,name,16);op=BPF_MAP_CREATE;}
 else{a.prog_type=BPF_PROG_TYPE_TRACEPOINT;a.insn_cnt=2;a.insns=(uintptr_t)instructions;a.license=(uintptr_t)"GPL";memcpy(a.prog_name,name,16);op=BPF_PROG_LOAD;}
 errno=0;int fd=call(op,&a),error=fd<0?errno:0,roundtrip=0;
 if((valid&&fd<0)||(!valid&&(fd!=-1||error!=EINVAL))){fprintf(stderr,"name case %u kind %u form %u byte %u len %u errno %d valid %d\n",sequence,kind,form,byte,length,error,valid);return 1;}
 if(fd>=0){
  struct bpf_map_info map={0};struct bpf_prog_info program={0};
  a=(union bpf_attr){0};a.info.bpf_fd=fd;a.info.info_len=kind?sizeof(program):sizeof(map);a.info.info=(uintptr_t)(kind?(void*)&program:(void*)&map);
  if(call(BPF_OBJ_GET_INFO_BY_FD,&a)||memcmp(kind?program.name:map.name,expected,16)||close(fd))return 2;
  roundtrip=1;
 }
 printf("%u,%u,%u,%u,%u,%d,%d\n",sequence,kind,form,byte,length,error,roundtrip);return 0;
}
int main(void)
{
 unsigned sequence=0;puts("case,kind,form,byte,length,errno,roundtrip");
 for(unsigned kind=0;kind<2;kind++){
  for(unsigned byte=0;byte<256;byte++)if(one(sequence++,kind,0,byte,0))return 3;
  for(unsigned length=0;length<=16;length++)if(one(sequence++,kind,1,0,length))return 4;
 }
 return 0;
}
