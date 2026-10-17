/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef PP_FACTORY_EFFECT_COMMIT_H
#define PP_FACTORY_EFFECT_COMMIT_H
#include "../rt-live/function_view_effect.h"
/* Native bootstrap stimulus. audit_tail is diagnostic only: neither inverse
 * nor replay reads it. Only the delivered result enters source progress. */
struct factory_effect_commit {
 struct factory_effect effect;
 struct rt_function_view_result update_result;
 struct rt_function_view_effect_result tail_result;
 atomic_uint entered,tid;
 unsigned protected_result,asynchronous,cleanups;
 long audit_tail;
 int incoming,gate[2];
};
static long commit_tail(void *argument)
{
 struct factory_effect_commit *c=argument;
 long result=write(c->effect.data[1],"BC",2);CHECK(result==2);c->audit_tail=result;
 atomic_store(&c->entered,1);char go;CHECK(read(c->gate[0],&go,1)==1&&go=='g');
 return result;
}
static int commit_apply(void *argument)
{
 struct factory_effect_commit *c=argument;struct factory_effect *e=&c->effect;++e->entered;
 e->candidate=construct(&source);CHECK(e->candidate>=0);
 for(unsigned i=0;i<2;++i){e->candidate_aliases[i]=mmap(NULL,65536,PROT_READ|PROT_WRITE,MAP_SHARED,e->candidate,0);CHECK(e->candidate_aliases[i]!=MAP_FAILED);}
 CHECK(!rt_migrate_forward(e->old,e->next));e->active=2;
 CHECK(write(e->data[1],"A",1)==1);effect_set_progress(e,1,0);char ack;
 CHECK(read(e->ack[0],&ack,1)==1&&ack=='a');effect_set_progress(e,1,1);
 long result;
 if(c->protected_result)result=rt_function_view_effect_delivered(commit_tail,c,&c->tail_result);
 else{result=commit_tail(c);c->tail_result=(struct rt_function_view_effect_result){result,result<0?errno:0};}
 /* Queue cancellation before the operation's return,then ensure it wins before
  * this later aggregate update. The inverse must consume the retained receipt. */
 pthread_testcancel();CHECK(result==2);effect_set_progress(e,3,1);errno=ECANCELED;return -1;
}
static int commit_inverse(void *argument)
{
 struct factory_effect_commit *c=argument;
 if(c->tail_result.error==0){CHECK(c->tail_result.value==2);effect_set_progress(&c->effect,3,1);}
 return effect_inverse(&c->effect);
}
static void commit_cleanup(void *argument)
{
 struct factory_effect_commit *c=argument;struct factory_effect *e=&c->effect;
 int previous;CHECK(!rt_function_view_lock_owner(&owner,&previous));
 CHECK(owner.recovery_fd>=0&&owner.recover_effect==commit_inverse&&owner.recover_argument==c&&owner.apply_error==ECANCELED&&!owner.effect_error&&!owner.restore_error);
 CHECK(c->update_result.value==-1&&c->update_result.error==ECANCELED&&e->active==2&&e->cursor==0&&!e->inverse_calls);
 CHECK(c->tail_result.value==(c->protected_result?2:-1)&&c->tail_result.error==(c->protected_result?0:EINPROGRESS));
 CHECK(e->next->accepted==1&&e->next->delivered==1&&c->audit_tail==2);++c->cleanups;
 rt_function_view_unlock(&owner,previous);
}
static void *commit_thread(void *argument)
{
 struct factory_effect_commit *c=argument;CHECK(!pthread_setcanceltype(c->asynchronous?PTHREAD_CANCEL_ASYNCHRONOUS:PTHREAD_CANCEL_DEFERRED,NULL));
 pthread_cleanup_push(commit_cleanup,c);atomic_store(&c->tid,syscall(SYS_gettid));
 rt_function_view_update_effects_interruptible(&owner,c->incoming,commit_apply,commit_inverse,c,&c->update_result);
 pthread_testcancel();CHECK(0);pthread_cleanup_pop(0);return NULL;
}
static void commit_wait_read(struct factory_effect_commit *c)
{
 cancel_wait(&c->entered,1);char path[100];snprintf(path,sizeof(path),"/proc/self/task/%u/syscall",atomic_load(&c->tid));
 for(unsigned n=0;n<3000;++n){FILE *f=fopen(path,"r");CHECK(f);char line[256];CHECK(fgets(line,sizeof(line),f));fclose(f);
  long call=-1;unsigned long fd=~0UL;if(sscanf(line,"%ld %lx",&call,&fd)==2&&call==SYS_read&&fd==(unsigned)c->gate[0])return;usleep(1000);}
 CHECK(0);
}
static void commit_case(int existing,int incoming,unsigned version,unsigned program,unsigned flags,unsigned asynchronous,unsigned protected_result)
{
 unsigned count=fd_count();char before[2048],after[2048];selector_snapshot(before,sizeof(before));
 struct factory_effect_commit c={.update_result={-1,EINPROGRESS},.tail_result={-1,EINPROGRESS},.protected_result=protected_result,.asynchronous=asynchronous,.incoming=incoming,
  .effect={.mode=3,.flags=flags,.offset=61440+1024*group+512*phase+256*flags+128*asynchronous+64*protected_result,.active=1,.candidate=-1}};
 struct factory_effect *e=&c.effect;CHECK(!getrlimit(RLIMIT_NOFILE,&e->original_limit));
 int alias=dup(existing);CHECK(alias>=0);for(unsigned i=0;i<2;++i){e->aliases[i]=mmap(NULL,65536,PROT_READ|PROT_WRITE,MAP_SHARED,i?alias:existing,0);CHECK(e->aliases[i]!=MAP_FAILED);}
 e->old=(struct rt_effect_old*)(e->aliases[0]+e->offset);e->next=(struct rt_effect_new*)(e->aliases[0]+e->offset+16);memset(e->old,0,16);memset(e->next,0,24);
 CHECK(!pipe(e->data)&&!pipe(e->ack)&&!pipe(e->gate)&&!pipe(e->output)&&!pipe(c.gate));pid_t child=fork();CHECK(child>=0);
 if(!child){
  close(e->ack[0]);close(e->gate[1]);close(e->output[0]);char history[16],ready='r';CHECK(write(e->ack[1],&ready,1)==1);
  CHECK(read(e->data[0],history,1)==1&&history[0]=='A');CHECK(write(e->data[1],"uv",2)==2);close(e->data[1]);ready='a';CHECK(write(e->ack[1],&ready,1)==1);
  CHECK(read(e->gate[0],&ready,1)==1&&ready=='g');unsigned used=1;ssize_t n;
  while((n=read(e->data[0],history+used,sizeof(history)-used))>0)used+=n;
  unsigned expected=protected_result?5:7;CHECK(n==0&&used==expected&&!memcmp(history,protected_result?"AuvBC":"AuvBCBC",expected));
  CHECK(e->old->accepted==3&&e->old->delivered==1&&e->aliases[0][0]=='Z'&&e->aliases[1][0]=='Z');CHECK(write(e->output[1],history,used)==(ssize_t)used);_exit(0);
 }
 close(e->data[0]);close(e->ack[1]);close(e->gate[0]);close(e->output[1]);char ready;CHECK(read(e->ack[0],&ready,1)==1&&ready=='r');effect_wait_sleep(child);
 pthread_t thread;CHECK(!pthread_create(&thread,NULL,commit_thread,&c));commit_wait_read(&c);CHECK(pthread_mutex_trylock(&owner.update_lock)==EBUSY);
 CHECK(!pthread_cancel(thread));
 if(protected_result){void *value=NULL;CHECK(pthread_tryjoin_np(thread,&value)==EBUSY&&!c.cleanups);CHECK(write(c.gate[1],"g",1)==1);}
 void *value=NULL;CHECK(!pthread_join(thread,&value)&&value==PTHREAD_CANCELED&&c.cleanups==1);
 unsigned projected=protected_result?3:1;int entered=e->entered;errno=0;
 CHECK(rt_function_view_create(&owner,effect_blocked_constructor,e)==-1&&errno==EOWNERDEAD&&e->entered==entered);
 check_policy(existing,version,program,flags,0,"factory-commit-pending");
 errno=0;CHECK(rt_function_view_recover(&owner)==-1&&errno==EINVAL&&e->cursor==1&&e->next->accepted==projected);
 e->repair=1;e->next->reserved=1;errno=0;CHECK(rt_function_view_recover(&owner)==-1&&errno==ERANGE&&e->cursor==2);
 e->next->reserved=0;struct rlimit limit=e->original_limit;limit.rlim_cur=PP_PROCESS_VIEW_FD;CHECK(!setrlimit(RLIMIT_NOFILE,&limit));
 errno=0;CHECK(rt_function_view_recover(&owner)==-1&&errno==EBADF&&e->active==1&&e->candidate==-1&&e->old->accepted==projected&&!owner.recover_effect&&!owner.recover_argument&&owner.recovery_fd>=0);
 CHECK(!setrlimit(RLIMIT_NOFILE,&e->original_limit)&&!rt_function_view_recover(&owner)&&!rt_function_view_recover(&owner)&&e->inverse_calls==3);
 /* Deliberately unsafe replay control:an absent result cannot establish that
  * the original effect did not happen. Only this control retries BC. */
 if(!protected_result){CHECK(write(e->data[1],"BC",2)==2);effect_set_progress(e,3,1);}
 selector_snapshot(after,sizeof(after));CHECK(!strcmp(before,after)&&fcntl(PP_PROCESS_VIEW_FD,F_GETFD)==(int)flags);
 int fresh=rt_function_view_create(&owner,construct,&source);CHECK(fresh>=0);check_policy(fresh,version,program,flags,1,"factory-commit-restored");CHECK(!close(fresh));
 CHECK(write(e->gate[1],"g",1)==1&&!close(e->data[1]));char history[16];ssize_t used=read(e->output[0],history,sizeof(history));CHECK(used==(protected_result?5:7)&&!memcmp(history,protected_result?"AuvBC":"AuvBCBC",used));
 int status;CHECK(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status));e->old->delivered=3;
 CHECK(((struct rt_effect_old*)(e->aliases[1]+e->offset))->accepted==3&&((struct rt_effect_old*)(e->aliases[1]+e->offset))->delivered==3);
 CHECK(!close(e->ack[0])&&!close(e->gate[1])&&!close(e->output[0])&&!close(c.gate[0])&&!close(c.gate[1]));for(unsigned i=0;i<2;++i)CHECK(!munmap(e->aliases[i],65536));CHECK(!close(alias)&&fd_count()==count);
 history[used]=0;printf("factory-commit-case,%u,%u,%u,%u,%u,%ld,%d,%u,%ld,%s,3,3,3,1\n",group,phase,flags,asynchronous,protected_result,c.tail_result.value,c.tail_result.error,projected,(long)used,history);
}
static long commit_control(void *argument)
{int *mode=argument;++*mode;if(*mode==1){errno=EIO;return -1;}return 1L<<40;}
static void commit_controls(void)
{
 int mode=0;struct rt_function_view_effect_result result={-1,EINPROGRESS};errno=0;
 CHECK(rt_function_view_effect_delivered(commit_control,&mode,NULL)==-1&&errno==EINVAL&&!mode);
 errno=0;CHECK(rt_function_view_effect_delivered(commit_control,&mode,&result)==-1&&errno==EIO&&result.value==-1&&result.error==EIO&&mode==1);
 errno=E2BIG;CHECK(rt_function_view_effect_delivered(commit_control,&mode,&result)==(1L<<40)&&result.value==(1L<<40)&&result.error==0&&mode==2);
 printf("factory-commit-controls,%u,%u,1,1,1099511627776,1\n",group,phase);
}
static void commit_updates(int existing,int incoming,unsigned version,unsigned program)
{
 int flags=fcntl(PP_PROCESS_VIEW_FD,F_GETFD);CHECK(flags>=0);commit_controls();
 for(unsigned f=0;f<2;++f){CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,f));for(unsigned a=0;a<2;++a)for(unsigned p=0;p<2;++p)commit_case(existing,incoming,version,program,f,a,p);}
 CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,flags));
}
#endif
