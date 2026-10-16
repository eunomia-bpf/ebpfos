/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
#include <sys/wait.h>
#include <string.h>
/* Userspace inheritance callers. Linux's VMA open/close protocol owns the
 * inherited code lease; each mm publishes its replacement under mmap_lock.
 * The tests add no instruction to the kernel's ordinary callback path. */
static int fork_token(int descriptor,char value,int send)
{
 char actual=value;
 return (send?write(descriptor,&actual,1):read(descriptor,&actual,1))!=1||actual!=value;
}
static int fork_observe(int device,unsigned char *p,unsigned group,unsigned test,
                        const char *role,const char *stage,unsigned version,int shared,int kind)
{
 /* Restoring protection need not merge VMAs carrying close callbacks. Use
  * disjoint, previously unsplit boundaries so each request calls may_split. */
 unsigned step=!strcmp(stage,"inherited")?1:!strcmp(stage,"selected")?2:
               !strcmp(stage,"rebound")?3:!strcmp(stage,"isolated")?4:0;
 unsigned long address=(unsigned long)p+4096+step*131072UL;
 int expected=field_result(version,shared,address);
 struct pp_file_measure sample={.address=(unsigned long)p};
 if(ioctl(device,PP_FILE_MEASURE,&sample)||sample.result.calls!=1024||sample.result.sum!=1024*expected)return 1;
 errno=0;int actual=mprotect((void*)address,65536,PROT_READ),error=errno;
 int result=actual==-1&&error==EINVAL?-22:actual==0?0:1;
 if(result!=expected||(!result&&mprotect((void*)address,65536,PROT_READ|PROT_WRITE)))return 2;
 printf("fork-check,%u,%u,%s,%s,%u,%u,%u,%lu,%d,1,%lu\n",group,test,role,stage,version,shared,kind,address,result,(unsigned long)p);
 return 0;
}
static int fork_cost(int device,unsigned char *p,unsigned group,unsigned test,
                     const char *role,unsigned version,int shared,int kind)
{
 int expected=field_result(version,shared,(unsigned long)p+4096);
 for(unsigned window=0;window<32;window++){
  struct pp_file_measure sample={.address=(unsigned long)p};
  if(ioctl(device,PP_FILE_MEASURE,&sample)||sample.result.calls!=1024||sample.result.sum!=1024*expected)return 1;
  printf("fork-cost,%u,%u,%s,%u,%u,%u,%u,%lu,%llu,%llu,%lld,%llu\n",group,test,role,version,shared,kind,window,
         (unsigned long)p+4096,(unsigned long long)sample.result.calls,(unsigned long long)sample.result.cycles,
         (long long)sample.result.sum,(unsigned long long)sample.result.tsc_khz);
 }
 return 0;
}
static int fork_data(unsigned char *p,unsigned char *alias,unsigned group,unsigned test,
                     const char *role,int shared,unsigned char expected,unsigned char expected_alias)
{
 unsigned long byte=1048576+8*group;
 unsigned char actual=p[byte],file=alias[byte];
 if(actual!=expected||file!=expected_alias)return 1;
 printf("fork-data,%u,%u,%s,%u,%lu,%u,%u,%u,%u,1\n",group,test,role,shared,byte,actual,expected,file,expected_alias);
 return 0;
}
static int fork_child(int device,int *views,unsigned char *p,unsigned char *alias,
                      unsigned group,unsigned test,unsigned version,int shared,int kind,int input,int output)
{
 unsigned next=(version+1)%3;unsigned long byte=1048576+8*group;
 cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(2*group+1,&mask);
 if(sched_setaffinity(0,sizeof(mask),&mask))return 1;
 printf("fork-identity,%u,%u,child,%d,%d,%d,%u,%u\n",group,test,getpid(),getppid(),getpgrp(),getuid(),geteuid());
 if(fork_observe(device,p,group,test,"child","inherited",version,shared,kind))return 2;
 if(dup2(views[next],PP_PROCESS_VIEW_FD)<0)return 3;
 /* Descriptor selection changes future attachments, not an existing VMA. */
 if(fork_observe(device,p,group,test,"child","selected",version,shared,kind))return 4;
 int changed=ioctl(device,PP_FILE_REBIND,0);if(changed<1)return 5;
 printf("fork-update,%u,%u,child,%u,%u,%d\n",group,test,version,next,changed);
 if(fork_observe(device,p,group,test,"child","rebound",next,shared,kind))return 6;
 p[byte]=0x60+group;
 if(fork_token(output,'c',1)||fork_token(input,'p',0))return 7;
 if(fork_data(p,alias,group,test,"child",shared,shared?0x80+group:0x60+group,shared?0x80+group:0))return 8;
 if(fork_observe(device,p,group,test,"child","isolated",next,shared,kind)||
    fork_cost(device,p,group,test,"child",next,shared,kind))return 9;
 unsigned char *fresh=mapping_mode(device,kind,shared);if(fresh==MAP_FAILED)return 10;
 if(fork_observe(device,fresh,group,test,"child","fresh",next,shared,kind)||munmap(fresh,PP_ALIGNED_LENGTH))return 11;
 if(munmap(p,PP_ALIGNED_LENGTH)||munmap(alias,PP_ALIGNED_LENGTH)||fork_token(output,'d',1))return 12;
 return 0;
}
static int fork_cases(int device,int *views,unsigned group,unsigned original)
{
 cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(2*group,&mask);
 if(sched_setaffinity(0,sizeof(mask),&mask))return 1;
 for(unsigned step=0;step<3;step++)for(int shared=0;shared<2;shared++)for(int kind=0;kind<2;kind++){
  unsigned test=4*step+2*shared+kind,version=(group+step)%3,final=(version+2)%3;
  if(dup2(views[version],PP_PROCESS_VIEW_FD)<0)return 2;
  unsigned char *p=mapping_mode(device,kind,shared);if(p==MAP_FAILED)return 3;
  int file=open("/file-store/aligned-policy",O_RDWR);if(file<0)return 4;
  unsigned char *alias=mmap(NULL,PP_ALIGNED_LENGTH,PROT_READ|PROT_WRITE,MAP_SHARED,file,0);close(file);
  if(alias==MAP_FAILED)return 5;
  unsigned long byte=1048576+8*group;
  if(p[byte]||alias[byte])return 6;
  p[byte]=0x40+group;
  if(fork_observe(device,p,group,test,"parent","created",version,shared,kind))return 7;
  int to_child[2],from_child[2];if(pipe(to_child)||pipe(from_child))return 8;
  pid_t child=fork();if(child<0)return 9;
  if(!child){
   close(to_child[1]);close(from_child[0]);
   int error=fork_child(device,views,p,alias,group,test,version,shared,kind,to_child[0],from_child[1]);
   if(error)printf("fork-error,%u,%u,child,%d\n",group,test,error);
   _exit(error);
  }
  close(to_child[0]);close(from_child[1]);
  printf("fork-identity,%u,%u,parent,%d,%d,%d,%u,%u\n",group,test,getpid(),getppid(),getpgrp(),getuid(),geteuid());
  if(fork_token(from_child[0],'c',0))return 10;
  if(fork_observe(device,p,group,test,"parent","isolated",version,shared,kind)||
     fork_data(p,alias,group,test,"parent",shared,shared?0x60+group:0x40+group,shared?0x60+group:0))return 11;
  if(dup2(views[final],PP_PROCESS_VIEW_FD)<0)return 12;
  int changed=ioctl(device,PP_FILE_REBIND,0);if(changed<1)return 13;
  printf("fork-update,%u,%u,parent,%u,%u,%d\n",group,test,version,final,changed);
  if(fork_observe(device,p,group,test,"parent","rebound",final,shared,kind))return 14;
  p[byte]=0x80+group;
  if(fork_token(to_child[1],'p',1)||fork_cost(device,p,group,test,"parent",final,shared,kind))return 15;
  unsigned char *fresh=mapping_mode(device,kind,shared);if(fresh==MAP_FAILED)return 16;
  if(fork_observe(device,fresh,group,test,"parent","fresh",final,shared,kind)||munmap(fresh,PP_ALIGNED_LENGTH))return 17;
  int status;
  if(fork_token(from_child[0],'d',0)||waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status))return 18;
  close(to_child[1]);close(from_child[0]);
  p[byte]=0;
  if(p[byte]||alias[byte]||munmap(p,PP_ALIGNED_LENGTH)||munmap(alias,PP_ALIGNED_LENGTH))return 19;
  printf("fork-complete,%u,%u,%u,%u,%u,1\n",group,test,version,(version+1)%3,final);
 }
 /* Keep the preceding workload's final old-object/lifetime checks intact. */
 if(dup2(views[original],PP_PROCESS_VIEW_FD)<0||ioctl(device,PP_FILE_REBIND,0)<0)return 20;
 return 0;
}
