/* SPDX-License-Identifier: GPL-2.0-only */
/* Actual live journal at the worker's cooperative idle boundary. */
static void owner_alias_row(FILE *out,unsigned group,unsigned policy,const char *check,
 int rc,int expected,int previous_live,int current_live,unsigned errors)
{
 fprintf(out,"%u,%u,%s,%d,%d,%d,%d,%u\n",group,policy,check,rc,expected,previous_live,current_live,errors);fflush(out);
}
static int owner_alias_checks(FILE *out,unsigned group,unsigned policy,struct rt_cooperative_views *views)
{
 struct rt_task_view_owner *owner=&views->owner,copy=*owner;
 int previous=owner->previous,current=owner->current;
 int rc=rt_task_view_trial_finish(&copy,views->manager,1),live=fcntl(previous,F_GETFD)>=0;
 owner_alias_row(out,group,policy,"copy-commit",rc,-EXDEV,live,fcntl(current,F_GETFD)>=0,rc!=-EXDEV||!live);
 if(rc!=-EXDEV||!live){
  /* Old code has released the original's rollback pin. Reuse that number;
   * the original then tries to restore an unrelated ordinary file. */
  if(!live){
   int unrelated=memfd_create("unrelated-rollback-resource",MFD_CLOEXEC);if(unrelated<0)return 1;
   if(unrelated!=previous){int pinned=fcntl(unrelated,F_DUPFD_CLOEXEC,previous);close(unrelated);if(pinned!=previous)return 1;unrelated=pinned;}
   rc=rt_cooperative_finish(views,0);
   owner_alias_row(out,group,policy,"original-rollback-after-reuse",rc,0,fcntl(unrelated,F_GETFD)>=0,fcntl(current,F_GETFD)>=0,1);
   close(unrelated);
  }
  return 1;
 }
 struct rt_task_view_owner saved=*owner;
 #define OWNER_COPY_CHECK(label,expression) do { \
  rc=(expression);live=fcntl(previous,F_GETFD)>=0; \
  unsigned bad=rc!=-EXDEV||!live||fcntl(current,F_GETFD)<0||memcmp(owner,&saved,sizeof(saved)); \
  owner_alias_row(out,group,policy,label,rc,-EXDEV,live,fcntl(current,F_GETFD)>=0,bad);if(bad)return 1; \
 } while(0)
 OWNER_COPY_CHECK("copy-rollback",rt_task_view_trial_finish(&copy,views->manager,0));
 OWNER_COPY_CHECK("copy-begin",rt_task_view_trial_begin(&copy,views->manager,-1));
 OWNER_COPY_CHECK("copy-init",rt_task_view_owner_init(&copy,views->manager));
 OWNER_COPY_CHECK("copy-close",rt_task_view_owner_close(&copy,views->manager));
 #undef OWNER_COPY_CHECK
 rc=rt_cooperative_finish(views,0);live=fcntl(previous,F_GETFD)>=0;
 unsigned bad=rc||!live||fcntl(current,F_GETFD)>=0||owner->current!=previous||owner->active;
 owner_alias_row(out,group,policy,"original-rollback",rc,0,live,fcntl(current,F_GETFD)>=0,bad);if(bad)return 1;
 int unrelated=memfd_create("reused-trial-resource",MFD_CLOEXEC);if(unrelated<0)return 1;
 if(unrelated!=current){int pin=fcntl(unrelated,F_DUPFD_CLOEXEC,current);close(unrelated);if(pin!=current)return 1;unrelated=pin;}
 rc=rt_task_view_trial_finish(&copy,views->manager,0);bad=rc!=-EXDEV||fcntl(unrelated,F_GETFD)<0||fcntl(previous,F_GETFD)<0;
 owner_alias_row(out,group,policy,"stale-copy-rollback",rc,-EXDEV,fcntl(previous,F_GETFD)>=0,fcntl(unrelated,F_GETFD)>=0,bad);
 if(fcntl(unrelated,F_GETFD)>=0)close(unrelated);return bad;
}
