// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
static int call(enum bpf_cmd op,union bpf_attr*a){return syscall(SYS_bpf,op,a,sizeof(*a));}
static int memory(int fd,unsigned type,unsigned entries,unsigned long long*out)
{
 char path[64],line[256];snprintf(path,sizeof(path),"/proc/self/fdinfo/%d",fd);FILE*f=fopen(path,"r");if(!f)return 1;
 unsigned seen=0,x;while(fgets(line,sizeof(line),f)){
  if(sscanf(line,"map_type: %u",&x)==1&&x==type)seen|=1;
  if(sscanf(line,"max_entries: %u",&x)==1&&x==entries)seen|=2;
  if(sscanf(line,"memlock: %llu",out)==1)seen|=4;
 }
 int failed=ferror(f);return fclose(f)||failed||seen!=7;
}
static int exchange(unsigned index)
{
 int data[2],ack[2];if(pipe2(data,O_CLOEXEC)||pipe2(ack,O_CLOEXEC))return 1;
 int duplicate=dup(data[1]);if(duplicate<0||close(data[1]))return 2;
 pid_t child=fork();if(child<0)return 3;
 if(!child){
  if(close(duplicate)||close(ack[0]))_exit(4);
  struct pollfd p={.fd=data[0],.events=POLLIN};if(poll(&p,1,0)!=0)_exit(5);
  uint64_t ready=1;if(write(ack[1],&ready,sizeof(ready))!=sizeof(ready))_exit(6);
  if(poll(&p,1,2000)!=1||!(p.revents&POLLIN))_exit(7);
  uint64_t words[32],sum=0;if(read(data[0],words,sizeof(words))!=sizeof(words))_exit(8);
  for(unsigned j=0;j<32;j++){if(words[j]!=1000ULL*index+j)_exit(9);sum+=words[j];}
  if(write(ack[1],&sum,sizeof(sum))!=sizeof(sum))_exit(10);
  if(close(data[0])||close(ack[1]))_exit(11);_exit(0);
 }
 if(close(data[0])||close(ack[1]))return 12;
 uint64_t ready=0,words[32],sum=0,received=0;
 if(read(ack[0],&ready,sizeof(ready))!=sizeof(ready)||ready!=1)return 13;
 for(unsigned j=0;j<32;j++){words[j]=1000ULL*index+j;sum+=words[j];}
 if(write(duplicate,words,sizeof(words))!=sizeof(words)||read(ack[0],&received,sizeof(received))!=sizeof(received)||received!=sum)return 14;
 if(close(duplicate)||close(ack[0]))return 15;int status=-1;
 if(waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status))return 16;
 printf("pipe,%u,0,32,%llu,%llu,0\n",index,(unsigned long long)sum,(unsigned long long)received);return 0;
}
int main(void)
{
 puts("kind,case,type,entries,bytes,duplicate_bytes,errno");
 unsigned types[]={BPF_MAP_TYPE_HASH,BPF_MAP_TYPE_QUEUE,BPF_MAP_TYPE_STACK,BPF_MAP_TYPE_RINGBUF};
 for(unsigned i=0;i<64;i++){
  unsigned type=types[i%4],entries=type==BPF_MAP_TYPE_RINGBUF?4096U<<(i%3):1+i%16;
  union bpf_attr a;memset(&a,0,sizeof(a));a.map_type=type;a.max_entries=entries;a.key_size=type==BPF_MAP_TYPE_HASH?4:0;a.value_size=type==BPF_MAP_TYPE_RINGBUF?0:8;
  int fd=call(BPF_MAP_CREATE,&a);if(fd<0){perror("accounting map create");return 20;}
  unsigned long long first=0,second=0;if(memory(fd,type,entries,&first)||!first)return 21;
  int duplicate=dup(fd);if(duplicate<0||close(fd)||memory(duplicate,type,entries,&second)||first!=second||close(duplicate))return 22;
  printf("map,%u,%u,%u,%llu,%llu,0\n",i,type,entries,first,second);
 }
 for(unsigned i=0;i<64;i++){int error=exchange(i);if(error){fprintf(stderr,"pipe %u error %d errno %d\n",i,error,errno);return 30;}}
 return 0;
}
