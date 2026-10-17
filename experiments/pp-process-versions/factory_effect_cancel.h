/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef PP_FACTORY_EFFECT_CANCEL_H
#define PP_FACTORY_EFFECT_CANCEL_H
/* Native stimulus for the existing cold owner. Recovery storage belongs to
 * the surviving main thread, not either thread that will be cancelled. */
struct effect_cancel {
 struct factory_effect effect; /* Existing callbacks accept this first member. */
 struct rt_function_view_result update_result;
 atomic_uint stage, release, constructor_started, constructor_called;
 unsigned cleanup_checks, incoming, recovering;
 int constructor_file, constructor_error;
};
static void cancel_wait(atomic_uint *value,unsigned expected)
{
 for(unsigned n=0;n<3000;++n){if(atomic_load(value)>=expected)return;usleep(1000);}
 CHECK(atomic_load(value)>=expected);
}
static int cancel_inverse(void *argument)
{
 struct effect_cancel *c=argument;
 int rc=effect_inverse(&c->effect),error=errno;
 unsigned stage=atomic_fetch_add(&c->stage,1)+1;
 CHECK(stage<=3);cancel_wait(&c->release,stage);
 errno=error;return rc;
}
static void cancel_cleanup(void *argument)
{
 struct effect_cancel *c=argument;
 int cancelled;CHECK(!rt_function_view_lock_owner(&owner,&cancelled));
 CHECK(owner.recovery_fd>=0&&fcntl(owner.recovery_fd,F_GETFD)==FD_CLOEXEC);
 CHECK(owner.recover_effect==cancel_inverse&&owner.recover_argument==c);
 CHECK(owner.apply_error==ECANCELED&&!owner.restore_error);
 CHECK(owner.effect_error==(c->recovering?ERANGE:EINVAL));
 CHECK(c->effect.cursor==(c->recovering?2:1)&&c->effect.active==2&&c->effect.candidate>=0);
 if(!c->recovering){
#ifdef RT_FUNCTION_VIEW_UPDATE_RESULT_DELIVERY
  CHECK(c->update_result.value==-1&&c->update_result.error==EINVAL);
#else
  CHECK(c->update_result.value==-1&&c->update_result.error==EINPROGRESS);
#endif
  printf("factory-update-effect-result,%u,%u,%u,%d,%d,1\n",group,phase,c->effect.flags,c->update_result.value,c->update_result.error);
 }
 ++c->cleanup_checks;
 rt_function_view_unlock(&owner,cancelled);
}
static void *cancel_updater(void *argument)
{
 struct effect_cancel *c=argument;
 pthread_cleanup_push(cancel_cleanup,c);
 if(c->recovering)rt_function_view_recover(&owner);
 else {
#ifdef RT_FUNCTION_VIEW_UPDATE_RESULT_DELIVERY
  rt_function_view_update_effects_delivered(&owner,c->incoming,effect_apply,cancel_inverse,c,&c->update_result);
#else
  rt_function_view_update_effects(&owner,c->incoming,effect_apply,cancel_inverse,c);
#endif
 }
 /* With deferred cancellation, explicit testing also covers libcs that do
  * not deliver the pending request inside setcancelstate at owner unlock. */
 pthread_testcancel();CHECK(0);
 pthread_cleanup_pop(0);return NULL;
}
static int cancel_constructor_callback(void *argument)
{
 struct effect_cancel *c=argument;atomic_fetch_add(&c->constructor_called,1);
 return construct(&source);
}
static void *cancel_constructor(void *argument)
{
 struct effect_cancel *c=argument;
 CHECK(pthread_mutex_trylock(&owner.update_lock)==EBUSY);
 atomic_fetch_add(&c->constructor_started,1);
 errno=0;c->constructor_file=rt_function_view_create(&owner,cancel_constructor_callback,c);
 c->constructor_error=errno;return NULL;
}
static void *cancel_final_recovery(void *argument)
{
 (void)argument;CHECK(!rt_function_view_recover(&owner));return NULL;
}
static void cancel_case(int existing,int incoming,unsigned version,unsigned program,unsigned flags)
{
 unsigned count=fd_count();char before[2048],after[2048];selector_snapshot(before,sizeof(before));
 struct effect_cancel c={.update_result={-1,EINPROGRESS},.effect={.mode=3,.flags=flags,.offset=49152+4096*group+1024*phase+64*flags,.active=1,.candidate=-1},.incoming=incoming,.constructor_file=-1};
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
  CHECK(read(e->data[0],history,1)==1&&history[0]=='A');
  CHECK(write(e->data[1],"uv",2)==2);close(e->data[1]);ready='a';CHECK(write(e->ack[1],&ready,1)==1);
  CHECK(read(e->gate[0],&ready,1)==1&&ready=='g');unsigned used=5;char extra;
  transfer(e->data[0],history+1,4,0);
  CHECK(read(e->data[0],&extra,1)==0&&!memcmp(history,"AuvBC",5));
  CHECK(e->old->accepted==3&&e->old->delivered==1&&e->aliases[0][0]=='Z'&&e->aliases[1][0]=='Z');
  CHECK(write(e->output[1],history,used)==(ssize_t)used);_exit(0);
 }
 close(e->data[0]);close(e->ack[1]);close(e->gate[0]);close(e->output[1]);
 char ready;CHECK(read(e->ack[0],&ready,1)==1&&ready=='r');effect_wait_sleep(child);
 for(unsigned stage=1;stage<=2;++stage){
  if(stage==2){int previous;CHECK(!rt_function_view_lock_owner(&owner,&previous));
   e->repair=1;e->next->reserved=1;c.recovering=1;rt_function_view_unlock(&owner,previous);}
  pthread_t updating,waiting;CHECK(!pthread_create(&updating,NULL,cancel_updater,&c));
  cancel_wait(&c.stage,stage);
  CHECK(pthread_mutex_trylock(&owner.update_lock)==EBUSY&&e->inverse_calls==stage&&e->cursor==stage);
  /* Existing operations stay usable while the cold inverse owns the lock. */
  check_policy(existing,version,program,flags,0,"factory-cancel-pending");
  CHECK(!pthread_create(&waiting,NULL,cancel_constructor,&c));cancel_wait(&c.constructor_started,stage);
  CHECK(!atomic_load(&c.constructor_called));
  CHECK(!pthread_cancel(updating));atomic_store(&c.release,stage);
  void *result=NULL;CHECK(!pthread_join(updating,&result)&&result==PTHREAD_CANCELED);
  CHECK(!pthread_join(waiting,NULL)&&c.constructor_file==-1&&c.constructor_error==EOWNERDEAD);
  CHECK(c.cleanup_checks==stage&&e->inverse_calls==stage&&owner.recover_effect==cancel_inverse);
  effect_wait_sleep(child);
  printf("factory-cancel-pending-state,%u,%u,%u,%u,%u,%d,1\n",group,phase,flags,stage,e->cursor,owner.effect_error);
 }
 int previous;CHECK(!rt_function_view_lock_owner(&owner,&previous));e->next->reserved=0;rt_function_view_unlock(&owner,previous);
 pthread_t recovering,waiting;CHECK(!pthread_create(&recovering,NULL,cancel_final_recovery,&c));cancel_wait(&c.stage,3);
 CHECK(e->active==1&&e->candidate==-1&&e->inverse_calls==3&&owner.recover_effect==cancel_inverse);
 CHECK(!pthread_create(&waiting,NULL,cancel_constructor,&c));cancel_wait(&c.constructor_started,3);
 CHECK(!atomic_load(&c.constructor_called));atomic_store(&c.release,3);
 CHECK(!pthread_join(recovering,NULL)&&!pthread_join(waiting,NULL));
 CHECK(c.constructor_file>=0&&atomic_load(&c.constructor_called)==1);
 selector_snapshot(after,sizeof(after));CHECK(!strcmp(before,after)&&fcntl(PP_PROCESS_VIEW_FD,F_GETFD)==(int)flags);
 CHECK(owner.recovery_fd==-1&&!owner.recover_effect&&!owner.recover_argument&&!owner.effect_error&&!owner.restore_error);
 CHECK(e->old->accepted==3&&e->old->delivered==1);
 check_policy(existing,version,program,flags,0,"factory-cancel-restored");
 check_policy(c.constructor_file,version,program,flags,1,"factory-cancel-restored");CHECK(!close(c.constructor_file));
 CHECK(!rt_function_view_recover(&owner)&&e->inverse_calls==3);
 CHECK(write(e->gate[1],"g",1)==1&&!close(e->data[1]));char history[16];
 CHECK(read(e->output[0],history,sizeof(history))==5&&!memcmp(history,"AuvBC",5));
 int status;CHECK(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status));e->old->delivered=3;
 CHECK(((struct rt_effect_old*)(e->aliases[1]+e->offset))->accepted==3&&((struct rt_effect_old*)(e->aliases[1]+e->offset))->delivered==3);
 CHECK(!close(e->ack[0])&&!close(e->gate[1])&&!close(e->output[0]));
 for(unsigned i=0;i<2;++i)CHECK(!munmap(e->aliases[i],65536));CHECK(!close(alias)&&fd_count()==count);
 printf("factory-cancel-case,%u,%u,%u,%u,2,2,3,2,3,3,5,AuvBC,1\n",group,phase,flags,version);
}
static void cancel_updates(int existing,int incoming,unsigned version,unsigned program)
{
 int flags=fcntl(PP_PROCESS_VIEW_FD,F_GETFD);CHECK(flags>=0);
 for(unsigned f=0;f<2;++f){CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,f));cancel_case(existing,incoming,version,program,f);}
 CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,flags));
}
#endif
