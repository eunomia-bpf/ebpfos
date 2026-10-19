/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SQLITE_OPEN_RETRY_H
#define RT_SQLITE_OPEN_RETRY_H
#include <dirent.h>
/* Exercise failed cold setup against actual Linux descriptors. The same
 * fixture runs before either selected owner starts application work. */
static int open_retry_fd_count(void)
{
 DIR *directory=opendir("/proc/self/fd");if(!directory)return -1;
 int count=0;struct dirent *entry;while((entry=readdir(directory)))if(entry->d_name[0]!='.')count++;
 closedir(directory);return count;
}
static int open_retry_empty(const struct rt_cooperative_views *v)
{
 return !v->manager&&!v->descriptors&&!v->count&&!v->channel&&!v->acknowledgement&&!v->producer&&
  !v->owner.current&&!v->owner.previous&&!v->owner.active&&!v->owner.initialized&&!v->owner.published;
}
static int open_retry_controls(FILE *out,unsigned group,const char *wrong_manager)
{
 const char *value=getenv("RT_WORKLOAD_VIEW_FDS"),*channel=getenv("RT_WORKLOAD_VIEW_CHANNEL");
 char *saved=value?strdup(value):NULL,*saved_channel=channel?strdup(channel):NULL;
 int fd=open("/dev/null",O_RDONLY),pipes[2];if(fd<0||pipe(pipes))return 1;
 int handles[]={fd,pipes[0],pipes[1]},flags[3];for(unsigned i=0;i<3;++i)flags[i]=fcntl(handles[i],F_GETFD);
 char good[96],bad[96],pipe_text[96];snprintf(good,sizeof(good),"%d,%d,-1",fd,fd);snprintf(bad,sizeof(bad),"%s,",good);
 snprintf(pipe_text,sizeof(pipe_text),"%d,%d,%d",pipes[0],pipes[1],fd);
 const char *names[]={"trailing-slot","malformed-channel","missing-manager","wrong-manager-layout"};
 int errors=0,before=open_retry_fd_count();struct rt_cooperative_views views={};
 fprintf(out,"group,case,check,rc,expected,errors\n");
 for(unsigned trial=0;trial<4;++trial){
  setenv("RT_WORKLOAD_VIEW_FDS",trial==0?bad:good,1);
  setenv("RT_WORKLOAD_VIEW_CHANNEL",trial==1?"0,":pipe_text,1);
  int wanted=trial<2?-EINVAL:trial==2?-ENOENT:-EPROTOTYPE;
  int rc=rt_cooperative_open(&views,trial==3?wrong_manager:"/missing-open-manager.o");
  int stable=1;for(unsigned i=0;i<3;++i)stable&=fcntl(handles[i],F_GETFD)==flags[i];
  int checks[]={rc==wanted,open_retry_empty(&views),open_retry_fd_count()==before,stable};
  const char *labels[]={"specific-refusal","reusable-record","descriptor-count","original-flags"};
  for(unsigned i=0;i<4;++i){int fail=!checks[i];errors+=fail;fprintf(out,"%u,%s,%s,%d,%d,%d\n",group,names[trial],labels[i],i?checks[i]:rc,i?1:wanted,fail);}
 }
 /* A broken pre-fix record is intentionally not closed: it never acquired
  * ownership of the borrowed handles. Its diagnostic host process exits. */
 if(saved){setenv("RT_WORKLOAD_VIEW_FDS",saved,1);free(saved);}else unsetenv("RT_WORKLOAD_VIEW_FDS");
 if(saved_channel){setenv("RT_WORKLOAD_VIEW_CHANNEL",saved_channel,1);free(saved_channel);}else unsetenv("RT_WORKLOAD_VIEW_CHANNEL");
 close(fd);close(pipes[0]);close(pipes[1]);return errors;
}
#endif
