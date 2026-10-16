// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/ioctl.h>
#include <sys/wait.h>
#include <fcntl.h>
#include <unistd.h>
#include <sched.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include "abi.h"
#include "rebind.h"
#ifdef PP_SPLIT_REBIND
#include "split_callers.h"
#endif
#ifdef PP_CONCURRENT_REBIND
#include <pthread.h>
#include <stdatomic.h>
/* Epochs are test coordination in userspace, outside the kernel call path.
 * Bit zero marks an update; bit one records the completed view version. */
struct callers {
 int device;
 unsigned group;
 unsigned char *mapping;
 atomic_uint epoch,stop,failed,ack[2];
};
struct caller {
 struct callers *shared;
 unsigned index;
 unsigned long batches[2],stable,crossing;
};
static void *call_policy(void *argument)
{
 struct caller *caller=argument;struct callers *s=caller->shared;
 cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(s->group*2+caller->index,&mask);
 if(pthread_setaffinity_np(pthread_self(),sizeof(mask),&mask)){atomic_store(&s->failed,1);return NULL;}
 while(!atomic_load(&s->stop)){
  unsigned before=atomic_load(&s->epoch);
  struct pp_file_measure sample={.address=(unsigned long)s->mapping};
  if(ioctl(s->device,PP_FILE_MEASURE,&sample)||sample.result.calls!=1024||
     (sample.result.sum!=0&&sample.result.sum!=-22528)){atomic_store(&s->failed,2);break;}
  unsigned after=atomic_load(&s->epoch),version=sample.result.sum==0;
  caller->batches[version]++;
  if(before==after&&!(after&1)){
   if(version!=((after>>1)&1)){atomic_store(&s->failed,3);break;}
   caller->stable++;atomic_store(&s->ack[caller->index],after);
  }else caller->crossing++;
 }
 return NULL;
}
static int await_callers(struct callers *s,unsigned epoch)
{
 while(atomic_load(&s->ack[0])!=epoch||atomic_load(&s->ack[1])!=epoch){
  if(atomic_load(&s->failed))return 1;sched_yield();
 }
 return 0;
}
static int concurrent_rebind(int device,int *views,unsigned char *mapping,unsigned group,unsigned version,unsigned vmas)
{
 struct callers s={.device=device,.group=group,.mapping=mapping};
 atomic_init(&s.epoch,version*2);atomic_init(&s.stop,0);atomic_init(&s.failed,0);
 struct caller callers[2]={{.shared=&s,.index=0},{.shared=&s,.index=1}};pthread_t threads[2];
 for(unsigned i=0;i<2;i++){
  atomic_init(&s.ack[i],~0U);
  if(pthread_create(&threads[i],NULL,call_policy,&callers[i]))return 1;
 }
 int error=await_callers(&s,version*2);
 for(unsigned round=0;round<256&&!error;round++){
  unsigned next=version^((round+1)&1),epoch=(round+1)*4+next*2;
  atomic_store(&s.epoch,epoch|1);
  if(dup2(views[next],PP_PROCESS_VIEW_FD)<0||ioctl(device,PP_FILE_REBIND,0)!=(int)vmas){error=2;break;}
  atomic_store(&s.epoch,epoch);
  error=await_callers(&s,epoch);
 }
 atomic_store(&s.stop,1);
 for(unsigned i=0;i<2;i++){
  if(pthread_join(threads[i],NULL))error=3;
  printf("concurrent-caller,%u,%u,%lu,%lu,%lu,%lu,%u\n",group,i,callers[i].batches[0],callers[i].batches[1],callers[i].stable,callers[i].crossing,atomic_load(&s.failed));
 }
 printf("concurrent-updates,%u,256,%u,%u,%d\n",group,256*vmas,version,error);
 return error||atomic_load(&s.failed);
}
#endif
static int token(int descriptor,char expected)
{char actual;return read(descriptor,&actual,1)==1&&actual==expected?0:-1;}
static int send_token(int descriptor,char value)
{return write(descriptor,&value,1)==1?0:-1;}
static unsigned char *mapping(int device,int shared)
{
 int descriptor=open(shared?"/file-store/rebind-shared":"/file-store/rebind-private",O_RDWR);
 if(descriptor<0)return MAP_FAILED;
 unsigned char *p=mmap(NULL,PP_REBIND_LENGTH,PROT_READ|PROT_WRITE,shared?MAP_SHARED:MAP_PRIVATE,descriptor,0);
 close(descriptor);if(p==MAP_FAILED)return p;
 struct pp_file_bind bind={(unsigned long)p,PP_REBIND_LENGTH};
 if(ioctl(device,PP_FILE_BIND,&bind)){munmap(p,PP_REBIND_LENGTH);return MAP_FAILED;}return p;
}
static int policy(unsigned char *p,unsigned version,unsigned page)
{
 errno=0;int result=mprotect(p+page*4096,4096,PROT_READ),error=errno;
 if(version)return result||mprotect(p+page*4096,4096,PROT_READ|PROT_WRITE);
 if(!result){mprotect(p+page*4096,4096,PROT_READ|PROT_WRITE);return 1;}
 return result!=-1||error!=EINVAL;
}
static int contents(unsigned char **pages,unsigned group,unsigned phase,int child)
{
 for(unsigned object=0;object<PP_REBIND_PRIVATE;object++)for(unsigned i=0;i<PP_REBIND_LENGTH;i++){
  unsigned char expected=pp_rebind_byte(i,object,group);
  if(!i&&!child)expected=0x20+phase;
  if(i==PP_REBIND_LENGTH-1&&child)expected=0x80+phase;
  if(pages[object][i]!=expected)return 1;
 }
 unsigned char *shared=pages[PP_REBIND_PRIVATE];
 for(unsigned i=0;i<PP_REBIND_LENGTH;i++){
  unsigned char expected=pp_rebind_byte(i,0,0);
  if(i==PP_REBIND_LENGTH-4096||i==PP_REBIND_LENGTH-4096+8)expected=0x60+phase;
  if(shared[i]!=expected)return 2;
 }
 return 0;
}
static int shadow(unsigned char **pages,unsigned group,int read_command,int write_ack)
{
 if(send_token(write_ack,'c'))return 40;
 for(unsigned phase=0;phase<PP_REBIND_PHASES;phase++){
  if(token(read_command,'t'))return 41;
  for(unsigned object=0;object<PP_REBIND_MAPS;object++)if(policy(pages[object],group,phase*2+1))return 42;
  for(unsigned object=0;object<PP_REBIND_PRIVATE;object++)pages[object][PP_REBIND_LENGTH-1]=0x80+phase;
  if(contents(pages,group,phase,1))return 43;
  printf("rebind-shadow,%u,%u,%u,5,1048576,262144,1\n",group,phase,group);
  if(send_token(write_ack,'d'))return 44;
 }
 if(token(read_command,'f'))return 45;
 for(unsigned object=0;object<PP_REBIND_MAPS;object++)if(policy(pages[object],group,15)||munmap(pages[object],PP_REBIND_LENGTH))return 46;
 printf("rebind-final-child,%u,%u,5,1\n",group,group);return 0;
}
int main(int argc,char **argv)
{
 if(argc!=7)return 2;alarm(40);setvbuf(stdout,NULL,_IOLBF,0);
 unsigned group=atoi(argv[1]);int device=atoi(argv[2]),views[2]={atoi(argv[3]),atoi(argv[4])},input=atoi(argv[5]),output=atoi(argv[6]);
 unsigned char *pages[PP_REBIND_MAPS],*measured;
 for(unsigned object=0;object<PP_REBIND_MAPS;object++){
  pages[object]=mapping(device,object==PP_REBIND_PRIVATE);if(pages[object]==MAP_FAILED)return 3;
  if(object<PP_REBIND_PRIVATE)for(unsigned i=0;i<PP_REBIND_LENGTH;i++)pages[object][i]=pp_rebind_byte(i,object,group);
 }
 measured=mapping(device,0);if(measured==MAP_FAILED)return 4;
 int commands[2],acks[2];if(pipe(commands)||pipe(acks))return 5;
 pid_t child=fork();if(child<0)return 6;
 if(!child){
  close(commands[1]);close(acks[0]);close(input);close(output);close(device);
  close(views[0]);close(views[1]);close(PP_PROCESS_VIEW_FD);munmap(measured,PP_REBIND_LENGTH);
  int result=shadow(pages,group,commands[0],acks[1]);if(result)fprintf(stderr,"rebind shadow group%u rc%d\n",group,result);_exit(result);
 }
 close(commands[0]);close(acks[1]);if(token(acks[0],'c'))return 7;
 for(unsigned bad=0;bad<2;bad++){
  if(bad){if(dup2(device,PP_PROCESS_VIEW_FD)<0)return 8;}else close(PP_PROCESS_VIEW_FD);
  errno=0;int result=ioctl(device,PP_FILE_REBIND,0),error=result<0?-errno:result;
  if(error!=(bad?-EINVAL:-EBADF))return 9;
  for(unsigned object=0;object<PP_REBIND_MAPS;object+=PP_REBIND_PRIVATE)if(policy(pages[object],group,20+bad*2))return 10;
  printf("rebind-refusal,%u,%u,%d,2,1\n",group,bad,error);
 }
 unsigned previous=group,vmas=6+(group?8:0);
 for(unsigned phase=0;phase<PP_REBIND_PHASES;phase++){
  unsigned version=pp_rebind_versions[group][phase];
  if(dup2(views[version],PP_PROCESS_VIEW_FD)<0||send_token(output,'r')||token(input,'r'))return 11;
  cpu_set_t mask;CPU_ZERO(&mask);CPU_SET((group+phase)%4,&mask);if(sched_setaffinity(0,sizeof(mask),&mask))return 12;
  int changed=ioctl(device,PP_FILE_REBIND,0);unsigned expected=version==previous?0:vmas;
  if(changed<0||(unsigned)changed!=expected){fprintf(stderr,"rebind count group%u phase%u got%d expected%u\n",group,phase,changed,expected);return 13;}
  for(unsigned window=0;window<128;window++){
   struct pp_file_measure sample={.address=(unsigned long)measured};
   if(ioctl(device,PP_FILE_MEASURE,&sample)||sample.result.calls!=1024||sample.result.sum!=(version?0:-22528))return 14;
   printf("rebind-cost,%u,%u,%u,%u,%llu,%llu,%lld,%llu\n",group,phase,version,window,(unsigned long long)sample.result.calls,(unsigned long long)sample.result.cycles,(long long)sample.result.sum,(unsigned long long)sample.result.tsc_khz);
  }
  for(unsigned object=0;object<PP_REBIND_MAPS;object++)if(policy(pages[object],version,phase*2+1))return 15;
  if(version)vmas+=10;previous=version;
  for(unsigned object=0;object<PP_REBIND_PRIVATE;object++)pages[object][0]=0x20+phase;
  pages[PP_REBIND_PRIVATE][PP_REBIND_LENGTH-4096+group*8]=0x60+phase;
  if(send_token(output,'s')||token(input,'s')||send_token(commands[1],'t')||token(acks[0],'d'))return 16;
  if(contents(pages,group,phase,0))return 17;
  printf("rebind-phase,%u,%u,%u,%u,%d,%u,5,4,1048576,262144,1\n",group,phase,version,group,changed,vmas);
  if(send_token(output,'d'))return 18;
 }
#ifdef PP_CONCURRENT_REBIND
 if(concurrent_rebind(device,views,measured,group,previous,vmas))return 23;
#endif
#ifdef PP_SPLIT_REBIND
 if(split_rebind(device,views,group,previous,vmas))return 24;
#endif
 close(views[0]);close(views[1]);close(PP_PROCESS_VIEW_FD);
 if(send_token(output,'m')||token(input,'m'))return 19;
 for(unsigned object=0;object<PP_REBIND_MAPS;object++)if(policy(pages[object],previous,15)||munmap(pages[object],PP_REBIND_LENGTH))return 20;
 if(munmap(measured,PP_REBIND_LENGTH)||send_token(output,'k')||token(input,'g')||send_token(commands[1],'f'))return 21;
 close(commands[1]);close(acks[0]);close(device);close(input);close(output);
 int status;if(waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status))return 22;
 printf("rebind-worker,%u,%d,%d,5,5,5,1\n",group,getpid(),getpgrp());return 0;
}
