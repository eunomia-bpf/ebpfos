/* SPDX-License-Identifier: GPL-2.0-only */
/* Paired controls use this same controller and the same probe on all kernels. */
#include <linux/perf_event.h>
struct plt_cpu_counter { int fd, error; uint64_t enabled, running; };
struct plt_cpu_read { uint64_t value, enabled, running; };
static cpu_set_t plt_counter_cpus;
static struct plt_cpu_counter plt_counters[CPU_SETSIZE];
static struct plt_cpu_counter plt_counter_open(int cpu)
{
 struct perf_event_attr attr={.type=PERF_TYPE_HARDWARE,.size=sizeof(attr),
  .config=PERF_COUNT_HW_INSTRUCTIONS,.disabled=1,.pinned=1,.exclude_user=1,.exclude_hv=1,
  .read_format=PERF_FORMAT_TOTAL_TIME_ENABLED|PERF_FORMAT_TOTAL_TIME_RUNNING};
 int fd=syscall(SYS_perf_event_open,&attr,-1,cpu,-1,0);
 return (struct plt_cpu_counter){fd,fd<0?errno:0};
}
static void plt_counter_start(struct plt_cpu_counter *c)
{
 if(c->fd<0)return;
 struct plt_cpu_read before={};
 if(ioctl(c->fd,PERF_EVENT_IOC_RESET,0))c->error=errno;
 if(read(c->fd,&before,sizeof(before))!=sizeof(before))c->error=errno?errno:EIO;
 c->enabled=before.enabled;c->running=before.running;
 if(ioctl(c->fd,PERF_EVENT_IOC_ENABLE,0))c->error=errno;
}
static struct plt_cpu_read plt_counter_stop(struct plt_cpu_counter *c)
{
 struct plt_cpu_read value={};
 if(c->fd<0)return value;
 if(ioctl(c->fd,PERF_EVENT_IOC_DISABLE,0))c->error=errno;
 if(read(c->fd,&value,sizeof(value))!=sizeof(value))c->error=errno?errno:EIO;
 value.enabled-=c->enabled;value.running-=c->running;
 return value;
}
static void plt_memory_snapshot(int fd,const char *mode)
{
 struct l6_plt_info info={};
 FILE *symbols=fopen("/proc/kallsyms","r");check("cost_symbols",!!symbols,1);
 char line[512],name[256],kind;unsigned long long address;
 while(fgets(line,sizeof(line),symbols)) {
  if(sscanf(line,"%llx %c %255s",&address,&kind,name)!=3)continue;
  if(!strcmp(name,"_stext"))info.text.start=address;
  if(!strcmp(name,"_etext"))info.text.end=address;
 }
 fclose(symbols);check("cost_text_extent",info.text.start&&info.text.end>info.text.start,1);
 check("cost_page_walk",ioctl(fd,L6_PLT_INFO,&info),0);
 FILE *out=fopen("/output/memory.csv","a");check("cost_memory_output",!!out,1);
 fprintf(out,"%s,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu\n",mode,
 (unsigned long long)info.task_bytes,(unsigned long long)info.mm_bytes,
 (unsigned long long)info.private_task_binding_bytes,(unsigned long long)info.private_root,
 (unsigned long long)(info.text.end-info.text.start),
 (unsigned long long)info.text.pages4k,(unsigned long long)info.text.pages2m,(unsigned long long)info.text.pages1g,
 (unsigned long long)info.direct.pages4k,(unsigned long long)info.direct.pages2m,(unsigned long long)info.direct.pages1g,
 (unsigned long long)info.target.pages4k,(unsigned long long)info.target.pages2m,(unsigned long long)info.target.pages1g,
 (unsigned long long)info.target.first_pfn);fclose(out);
}
static void plt_process_snapshot(const char *mode)
{
 char path[128];snprintf(path,sizeof(path),"/output/maps-%s.txt",mode);
 FILE *in=fopen("/proc/self/maps","r");FILE *out=fopen(path,"w");check("cost_process_maps",in&&out,1);
 char line[512];while(fgets(line,sizeof(line),in))fputs(line,out);fclose(in);fclose(out);
 unsigned long pages[7]={};in=fopen("/proc/self/statm","r");
 check("cost_process_statm",!!in,1);
 check("cost_process_statm_fields",fscanf(in,"%lu %lu %lu %lu %lu %lu %lu",&pages[0],&pages[1],&pages[2],&pages[3],&pages[4],&pages[5],&pages[6]),7);fclose(in);
 out=fopen("/output/process.csv","a");check("cost_process_output",!!out,1);
 fprintf(out,"%s,%ld,%lu,%lu,%lu,%lu",mode,sysconf(_SC_PAGESIZE),pages[0],pages[1],pages[2],pages[5]);
 fputc(10,out);fclose(out);

}
static void plt_syscall_cost(FILE *out,const char *mode,int forking)
{
 const unsigned iterations=1000000;
 for(int i=0;i<CPU_SETSIZE;++i)if(CPU_ISSET(i,&plt_counter_cpus))plt_counters[i]=plt_counter_open(i);
 unsigned trials=forking?1:5;
 for(unsigned trial=0;trial<trials;++trial) {
  uint64_t sum=0;long expected=syscall(SYS_getpid);
  for(int i=0;i<CPU_SETSIZE;++i)if(CPU_ISSET(i,&plt_counter_cpus))plt_counter_start(&plt_counters[i]);
  uint64_t start=plt_clock();
  for(unsigned i=0;i<iterations;++i) {
   if(!forking)sum+=syscall(SYS_getpid);
   else {
    long child=syscall(SYS_fork);
    if(child<0){perror("cost fork");exit(2);}
    if(!child){long pid=syscall(SYS_getpid);syscall(SYS_exit,pid>0?0:3);__builtin_unreachable();}
    int status;long waited;
    do {waited=syscall(SYS_wait4,child,&status,0,NULL);}while(waited<0&&errno==EINTR);
    if(waited!=child||status){fprintf(stderr,"cost child failure %ld status %d\n",waited,status);exit(2);}
    sum+=1;
   }
  }
  uint64_t elapsed=plt_clock()-start;struct plt_cpu_read count={};int counter_error=0;
  for(int i=0;i<CPU_SETSIZE;++i)if(CPU_ISSET(i,&plt_counter_cpus)) {
   struct plt_cpu_read one=plt_counter_stop(&plt_counters[i]);
   count.value+=one.value;count.enabled+=one.enabled;count.running+=one.running;
   if(plt_counters[i].error)counter_error=plt_counters[i].error;
  }
  check(forking?"fork_first_result":"null_syscall_result",sum,forking?iterations:(uint64_t)expected*iterations);
  fprintf(out,"%s,%s,1,%u,%u,%llu,%llu,%d,%llu,%llu,%llu,all_guest_cpus\n",forking?"fork_first_syscall":"null_syscall",mode,trial,iterations,(unsigned long long)elapsed,(unsigned long long)count.value,counter_error,(unsigned long long)count.enabled,(unsigned long long)count.running,(unsigned long long)sum);fflush(out);
 }
 for(int i=0;i<CPU_SETSIZE;++i)if(CPU_ISSET(i,&plt_counter_cpus)&&plt_counters[i].fd>=0)close(plt_counters[i].fd);
}
static void plt_function_cost(FILE *out,int fd,const char *mode,unsigned versions,int unrelated,int expected)
{
 for(unsigned trial=0;trial<8;++trial) {
  struct l6_plt_sample sample={.iterations=1000000};
  check("cost_function_sample",ioctl(fd,unrelated?L6_PLT_UNRELATED:L6_PLT_SAMPLE,&sample),0);
  check("cost_function_result",sample.result,(uint64_t)expected*sample.iterations);
  fprintf(out,"%s,%s,%u,%u,%llu,%llu,%llu,%d,%llu,%llu,%llu,calling_task\n",unrelated?"unrelated_function":"source_function",mode,versions,trial,(unsigned long long)sample.iterations,(unsigned long long)sample.ns,(unsigned long long)sample.instructions,sample.perf_error,(unsigned long long)sample.enabled,(unsigned long long)sample.running,(unsigned long long)sample.result);fflush(out);
 }
}
static int plt_cost_checks(void)
{
 cpu_set_t allowed,pinned;check("cost_affinity",sched_getaffinity(0,sizeof(allowed),&allowed),0);
 plt_counter_cpus=allowed;
 int cpu=-1;for(int i=0;i<CPU_SETSIZE;++i)if(CPU_ISSET(i,&allowed))cpu=i;
 check("cost_cpu",cpu>=0,1);CPU_ZERO(&pinned);CPU_SET(cpu,&pinned);
 check("cost_pin",sched_setaffinity(0,sizeof(pinned),&pinned),0);
 long online=sysconf(_SC_NPROCESSORS_ONLN);check("cost_all_online_cpus",CPU_COUNT(&allowed),online);
 FILE *cpus=fopen("/output/counter-cpus.csv","w");check("cost_cpu_output",!!cpus,1);
 fputs("cpu,online_cpus,counters",cpus);fputc(10,cpus);
 for(int i=0;i<CPU_SETSIZE;++i)if(CPU_ISSET(i,&allowed)) {
  fprintf(cpus,"%d,%ld,%d",i,online,CPU_COUNT(&allowed));fputc(10,cpus);
 }
 fclose(cpus);

 int fd=object();FILE *out=fopen("/output/cost.csv","w");check("cost_output",!!out,1);
 fputs("case,mode,versions,trial,iterations,nanoseconds,retired_instructions,perf_error,enabled,running,checksum,counter_scope\n",out);
 FILE *memory=fopen("/output/memory.csv","w");check("cost_memory_header",!!memory,1);
 fputs("mode,task_bytes,mm_bytes,private_task_binding_bytes,private_root,text_bytes,text_4k,text_2m,text_1g,direct_4k,direct_2m,direct_1g,target_4k,target_2m,target_1g,target_pfn\n",memory);fclose(memory);
 plt_memory_snapshot(fd,"no_rule");
 FILE *process=fopen("/output/process.csv","w");check("cost_process_header",!!process,1);
 fputs("mode,page_bytes,virtual_pages,resident_pages,shared_pages,data_pages",process);fputc(10,process);fclose(process);
 plt_syscall_cost(out,"no_rule",0);
 plt_process_snapshot("before_fork");plt_syscall_cost(out,"no_rule",1);plt_process_snapshot("after_fork");
 plt_function_cost(out,fd,"no_rule",1,0,17);plt_function_cost(out,fd,"no_rule",1,1,17);
 plt_memory_snapshot(fd,"after_no_rule");fclose(out);close(fd);return 0;
}
