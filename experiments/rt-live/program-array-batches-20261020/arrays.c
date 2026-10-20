// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/perf_event.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>
static unsigned ids[65],active[65],sequence;
static int event_id(void)
{
 const char *path="/sys/kernel/tracing/events/sched/sched_switch/id";
 FILE *file=fopen(path,"r");
 if(!file){mkdir("/sys/kernel/tracing",0755);if(mount("tracefs","/sys/kernel/tracing","tracefs",0,0)&&errno!=EBUSY)return -1;file=fopen(path,"r");}
 if(!file)return -1;int id=-1;if(fscanf(file,"%d",&id)!=1)id=-1;fclose(file);return id;
}
static int event(int id)
{
 struct perf_event_attr attr={.type=PERF_TYPE_TRACEPOINT,.size=sizeof(attr),.config=(unsigned)id,.sample_period=1,.sample_type=PERF_SAMPLE_RAW,.disabled=1};
 return syscall(SYS_perf_event_open,&attr,0,-1,-1,PERF_FLAG_FD_CLOEXEC);
}
static int query(int fd,unsigned requested,int expected_error)
{
 struct {unsigned ids_len,prog_cnt,ids[66];} value;
 memset(&value,0xa5,sizeof(value));value.ids_len=requested;
 unsigned expected[65],count=0;for(unsigned i=0;i<65;i++)if(active[i])expected[count++]=ids[i];
 errno=0;int rc=ioctl(fd,PERF_EVENT_IOC_QUERY_BPF,&value);int error=rc<0?errno:0;
 if((rc<0)!=(expected_error!=0)||error!=expected_error)return -1;
 if(expected_error!=E2BIG){
  if(value.prog_cnt!=count)return -1;
  for(unsigned i=0;i<requested;i++){
   if(i>=count){if(value.ids[i])return -1;continue;}
   unsigned matches=0;for(unsigned j=0;j<count;j++)matches+=value.ids[i]==expected[j];
   if(matches!=1)return -1;for(unsigned j=0;j<i;j++)if(value.ids[j]==value.ids[i])return -1;
  }
 }
 for(unsigned i=requested;i<66;i++)if(value.ids[i]!=0xa5a5a5a5U)return -1;
 printf("%u,%u,%u,%d,%d,1\n",sequence++,count,requested,rc,error);return 0;
}
static int refusal(int event_fd,int program,int expected)
{
 errno=0;int rc=ioctl(event_fd,PERF_EVENT_IOC_SET_BPF,program);
 if(rc!=-1||errno!=expected)return -1;
 printf("%u,0,0,-1,%d,1\n",sequence++,expected);return 0;
}
int main(void)
{
 int id=event_id();if(id<0){perror("trace event");return 10;}
 struct bpf_insn instructions[]={{.code=BPF_ALU64|BPF_MOV|BPF_K,.dst_reg=BPF_REG_0},{.code=BPF_JMP|BPF_EXIT}};
 int programs[65],events[65];char log[65536];
 for(unsigned i=0;i<65;i++){
  LIBBPF_OPTS(bpf_prog_load_opts,options,.log_buf=log,.log_size=sizeof(log),.log_level=1);
  programs[i]=bpf_prog_load(BPF_PROG_TYPE_TRACEPOINT,"rt_array","GPL",instructions,2,&options);
  if(programs[i]<0){fprintf(stderr,"load %u %d %s\n",i,errno,log);return 11;}
  struct bpf_prog_info info={0};unsigned size=sizeof(info);
  if(bpf_obj_get_info_by_fd(programs[i],&info,&size))return 12;ids[i]=info.id;
  events[i]=event(id);if(events[i]<0){perror("perf event");return 13;}
 }
 int reader=event(id);if(reader<0)return 14;
 puts("case,members,requested,result,errno,ids_match");
 if(query(reader,64,0))return 15;
 for(unsigned i=0;i<64;i++){
  if(ioctl(events[i],PERF_EVENT_IOC_SET_BPF,programs[i])){perror("attach");return 16;}active[i]=1;
  if(query(reader,64,0)||query(reader,0,0)||query(reader,i,i?ENOSPC:0))return 17;
  if(!i&&(refusal(events[64],programs[0],EEXIST)||refusal(events[0],programs[1],EEXIST)))return 18;
 }
 if(refusal(events[64],programs[64],E2BIG)||query(reader,65,E2BIG))return 19;
 for(unsigned i=1;i<64;i+=2){if(close(events[i]))return 20;active[i]=0;events[i]=-1;}
 if(query(reader,64,0)||query(reader,31,ENOSPC))return 21;
 for(unsigned i=1;i<64;i+=2){events[i]=event(id);if(events[i]<0||ioctl(events[i],PERF_EVENT_IOC_SET_BPF,programs[i]))return 22;active[i]=1;}
 if(query(reader,64,0)||refusal(events[64],programs[64],E2BIG))return 23;
 for(unsigned i=0;i<64;i++){if(close(events[i]))return 24;active[i]=0;}
 if(query(reader,64,0)||ioctl(events[64],PERF_EVENT_IOC_SET_BPF,programs[64]))return 25;active[64]=1;
 if(query(reader,64,0)||close(events[64]))return 26;active[64]=0;
 if(query(reader,64,0)||close(reader))return 27;
 for(unsigned i=0;i<65;i++)if(close(programs[i]))return 28;
 return 0;
}
