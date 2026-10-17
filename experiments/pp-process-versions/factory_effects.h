/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef PP_FACTORY_EFFECTS_H
#define PP_FACTORY_EFFECTS_H
#include "factory_effect_migration.h"
/* Native bootstrap owner stimulus. The policies/methods remain the actual
 * admitted compiled component; these callbacks test the cold recovery API.
 * The records are owned work progress, not Linux VMA/file layout changes. */
struct factory_effect {
 unsigned mode, flags, offset, active, cursor, inverse_calls, repair;
 int entered, candidate, data[2], ack[2], gate[2], output[2];
 unsigned char *aliases[2], *candidate_aliases[2];
 struct rt_effect_old *old;
 struct rt_effect_new *next;
 struct rlimit original_limit;
};
static void effect_set_progress(struct factory_effect *c,unsigned accepted,unsigned delivered)
{
 if(c->active==1){c->old->accepted=accepted;c->old->delivered=delivered;}
 else{c->next->accepted=accepted;c->next->delivered=delivered;}
}
static void effect_emit(struct factory_effect *c)
{
 CHECK(write(c->data[1],"A",1)==1);effect_set_progress(c,1,0);
 char ack;CHECK(read(c->ack[0],&ack,1)==1&&ack=='a');effect_set_progress(c,1,1);
 CHECK(write(c->data[1],"BC",2)==2);effect_set_progress(c,3,1);
}
static void effect_wait_sleep(pid_t child)
{
 char path[80],line[256],state=0;snprintf(path,sizeof(path),"/proc/%d/stat",child);
 for(unsigned n=0;n<2000;++n){FILE *f=fopen(path,"r");CHECK(f);CHECK(fgets(line,sizeof(line),f));fclose(f);
  char *end=strrchr(line,')');CHECK(end);state=end[2];if(state=='S')return;usleep(1000);}
 CHECK(state=='S');
}
static int effect_prepare(int selected,void *argument)
{
 struct factory_effect *c=argument;
 if(!c->mode){errno=EAGAIN;return -1;}
 return fcntl(selected,F_DUPFD_CLOEXEC,0);
}
static int effect_apply(void *argument)
{
 struct factory_effect *c=argument;++c->entered;
 if(c->mode==1){errno=ECANCELED;return -1;}
 c->candidate=construct(&source);CHECK(c->candidate>=0);
 for(unsigned i=0;i<2;++i){c->candidate_aliases[i]=mmap(NULL,65536,PROT_READ|PROT_WRITE,MAP_SHARED,c->candidate,0);CHECK(c->candidate_aliases[i]!=MAP_FAILED);}
 CHECK(!rt_migrate_forward(c->old,c->next));c->active=2;
 CHECK(((struct rt_effect_new*)(c->aliases[1]+c->offset+16))->accepted==0);
 effect_emit(c);
 if(c->mode==4){struct rlimit limit=c->original_limit;limit.rlim_cur=PP_PROCESS_VIEW_FD;CHECK(!setrlimit(RLIMIT_NOFILE,&limit));}
 if(c->mode==5)c->next->reserved=1; /* Real generated inverse-domain refusal. */
 errno=ECANCELED;return -1;
}
static int effect_inverse(void *argument)
{
 struct factory_effect *c=argument;++c->inverse_calls;
 while(c->cursor<2){unsigned i=c->cursor;
  if(c->candidate_aliases[i]){
   void *address=c->candidate_aliases[i];
   if(c->mode==3&&i==1&&!c->repair)address=(char*)address+1;
   if(munmap(address,65536))return -1;
   c->candidate_aliases[i]=NULL;
  }
  ++c->cursor;
 }
 if(c->active==2){int rc=rt_migrate_reverse(c->next,c->old);if(rc){errno=-rc;return -1;}c->active=1;}
 if(c->candidate>=0){CHECK(!close(c->candidate));c->candidate=-1;}
 return 0;
}
static int effect_blocked_constructor(void *argument)
{struct factory_effect *c=argument;++c->entered;return construct(&source);}
static int effect_blocked_prepare(int selected,void *argument)
{(void)selected;struct factory_effect *c=argument;++c->entered;errno=EINVAL;return -1;}
static void effect_case(int existing,int incoming,unsigned version,unsigned program,unsigned flags,unsigned mode)
{
 unsigned count=fd_count();char before[2048],after[2048];selector_snapshot(before,sizeof(before));
 struct factory_effect c={.mode=mode,.flags=flags,.offset=32768+4096*group+1024*phase+512*flags+48*mode,.active=1,.candidate=-1};
 CHECK(!getrlimit(RLIMIT_NOFILE,&c.original_limit));
 int alias=dup(existing);CHECK(alias>=0);
 for(unsigned i=0;i<2;++i){c.aliases[i]=mmap(NULL,65536,PROT_READ|PROT_WRITE,MAP_SHARED,i?alias:existing,0);CHECK(c.aliases[i]!=MAP_FAILED);}
 c.old=(struct rt_effect_old*)(c.aliases[0]+c.offset);c.next=(struct rt_effect_new*)(c.aliases[0]+c.offset+16);
 memset(c.old,0,16);memset(c.next,0,24);
 CHECK(!pipe(c.data)&&!pipe(c.ack)&&!pipe(c.gate)&&!pipe(c.output));
 pid_t child=fork();CHECK(child>=0);
 if(!child){
  close(c.ack[0]);close(c.gate[1]);close(c.output[0]);
  char history[16],ready='r';CHECK(write(c.ack[1],&ready,1)==1);
  CHECK(read(c.data[0],history,1)==1&&history[0]=='A');
  CHECK(write(c.data[1],"uv",2)==2);close(c.data[1]);ready='a';CHECK(write(c.ack[1],&ready,1)==1);
  CHECK(read(c.gate[0],&ready,1)==1&&ready=='g');
  unsigned used=1;ssize_t n;while((n=read(c.data[0],history+used,sizeof(history)-used))>0)used+=n;
  CHECK(n==0&&used==5&&!memcmp(history,"AuvBC",5));
  CHECK(c.aliases[0][0]=='Z'&&c.aliases[1][0]=='Z'&&c.old->accepted==3&&c.old->delivered==1);
  CHECK(write(c.output[1],history,used)==(ssize_t)used);
  close(c.data[0]);close(c.ack[1]);close(c.gate[0]);close(c.output[1]);_exit(0);
 }
 close(c.data[0]);close(c.ack[1]);close(c.gate[0]);close(c.output[1]);
 char ready;CHECK(read(c.ack[0],&ready,1)==1&&ready=='r');effect_wait_sleep(child);
 errno=0;int result,error;
#ifdef RT_FUNCTION_VIEW_EFFECT_RECOVERY
 if(!mode){result=rt_function_view_update_effects_prepared(&owner,effect_prepare,&c,effect_apply,effect_inverse,&c);}
 else result=rt_function_view_update_effects(&owner,incoming,effect_apply,effect_inverse,&c);
#else
 if(!mode)result=rt_function_view_update_prepared(&owner,effect_prepare,&c,effect_apply,&c);
 else result=rt_function_view_update(&owner,incoming,effect_apply,&c);
#endif
 error=errno;CHECK(result==-1);unsigned initial_calls=c.inverse_calls,initial_cursor=c.cursor,initial_layout=c.active;
 unsigned pending=0,blocked=0;
#ifdef RT_FUNCTION_VIEW_EFFECT_RECOVERY
 pending=mode>=3;
 CHECK(error==(!mode?EAGAIN:mode==3?EINVAL:mode==4?EBADF:mode==5?ERANGE:ECANCELED));
 CHECK(c.inverse_calls==!!mode);
 if(pending){
  int saved=owner.recovery_fd,entered=c.entered;CHECK(saved>=0&&fcntl(saved,F_GETFD)==FD_CLOEXEC&&owner.apply_error==ECANCELED);
  CHECK(owner.effect_error==(mode==3?EINVAL:mode==5?ERANGE:0));
  CHECK(owner.restore_error==(mode==4?EBADF:0));
  errno=0;CHECK(rt_function_view_create(&owner,effect_blocked_constructor,&c)==-1&&errno==EOWNERDEAD&&c.entered==entered);
  errno=0;CHECK(rt_function_view_update_prepared(&owner,effect_blocked_prepare,&c,unchanged,NULL)==-1&&errno==EOWNERDEAD&&c.entered==entered);blocked=2;
  update_delivery_pending(incoming,flags,mode);
  check_policy(existing,version,program,flags,0,"factory-effect-pending");
  effect_wait_sleep(child);
  errno=0;CHECK(rt_function_view_recover(&owner)==-1&&errno==error&&owner.recovery_fd==saved);
  CHECK(c.cursor==initial_cursor&&c.inverse_calls==initial_calls+(mode!=4));
  CHECK(!setrlimit(RLIMIT_NOFILE,&c.original_limit));
  int cancelled;CHECK(!rt_function_view_lock_owner(&owner,&cancelled));c.repair=1;c.next->reserved=0;rt_function_view_unlock(&owner,cancelled);
  CHECK(!rt_function_view_recover(&owner));CHECK(owner.recovery_fd==-1&&!owner.recover_effect&&!owner.recover_argument&&!owner.effect_error&&!owner.restore_error);
 }
 CHECK(c.active==1&&c.candidate==-1);
#else
 CHECK(error==(!mode?EAGAIN:mode==4?EBADF:ECANCELED));
 /* The legacy API explicitly has no external-effect contract. Record its
  * unprojected state, then repair separately; no API inverse credit. */
 if(mode>=2)CHECK(c.active==2&&c.inverse_calls==0&&c.old->accepted==0&&c.next->accepted==3&&c.next->delivered==1);
 CHECK(!setrlimit(RLIMIT_NOFILE,&c.original_limit));c.repair=1;c.next->reserved=0;
 if(mode)CHECK(!effect_inverse(&c));
 CHECK(!rt_function_view_recover(&owner));
#endif
 selector_snapshot(after,sizeof(after));CHECK(!strcmp(before,after)&&fcntl(PP_PROCESS_VIEW_FD,F_GETFD)==(int)flags);
 CHECK(c.old->accepted==(mode>=2?3:0)&&c.old->delivered==(mode>=2?1:0));
 unsigned calls=c.inverse_calls;int fresh=rt_function_view_create(&owner,construct,&source);CHECK(fresh>=0);
 CHECK(!rt_function_view_recover(&owner)&&c.inverse_calls==calls);
 check_policy(existing,version,program,flags,0,"factory-effect-restored");
 check_policy(fresh,version,program,flags,1,"factory-effect-restored");CHECK(!close(fresh));
 if(!c.old->accepted)effect_emit(&c);
 CHECK(c.old->accepted==3&&c.old->delivered==1);CHECK(write(c.gate[1],"g",1)==1&&!close(c.data[1]));
 char history[16];ssize_t n=read(c.output[0],history,sizeof(history));CHECK(n==5&&!memcmp(history,"AuvBC",5));
 int status;CHECK(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status));c.old->delivered=3;
 CHECK(((struct rt_effect_old*)(c.aliases[1]+c.offset))->accepted==3&&((struct rt_effect_old*)(c.aliases[1]+c.offset))->delivered==3);
 CHECK(!close(c.ack[0])&&!close(c.gate[1])&&!close(c.output[0]));
 for(unsigned i=0;i<2;++i)CHECK(!munmap(c.aliases[i],65536));CHECK(!close(alias)&&fd_count()==count);
 printf("factory-effect-case,%u,%u,%u,%u,%u,%d,%d,%u,%u,%u,%u,%u,%u,3,3,5,AuvBC,1\n",group,phase,flags,mode,version,result,error,initial_layout,initial_cursor,initial_calls,pending,blocked,c.inverse_calls);
}
static void effect_updates(int existing,int incoming,unsigned version,unsigned program)
{
 int flags=fcntl(PP_PROCESS_VIEW_FD,F_GETFD);CHECK(flags>=0);
#ifdef RT_FUNCTION_VIEW_EFFECT_RECOVERY
 struct factory_effect control={0};errno=0;
 CHECK(rt_function_view_update_effects(&owner,incoming,effect_apply,NULL,&control)==-1&&errno==EINVAL&&!control.entered);
 printf("factory-effect-null-inverse,%u,%u,1\n",group,phase);
#endif
 for(unsigned f=0;f<2;++f){CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,f));for(unsigned mode=0;mode<6;++mode)effect_case(existing,incoming,version,program,f,mode);}
 CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,flags));
}
#endif
