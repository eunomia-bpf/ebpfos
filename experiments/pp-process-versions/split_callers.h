/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
#include <pthread.h>
/* Test coordination is entirely in userspace. Each request uses a fresh
 * interior page, preserving Linux's original may_split call on every attempt. */
#define PP_SPLIT_ROUNDS 256
#define PP_SPLIT_LENGTH (2048UL*4096)
struct split_team {
 pthread_mutex_t lock;
 pthread_cond_t changed;
 unsigned phase,entered,acknowledged,version,stop,error,group;
};
struct split_caller {
 struct split_team *team;
 unsigned index,attempts,stable[2],racing[2];
 unsigned char *mapping;
};
static int split_request(struct split_caller *caller,int expected)
{
 /* Skip the shared coordination and marker pages. Gaps preserve fresh split
  * boundaries even when previous allow requests left separate VMAs. */
 unsigned page=3+2*caller->attempts++;
 if((page+1)*4096>=PP_SPLIT_LENGTH)return 1;
 errno=0;int result=mprotect(caller->mapping+page*4096,4096,PROT_READ),error=errno;
 unsigned version;
 if(!result){
  version=1;
  if(mprotect(caller->mapping+page*4096,4096,PROT_READ|PROT_WRITE))return 2;
 }else if(result==-1&&error==EINVAL)version=0;
 else return 3;
 if(expected>=0){if(version!=(unsigned)expected)return 4;caller->stable[version]++;}
 else caller->racing[version]++;
 return 0;
}
static void split_failed(struct split_team *team,unsigned error)
{
 pthread_mutex_lock(&team->lock);
 team->error=error;team->stop=1;pthread_cond_broadcast(&team->changed);
 pthread_mutex_unlock(&team->lock);
}
static void *split_calls(void *argument)
{
 struct split_caller *caller=argument;struct split_team *team=caller->team;
 cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(team->group*2+caller->index,&mask);
 if(pthread_setaffinity_np(pthread_self(),sizeof(mask),&mask)){split_failed(team,1);return NULL;}
 unsigned error=split_request(caller,team->version);
 if(error){split_failed(team,10+error);return NULL;}
 pthread_mutex_lock(&team->lock);
 team->acknowledged++;pthread_cond_broadcast(&team->changed);
 for(unsigned round=0;round<PP_SPLIT_ROUNDS;round++){
  unsigned odd=2*round+1;
  while(team->phase!=odd&&!team->stop)pthread_cond_wait(&team->changed,&team->lock);
  if(team->stop)break;
  /* Release both callers before the updater enters its kernel operation.
   * Actual syscall ordering is decided by Linux's mm write lock. */
  team->entered++;pthread_cond_broadcast(&team->changed);pthread_mutex_unlock(&team->lock);
  error=split_request(caller,-1);
  if(error){split_failed(team,20+error);return NULL;}
  pthread_mutex_lock(&team->lock);
  while(team->phase!=odd+1&&!team->stop)pthread_cond_wait(&team->changed,&team->lock);
  if(team->stop)break;
  unsigned version=team->version;pthread_mutex_unlock(&team->lock);
  error=split_request(caller,version);
  if(error){split_failed(team,30+error);return NULL;}
  pthread_mutex_lock(&team->lock);
  team->acknowledged++;pthread_cond_broadcast(&team->changed);
 }
 unsigned stopped=team->stop;pthread_mutex_unlock(&team->lock);
 if(!stopped)caller->mapping[4096+(team->group*2+caller->index)*8]=0x90+team->group*2+caller->index;
 return NULL;
}
static int split_rebind(int device,int *views,unsigned group,unsigned version,unsigned base_vmas)
{
 int source=open("/file-store/split-policy",O_RDWR);if(source<0)return 1;
 unsigned char *shared=mmap(NULL,PP_SPLIT_LENGTH,PROT_READ|PROT_WRITE,MAP_SHARED,source,0);
 if(shared==MAP_FAILED){close(source);return 2;}
 /* A separate, unbound mapping carries process rendezvous and shared data.
  * It never becomes a versioned policy object. */
 unsigned *ready=(unsigned*)shared,*done=ready+1;
 struct split_team team={.lock=PTHREAD_MUTEX_INITIALIZER,.changed=PTHREAD_COND_INITIALIZER,.version=version,.group=group};
 struct split_caller callers[2]={{.team=&team,.index=0},{.team=&team,.index=1}};
 pthread_t threads[2];unsigned created=0,error=0;
 for(unsigned i=0;i<2;i++){
  callers[i].mapping=mmap(NULL,PP_SPLIT_LENGTH,PROT_READ|PROT_WRITE,MAP_SHARED,source,0);
  if(callers[i].mapping==MAP_FAILED){close(source);return 3;}
  struct pp_file_bind bind={(unsigned long)callers[i].mapping,PP_SPLIT_LENGTH};
  if(ioctl(device,PP_FILE_BIND,&bind)){close(source);return 4;}
 }
 close(source);
 __atomic_add_fetch(ready,1,__ATOMIC_SEQ_CST);
 while(__atomic_load_n(ready,__ATOMIC_SEQ_CST)!=2)sched_yield();
 for(unsigned i=0;i<2;i++){
  if(pthread_create(&threads[i],NULL,split_calls,&callers[i])){split_failed(&team,2);error=5;break;}
  created++;
 }
 pthread_mutex_lock(&team.lock);
 while(team.acknowledged!=2&&!team.stop)pthread_cond_wait(&team.changed,&team.lock);
 unsigned vmas=base_vmas+2+4*version,total_changed=0;
 for(unsigned round=0;round<PP_SPLIT_ROUNDS&&!team.stop;round++){
  unsigned next=version^((round+1)&1),before=vmas;
  unsigned prior_allow=callers[0].racing[1]+callers[1].racing[1];
  unsigned prior_deny=callers[0].racing[0]+callers[1].racing[0];
  team.phase=2*round+1;team.entered=team.acknowledged=0;
  pthread_cond_broadcast(&team.changed);
  while(team.entered!=2&&!team.stop)pthread_cond_wait(&team.changed,&team.lock);
  unsigned proceed=!team.stop;pthread_mutex_unlock(&team.lock);
  int changed=-1;
  if(proceed&&dup2(views[next],PP_PROCESS_VIEW_FD)>=0)changed=ioctl(device,PP_FILE_REBIND,0);
  pthread_mutex_lock(&team.lock);
  if(changed<(int)before||changed>(int)before+4||((changed-before)&1)){team.error=3;team.stop=1;}
  team.version=next;team.phase=2*round+2;pthread_cond_broadcast(&team.changed);
  while(team.acknowledged!=2&&!team.stop)pthread_cond_wait(&team.changed,&team.lock);
  if(team.stop)break;
  unsigned allow=callers[0].racing[1]+callers[1].racing[1]-prior_allow;
  unsigned deny=callers[0].racing[0]+callers[1].racing[0]-prior_deny;
  if(allow+deny!=2||(unsigned)changed>before+2*allow){team.error=4;team.stop=1;break;}
  vmas=before+2*(allow+2*next);total_changed+=changed;
  printf("split-update,%u,%u,%u,%u,%d,%u,%u,%u,2,0\n",group,round,next,before,changed,vmas,deny,allow);
 }
 if(team.stop){team.stop=1;error=6;pthread_cond_broadcast(&team.changed);}
 pthread_mutex_unlock(&team.lock);
 for(unsigned i=0;i<created;i++)if(pthread_join(threads[i],NULL))error=7;
 for(unsigned i=0;i<2;i++){
  printf("split-caller,%u,%u,%u,%u,%u,%u,%u,%u\n",group,i,callers[i].stable[0],callers[i].stable[1],callers[i].racing[0],callers[i].racing[1],callers[i].attempts,team.error);
  if(munmap(callers[i].mapping,PP_SPLIT_LENGTH))error=8;
 }
 if(!error){
  __atomic_add_fetch(done,1,__ATOMIC_SEQ_CST);
  while(__atomic_load_n(done,__ATOMIC_SEQ_CST)!=2)sched_yield();
  for(unsigned long i=8;i<PP_SPLIT_LENGTH;i++){
   unsigned char expected=0;
   if(i>=4096&&i<=4096+24&&(i-4096)%8==0)expected=0x90+(i-4096)/8;
   if(shared[i]!=expected){error=9;break;}
  }
 }
 printf("split-shared,%u,%lu,%u,%u,4,%u\n",group,PP_SPLIT_LENGTH,__atomic_load_n(ready,__ATOMIC_SEQ_CST),__atomic_load_n(done,__ATOMIC_SEQ_CST),error);
 printf("split-worker,%u,%u,%u,%u,%u,%u\n",group,PP_SPLIT_ROUNDS,total_changed,base_vmas,vmas,error);
 if(munmap(shared,PP_SPLIT_LENGTH))error=10;
 pthread_cond_destroy(&team.changed);pthread_mutex_destroy(&team.lock);
 return error||team.error;
}
