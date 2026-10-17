/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef PP_FACTORY_UPDATE_DELIVERY_H
#define PP_FACTORY_UPDATE_DELIVERY_H
/* Native cold-owner stimulus. audit_fd lets the control explicitly reap an
 * undisclosed apply result;that diagnostic is not API result delivery. */
struct update_delivery {
 atomic_uint started,ready,release;
 struct rt_function_view_result result;
 unsigned mode,asynchronous,prepared,applied,cleanup;
 int incoming,audit_fd;
};
static void update_delivery_pause(struct update_delivery *c)
{
 int previous;CHECK(!pthread_setcancelstate(PTHREAD_CANCEL_DISABLE,&previous)&&previous==PTHREAD_CANCEL_DISABLE);
 atomic_store(&c->ready,1);cancel_wait(&c->release,1);
}
static int update_delivery_prepare(int selected,void *argument)
{
 (void)selected;struct update_delivery *c=argument;++c->prepared;
 if(c->mode==2){update_delivery_pause(c);errno=EAGAIN;return -1;}
 return fcntl(c->incoming,F_DUPFD_CLOEXEC,0);
}
static int update_delivery_apply(void *argument)
{
 struct update_delivery *c=argument;++c->applied;
 c->audit_fd=construct(&source);CHECK(c->audit_fd>=0);
 if(c->mode==1)CHECK(!close(c->audit_fd));
 update_delivery_pause(c);errno=c->mode==1?EIO:EUCLEAN;
 return c->mode==1?-1:c->audit_fd;
}
static void update_delivery_cleanup(void *argument)
{
 struct update_delivery *c=argument;int previous;
 CHECK(!rt_function_view_lock_owner(&owner,&previous));
 if(c->mode==3)CHECK(owner.recovery_fd>=0||owner.recover_effect);
 else CHECK(owner.recovery_fd==-1&&!owner.recover_effect);
#ifdef RT_FUNCTION_VIEW_UPDATE_RESULT_DELIVERY
 CHECK(c->result.value==(c->mode?-1:c->audit_fd));
 CHECK(c->result.error==(c->mode==3?EOWNERDEAD:c->mode==2?EAGAIN:c->mode==1?EIO:0));
#else
 CHECK(c->result.value==-1&&c->result.error==EINPROGRESS);
#endif
 ++c->cleanup;rt_function_view_unlock(&owner,previous);
}
static void *update_delivery_thread(void *argument)
{
 struct update_delivery *c=argument;
 CHECK(!pthread_setcanceltype(c->asynchronous?PTHREAD_CANCEL_ASYNCHRONOUS:PTHREAD_CANCEL_DEFERRED,NULL));
 pthread_cleanup_push(update_delivery_cleanup,c);
 atomic_store(&c->started,1);
 int result,error;
#ifdef RT_FUNCTION_VIEW_UPDATE_RESULT_DELIVERY
 result=rt_function_view_update_prepared_delivered(&owner,update_delivery_prepare,c,update_delivery_apply,c,&c->result);
#else
 result=rt_function_view_update_prepared(&owner,update_delivery_prepare,c,update_delivery_apply,c);
#endif
 error=errno;pthread_testcancel();
 c->result.value=result;c->result.error=result<0?error:0;CHECK(0);
 pthread_cleanup_pop(0);return NULL;
}
static void update_delivery_pending(int incoming,unsigned flags,unsigned mode)
{
 struct update_delivery c={.result={-1,EINPROGRESS},.mode=3,.incoming=incoming,.audit_fd=-1};
 int previous;CHECK(!rt_function_view_lock_owner(&owner,&previous));
 CHECK(owner.recovery_fd>=0||owner.recover_effect);
 pthread_t thread;CHECK(!pthread_create(&thread,NULL,update_delivery_thread,&c));cancel_wait(&c.started,1);
 // Deferred cancellation cannot interrupt mutex acquisition. The pending
 // request reaches the API's unlock after it observes the real recovery gate.
 CHECK(!pthread_cancel(thread));rt_function_view_unlock(&owner,previous);
 void *value=NULL;CHECK(!pthread_join(thread,&value)&&value==PTHREAD_CANCELED&&c.cleanup==1&&!c.prepared&&!c.applied);
 printf("factory-update-pending,%u,%u,%u,%u,%d,%d,%u,1\n",group,phase,flags,mode,c.result.value,c.result.error,c.cleanup);
}
static void update_delivery_case(int incoming,unsigned version,unsigned flags,unsigned mode,unsigned asynchronous)
{
 unsigned count=fd_count();char before[2048],after[2048];selector_snapshot(before,sizeof(before));
 int saved=fcntl(PP_PROCESS_VIEW_FD,F_DUPFD_CLOEXEC,0);CHECK(saved>=0);
 struct update_delivery c={.result={-1,EINPROGRESS},.mode=mode,.asynchronous=asynchronous,.incoming=incoming,.audit_fd=-1};
 pthread_t thread;CHECK(!pthread_create(&thread,NULL,update_delivery_thread,&c));cancel_wait(&c.ready,1);
 CHECK(pthread_mutex_trylock(&owner.update_lock)==EBUSY&&c.prepared==1&&c.applied==(mode!=2));
 CHECK(!pthread_cancel(thread));atomic_store(&c.release,1);
 void *value=NULL;CHECK(!pthread_join(thread,&value)&&value==PTHREAD_CANCELED&&c.cleanup==1);
 unsigned delivered=0,unclaimed=0;
#ifdef RT_FUNCTION_VIEW_UPDATE_RESULT_DELIVERY
 delivered=1;
#else
 unclaimed=!mode;
#endif
 selector_snapshot(after,sizeof(after));CHECK((strcmp(before,after)!=0)==!mode&&fcntl(PP_PROCESS_VIEW_FD,F_GETFD)==(int)flags);
 if(!mode)CHECK(!rt_function_view_update(&owner,saved,unchanged,NULL));
 CHECK(!close(saved));selector_snapshot(after,sizeof(after));CHECK(!strcmp(before,after));
 if(!mode){
  CHECK(fd_count()==count+1&&fcntl(c.audit_fd,F_GETFD)==FD_CLOEXEC);
  int file=delivered?c.result.value:c.audit_fd;unsigned generation=0;
  unsigned program=description(file,memory_id,&generation);CHECK(generation==3-version);
  // The returned object retains its newly acquired operations after the
  // process selector has already been restored to its original version.
  check_policy(file,generation,program,flags,0,"factory-update-result");CHECK(!close(file));
 }else if(c.audit_fd>=0){errno=0;CHECK(fcntl(c.audit_fd,F_GETFD)==-1&&errno==EBADF);}
 CHECK(fd_count()==count&&!rt_function_view_recover(&owner));
 printf("factory-update-delivery,%u,%u,%u,%u,%u,%u,%u,%u,%d,%u,%u,%u,1,1\n",group,phase,flags,mode,asynchronous,version,delivered,unclaimed,c.result.error,c.prepared,c.applied,c.cleanup);
}
static void update_delivery_updates(int incoming,unsigned version)
{
 int original=fcntl(PP_PROCESS_VIEW_FD,F_GETFD);CHECK(original>=0);
#ifdef RT_FUNCTION_VIEW_UPDATE_RESULT_DELIVERY
 struct update_delivery c={0};errno=0;
 CHECK(rt_function_view_update_prepared_delivered(&owner,update_delivery_prepare,&c,update_delivery_apply,&c,NULL)==-1&&errno==EINVAL&&!c.prepared);
 printf("factory-update-null,%u,%u,1\n",group,phase);
#endif
 for(unsigned f=0;f<2;++f){CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,f));
  for(unsigned mode=0;mode<3;++mode)for(unsigned a=0;a<2;++a)update_delivery_case(incoming,version,f,mode,a);}
 CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,original));
}
#endif
