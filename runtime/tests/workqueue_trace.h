/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_TEST_WORKQUEUE_TRACE_H
#define RT_TEST_WORKQUEUE_TRACE_H
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <unistd.h>

/* Shared diagnostics for the original Linux worker. Both Native and Source
 * controls enable the same existing trace event; no callback is wrapped. */
static inline int rt_workqueue_trace_begin(void (*control)(const char *,const char *))
{
 if(mount("tracefs","/sys/kernel/tracing","tracefs",0,NULL)&&errno!=EBUSY)return -errno;
 control("/sys/kernel/tracing/tracing_on","0\n");
 int fd=open("/sys/kernel/tracing/trace",O_WRONLY|O_TRUNC);
 if(fd<0)return -errno;
 close(fd);
 control("/sys/kernel/tracing/events/workqueue/workqueue_execute_start/enable","1\n");
 control("/sys/kernel/tracing/tracing_on","1\n");
 return 0;
}
static inline int rt_workqueue_trace_end(void (*control)(const char *,const char *),
 const char *path,const char *function,int compiled)
{
 control("/sys/kernel/tracing/tracing_on","0\n");
 FILE *input=fopen("/sys/kernel/tracing/trace","r"),*saved=fopen(path,"w");
 int error=(!input||!saved)?-errno:0,seen=0;
 char *line=NULL;size_t size=0;
 if(!error) {
  while(getline(&line,&size,input)>=0) {
   fputs(line,saved);
   if(strstr(line,"workqueue_execute_start:")&&strstr(line,function))
    seen|=(strstr(line,"bpf_prog_")!=NULL)==compiled;
  }
  if(ferror(input)||ferror(saved))error=-EIO;
 }
 free(line);
 if(input&&fclose(input)&&!error)error=-errno;
 if(saved&&fclose(saved)&&!error)error=-errno;
 control("/sys/kernel/tracing/events/workqueue/workqueue_execute_start/enable","0\n");
 return error?error:seen;
}
#endif
