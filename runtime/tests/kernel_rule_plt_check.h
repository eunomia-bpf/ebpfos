/* SPDX-License-Identifier: GPL-2.0-only */
/* Included after the existing rule controller's helpers. */
#include <pthread.h>
#include <stdatomic.h>
#include <time.h>
struct l6_plt_worker {
 pthread_t thread;
 _Atomic int tid, expected, ack, strict_done;
 _Atomic unsigned long long strict_calls, load_calls, wrong;
};
static struct l6_plt_worker plt_workers[4];
static _Atomic int plt_mode, plt_generation;
static uint64_t plt_clock(void)
{
 struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);
 return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;
}
static void *plt_worker(void *opaque)
{
 struct l6_plt_worker *w=opaque;int fd=open("/dev/l6-rules",O_RDWR),seen=0;
 atomic_store(&w->tid,syscall(SYS_gettid));
 if(fd<0){atomic_fetch_add(&w->wrong,1);return NULL;}
 while(atomic_load(&plt_mode)!=3) {
  int generation=atomic_load(&plt_generation),mode=atomic_load(&plt_mode);
  if(generation!=seen) {
   /* A completed ordinary syscall provides the next return to user mode.
    * The subsequent target call must observe the newly published binding. */
   syscall(SYS_gettid);
   long actual=ioctl(fd,L6_PLT_CALL,0);
   if(actual!=atomic_load(&w->expected))atomic_fetch_add(&w->wrong,1);
   seen=generation;atomic_store(&w->ack,generation);
   if(mode==1) {
    int expected=atomic_load(&w->expected);
    for(unsigned i=0;i<1000000;++i) {
     long value=ioctl(fd,L6_PLT_CALL,0);
     if(value!=expected)atomic_fetch_add(&w->wrong,1);
    }
    atomic_store(&w->strict_calls,1000000);atomic_store(&w->strict_done,1);
   }
  } else if(mode==2) {
   long value=ioctl(fd,L6_PLT_CALL,0);
   if(value!=17&&value!=101&&value!=201)atomic_fetch_add(&w->wrong,1);
   atomic_fetch_add(&w->load_calls,1);
  } else sched_yield();
 }
 close(fd);return NULL;
}
static int plt_rule(int swap,int parent)
{
 struct bpf_insn insns[32];int n=0;
 insns[n++]=INS(BPF_LDX|BPF_MEM|BPF_DW,2,1,offsetof(struct bpf_kernel_rule_ctx,task),0);
 for(int i=0;i<5;++i) {
  int tid=i==4?parent:atomic_load(&plt_workers[i].tid);
  int version=i==4?1:((i&1)^swap)+1;
  insns[n++]=INS(BPF_JMP|BPF_JNE|BPF_K,2,0,2,tid);
  insns[n++]=INS(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,version);
  insns[n++]=INS(BPF_JMP|BPF_EXIT,0,0,0,0);
 }
 insns[n++]=INS(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0);
 insns[n++]=INS(BPF_JMP|BPF_EXIT,0,0,0,0);
 char log[65536]={};int fd=rt_kernel_rule_load(insns,n,log,sizeof(log),"thread_select");
 FILE *out=fopen(swap?"/output/thread-rule-swap.log":"/output/thread-rule.log","w");
 if(out){fputs(log,out);fclose(out);}check("thread_rule_verified",fd>=0,1);return fd;
}
static int plt_body_export(const char *input,const char *function,const char *output)
{
 char log[65536]={};
 struct bpf_object *object=bpf_object__open_file(input,NULL);
 check("thread_body_object",libbpf_get_error(object),0);
 struct bpf_program *program=bpf_object__next_program(object,NULL);
 check("thread_body_program",program!=NULL,1);
 bpf_program__set_type(program,BPF_PROG_TYPE_TRACING);
 bpf_program__set_expected_attach_type(program,BPF_TRACE_REPLACE);
 bpf_program__set_flags(program,BPF_F_EBPFOS_COMPONENT);
 check("thread_body_target",bpf_program__set_attach_target(program,0,function),0);
 bpf_program__set_log_buf(program,log,sizeof(log));bpf_program__set_log_level(program,1);
 int error=bpf_object__load(object);
 FILE *out=fopen(output,"w");if(out){fputs(log,out);fclose(out);}
 check("thread_body_verified",error,0);
 int fd=fcntl(bpf_program__fd(program),F_DUPFD_CLOEXEC,3);
 check("thread_body_reference",fd>=0,1);bpf_object__close(object);return fd;
}
static int plt_body(int btf,unsigned target,int value)
{
 char input[128],output[128];
 snprintf(input,sizeof(input),"/body-%d.o",value);
 snprintf(output,sizeof(output),"/output/body-%d-verifier.log",value);
 return plt_body_export(input,"l6_plt_target",output);
}
static void plt_acknowledge(int swap,int native)
{
 for(int i=0;i<4;++i)atomic_store(&plt_workers[i].expected,native?17:(((i&1)^swap)?201:101));
 int generation=atomic_fetch_add(&plt_generation,1)+1;
 for(int i=0;i<4;++i)while(atomic_load(&plt_workers[i].ack)!=generation)usleep(100);
}
static int plt_checks(struct btf *types,int btf)
{
 unsigned target=btf__find_by_name_kind(types,"l6_plt_target",BTF_KIND_FUNC);
 check("thread_target",target>0,1);
 int counter_fd=object();struct l6_plt_sample counter={.iterations=1000000};
 check("counter_probe",ioctl(counter_fd,L6_PLT_SAMPLE,&counter),0);close(counter_fd);
 check("counter_probe_result",counter.result,17000000);
 FILE *counter_out=fopen("/output/probe-counter.csv","w");check("counter_probe_output",!!counter_out,1);
 fprintf(counter_out,"iterations,nanoseconds,retired_instructions,perf_error,token\n%llu,%llu,%llu,%d,%u\n",(unsigned long long)counter.iterations,(unsigned long long)counter.ns,(unsigned long long)counter.instructions,counter.perf_error,counter.token);fclose(counter_out);
 for(int i=0;i<4;++i)check("thread_create",pthread_create(&plt_workers[i].thread,NULL,plt_worker,&plt_workers[i]),0);
 for(int i=0;i<4;++i)while(!atomic_load(&plt_workers[i].tid))usleep(100);
 int programs[2]={plt_body(btf,target,101),plt_body(btf,target,201)};
 unsigned ids[2];
 for(int i=0;i<2;++i) {
  struct bpf_prog_info info={};unsigned size=sizeof(info);
  check("thread_body_info",bpf_prog_get_info_by_fd(programs[i],&info,&size),0);
  check("thread_body_jited",info.jited_prog_len>0,1);
  check("thread_body_admitted",info.verified_insns>0,1);ids[i]=info.id;
 }
 struct bpf_kernel_rule_function targets[2]={
  {.btf_obj_fd=btf,.btf_id=target,.prog_fd=programs[0]},
  {.btf_obj_fd=btf,.btf_id=target,.prog_fd=programs[1]}};
 struct bpf_kernel_rule_version versions[2]={
  {.function_count=1,.function_btf_ids=(uintptr_t)&targets[0]},
  {.function_count=1,.function_btf_ids=(uintptr_t)&targets[1]}};
 int original=plt_rule(0,syscall(SYS_gettid)),swapped=plt_rule(1,syscall(SYS_gettid));
 int link=rt_kernel_rule_link(original,versions,2,0);check("thread_link_create",link>=0,1);
 atomic_store(&plt_mode,1);plt_acknowledge(0,0);
 for(int i=0;i<4;++i)while(!atomic_load(&plt_workers[i].strict_done))usleep(100);
 for(int i=0;i<4;++i)check("thread_million_wrong",atomic_load(&plt_workers[i].wrong),0);
 atomic_store(&plt_mode,2);
 FILE *updates=fopen("/output/thread-updates.csv","w");check("thread_update_output",!!updates,1);
 fputs("round,operation,nanoseconds,threads_acknowledged\n",updates);
 for(unsigned round=0;round<32;++round) {
  uint64_t start=plt_clock();check("thread_switch",rt_kernel_rule_update(link,swapped,original),0);
  uint64_t elapsed=plt_clock()-start;plt_acknowledge(1,0);
  fprintf(updates,"%u,switch,%llu,4\n",round,(unsigned long long)elapsed);fflush(updates);
  start=plt_clock();check("thread_rollback",rt_kernel_rule_update(link,original,swapped),0);
  elapsed=plt_clock()-start;plt_acknowledge(0,0);
  fprintf(updates,"%u,rollback,%llu,4\n",round,(unsigned long long)elapsed);fflush(updates);
 }
 fclose(updates);
 int fd=object();struct l6_plt_sample contexts={.iterations=1000000};
 check("context_selected_task",ioctl(fd,L6_PLT_CALL,0),101);
 check("context_run",ioctl(fd,L6_PLT_CONTEXT,&contexts),0);
 check("context_token",contexts.token>0,1);
 check("softirq_default_calls",contexts.softirq_calls,1000000);
 check("softirq_wrong",contexts.softirq_wrong,0);
 check("softirq_context",contexts.softirq_context,1000000);
 check("kthread_default_calls",contexts.kthread_calls,1000000);
 check("kthread_wrong",contexts.kthread_wrong,0);
 check("kthread_context",contexts.kthread_context,1000000);
 FILE *out=fopen("/output/thread-contexts.csv","w");
 fprintf(out,"context,calls,wrong,context_matches,initiating_token\nsoftirq,%llu,%llu,%llu,%u\nkthread,%llu,%llu,%llu,%u\n",(unsigned long long)contexts.softirq_calls,(unsigned long long)contexts.softirq_wrong,(unsigned long long)contexts.softirq_context,contexts.token,(unsigned long long)contexts.kthread_calls,(unsigned long long)contexts.kthread_wrong,(unsigned long long)contexts.kthread_context,contexts.token);fclose(out);close(fd);
 for(int i=0;i<4;++i)while(atomic_load(&plt_workers[i].load_calls)<1000000)usleep(100);
 check("thread_detach",bpf_link_detach(link),0);close(link);plt_acknowledge(0,1);
 atomic_store(&plt_mode,3);
 out=fopen("/output/threads.csv","w");fputs("thread,tid,strict_calls,load_calls,wrong\n",out);
 for(int i=0;i<4;++i) {
  check("thread_join",pthread_join(plt_workers[i].thread,NULL),0);
  check("thread_final_wrong",atomic_load(&plt_workers[i].wrong),0);
  fprintf(out,"%d,%d,%llu,%llu,%llu\n",i,atomic_load(&plt_workers[i].tid),atomic_load(&plt_workers[i].strict_calls),atomic_load(&plt_workers[i].load_calls),atomic_load(&plt_workers[i].wrong));
 }
 fclose(out);close(original);close(swapped);close(programs[0]);close(programs[1]);
 out=fopen("/output/thread-retirement.csv","w");fputs("body_id,reclaimed,wait_nanoseconds\n",out);
 for(int i=0;i<2;++i) {
  uint64_t start=plt_clock();int reclaimed=0;
  while(plt_clock()-start<30000000000ULL) {
   int ref=bpf_prog_get_fd_by_id(ids[i]);
   if(ref<0&&errno==ENOENT){reclaimed=1;break;}
   if(ref>=0)close(ref);syscall(SYS_gettid);usleep(10000);
  }
  fprintf(out,"%u,%d,%llu\n",ids[i],reclaimed,(unsigned long long)(plt_clock()-start));
  check("thread_body_reclaimed",reclaimed,1);
 }
 fclose(out);puts("four-thread versions, live switch, rollback and default contexts: PASS");return 0;
}
