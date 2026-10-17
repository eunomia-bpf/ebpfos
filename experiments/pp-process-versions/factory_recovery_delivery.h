/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef PP_FACTORY_RECOVERY_DELIVERY_H
#define PP_FACTORY_RECOVERY_DELIVERY_H
/* Native cold-owner stimulus. The shared alias graph and sleeping consumer are
 * real; the work-record representation and complete alias membership are supplied.
 * Completion storage and inverse arguments belong to the surviving main thread. */
struct recovery_delivery {
 struct factory_effect effect; /* effect_apply/inverse use this first member. */
 struct rt_function_view_result result;
 atomic_uint entered, release, tid;
 unsigned attempt, delivered, asynchronous, cleanups;
};
static int recovery_delivery_inverse(void *argument)
{
 struct recovery_delivery *c=argument;
 int rc=effect_inverse(&c->effect),error=errno;
 if(c->attempt){atomic_store(&c->entered,c->attempt);cancel_wait(&c->release,c->attempt);}
 errno=error;return rc;
}
static void recovery_delivery_cleanup(void *argument)
{
 struct recovery_delivery *c=argument;struct factory_effect *e=&c->effect;
 int previous;CHECK(!rt_function_view_lock_owner(&owner,&previous));
 unsigned a=c->attempt;int error=a==1?EINVAL:a==2?ERANGE:a==3?EBADF:0;
 CHECK(c->result.value==(c->delivered?(a<4?-1:0):-1));
 CHECK(c->result.error==(c->delivered?error:EINPROGRESS));
 CHECK(e->inverse_calls==(a==1?2:a==2?3:4));
 CHECK(e->cursor==(a==1?1:2));
 CHECK(e->active==(a<3?2:1)&&((e->candidate>=0)==(a<3)));
 CHECK((owner.recovery_fd>=0)==(a<4));
 CHECK((owner.recover_effect!=NULL)==(a<3));
 CHECK((owner.recover_argument!=NULL)==(a<3));
 CHECK(owner.effect_error==(a==1?EINVAL:a==2?ERANGE:0));
 CHECK(owner.restore_error==(a==3?EBADF:0));
 if(a<4)CHECK(fcntl(owner.recovery_fd,F_GETFD)==FD_CLOEXEC);
 if(a>=3)CHECK(e->old->accepted==3&&e->old->delivered==1);
 ++c->cleanups;
 printf("factory-recovery-delivery,%u,%u,%u,%u,%u,%u,%d,%d,%u,%u,%u,%u,%u,1\n",
  group,phase,e->flags,c->asynchronous,c->delivered,a,c->result.value,c->result.error,
  e->inverse_calls,e->cursor,e->active,owner.recovery_fd>=0,owner.recover_effect!=NULL);
 rt_function_view_unlock(&owner,previous);
}
static void *recovery_delivery_thread(void *argument)
{
 struct recovery_delivery *c=argument;
 CHECK(!pthread_setcanceltype(c->asynchronous?PTHREAD_CANCEL_ASYNCHRONOUS:PTHREAD_CANCEL_DEFERRED,NULL));
 pthread_cleanup_push(recovery_delivery_cleanup,c);
 atomic_store(&c->tid,syscall(SYS_gettid));errno=E2BIG;
 if(c->delivered)rt_function_view_recover_delivered(&owner,&c->result);
 else rt_function_view_recover(&owner);
 pthread_testcancel();CHECK(0);
 pthread_cleanup_pop(0);return NULL;
}
/* For selector-only/no-op recovery, stop at the existing mutex, not a new API
 * test hook. Check the actual waiting thread's syscall before queuing cancel;
 * it has already disabled cancellation inside the owner at this point. */
