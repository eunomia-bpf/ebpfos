// SPDX-License-Identifier: GPL-2.0-only
#include <fcntl.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <unistd.h>
#include "commands.h"
#include "runtime/link/include/object_selection.h"
#include "runtime/link/include/view_channel.h"
struct request {unsigned count; int stop;};
static int channels(int create,int *input,int *output)
{
 if (create && (mkfifo("/output/table-in",0600)||mkfifo("/output/table-out",0600))) return 1;
 *input=open("/output/table-in",O_RDWR|O_CLOEXEC);*output=open("/output/table-out",O_RDWR|O_CLOEXEC);
 return *input<0||*output<0;
}
static int measure(int observer,int *files,unsigned count,long expected,const char *group)
{
 struct rt_object_tables result={.descriptors=(uintptr_t)files,.count=count};
 if (ioctl(observer,RT_OBJECT_TABLES,&result)) return 2;
 unsigned errors=result.errors+(result.version!=expected)+(result.kernel_worker!=1);
 printf("%s,%d,%u,%u,%llu,%llu,%llu,%lld,%u,%u\n",group,getpid(),count,result.shared_tables,
  (unsigned long long)result.shared_bytes,(unsigned long long)result.copy_bytes,(unsigned long long)result.calls,
  (long long)result.version,result.kernel_worker,errors);fflush(stdout);
 return errors?3:0;
}
int main(int argc,char **argv)
{
 if (argc<2) return 2;
 int hold=!strcmp(argv[1],"hold"),control=!strcmp(argv[1],"control");
 if (!hold&&!control) {
  int input,output;if (channels(0,&input,&output)) return 4;
  struct request request={.count=argc==3?strtoul(argv[2],NULL,10):0,.stop=!strcmp(argv[1],"stop")};
  if (rt_view_write(input,&request,sizeof(request))) return 5;
  struct pollfd wait={.fd=output,.events=POLLIN};int result;
  if (poll(&wait,1,30000)!=1||rt_view_read(output,&result,sizeof(result))) return 6;
  close(input);close(output);return result;
 }
 int files[RT_OBJECT_MAX_FILES],observer=open("/dev/rt_object",O_RDONLY),input=-1,output=-1;unsigned opened=0;
 if (observer<0) return 7;
 puts("group,pid,files,shared_tables,shared_bytes,copy_bytes,calls,version,kernel_worker,errors");fflush(stdout);
 if (hold) {
  if (channels(1,&input,&output)) return 4;
  const char *ready=getenv("RT_WORKLOAD_READY_FD");if (!ready) return 8;
  int channel=atoi(ready);int64_t pid=getpid();if (write(channel,&pid,sizeof(pid))!=sizeof(pid)) return 9;close(channel);
 }
 unsigned sizes[]={64,256,512},round=0;
 for (;;) {
  struct request request={};
  if (hold) {struct pollfd wait={.fd=input,.events=POLLIN};if (poll(&wait,1,30000)!=1||rt_view_read(input,&request,sizeof(request))) return 10;}
  else {if (round==3) break;request.count=sizes[round++];}
  int result=0;
  if (!request.stop) {
   if (!request.count||request.count<opened||request.count>RT_OBJECT_MAX_FILES) return 11;
   while (opened<request.count) {files[opened]=open("/dev/null",O_RDONLY);if (files[opened]<0) return 12;++opened;}
   if (request.count==RT_OBJECT_MAX_FILES&&rt_object_view_select("/manager.o",-1)) return 13;
   result=measure(observer,files,opened,hold?7:0,hold?"private":"global");
  }
  if (hold&&rt_view_write(output,&result,sizeof(result))) return 14;
  if (result||request.stop) {if (result) return result;break;}
 }
 for (unsigned i=0;i<opened;++i) close(files[i]);close(observer);
 if (hold) {close(input);close(output);}return 0;
}
