/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef PP_FACTORY_DELIVERY_H
#define PP_FACTORY_DELIVERY_H
#ifndef RT_FUNCTION_VIEW_RESULT_DELIVERY
struct rt_function_view_result {int value,error;};
#endif
/* The main thread owns delivery storage. audit_fd exists only to inspect and
 * manually reap a return-only control's undisclosed result; it is not API
 * delivery and earns no ownership-transfer credit. */
struct factory_delivery {
 atomic_uint ready, release;
 struct rt_function_view_result result;
 unsigned mode, asynchronous, cleanup, entered;
 int audit_fd;
};
static int delivery_construct(void *argument)
{
 struct factory_delivery *c=argument;int previous;
 CHECK(!pthread_setcancelstate(PTHREAD_CANCEL_DISABLE,&previous)&&previous==PTHREAD_CANCEL_DISABLE);
 ++c->entered;c->audit_fd=construct(&source);CHECK(c->audit_fd>=0);
 if(c->mode)CHECK(!close(c->audit_fd));
 atomic_store(&c->ready,1);cancel_wait(&c->release,1);
 errno=c->mode?EIO:EUCLEAN;return c->mode?-1:c->audit_fd;
}
static void delivery_cleanup(void *argument)
{
 struct factory_delivery *c=argument;int previous;
 CHECK(!rt_function_view_lock_owner(&owner,&previous));
 CHECK(owner.recovery_fd==-1&&!owner.recover_effect);
#ifdef RT_FUNCTION_VIEW_RESULT_DELIVERY
 CHECK(c->result.value==(c->mode?-1:c->audit_fd)&&c->result.error==(c->mode?EIO:0));
#else
 CHECK(c->result.value==-1&&c->result.error==EINPROGRESS);
#endif
 ++c->cleanup;rt_function_view_unlock(&owner,previous);
}
static void *delivery_thread(void *argument)
{
 struct factory_delivery *c=argument;
 CHECK(!pthread_setcanceltype(c->asynchronous?PTHREAD_CANCEL_ASYNCHRONOUS:PTHREAD_CANCEL_DEFERRED,NULL));
 pthread_cleanup_push(delivery_cleanup,c);
 int result,error;
#ifdef RT_FUNCTION_VIEW_RESULT_DELIVERY
 result=rt_function_view_create_delivered(&owner,delivery_construct,c,&c->result);
#else
 result=rt_function_view_create(&owner,delivery_construct,c);
#endif
 error=errno;pthread_testcancel();
 /* A pending cancellation prevents this ordinary caller-side handoff. */
 c->result.value=result;c->result.error=result<0?error:0;CHECK(0);
 pthread_cleanup_pop(0);return NULL;
}
static void delivery_case(unsigned version,unsigned program,unsigned flags,unsigned mode,unsigned asynchronous)
{
 unsigned count=fd_count();char before[2048],after[2048];selector_snapshot(before,sizeof(before));
 struct factory_delivery c={.result={-1,EINPROGRESS},.mode=mode,.asynchronous=asynchronous,.audit_fd=-1};
 pthread_t thread;CHECK(!pthread_create(&thread,NULL,delivery_thread,&c));cancel_wait(&c.ready,1);
 CHECK(pthread_mutex_trylock(&owner.update_lock)==EBUSY&&c.entered==1);
 CHECK(!pthread_cancel(thread));atomic_store(&c.release,1);
 void *value=NULL;CHECK(!pthread_join(thread,&value)&&value==PTHREAD_CANCELED&&c.cleanup==1);
 unsigned delivered=0,unclaimed=0;
#ifdef RT_FUNCTION_VIEW_RESULT_DELIVERY
 CHECK(c.result.value==(mode?-1:c.audit_fd)&&c.result.error==(mode?EIO:0));delivered=1;
#else
 CHECK(c.result.value==-1&&c.result.error==EINPROGRESS);unclaimed=!mode;
#endif
 selector_snapshot(after,sizeof(after));CHECK(!strcmp(before,after)&&fcntl(PP_PROCESS_VIEW_FD,F_GETFD)==(int)flags);
 if(!mode){
  CHECK(fd_count()==count+1&&fcntl(c.audit_fd,F_GETFD)==FD_CLOEXEC);
  /* Control needs an explicit manual reap/transfer. The new API obtains this
   * descriptor from its persistent result, even after the thread has exited. */
  int file=delivered?c.result.value:c.audit_fd;CHECK(file>=0);
  check_policy(file,version,program,flags,0,"factory-delivery-parent");
  int alias=dup(file),gate[2];CHECK(alias>=0&&!pipe(gate));pid_t child=fork();CHECK(child>=0);
  if(!child){
   close(gate[1]);close(file);char ready;CHECK(read(gate[0],&ready,1)==1&&ready=='g');close(gate[0]);
   check_policy(alias,version,program,flags,1,"factory-delivery-child");CHECK(!close(alias));_exit(0);
  }
  CHECK(!close(gate[0])&&!close(file)&&!close(alias));
  CHECK(write(gate[1],"g",1)==1&&!close(gate[1]));int status;
  CHECK(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status));
 }else{errno=0;CHECK(fcntl(c.audit_fd,F_GETFD)==-1&&errno==EBADF);}
 CHECK(fd_count()==count&&!rt_function_view_recover(&owner));
 printf("factory-delivery-case,%u,%u,%u,%u,%u,%u,%u,%u,%d,%u,1,1,1\n",group,phase,flags,mode,asynchronous,version,delivered,unclaimed,c.result.error,c.cleanup);
}
static void delivery_updates(unsigned version,unsigned program)
{
 int original_flags=fcntl(PP_PROCESS_VIEW_FD,F_GETFD);CHECK(original_flags>=0);
#ifdef RT_FUNCTION_VIEW_RESULT_DELIVERY
 struct factory_delivery c={0};errno=0;
 CHECK(rt_function_view_create_delivered(&owner,delivery_construct,&c,NULL)==-1&&errno==EINVAL&&!c.entered);
 printf("factory-delivery-null,%u,%u,1\n",group,phase);
#endif
 for(unsigned flags=0;flags<2;++flags){CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,flags));
  for(unsigned mode=0;mode<2;++mode)for(unsigned asynchronous=0;asynchronous<2;++asynchronous)
   delivery_case(version,program,flags,mode,asynchronous);}
 CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,original_flags));
}
#endif
