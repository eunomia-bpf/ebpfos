// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include "state.h"
struct parser_case {const char*text;unsigned flags;int result;uint64_t value;};
static const struct parser_case parsers[]={
 {"0",0,1,0},{"42",10,2,42},{"0xff",0,4,255},{"077",0,3,63},
 {"18446744073709551615",10,20,UINT64_MAX},{"18446744073709551616",10,-ERANGE,0},
 {"-1",0,-EINVAL,0},{"+7",0,-EINVAL,0},{" \t12tail",10,4,12},{"123tail",10,3,123},
 {"",0,-EINVAL,0},{"100101",2,-EINVAL,0},{"ffffffffffffffff",16,16,UINT64_MAX},
 {"000000000000000000000000000000000000000000000000000000000000000",0,63,0},{"17",64,-EINVAL,0}
};
static int exchange(int input,int output,struct request*q,struct response*r)
{
 unsigned key=0;memset(r,0,sizeof(*r));q->pid=getpid();return bpf_map_update_elem(input,&key,q,BPF_ANY)||bpf_map_update_elem(output,&key,r,BPF_ANY)||syscall(SYS_getppid)<0||bpf_map_lookup_elem(output,&key,r)||r->calls!=1;
}
int main(void)
{
 char log[65536]={0};LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=1);
 struct bpf_object*object=bpf_object__open_file("/query.o",&options);if(libbpf_get_error(object))return 1;
 if(bpf_object__load(object)){fprintf(stderr,"query load: %s\n",log);return 2;}
 struct bpf_program*program=bpf_object__find_program_by_name(object,"observe");if(!program)return 3;
 struct bpf_link*link=bpf_program__attach_raw_tracepoint(program,"sys_enter");if(libbpf_get_error(link))return 4;
 int input=bpf_object__find_map_fd_by_name(object,"requests"),output=bpf_object__find_map_fd_by_name(object,"responses");if(input<0||output<0)return 5;
 puts("kind,case,variant,create,clone,adjust,source_size,clone_size,first,source_after,parser_result,parser_value");
 unsigned starts[]={0,8,64,25,0,65,0,4},ends[]={64,24,64,24,65,65,64,12};
 for(unsigned i=0;i<80;i++){
  unsigned variant=i%8;struct request q;memset(&q,0,sizeof(q));q.variant=variant;q.start=starts[variant];q.end=ends[variant];for(unsigned j=0;j<64;j++)q.buffer[j]=(unsigned char)(i+j);
  struct response r;if(exchange(input,output,&q,&r))return 6;
  int adjust=variant==3||variant==6?-EINVAL:variant==4||variant==5?-ERANGE:0;
  uint64_t source_size=variant==6?(uint64_t)-EINVAL:variant==7?32:64,clone_size=variant==6?(uint64_t)-EINVAL:adjust?64:ends[variant]-starts[variant];
  unsigned first=variant==6||!clone_size?0:(unsigned char)(i+(adjust?0:starts[variant])),after=variant==6||!clone_size?0:0xa0+variant;
  if(r.create_result!=(variant==6?-EINVAL:0)||r.clone_result!=(variant==6?-EINVAL:0)||r.adjust_result!=adjust||r.source_size!=source_size||r.clone_size!=clone_size||r.first!=first||r.source_after!=after||r.read_result||r.write_result){fprintf(stderr,"descriptor %u create %d clone %d adjust %d source %llu copy %llu first %u after %u read %d write %d\n",i,r.create_result,r.clone_result,r.adjust_result,(unsigned long long)r.source_size,(unsigned long long)r.clone_size,r.first,r.source_after,r.read_result,r.write_result);return 7;}
  printf("descriptor,%u,%u,%d,%d,%d,%llu,%llu,%u,%u,0,0\n",i,variant,r.create_result,r.clone_result,r.adjust_result,(unsigned long long)r.source_size,(unsigned long long)r.clone_size,r.first,r.source_after);
 }
 for(unsigned i=0;i<60;i++){
  unsigned variant=i%15;const struct parser_case*c=&parsers[variant];struct request q;memset(&q,0,sizeof(q));q.mode=1;q.variant=variant;q.flags=c->flags;memcpy(q.buffer,c->text,strlen(c->text));struct response r;
  if(exchange(input,output,&q,&r))return 8;if(r.parser_result!=c->result||r.parser_value!=c->value){fprintf(stderr,"parser %u result %d value %llu expected %d %llu\n",i,r.parser_result,(unsigned long long)r.parser_value,c->result,(unsigned long long)c->value);return 9;}
  printf("parser,%u,%u,0,0,0,0,0,0,0,%d,%llu\n",i,variant,r.parser_result,(unsigned long long)r.parser_value);
 }
 if(bpf_link__destroy(link))return 10;bpf_object__close(object);return 0;
}
