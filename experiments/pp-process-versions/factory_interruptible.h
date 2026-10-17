/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef PP_FACTORY_INTERRUPTIBLE_H
#define PP_FACTORY_INTERRUPTIBLE_H
/* Native stimulus: only apply is interruptible. Source-specific progress and
 * alias membership are supplied; storage outlives the interrupted updater. */
struct factory_interrupt {
 struct factory_effect effect;
 struct rt_function_view_result result;
 atomic_uint entered,tid;
 unsigned route,asynchronous,cleanups;
 int resume[2],incoming;
};
static int interrupt_apply(void *argument)
{
 struct factory_interrupt *c=argument;struct factory_effect *e=&c->effect;++e->entered;
 e->candidate=construct(&source);CHECK(e->candidate>=0);
 for(unsigned i=0;i<2;++i){e->candidate_aliases[i]=mmap(NULL,65536,PROT_READ|PROT_WRITE,MAP_SHARED,e->candidate,0);CHECK(e->candidate_aliases[i]!=MAP_FAILED);}
 CHECK(!rt_migrate_forward(e->old,e->next));e->active=2;effect_emit(e);
 atomic_store(&c->entered,1);char go;CHECK(read(c->resume[0],&go,1)==1&&go=='g');
 if(c->route==2)pthread_exit((void*)0x1234);
 errno=ECANCELED;return -1;
}
static void interrupt_cleanup(void *argument)
{
 struct factory_interrupt *c=argument;struct factory_effect *e=&c->effect;
 int previous;CHECK(!pthread_setcancelstate(PTHREAD_CANCEL_DISABLE,&previous));
 CHECK(!rt_function_view_lock_owner(&owner,&previous));
 CHECK(owner.recovery_fd>=0&&fcntl(owner.recovery_fd,F_GETFD)==FD_CLOEXEC);
 CHECK(owner.recover_effect==effect_inverse&&owner.recover_argument==c);
 CHECK(owner.apply_error==ECANCELED&&!owner.restore_error);
 CHECK(e->active==2&&e->candidate>=0&&e->next->accepted==3&&e->next->delivered==1);
 CHECK(e->inverse_calls==!c->route&&e->cursor==!c->route);
 CHECK(owner.effect_error==(c->route?0:EINVAL));
 CHECK(c->result.value==-1&&c->result.error==(c->route?ECANCELED:EINVAL));
 ++c->cleanups;rt_function_view_unlock(&owner,previous);
}
static void *interrupt_thread(void *argument)
{
 struct factory_interrupt *c=argument;
 CHECK(!pthread_setcanceltype(c->asynchronous?PTHREAD_CANCEL_ASYNCHRONOUS:PTHREAD_CANCEL_DEFERRED,NULL));
 pthread_cleanup_push(interrupt_cleanup,c);
 atomic_store(&c->tid,syscall(SYS_gettid));
 if(c->route)rt_function_view_update_effects_interruptible(&owner,c->incoming,interrupt_apply,effect_inverse,c,&c->result);
 else rt_function_view_update_effects_delivered(&owner,c->incoming,interrupt_apply,effect_inverse,c,&c->result);
 pthread_testcancel();CHECK(0);
 pthread_cleanup_pop(0);return NULL;
}
static void interrupt_wait_read(struct factory_interrupt *c)
{
 cancel_wait(&c->entered,1);char path[100];snprintf(path,sizeof(path),"/proc/self/task/%u/syscall",atomic_load(&c->tid));
 for(unsigned n=0;n<3000;++n){FILE *f=fopen(path,"r");CHECK(f);char line[256];CHECK(fgets(line,sizeof(line),f));fclose(f);
  long call=-1;unsigned long fd=~0UL;if(sscanf(line,"%ld %lx",&call,&fd)==2&&call==SYS_read&&fd==(unsigned)c->resume[0])return;usleep(1000);}
 CHECK(0);
}
static void interrupt_case(int existing,int incoming,unsigned version,unsigned program,unsigned flags,unsigned asynchronous,unsigned route)
{
 unsigned count=fd_count();char before[2048],after[2048];selector_snapshot(before,sizeof(before));
 struct factory_interrupt c={.result={-1,EINPROGRESS},.route=route,.asynchronous=asynchronous,.incoming=incoming,
  .effect={.mode=3,.flags=flags,.offset=57344+2048*group+1024*phase+512*flags+256*asynchronous+64*route,.active=1,.candidate=-1}};
 struct factory_effect *e=&c.effect;CHECK(!getrlimit(RLIMIT_NOFILE,&e->original_limit));
 int alias=dup(existing);CHECK(alias>=0);
 for(unsigned i=0;i<2;++i){e->aliases[i]=mmap(NULL,65536,PROT_READ|PROT_WRITE,MAP_SHARED,i?alias:existing,0);CHECK(e->aliases[i]!=MAP_FAILED);}
 e->old=(struct rt_effect_old*)(e->aliases[0]+e->offset);e->next=(struct rt_effect_new*)(e->aliases[0]+e->offset+16);memset(e->old,0,16);memset(e->next,0,24);
 CHECK(!pipe(e->data)&&!pipe(e->ack)&&!pipe(e->gate)&&!pipe(e->output)&&!pipe(c.resume));
 pid_t child=fork();CHECK(child>=0);
 if(!child){
  close(e->ack[0]);close(e->gate[1]);close(e->output[0]);char history[16],ready='r';CHECK(write(e->ack[1],&ready,1)==1);
  CHECK(read(e->data[0],history,1)==1&&history[0]=='A');CHECK(write(e->data[1],"uv",2)==2);close(e->data[1]);ready='a';CHECK(write(e->ack[1],&ready,1)==1);
  CHECK(read(e->gate[0],&ready,1)==1&&ready=='g');transfer(e->data[0],history+1,4,0);char extra;
  CHECK(read(e->data[0],&extra,1)==0&&!memcmp(history,"AuvBC",5)&&e->old->accepted==3&&e->old->delivered==1);
  CHECK(e->aliases[0][0]=='Z'&&e->aliases[1][0]=='Z'&&write(e->output[1],history,5)==5);_exit(0);
 }
 close(e->data[0]);close(e->ack[1]);close(e->gate[0]);close(e->output[1]);char ready;
 CHECK(read(e->ack[0],&ready,1)==1&&ready=='r');effect_wait_sleep(child);
 pthread_t thread;CHECK(!pthread_create(&thread,NULL,interrupt_thread,&c));interrupt_wait_read(&c);
 CHECK(pthread_mutex_trylock(&owner.update_lock)==EBUSY);
 unsigned unblocked=0;
 if(route==2)CHECK(write(c.resume[1],"g",1)==1);
 else{
  CHECK(!pthread_cancel(thread));
  if(!route){void *result=NULL;CHECK(pthread_tryjoin_np(thread,&result)==EBUSY&&!c.cleanups);unblocked=1;CHECK(write(c.resume[1],"g",1)==1);}
 }
 void *result=NULL;int joined=pthread_join(thread,&result);
 printf("factory-interrupt-join,%u,%u,%u,%u,%u,%d,%ld,%u\n",group,phase,flags,asynchronous,route,joined,(long)result,c.cleanups);
 CHECK(!joined&&result==(route==2?(void*)0x1234:PTHREAD_CANCELED)&&c.cleanups==1);
 CHECK(owner.recover_effect==effect_inverse&&owner.recover_argument==&c);
 int initial_calls=e->inverse_calls,initial_cursor=e->cursor,initial_error=c.result.error;
 struct rt_function_view_result refused={-1,EINPROGRESS};int entered=e->entered;
 errno=0;CHECK(rt_function_view_create(&owner,effect_blocked_constructor,e)==-1&&errno==EOWNERDEAD&&e->entered==entered);
 errno=0;CHECK(rt_function_view_update_effects_interruptible_prepared(&owner,effect_blocked_prepare,e,unchanged,effect_inverse,&c,&refused)==-1&&errno==EOWNERDEAD&&e->entered==entered&&refused.error==EOWNERDEAD);
 check_policy(existing,version,program,flags,0,"factory-interrupt-pending");
 errno=0;CHECK(rt_function_view_recover(&owner)==-1&&errno==EINVAL&&e->cursor==1);
 e->repair=1;e->next->reserved=1;errno=0;CHECK(rt_function_view_recover(&owner)==-1&&errno==ERANGE&&e->cursor==2&&e->active==2);
 e->next->reserved=0;struct rlimit limit=e->original_limit;limit.rlim_cur=PP_PROCESS_VIEW_FD;CHECK(!setrlimit(RLIMIT_NOFILE,&limit));
 errno=0;CHECK(rt_function_view_recover(&owner)==-1&&errno==EBADF&&e->active==1&&e->candidate==-1&&!owner.recover_effect&&!owner.recover_argument&&owner.recovery_fd>=0);
 CHECK(!setrlimit(RLIMIT_NOFILE,&e->original_limit)&&!rt_function_view_recover(&owner)&&!rt_function_view_recover(&owner));
 CHECK(e->inverse_calls==(route?3:4)&&e->old->accepted==3&&e->old->delivered==1);
 selector_snapshot(after,sizeof(after));CHECK(!strcmp(before,after)&&fcntl(PP_PROCESS_VIEW_FD,F_GETFD)==(int)flags);
 int fresh=rt_function_view_create(&owner,construct,&source);CHECK(fresh>=0);check_policy(fresh,version,program,flags,1,"factory-interrupt-restored");CHECK(!close(fresh));
 CHECK(write(e->gate[1],"g",1)==1&&!close(e->data[1]));char history[16];CHECK(read(e->output[0],history,sizeof(history))==5&&!memcmp(history,"AuvBC",5));
 int status;CHECK(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status));e->old->delivered=3;
 CHECK(((struct rt_effect_old*)(e->aliases[1]+e->offset))->accepted==3&&((struct rt_effect_old*)(e->aliases[1]+e->offset))->delivered==3);
 CHECK(!close(e->ack[0])&&!close(e->gate[1])&&!close(e->output[0])&&!close(c.resume[0])&&!close(c.resume[1]));
 for(unsigned i=0;i<2;++i)CHECK(!munmap(e->aliases[i],65536));CHECK(!close(alias)&&fd_count()==count);
 printf("factory-interrupt-case,%u,%u,%u,%u,%u,%u,%d,%d,%d,%u,3,3,5,AuvBC,1\n",group,phase,flags,asynchronous,route,unblocked,initial_error,initial_calls,initial_cursor,e->inverse_calls);
}
struct interrupt_control {unsigned prepared,applied,inverted;int failure;};
static int interrupt_control_prepare(int selected,void *argument)
{(void)selected;struct interrupt_control *c=argument;++c->prepared;errno=EAGAIN;return -1;}
static int interrupt_control_apply(void *argument)
{struct interrupt_control *c=argument;++c->applied;if(c->failure){errno=EIO;return -1;}return 17;}
static int interrupt_control_inverse(void *argument)
{struct interrupt_control *c=argument;++c->inverted;return 0;}
static void interrupt_controls(int incoming)
{
 unsigned count=fd_count();char before[2048],after[2048];selector_snapshot(before,sizeof(before));
 int previous=fcntl(PP_PROCESS_VIEW_FD,F_DUPFD_CLOEXEC,0);CHECK(previous>=0);
 int original_type;CHECK(!pthread_setcanceltype(PTHREAD_CANCEL_ASYNCHRONOUS,&original_type));
 struct interrupt_control c={0};struct rt_function_view_result result={-1,EINPROGRESS};errno=0;
 CHECK(rt_function_view_update_effects_interruptible(&owner,incoming,interrupt_control_apply,NULL,&c,&result)==-1&&errno==EINVAL&&!c.applied);
 errno=0;CHECK(rt_function_view_update_effects_interruptible(&owner,incoming,interrupt_control_apply,interrupt_control_inverse,&c,NULL)==-1&&errno==EINVAL&&!c.applied);
 errno=0;CHECK(rt_function_view_update_effects_interruptible_prepared(&owner,interrupt_control_prepare,&c,interrupt_control_apply,interrupt_control_inverse,&c,&result)==-1&&errno==EAGAIN&&result.error==EAGAIN&&c.prepared==1&&!c.applied&&!c.inverted);
 c.failure=1;errno=0;CHECK(rt_function_view_update_effects_interruptible(&owner,incoming,interrupt_control_apply,interrupt_control_inverse,&c,&result)==-1&&errno==EIO&&result.error==EIO&&c.applied==1&&c.inverted==1);
 c.failure=0;errno=E2BIG;CHECK(rt_function_view_update_effects_interruptible(&owner,incoming,interrupt_control_apply,interrupt_control_inverse,&c,&result)==17&&result.value==17&&!result.error&&c.applied==2&&c.inverted==1);
 int original_state,observed_state,observed_type;CHECK(!pthread_setcancelstate(PTHREAD_CANCEL_DISABLE,&original_state));
 CHECK(rt_function_view_update_effects_interruptible(&owner,incoming,interrupt_control_apply,interrupt_control_inverse,&c,&result)==17&&result.value==17&&!result.error&&c.applied==3&&c.inverted==1);
 CHECK(!pthread_setcancelstate(original_state,&observed_state)&&observed_state==PTHREAD_CANCEL_DISABLE);
 CHECK(!pthread_setcanceltype(original_type,&observed_type)&&observed_type==PTHREAD_CANCEL_ASYNCHRONOUS);
 CHECK(owner.recovery_fd==-1&&!owner.recover_effect&&!owner.recover_argument&&!rt_function_view_update(&owner,previous,unchanged,NULL));
 CHECK(!close(previous));selector_snapshot(after,sizeof(after));CHECK(!strcmp(before,after)&&fd_count()==count);
 printf("factory-interrupt-controls,%u,%u,2,1,1,2,17,1,1,1\n",group,phase);
}
static void interrupt_updates(int existing,int incoming,unsigned version,unsigned program)
{
 int flags=fcntl(PP_PROCESS_VIEW_FD,F_GETFD);CHECK(flags>=0);interrupt_controls(incoming);
 for(unsigned f=0;f<2;++f){CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,f));for(unsigned a=0;a<2;++a)for(unsigned route=0;route<3;++route)interrupt_case(existing,incoming,version,program,f,a,route);}
 CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,flags));
}
#endif
