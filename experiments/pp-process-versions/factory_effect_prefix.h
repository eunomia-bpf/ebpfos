/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef PP_FACTORY_EFFECT_PREFIX_H
#define PP_FACTORY_EFFECT_PREFIX_H
#include "../rt-live/function_view_effect.h"
/* Native bootstrap stimulus. audit_tail is diagnostic only: neither inverse
 * nor replay reads it. Only the committed prefix enters source progress;both results exist in the unsafe control. */
struct factory_effect_prefix {
 struct factory_effect effect;
 struct rt_function_view_result update_result;
 struct rt_function_view_effect_result entries[2];
 struct rt_function_view_effect_ledger ledger;
 atomic_uint entered,tid;
 unsigned protected_result,asynchronous,cleanups;
 long audit_tail;
 int incoming,gate[2];
};
static long prefix_tail(void *argument)
{
 struct factory_effect_prefix *c=argument;
 long result=write(c->effect.data[1],"C",1);CHECK(result==1);c->audit_tail=result;
 if(c->protected_result){atomic_store(&c->entered,1);char go;CHECK(read(c->gate[0],&go,1)==1&&go=='g');}
 return result;
}
static long prefix_first(void *argument)
{struct factory_effect_prefix *c=argument;long result=write(c->effect.data[1],"B",1);CHECK(result==1);return result;}
static int prefix_apply(void *argument)
{
 struct factory_effect_prefix *c=argument;struct factory_effect *e=&c->effect;++e->entered;
 e->candidate=construct(&source);CHECK(e->candidate>=0);
 for(unsigned i=0;i<2;++i){e->candidate_aliases[i]=mmap(NULL,65536,PROT_READ|PROT_WRITE,MAP_SHARED,e->candidate,0);CHECK(e->candidate_aliases[i]!=MAP_FAILED);}
 CHECK(!rt_migrate_forward(e->old,e->next));e->active=2;
 CHECK(write(e->data[1],"A",1)==1);effect_set_progress(e,1,0);char ack;
 CHECK(read(e->ack[0],&ack,1)==1&&ack=='a');effect_set_progress(e,1,1);
 CHECK(rt_function_view_effect_append(prefix_first,c,&c->ledger)==1&&c->ledger.completed==1);
 long result;
 if(c->protected_result)result=rt_function_view_effect_append(prefix_tail,c,&c->ledger);
 else{
  result=rt_function_view_effect_delivered(prefix_tail,c,&c->entries[1]);
  /* Deliberately split receipt and prefix publication. Both bytes exist and
   * both results are recorded,but cancellation leaves only one in the prefix. */
  atomic_store(&c->entered,1);char go;CHECK(read(c->gate[0],&go,1)==1&&go=='g');++c->ledger.completed;
 }
 pthread_testcancel();CHECK(result==1);effect_set_progress(e,3,1);errno=ECANCELED;return -1;
}
static int prefix_inverse(void *argument)
{
 struct factory_effect_prefix *c=argument;
 unsigned accepted=1;
 for(size_t i=0;i<c->ledger.completed;++i){CHECK(c->ledger.entries[i].value==1&&!c->ledger.entries[i].error);accepted+=c->ledger.entries[i].value;}
 effect_set_progress(&c->effect,accepted,1);
 return effect_inverse(&c->effect);
}
static void prefix_cleanup(void *argument)
{
 struct factory_effect_prefix *c=argument;struct factory_effect *e=&c->effect;
 int previous;CHECK(!rt_function_view_lock_owner(&owner,&previous));
 CHECK(owner.recovery_fd>=0&&owner.recover_effect==prefix_inverse&&owner.recover_argument==c&&owner.apply_error==ECANCELED&&!owner.effect_error&&!owner.restore_error);
 CHECK(c->update_result.value==-1&&c->update_result.error==ECANCELED&&e->active==2&&e->cursor==0&&!e->inverse_calls);
 CHECK(c->ledger.completed==(c->protected_result?2:1));
 CHECK(c->entries[0].value==1&&!c->entries[0].error&&c->entries[1].value==1&&!c->entries[1].error);
 CHECK(e->next->accepted==1&&e->next->delivered==1&&c->audit_tail==1);++c->cleanups;
 rt_function_view_unlock(&owner,previous);
}
static void *prefix_thread(void *argument)
{
 struct factory_effect_prefix *c=argument;CHECK(!pthread_setcanceltype(c->asynchronous?PTHREAD_CANCEL_ASYNCHRONOUS:PTHREAD_CANCEL_DEFERRED,NULL));
 pthread_cleanup_push(prefix_cleanup,c);atomic_store(&c->tid,syscall(SYS_gettid));
 rt_function_view_update_effects_interruptible(&owner,c->incoming,prefix_apply,prefix_inverse,c,&c->update_result);
 pthread_testcancel();CHECK(0);pthread_cleanup_pop(0);return NULL;
}
static void prefix_wait_read(struct factory_effect_prefix *c)
{
 cancel_wait(&c->entered,1);char path[100];snprintf(path,sizeof(path),"/proc/self/task/%u/syscall",atomic_load(&c->tid));
 for(unsigned n=0;n<3000;++n){FILE *f=fopen(path,"r");CHECK(f);char line[256];CHECK(fgets(line,sizeof(line),f));fclose(f);
  long call=-1;unsigned long fd=~0UL;if(sscanf(line,"%ld %lx",&call,&fd)==2&&call==SYS_read&&fd==(unsigned)c->gate[0])return;usleep(1000);}
 CHECK(0);
}
static void prefix_case(int existing,int incoming,unsigned version,unsigned program,unsigned flags,unsigned asynchronous,unsigned protected_result)
{
 unsigned count=fd_count();char before[2048],after[2048];selector_snapshot(before,sizeof(before));
 struct factory_effect_prefix c={.update_result={-1,EINPROGRESS},.entries={{-1,EINPROGRESS},{-1,EINPROGRESS}},.protected_result=protected_result,.asynchronous=asynchronous,.incoming=incoming,
  .effect={.mode=3,.flags=flags,.offset=61440+1024*group+512*phase+256*flags+128*asynchronous+64*protected_result,.active=1,.candidate=-1}};
 c.ledger=(struct rt_function_view_effect_ledger){c.entries,2,0};
 struct factory_effect *e=&c.effect;CHECK(!getrlimit(RLIMIT_NOFILE,&e->original_limit));
 int alias=dup(existing);CHECK(alias>=0);for(unsigned i=0;i<2;++i){e->aliases[i]=mmap(NULL,65536,PROT_READ|PROT_WRITE,MAP_SHARED,i?alias:existing,0);CHECK(e->aliases[i]!=MAP_FAILED);}
 e->old=(struct rt_effect_old*)(e->aliases[0]+e->offset);e->next=(struct rt_effect_new*)(e->aliases[0]+e->offset+16);memset(e->old,0,16);memset(e->next,0,24);
 CHECK(!pipe(e->data)&&!pipe(e->ack)&&!pipe(e->gate)&&!pipe(e->output)&&!pipe(c.gate));pid_t child=fork();CHECK(child>=0);
 if(!child){
  close(e->ack[0]);close(e->gate[1]);close(e->output[0]);char history[16],ready='r';CHECK(write(e->ack[1],&ready,1)==1);
  CHECK(read(e->data[0],history,1)==1&&history[0]=='A');CHECK(write(e->data[1],"uv",2)==2);close(e->data[1]);ready='a';CHECK(write(e->ack[1],&ready,1)==1);
  CHECK(read(e->gate[0],&ready,1)==1&&ready=='g');unsigned used=1;ssize_t n;
  while((n=read(e->data[0],history+used,sizeof(history)-used))>0)used+=n;
  unsigned expected=protected_result?5:6;CHECK(n==0&&used==expected&&!memcmp(history,protected_result?"AuvBC":"AuvBCC",expected));
  CHECK(e->old->accepted==3&&e->old->delivered==1&&e->aliases[0][0]=='Z'&&e->aliases[1][0]=='Z');CHECK(write(e->output[1],history,used)==(ssize_t)used);_exit(0);
 }
 close(e->data[0]);close(e->ack[1]);close(e->gate[0]);close(e->output[1]);char ready;CHECK(read(e->ack[0],&ready,1)==1&&ready=='r');effect_wait_sleep(child);
 pthread_t thread;CHECK(!pthread_create(&thread,NULL,prefix_thread,&c));prefix_wait_read(&c);CHECK(pthread_mutex_trylock(&owner.update_lock)==EBUSY);
 CHECK(!pthread_cancel(thread));
 if(protected_result){void *value=NULL;CHECK(pthread_tryjoin_np(thread,&value)==EBUSY&&!c.cleanups);CHECK(write(c.gate[1],"g",1)==1);}
 void *value=NULL;CHECK(!pthread_join(thread,&value)&&value==PTHREAD_CANCELED&&c.cleanups==1);
 unsigned projected=protected_result?3:2;int entered=e->entered;errno=0;
 CHECK(rt_function_view_create(&owner,effect_blocked_constructor,e)==-1&&errno==EOWNERDEAD&&e->entered==entered);
 check_policy(existing,version,program,flags,0,"factory-prefix-pending");
 errno=0;CHECK(rt_function_view_recover(&owner)==-1&&errno==EINVAL&&e->cursor==1&&e->next->accepted==projected);
 e->repair=1;e->next->reserved=1;errno=0;CHECK(rt_function_view_recover(&owner)==-1&&errno==ERANGE&&e->cursor==2);
 e->next->reserved=0;struct rlimit limit=e->original_limit;limit.rlim_cur=PP_PROCESS_VIEW_FD;CHECK(!setrlimit(RLIMIT_NOFILE,&limit));
 errno=0;CHECK(rt_function_view_recover(&owner)==-1&&errno==EBADF&&e->active==1&&e->candidate==-1&&e->old->accepted==projected&&!owner.recover_effect&&!owner.recover_argument&&owner.recovery_fd>=0);
 CHECK(!setrlimit(RLIMIT_NOFILE,&e->original_limit)&&!rt_function_view_recover(&owner)&&!rt_function_view_recover(&owner)&&e->inverse_calls==3);
 /* Deliberately unsafe prefix replay. A recorded result excluded from the
  * committed prefix cannot authorize replay. Only this control retries C. */
 if(!protected_result){CHECK(write(e->data[1],"C",1)==1);effect_set_progress(e,3,1);}
 selector_snapshot(after,sizeof(after));CHECK(!strcmp(before,after)&&fcntl(PP_PROCESS_VIEW_FD,F_GETFD)==(int)flags);
 int fresh=rt_function_view_create(&owner,construct,&source);CHECK(fresh>=0);check_policy(fresh,version,program,flags,1,"factory-prefix-restored");CHECK(!close(fresh));
 CHECK(write(e->gate[1],"g",1)==1&&!close(e->data[1]));char history[16];ssize_t used=read(e->output[0],history,sizeof(history));CHECK(used==(protected_result?5:6)&&!memcmp(history,protected_result?"AuvBC":"AuvBCC",used));
 int status;CHECK(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status));e->old->delivered=3;
 CHECK(((struct rt_effect_old*)(e->aliases[1]+e->offset))->accepted==3&&((struct rt_effect_old*)(e->aliases[1]+e->offset))->delivered==3);
 CHECK(!close(e->ack[0])&&!close(e->gate[1])&&!close(e->output[0])&&!close(c.gate[0])&&!close(c.gate[1]));for(unsigned i=0;i<2;++i)CHECK(!munmap(e->aliases[i],65536));CHECK(!close(alias)&&fd_count()==count);
 history[used]=0;printf("factory-prefix-case,%u,%u,%u,%u,%u,%ld,%d,%u,%ld,%s,3,3,3,1\n",group,phase,flags,asynchronous,protected_result,(long)c.ledger.completed,c.entries[1].error,projected,(long)used,history);
}
static long prefix_control(void *argument)
{int *mode=argument;++*mode;if(*mode==1){errno=EIO;return -1;}return 1L<<40;}
static void prefix_controls(void)
{
 int mode=0;struct rt_function_view_effect_result results[2]={{17,18},{19,20}};
 struct rt_function_view_effect_ledger ledger={results,2,0},bad={results,1,2},empty={results,0,0},absent={NULL,2,0};
 errno=0;CHECK(rt_function_view_effect_append(prefix_control,&mode,NULL)==-1&&errno==EINVAL&&!mode);
 errno=0;CHECK(rt_function_view_effect_append(prefix_control,&mode,&bad)==-1&&errno==EINVAL&&!mode&&bad.completed==2);
 errno=0;CHECK(rt_function_view_effect_append(prefix_control,&mode,&absent)==-1&&errno==EINVAL&&!mode);
 errno=0;CHECK(rt_function_view_effect_append(prefix_control,&mode,&empty)==-1&&errno==ENOSPC&&!mode);
 CHECK(results[0].value==17&&results[0].error==18&&results[1].value==19&&results[1].error==20);
 errno=0;CHECK(rt_function_view_effect_append(prefix_control,&mode,&ledger)==-1&&errno==EIO&&results[0].value==-1&&results[0].error==EIO&&ledger.completed==1&&mode==1);
 errno=E2BIG;CHECK(rt_function_view_effect_append(prefix_control,&mode,&ledger)==(1L<<40)&&results[1].value==(1L<<40)&&!results[1].error&&ledger.completed==2&&mode==2);
 errno=0;CHECK(rt_function_view_effect_append(prefix_control,&mode,&ledger)==-1&&errno==ENOSPC&&ledger.completed==2&&mode==2&&results[0].value==-1&&results[0].error==EIO&&results[1].value==(1L<<40)&&!results[1].error);
 printf("factory-prefix-controls,%u,%u,3,2,2,1099511627776,1\n",group,phase);
}
static void prefix_updates(int existing,int incoming,unsigned version,unsigned program)
{
 int flags=fcntl(PP_PROCESS_VIEW_FD,F_GETFD);CHECK(flags>=0);prefix_controls();
 for(unsigned f=0;f<2;++f){CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,f));for(unsigned a=0;a<2;++a)for(unsigned p=0;p<2;++p)prefix_case(existing,incoming,version,program,f,a,p);}
 CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,flags));
}
#endif
