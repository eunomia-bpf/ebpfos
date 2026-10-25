/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SQLITE_EFFECT_TRIALS_H
#define RT_SQLITE_EFFECT_TRIALS_H
#include "../../../runtime/link/include/cooperative_effects.h"
/* Workload checks, not a loader. Native uses ordinary Linux resource cleanup;
 * the compiled arm uses the public resource journal and existing view API. */
static int resource_trial(unsigned group,unsigned round,int fd,void *retained,
 struct rt_cooperative_views *views,unsigned selected,int compiled,FILE *out)
{
 struct rt_cooperative_resource records[3]={};struct rt_cooperative_effect_trial trial={};
 int duplicate=-1,reused=-1,current=-1,previous=-1,errors=0;void *a=MAP_FAILED,*b=MAP_FAILED,*refused=NULL;
 int first=round==1;unsigned char resident;int old=compiled?views->owner.current:-1;
#define EFFECT_CHECK(label,expression,expected,exercised,valid) do{int got=(expression),want=(expected),bad=got!=want||!(valid);fprintf(out,"%u,%u,%s,%d,%d,%d,%d\n",group,round,label,exercised,got,want,bad);fflush(out);errors+=bad;if(bad)return errors;}while(0)
 EFFECT_CHECK("begin",compiled?rt_cooperative_effect_begin(&trial,views,3-selected,records,3):0,0,compiled,1);
 EFFECT_CHECK("fixed-replacement-refused",compiled?rt_cooperative_effect_map(&trial,retained,4096,PROT_READ,MAP_FIXED|MAP_SHARED,fd,0,&refused):0,compiled?-EINVAL:0,compiled,refused==NULL);
 EFFECT_CHECK("owned-duplicate",compiled?rt_cooperative_effect_dup(&trial,fd,&duplicate):((duplicate=fcntl(fd,F_DUPFD_CLOEXEC,0))<0?-errno:0),0,1,duplicate>=0);
 EFFECT_CHECK("first-alias",compiled?rt_cooperative_effect_map(&trial,NULL,4096,PROT_READ,MAP_SHARED,duplicate,0,&a):((a=mmap(NULL,4096,PROT_READ,MAP_SHARED,duplicate,0))==MAP_FAILED?-errno:0),0,1,a!=MAP_FAILED&&!memcmp(a,retained,4096));
 EFFECT_CHECK("second-alias",compiled?rt_cooperative_effect_map(&trial,NULL,4096,PROT_READ,MAP_SHARED,duplicate,0,&b):((b=mmap(NULL,4096,PROT_READ,MAP_SHARED,duplicate,0))==MAP_FAILED?-errno:0),0,1,b!=MAP_FAILED&&a!=b&&!memcmp(b,a,4096));
 int extra=-1;
 EFFECT_CHECK("capacity-refuses-before-effect",compiled?rt_cooperative_effect_dup(&trial,fd,&extra):0,compiled?-ENOSPC:0,compiled,extra==-1);
 if(first&&compiled){
  pid_t child=fork();if(child<0)return 1;
  if(!child)_exit(rt_cooperative_effect_finish(&trial,0)==-EXDEV?0:1);
  int status;EFFECT_CHECK("foreign-owner-refused",waitpid(child,&status,0)==child&&status==0?0:-ECHILD,0,1,trial.count==3&&fcntl(duplicate,F_GETFD)>=0);
  current=views->owner.current;previous=views->owner.previous;
  EFFECT_CHECK("freeze-restoration-transport",bpf_map_freeze(bpf_object__find_map_fd_by_name(views->manager,"task_requests"))?-errno:0,0,1,1);
 }else if(first){
  EFFECT_CHECK("foreign-owner-refused",0,0,0,1);EFFECT_CHECK("freeze-restoration-transport",0,0,0,1);
 }
 int result=compiled?rt_cooperative_effect_finish(&trial,0):(munmap(b,4096)||munmap(a,4096)||close(duplicate)?-errno:0);
 EFFECT_CHECK("abort",result,compiled&&first?-EPERM:0,1,!compiled||!trial.count);
 errno=0;int fd_gone=fcntl(duplicate,F_GETFD)==-1&&errno==EBADF;
 errno=0;int a_gone=mincore(a,4096,&resident)==-1&&errno==ENOMEM;
 errno=0;int b_gone=mincore(b,4096,&resident)==-1&&errno==ENOMEM;
 EFFECT_CHECK("private-effects-reversed",0,0,1,fd_gone&&a_gone&&b_gone&&mincore(retained,4096,&resident)==0);
 if(first){
  reused=fcntl(fd,F_DUPFD_CLOEXEC,duplicate);
  EFFECT_CHECK("released-fd-reused",reused<0?-errno:0,0,1,reused==duplicate);
  EFFECT_CHECK("pending-commit-refused",compiled?rt_cooperative_effect_finish(&trial,1):0,compiled?-EOWNERDEAD:0,compiled,1);
  EFFECT_CHECK("pending-allocation-refused",compiled?rt_cooperative_effect_dup(&trial,fd,&extra):0,compiled?-EOWNERDEAD:0,compiled,extra==-1);
  EFFECT_CHECK("missing-recovery-keeps-leases",compiled?rt_cooperative_effect_recover(&trial,"/missing-effect-manager.o"):0,compiled?-ENOENT:0,compiled,!compiled||(views->owner.current==current&&views->owner.previous==previous&&fcntl(current,F_GETFD)>=0&&fcntl(previous,F_GETFD)>=0));
  EFFECT_CHECK("fresh-recovery",compiled?rt_cooperative_effect_recover(&trial,"/task-manager.o"):0,0,compiled,!compiled||(!trial.views&&!views->owner.active&&views->owner.current==old));
  EFFECT_CHECK("completed-inverse-not-repeated",0,0,1,fcntl(reused,F_GETFD)>=0);
  close(reused);
  EFFECT_CHECK("commit-trial-begin",compiled?rt_cooperative_effect_begin(&trial,views,3-selected,records,3):0,0,compiled,1);
  EFFECT_CHECK("commit-owned-duplicate",compiled?rt_cooperative_effect_dup(&trial,fd,&duplicate):((duplicate=fcntl(fd,F_DUPFD_CLOEXEC,0))<0?-errno:0),0,1,duplicate>=0);
  EFFECT_CHECK("commit-first-alias",compiled?rt_cooperative_effect_map(&trial,NULL,4096,PROT_READ,MAP_SHARED,duplicate,0,&a):((a=mmap(NULL,4096,PROT_READ,MAP_SHARED,duplicate,0))==MAP_FAILED?-errno:0),0,1,a!=MAP_FAILED);
  EFFECT_CHECK("commit-second-alias",compiled?rt_cooperative_effect_map(&trial,NULL,4096,PROT_READ,MAP_SHARED,duplicate,0,&b):((b=mmap(NULL,4096,PROT_READ,MAP_SHARED,duplicate,0))==MAP_FAILED?-errno:0),0,1,b!=MAP_FAILED);
  EFFECT_CHECK("commit-transfers-resource-ownership",compiled?rt_cooperative_effect_finish(&trial,1):0,0,1,fcntl(duplicate,F_GETFD)>=0&&!memcmp(a,retained,4096)&&!memcmp(b,retained,4096)&&(!compiled||(!trial.views&&!views->owner.active)));
  EFFECT_CHECK("committed-resource-owner-drains",munmap(b,4096)||munmap(a,4096)||close(duplicate)?-errno:0,0,1,1);
  EFFECT_CHECK("restore-after-commit",compiled?(rt_cooperative_begin(views,selected)||rt_cooperative_finish(views,1)):0,0,compiled,1);
 }
 EFFECT_CHECK("prior-view-restored",0,0,compiled,!compiled||(!trial.views&&!views->owner.active&&fcntl(views->owner.current,F_GETFD)>=0&&(first||views->owner.current==old)));
#undef EFFECT_CHECK
 return errors;
}
#endif
