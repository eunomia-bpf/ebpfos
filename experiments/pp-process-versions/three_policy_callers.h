/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
#include <pthread.h>
/* Userspace coordination only. Every request has two fresh split boundaries;
 * the stock mm write lock orders policy calls against a process update. */
#define PP_THREE_ROUNDS 48
#define PP_THREE_LENGTH (32UL*1024*1024)
struct three_team {
 pthread_mutex_t lock;
 pthread_cond_t changed;
 unsigned phase,entered,acknowledged,version,stop,error,group;
};
struct three_caller {
 struct three_team *team;
 unsigned index,attempts,allowed,stable,racing;
 unsigned char *mapping;
};
static int three_request(struct three_caller *caller,unsigned round,int racing,
                         unsigned old,unsigned next)
{
 for(unsigned kind=0;kind<2;kind++){
  unsigned long offset=(2UL+2*caller->attempts++)*65536+(kind?4096:0);
  if(offset+PP_ALIGNED_SPAN>=PP_THREE_LENGTH)return 1;
  unsigned char *address=caller->mapping+offset;
  errno=0;int actual=mprotect(address,PP_ALIGNED_SPAN,PROT_READ),error=errno;
  int result=actual==-1&&error==EINVAL?-22:actual==0?0:1;
  if(result!=pp_aligned_result(next,(unsigned long)address)&&
     (!racing||result!=pp_aligned_result(old,(unsigned long)address)))return 2;
  if(!result){
   caller->allowed++;
   if(mprotect(address,PP_ALIGNED_SPAN,PROT_READ|PROT_WRITE))return 3;
  }
  if(racing)caller->racing++;else caller->stable++;
  printf("three-call,%u,%u,%u,%u,%u,%u,%u,%d,1\n",caller->team->group,
         caller->index,round,racing,kind,old,next,result);
 }
 return 0;
}
static void three_failed(struct three_team *team,unsigned error)
{
 pthread_mutex_lock(&team->lock);team->error=error;team->stop=1;
 pthread_cond_broadcast(&team->changed);pthread_mutex_unlock(&team->lock);
}
static void *three_calls(void *argument)
{
 struct three_caller *caller=argument;struct three_team *team=caller->team;
 cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(team->group*2+caller->index,&mask);
 if(pthread_setaffinity_np(pthread_self(),sizeof(mask),&mask)){three_failed(team,1);return NULL;}
 unsigned error=three_request(caller,0,0,team->version,team->version);
 if(error){three_failed(team,10+error);return NULL;}
 pthread_mutex_lock(&team->lock);team->acknowledged++;
 pthread_cond_broadcast(&team->changed);
 for(unsigned round=0;round<PP_THREE_ROUNDS;round++){
  unsigned odd=2*round+1;
  while(team->phase!=odd&&!team->stop)pthread_cond_wait(&team->changed,&team->lock);
  if(team->stop)break;
  unsigned old=team->version,next=(old+1)%3;
  team->entered++;pthread_cond_broadcast(&team->changed);pthread_mutex_unlock(&team->lock);
  error=three_request(caller,round+1,1,old,next);
  if(error){three_failed(team,20+error);return NULL;}
  pthread_mutex_lock(&team->lock);
  while(team->phase!=odd+1&&!team->stop)pthread_cond_wait(&team->changed,&team->lock);
  if(team->stop)break;
  unsigned version=team->version;pthread_mutex_unlock(&team->lock);
  error=three_request(caller,round+1,0,version,version);
  if(error){three_failed(team,30+error);return NULL;}
  pthread_mutex_lock(&team->lock);team->acknowledged++;
  pthread_cond_broadcast(&team->changed);
 }
 unsigned stopped=team->stop;pthread_mutex_unlock(&team->lock);
 if(!stopped)caller->mapping[4096+(team->group*2+caller->index)*8]=0xb0+team->group*2+caller->index;
 return NULL;
}
static unsigned char *three_mapping(int device,int file)
{
 unsigned long size=PP_THREE_LENGTH+65536;
 void *reservation=mmap(NULL,size,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 if(reservation==MAP_FAILED)return MAP_FAILED;
 unsigned long start=((unsigned long)reservation+65535)&~65535UL;
 void *pages=mmap((void*)start,PP_THREE_LENGTH,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_FIXED,file,0);
 if(pages==MAP_FAILED){munmap(reservation,size);return MAP_FAILED;}
 if(start>(unsigned long)reservation)munmap(reservation,start-(unsigned long)reservation);
 unsigned long end=start+PP_THREE_LENGTH,limit=(unsigned long)reservation+size;
 if(end<limit)munmap((void*)end,limit-end);
 struct pp_file_bind bind={start,PP_THREE_LENGTH};
 if(ioctl(device,PP_FILE_BIND,&bind)){munmap(pages,PP_THREE_LENGTH);return MAP_FAILED;}
 return pages;
}
static int three_rebind(int device,int *views,unsigned group,unsigned version,unsigned base_vmas)
{
 int file=open("/file-store/three-policy",O_RDWR);if(file<0)return 1;
 unsigned char *shared=mmap(NULL,PP_THREE_LENGTH,PROT_READ|PROT_WRITE,MAP_SHARED,file,0);
 if(shared==MAP_FAILED){close(file);return 2;}
 unsigned *ready=(unsigned*)shared,*done=ready+1,*turn=ready+2;
 struct three_team team={.lock=PTHREAD_MUTEX_INITIALIZER,.changed=PTHREAD_COND_INITIALIZER,.version=version,.group=group};
 struct three_caller callers[2]={{.team=&team,.index=0},{.team=&team,.index=1}};
 pthread_t threads[2];unsigned created=0,error=0;
 for(unsigned i=0;i<2;i++){
  callers[i].mapping=three_mapping(device,file);
  if(callers[i].mapping==MAP_FAILED){close(file);return 3;}
 }
 close(file);__atomic_add_fetch(ready,1,__ATOMIC_SEQ_CST);
 while(__atomic_load_n(ready,__ATOMIC_SEQ_CST)!=2)sched_yield();
 for(unsigned i=0;i<2;i++){
  if(pthread_create(&threads[i],NULL,three_calls,&callers[i])){three_failed(&team,2);error=4;break;}
  created++;
 }
 pthread_mutex_lock(&team.lock);
 while(team.acknowledged!=2&&!team.stop)pthread_cond_wait(&team.changed,&team.lock);
 unsigned vmas=base_vmas+2+2*(callers[0].allowed+callers[1].allowed),total=0;
 for(unsigned round=0;round<PP_THREE_ROUNDS&&!team.stop;round++){
  unsigned before=vmas,prior=callers[0].allowed+callers[1].allowed,next=(team.version+1)%3;
  team.phase=2*round+1;team.entered=team.acknowledged=0;
  pthread_cond_broadcast(&team.changed);
  while(team.entered!=2&&!team.stop)pthread_cond_wait(&team.changed,&team.lock);
  unsigned proceed=!team.stop;pthread_mutex_unlock(&team.lock);
  int changed=-1;
  if(proceed&&dup2(views[next],PP_PROCESS_VIEW_FD)>=0)changed=ioctl(device,PP_FILE_REBIND,0);
  pthread_mutex_lock(&team.lock);
  if(changed<(int)before||changed>(int)before+8||((changed-before)&1)){team.error=3;team.stop=1;}
  team.version=next;team.phase=2*round+2;pthread_cond_broadcast(&team.changed);
  while(team.acknowledged!=2&&!team.stop)pthread_cond_wait(&team.changed,&team.lock);
  if(team.stop)break;
  unsigned allowed=callers[0].allowed+callers[1].allowed-prior;
  unsigned stable_allowed=next==0?0:next==1?4:2;
  if(allowed<stable_allowed||(unsigned)changed>before+2*(allowed-stable_allowed)){team.error=4;team.stop=1;break;}
  vmas=before+2*allowed;total+=changed;
  printf("three-update,%u,%u,%u,%u,%d,%u,%u,4,0\n",group,round,next,before,changed,vmas,allowed);
  /* Both groups finish this epoch before either begins the next one. */
  __atomic_store_n(&turn[group],round+1,__ATOMIC_SEQ_CST);
  while(__atomic_load_n(&turn[group^1],__ATOMIC_SEQ_CST)<round+1)sched_yield();
 }
 if(team.stop){error=5;pthread_cond_broadcast(&team.changed);}
 pthread_mutex_unlock(&team.lock);
 for(unsigned i=0;i<created;i++)if(pthread_join(threads[i],NULL))error=6;
 for(unsigned i=0;i<2;i++){
  printf("three-caller,%u,%u,%u,%u,%u,%u,%u\n",group,i,callers[i].stable,callers[i].racing,callers[i].attempts,callers[i].allowed,team.error);
  if(munmap(callers[i].mapping,PP_THREE_LENGTH))error=7;
 }
 if(!error){
  __atomic_add_fetch(done,1,__ATOMIC_SEQ_CST);
  while(__atomic_load_n(done,__ATOMIC_SEQ_CST)!=2)sched_yield();
  for(unsigned long i=16;i<PP_THREE_LENGTH;i++){
   unsigned char expected=0;
   if(i>=4096&&i<=4120&&(i-4096)%8==0)expected=0xb0+(i-4096)/8;
   if(shared[i]!=expected){error=8;break;}
  }
 }
 printf("three-summary,%u,%u,%u,%u,%u,%lu,%u\n",group,PP_THREE_ROUNDS,total,base_vmas,vmas,PP_THREE_LENGTH,error);
 if(munmap(shared,PP_THREE_LENGTH))error=9;
 pthread_cond_destroy(&team.changed);pthread_mutex_destroy(&team.lock);
 return error||team.error;
}
