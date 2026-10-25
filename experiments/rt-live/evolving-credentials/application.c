/* SPDX-License-Identifier: GPL-2.0-only */
/* Persistent credential services use the generic cold self-selection client. */
#define main reference_application_main
#include "../shared-groups/application.c"
#undef main
#include "../../../runtime/link/include/cooperative_views.h"
struct answer { unsigned count, allowed; };
static unsigned phase_count(unsigned phase,unsigned group)
{return phase==2||phase==3?(group?17:0):4097;}
static unsigned phase_base(unsigned phase,unsigned group)
{return phase<2?0:phase<4?200000+group*10000:phase==4?300000+group*10000:400000+group*10000;}
static uint64_t digest_ids(const void *data,unsigned count)
{
 uint64_t hash=1469598103934665603ULL;const unsigned char *p=data;
 for(unsigned i=0;i<count*sizeof(gid_t);++i){hash^=p[i];hash*=1099511628211ULL;}
 return hash;
}
int main(int argc,char **argv)
{
 if(argc>=4&&!strcmp(argv[1],"launch"))return reference_application_main(argc,argv);
 if(argc!=3)return 2;
 unsigned group=strtoul(argv[1],NULL,10),jobs=strtoul(argv[2],NULL,10),count=4097;
 if(group>1||!jobs||jobs>8192)return 2;
 if(getpgrp()!=getpid()&&setpgid(0,0))return 2;
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(group+1,&cpus);
 if(sched_setaffinity(0,sizeof(cpus),&cpus))return 2;
 compatibility(count);if(errors)return 1;
 int compiled=getenv("RT_WORKLOAD_VIEW_FDS")!=NULL;
 struct rt_cooperative_views views={};int rc=0,selected=0;
 if(compiled&&(rc=rt_cooperative_open(&views,"/task-manager.o"))){fprintf(stderr,"open %d\n",rc);return 2;}
 check("reopen-owner",!compiled||rt_cooperative_open(&views,"/task-manager.o")==-EBUSY);
 check("view-bound",!compiled||(rt_cooperative_begin(&views,views.count)==-EINVAL&&!views.owner.active));
 if(errors)return 1;
 int in[2],out[2];if(pipe(in)||pipe(out))return 2;
 pid_t client=fork();if(client<0)return 2;
 if(!client){
  close(in[0]);close(out[1]);
  unsigned unused;
  int guard=!compiled||(rt_cooperative_begin(&views,0)==-EXDEV&&rt_cooperative_receive(&views,&unused)==-EXDEV);
  if(exchange(in[1],&guard,sizeof(guard),1))_exit(6);
  gid_t *ids=malloc(count*sizeof(*ids));if(!ids)_exit(2);
  char path[160];snprintf(path,sizeof(path),"/output/retained-%u.csv",group);
  FILE *retained=fopen(path,"w");if(!retained)_exit(2);
  fprintf(retained,"phase,pid,groups,digest,errors\n");
  for(unsigned phase=0;phase<7;++phase){
   /* This child keeps the original shared group_info alive while its server
    * replaces credentials. It must never inherit the server's later changes. */
   if(syscall(SYS_getgroups,count,ids)!=count)_exit(7);
   for(unsigned i=0;i<count;++i)if(ids[i]!=2*i+1)_exit(8);
   fprintf(retained,"%u,%d,%u,%llu,0\n",phase,getpid(),count,(unsigned long long)digest_ids(ids,count));fflush(retained);
   unsigned expected=phase_count(phase,group),base=phase_base(phase,group);
   for(unsigned job=0;job<jobs;++job){
   struct request request={job,base+(job&1?2*(job%count)+1:2*(job%count))};
   struct answer answer;
   if(exchange(in[1],&request,sizeof(request),1)||exchange(out[0],&answer,sizeof(answer),0)||exchange(out[0],ids,expected*sizeof(*ids),0))_exit(3);
   if(answer.count!=expected||answer.allowed!=(expected?job%count<expected&&(job&1):0))_exit(4);
   for(unsigned i=0;i<expected;++i)if(ids[i]!=base+2*i+1)_exit(5);
   }
  }
  fclose(retained);free(ids);close(in[1]);close(out[0]);_exit(0);
 }
 close(in[1]);close(out[0]);
 int guard=0;if(exchange(in[0],&guard,sizeof(guard),0))return 2;check("fork-owner",guard);if(errors)return 1;
 const char *ready=getenv("RT_WORKLOAD_READY_FD");
 if(ready){int fd=atoi(ready);int64_t pid=getpid();if(write(fd,&pid,sizeof(pid))!=sizeof(pid)||close(fd))return 2;unsetenv("RT_WORKLOAD_READY_FD");}
 char path[160];snprintf(path,sizeof(path),"/output/cooperative-%u.csv",group);
 FILE *table=fopen(path,"w");if(!table)return 2;
 fprintf(table,"phase,pid,group,requested_index,selected_index,begin_errno,finish_errno,rollback,requests,errors,digest,elapsed_ns,begin_ns,end_ns,groups,base,credential_update,refused_update\n");
 unsigned char *allocation=malloc(count*sizeof(gid_t)+8);if(!allocation)return 2;
 gid_t *ids=(void*)(allocation+(group?1:8));
 for(unsigned phase=0;phase<7;++phase){
  unsigned expected=phase_count(phase,group),base=phase_base(phase,group);
  int target=phase==1?1:phase==2||phase==5?2:phase==4?3:-1;
  int rollback=phase==2||phase==5,begin=0,finish=0,previous=selected;
  if(compiled&&(phase==1||phase==2||phase==4)){
   unsigned index=0;rc=rt_cooperative_receive(&views,&index);
   if(rc||index!=(unsigned)target||views.owner.active||selected!=previous){fprintf(stderr,"receive %d %u\n",rc,index);return 2;}
   if(views.descriptors[index]>=0&&!(fcntl(views.descriptors[index],F_GETFD)&FD_CLOEXEC))return 2;
  }
  if(compiled&&target>=0){begin=rt_cooperative_begin(&views,target);if(begin)return 2;selected=target;
   unsigned unused;if(rt_cooperative_receive(&views,&unused)!=-EBUSY)return 2;
  }
  /* Deliberately update after trial publication. A later code rollback must
   * retain this completed kernel effect, rather than restoring old credentials. */
  int changed=phase==2||phase==4||phase==5,refused=0;
  if(changed){
   gid_t *next=malloc((expected?expected:1)*sizeof(*next));if(!next)return 2;
   for(unsigned i=0;i<expected;++i)next[i]=base+2*i+1;
   if(setgroups(expected,next))return 2;free(next);
   errno=0;long result=syscall(SYS_setgroups,65537,NULL);
   refused=result==-1&&errno==EINVAL;if(!refused)return 2;
  }
  if(compiled&&phase==6){if(rt_cooperative_close(&views))return 2;selected=0;}
  char phase_name[64];snprintf(phase_name,sizeof(phase_name),"cooperative-%u",phase);
  if(rendezvous(phase_name,group))return 2;
  unsigned failed=0;uint64_t aggregate=0,start=now();
  for(unsigned job=0;job<jobs;++job){
   struct request request;if(exchange(in[0],&request,sizeof(request),0))return 2;
   memset(ids,0xa5,count*sizeof(*ids));
   long result=syscall(SYS_getgroups,count,ids);int allowed=0;
   if(result!=expected)++failed;
   for(unsigned i=0;i<count;++i){gid_t id;memcpy(&id,(char*)ids+i*sizeof(id),sizeof(id));if(i<expected){if(id!=base+2*i+1)++failed;allowed|=id==request.gid;}else if(id!=0xa5a5a5a5u)++failed;}
   struct answer answer={result<0?0:(unsigned)result,allowed};
   if(request.serial!=job)++failed;
   aggregate+=digest_ids(ids,expected)+job*0x9e3779b97f4a7c15ULL;
   if(exchange(out[1],&answer,sizeof(answer),1)||exchange(out[1],ids,expected*sizeof(*ids),1))return 2;
  }
  uint64_t duration=now()-start;
  int during=selected;
  if(compiled&&target>=0){finish=rt_cooperative_finish(&views,!rollback);if(finish)return 2;if(rollback)selected=previous;}
  if(compiled&&phase==2&&getenv("RT_STALE_CREDENTIAL_ROLLBACK")){
   /* Negative control: restoring a pre-trial credential snapshot is wrong.
    * The next ordinary batch must detect the lost completed setgroups. */
   gid_t *old=malloc(count*sizeof(*old));if(!old)return 2;
   for(unsigned i=0;i<count;++i)old[i]=2*i+1;
   if(setgroups(count,old))return 2;free(old);
  }
  fprintf(table,"%u,%d,%u,%d,%d,%d,%d,%d,%u,%u,%llu,%llu,%llu,%llu,%u,%u,%d,%d\n",phase,getpid(),group,target,compiled?during:-1,begin,finish,rollback,jobs,failed,(unsigned long long)aggregate,(unsigned long long)duration,(unsigned long long)start,(unsigned long long)(start+duration),expected,base,changed,refused);fflush(table);
  printf("batch,%u,%u,%u,%u,%llu\n",group,phase,jobs,failed,(unsigned long long)aggregate);
  if(failed)return 1;
 }
 free(allocation);fclose(table);close(in[0]);close(out[1]);int status=0;
 if(waitpid(client,&status,0)!=client||!WIFEXITED(status)||WEXITSTATUS(status))return 1;
 return 0;
}