static void recovery_wait_mutex(struct recovery_delivery *c)
{
 cancel_wait(&c->tid,1);char path[100];snprintf(path,sizeof(path),"/proc/self/task/%u/syscall",atomic_load(&c->tid));
 for(unsigned n=0;n<3000;++n){
  FILE *f=fopen(path,"r");CHECK(f);char line[256];CHECK(fgets(line,sizeof(line),f));fclose(f);
  long call=-1;if(sscanf(line,"%ld",&call)==1&&call==SYS_futex)return;
  usleep(1000);
 }
 CHECK(0);
}
static void recovery_delivery_case(int existing,int incoming,unsigned version,unsigned program,
 unsigned flags,unsigned asynchronous,unsigned delivered)
{
 unsigned count=fd_count();char before[2048],after[2048];selector_snapshot(before,sizeof(before));
 struct recovery_delivery c={.effect={.mode=3,.flags=flags,
  .offset=53248+2048*group+1024*phase+512*flags+256*asynchronous+128*delivered,
  .active=1,.candidate=-1},.delivered=delivered,.asynchronous=asynchronous};
 struct factory_effect *e=&c.effect;CHECK(!getrlimit(RLIMIT_NOFILE,&e->original_limit));
 int alias=dup(existing);CHECK(alias>=0);
 for(unsigned i=0;i<2;++i){e->aliases[i]=mmap(NULL,65536,PROT_READ|PROT_WRITE,MAP_SHARED,i?alias:existing,0);CHECK(e->aliases[i]!=MAP_FAILED);}
 e->old=(struct rt_effect_old*)(e->aliases[0]+e->offset);e->next=(struct rt_effect_new*)(e->aliases[0]+e->offset+16);
 memset(e->old,0,16);memset(e->next,0,24);
 CHECK(!pipe(e->data)&&!pipe(e->ack)&&!pipe(e->gate)&&!pipe(e->output));
 pid_t child=fork();CHECK(child>=0);
 if(!child){
  close(e->ack[0]);close(e->gate[1]);close(e->output[0]);char history[16],ready='r';
  CHECK(write(e->ack[1],&ready,1)==1);
  CHECK(read(e->data[0],history,1)==1&&history[0]=='A');CHECK(write(e->data[1],"uv",2)==2);close(e->data[1]);
  ready='a';CHECK(write(e->ack[1],&ready,1)==1);CHECK(read(e->gate[0],&ready,1)==1&&ready=='g');
  transfer(e->data[0],history+1,4,0);char extra;CHECK(read(e->data[0],&extra,1)==0&&!memcmp(history,"AuvBC",5));
  CHECK(e->old->accepted==3&&e->old->delivered==1&&e->aliases[0][0]=='Z'&&e->aliases[1][0]=='Z');
  CHECK(write(e->output[1],history,5)==5);_exit(0);
 }
 close(e->data[0]);close(e->ack[1]);close(e->gate[0]);close(e->output[1]);
 char ready;CHECK(read(e->ack[0],&ready,1)==1&&ready=='r');effect_wait_sleep(child);
 errno=0;CHECK(rt_function_view_update_effects(&owner,incoming,effect_apply,recovery_delivery_inverse,&c)==-1&&errno==EINVAL);
 CHECK(e->cursor==1&&e->inverse_calls==1&&owner.recover_argument==&c);
 int saved=owner.recovery_fd;errno=0;CHECK(rt_function_view_recover_delivered(&owner,NULL)==-1&&errno==EINVAL);
 CHECK(owner.recovery_fd==saved&&owner.recover_argument==&c&&e->inverse_calls==1);
 for(c.attempt=1;c.attempt<=5;++c.attempt){
  unsigned a=c.attempt;int previous=0;
  if(a==2){e->repair=1;e->next->reserved=1;}
  if(a==3){e->next->reserved=0;struct rlimit limit=e->original_limit;limit.rlim_cur=PP_PROCESS_VIEW_FD;CHECK(!setrlimit(RLIMIT_NOFILE,&limit));}
  if(a==4)CHECK(!setrlimit(RLIMIT_NOFILE,&e->original_limit));
  c.result=(struct rt_function_view_result){-1,EINPROGRESS};atomic_store(&c.tid,0);
  if(a>=4)CHECK(!rt_function_view_lock_owner(&owner,&previous));
  pthread_t thread;CHECK(!pthread_create(&thread,NULL,recovery_delivery_thread,&c));
  if(a<4){cancel_wait(&c.entered,a);CHECK(pthread_mutex_trylock(&owner.update_lock)==EBUSY);}
  else recovery_wait_mutex(&c);
  CHECK(!pthread_cancel(thread));
  if(a<4)atomic_store(&c.release,a);else rt_function_view_unlock(&owner,previous);
  void *result=NULL;CHECK(!pthread_join(thread,&result)&&result==PTHREAD_CANCELED&&c.cleanups==a);
  check_policy(existing,version,program,flags,0,"factory-recovery-existing");effect_wait_sleep(child);
 }
 CHECK(!rt_function_view_recover(&owner)&&e->inverse_calls==4);
 selector_snapshot(after,sizeof(after));CHECK(!strcmp(before,after)&&fcntl(PP_PROCESS_VIEW_FD,F_GETFD)==(int)flags);
 int fresh=rt_function_view_create(&owner,construct,&source);CHECK(fresh>=0);
 check_policy(fresh,version,program,flags,1,"factory-recovery-fresh");CHECK(!close(fresh));
 CHECK(write(e->gate[1],"g",1)==1&&!close(e->data[1]));char history[16];
 CHECK(read(e->output[0],history,sizeof(history))==5&&!memcmp(history,"AuvBC",5));
 int status;CHECK(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status));e->old->delivered=3;
 CHECK(((struct rt_effect_old*)(e->aliases[1]+e->offset))->accepted==3&&((struct rt_effect_old*)(e->aliases[1]+e->offset))->delivered==3);
 CHECK(!close(e->ack[0])&&!close(e->gate[1])&&!close(e->output[0]));
 for(unsigned i=0;i<2;++i)CHECK(!munmap(e->aliases[i],65536));CHECK(!close(alias)&&fd_count()==count);
 printf("factory-recovery-complete,%u,%u,%u,%u,%u,5,4,3,3,5,AuvBC,1\n",group,phase,flags,asynchronous,delivered);
}
static void recovery_delivery_updates(int existing,int incoming,unsigned version,unsigned program)
{
 int flags=fcntl(PP_PROCESS_VIEW_FD,F_GETFD);CHECK(flags>=0);
 for(unsigned f=0;f<2;++f){CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,f));
  for(unsigned asynchronous=0;asynchronous<2;++asynchronous)for(unsigned delivered=0;delivered<2;++delivered)
   recovery_delivery_case(existing,incoming,version,program,f,asynchronous,delivered);
 }
 CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,flags));
}
#endif
