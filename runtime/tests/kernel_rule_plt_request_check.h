/* SPDX-License-Identifier: GPL-2.0-only */
/* FSYNC requests use the normal rule loader and unchanged file methods. */
#include <sys/socket.h>
static cpu_set_t plt_request_cpus;
static int plt_request_rule(struct btf *types,unsigned process,uint64_t file,int selection)
{
 int context=btf__find_by_name_kind(types,"bpf_kernel_rule_ctx",BTF_KIND_STRUCT);
 check("request_context_type",context>0,1);
 const struct btf_type *type=btf__type_by_id(types,context);
 const struct btf_member *members=btf_members(type);unsigned process_offset=0,file_offset=0;
 for(unsigned m=0;m<btf_vlen(type);++m) {
  const char *name=btf__name_by_offset(types,members[m].name_off);
  if(!strcmp(name,"process"))process_offset=members[m].offset/8;
  if(!strcmp(name,"file_descriptor"))file_offset=members[m].offset/8;
 }
 check("request_process_field",process_offset>0,1);check("request_descriptor_field",file_offset>0,1);
 struct bpf_insn i[]={
  INS(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0),
  INS(BPF_LDX|BPF_MEM|BPF_DW,2,1,process_offset,0),
  INS(BPF_JMP|BPF_JNE|BPF_K,2,0,8,process),
  INS(BPF_LDX|BPF_MEM|BPF_DW,2,1,file_offset,0),
  INS(BPF_LD|BPF_DW|BPF_IMM,3,0,0,(uint32_t)file),
  INS(0,0,0,0,file>>32),
  INS(BPF_JMP|BPF_JNE|BPF_X,2,3,4,0),
  INS(BPF_LDX|BPF_MEM|BPF_DW,2,1,offsetof(struct bpf_kernel_rule_ctx,binding),0),
  INS(BPF_ALU64|BPF_AND|BPF_K,2,0,0,1),
  INS(BPF_JMP|BPF_JEQ|BPF_K,2,0,1,0),
  INS(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,selection),
  INS(BPF_JMP|BPF_EXIT,0,0,0,0)};
 char log[65536]={};int fd=rt_kernel_rule_load(i,sizeof(i)/sizeof(i[0]),log,sizeof(log),"file_request");
 FILE *out=fopen("/output/request-rule.log","w");if(out){fputs(log,out);fclose(out);}
 check("request_rule_load",fd>=0,1);return fd;
}
static void plt_request_run(FILE *out,int fd,const char *label,int selected,int async,int measure)
{
 struct plt_ring ring=plt_ring_open_entries(0,64);unsigned long tid=syscall(SYS_gettid);
 int progress=open("/dev/console",O_WRONLY);
 dprintf(progress,"PLT request begin %s pid=%d tid=%lu%c",label,getpid(),tid,10);
 uint64_t chosen=0,native=0,wrong=0;
 struct plt_cpu_counter counters[CPU_SETSIZE];
 for(int i=0;measure&&i<CPU_SETSIZE;++i)if(CPU_ISSET(i,&plt_request_cpus)) {
  counters[i]=plt_counter_open(i);plt_counter_start(&counters[i]);
 }
 uint64_t start=plt_clock();
 for(unsigned serial=0;serial<1000000;serial+=64) {
  struct io_uring_sqe sqes[64]={};struct io_uring_cqe cqes[64];uint64_t seen=0;
  for(unsigned j=0;j<64;++j) {
   sqes[j].opcode=IORING_OP_FSYNC;sqes[j].fd=fd;
   sqes[j].flags=async?IOSQE_ASYNC:0;sqes[j].user_data=((uint64_t)tid<<32)|(serial+j);
  }
  plt_ring_submit(&ring,sqes,64,cqes);
  for(unsigned j=0;j<64;++j) {
   uint64_t key=cqes[j].user_data;unsigned index=(uint32_t)key-serial;
   if((key>>32)!=tid||index>=64){++wrong;continue;}
   wrong+=!!(seen&(1ULL<<index));seen|=1ULL<<index;
   int expected=selected&&(key&1)?-EAGAIN:0;
   wrong+=cqes[j].res!=expected;chosen+=cqes[j].res==-EAGAIN;native+=cqes[j].res==0;
  }
  wrong+=seen!=~0ULL;
 }
 uint64_t elapsed=plt_clock()-start;struct plt_cpu_read count={};int error=measure?0:ENODATA;
 for(int i=0;measure&&i<CPU_SETSIZE;++i)if(CPU_ISSET(i,&plt_request_cpus)) {
  struct plt_cpu_read one=plt_counter_stop(&counters[i]);
  count.value+=one.value;count.enabled+=one.enabled;count.running+=one.running;
  if(counters[i].error)error=counters[i].error;
  if(counters[i].fd>=0)close(counters[i].fd);
 }
 check("request_million_results",wrong,0);check("request_selected_count",chosen,selected?500000:0);
 check("request_native_count",native,selected?500000:1000000);
 flockfile(out);
 fprintf(out,"%s,%d,%lu,%d,%d,1000000,%llu,%llu,%llu,%llu,%llu,%d,%llu,%llu\n",
  label,getpid(),tid,fd,async,(unsigned long long)chosen,(unsigned long long)native,
  (unsigned long long)wrong,(unsigned long long)elapsed,(unsigned long long)count.value,error,
  (unsigned long long)count.enabled,(unsigned long long)count.running);fflush(out);funlockfile(out);
 dprintf(progress,"PLT request end %s wrong=%llu%c",label,(unsigned long long)wrong,10);
 close(progress);plt_ring_close(&ring);
}
struct plt_request_thread { FILE *out;int fd,selected,async;unsigned index;pid_t tid; };
static void *plt_request_thread(void *opaque)
{
 struct plt_request_thread *t=opaque;
 check("request_thread_affinity",pthread_setaffinity_np(pthread_self(),sizeof(plt_request_cpus),&plt_request_cpus),0);
 t->tid=syscall(SYS_gettid);char label[32];snprintf(label,sizeof(label),"thread_%u",t->index);
 plt_request_run(t->out,t->fd,label,t->selected,t->async,0);return NULL;
}
/* SEND_ZC allocates a shadow notification even if the socket's issue path
 * later reports unsupported. This covers the second native allocator user. */
static void plt_request_notification(void)
{
 int pair[2];check("request_notify_pair",socketpair(AF_UNIX,SOCK_STREAM,0,pair),0);
 struct plt_ring ring=plt_ring_open(0);char data='x';
 struct io_uring_sqe sqe={.opcode=IORING_OP_SEND_ZC,.fd=pair[0],
  .addr=(uintptr_t)&data,.len=1,.user_data=7654321};
 struct io_uring_cqe result;plt_ring_submit(&ring,&sqe,1,&result);
 check("request_notify_identity",result.user_data,7654321);
 FILE *out=fopen("/output/request-notification.csv","w");check("request_notify_output",!!out,1);
 fprintf(out,"result,flags\n%d,%u\n",result.res,result.flags);fclose(out);
 recv(pair[1],&data,1,MSG_DONTWAIT);close(pair[0]);close(pair[1]);plt_ring_close(&ring);
}
static int plt_request_checks(struct btf *types)
{
 check("request_cpus",sched_getaffinity(0,sizeof(plt_request_cpus),&plt_request_cpus),0);
 int probe=object(),a=open("/merged/shared",O_RDONLY),b=open("/merged/shared",O_RDONLY);
 check("request_open_a",a>=0,1);check("request_open_b",b>=0,1);
 unsigned offset=0;int fops=btf__find_by_name_kind(types,"file_operations",BTF_KIND_STRUCT);
 check("request_method_slot",rt_btf_method_slot(types,fops,"fsync",&offset,NULL),0);
 struct l6_plt_file before=plt_file_info(probe,a,offset),other=plt_file_info(probe,b,offset);
 check("request_distinct_file_handles",before.identity!=other.identity,1);
 check("request_shared_inode",before.inode,other.inode);check("request_shared_device",before.device,other.device);
 FILE *memory=fopen("/output/request-memory.csv","w");check("request_memory",!!memory,1);
 fputs("type,bytes\n",memory);
 const char *names[]={"io_kiocb","ebpfos_task_rule","bpf_kernel_rule_ctx","ebpfos_task_rule_state"};
 for(unsigned i=0;i<4;++i) {
  int type=btf__find_by_name_kind(types,names[i],BTF_KIND_STRUCT);
  fprintf(memory,"%s,%lld\n",names[i],type>0?(long long)btf__resolve_size(types,type):-1LL);
 }
 fclose(memory);
 plt_capture("/sys/kernel/slab/io_kiocb/object_size","/output/request-slab-object.txt");
 plt_capture("/sys/kernel/slab/io_kiocb/slab_size","/output/request-slab-size.txt");
 FILE *out=fopen("/output/requests.csv","w");check("request_output",!!out,1);
 fputs("case,process,tid,fd,async,iterations,selected_returns,native_returns,wrong,nanoseconds,retired_instructions,perf_error,enabled,running\n",out);
 plt_request_run(out,a,"no_rule",0,0,1);
 if(getenv("L6_PLT_REQUEST_BASELINE")){fclose(out);close(a);close(b);close(probe);return 0;}
 int body=plt_body_export("/ovl-fsync.o","ovl_fsync","/output/request-body.log");
 unsigned target=btf__find_by_name_kind(types,"ovl_fsync",BTF_KIND_FUNC);check("request_target",target>0,1);
 struct bpf_kernel_rule_function fn={.btf_id=target,.prog_fd=body};
 struct bpf_kernel_rule_version version={.function_count=1,.function_btf_ids=(uintptr_t)&fn};
 int rule=plt_request_rule(types,getpid(),a,1),empty=plt_request_rule(types,getpid(),a,0);
 int link=rt_kernel_rule_link(rule,&version,1,0);check("request_link",link>=0,1);
 plt_request_run(out,a,"file_selected",1,0,1);
 plt_request_run(out,b,"file_unselected",0,0,1);
 plt_request_run(out,a,"forced_async",1,1,1);
 plt_request_notification();
 struct l6_plt_file live=plt_file_info(probe,a,offset);
 check("request_live_native_table",live.table,before.table);
 check("request_live_native_method",live.method,before.method);
 check("request_live_no_file_binding",live.binding,0);
 pthread_t threads[4];struct plt_request_thread work[4];
 for(unsigned i=0;i<4;++i) {
  work[i]=(struct plt_request_thread){out,i&1?b:a,!(i&1),!!(i&1),i,0};
  check("request_thread_create",pthread_create(&threads[i],NULL,plt_request_thread,&work[i]),0);
 }
 for(unsigned i=0;i<4;++i) {
  check("request_thread_join",pthread_join(threads[i],NULL),0);
  check("request_distinct_tid",work[i].tid!=getpid(),1);
 }
 fflush(NULL);pid_t child=fork();check("request_child_fork",child>=0,1);
 if(!child) {
  struct l6_plt_file inherited=plt_file_info(probe,a,offset);
  check("request_inherited_identity",inherited.identity,before.identity);
  plt_request_run(out,a,"other_process_inherited",0,0,1);fclose(out);_exit(0);
 }
 int status;check("request_child_wait",waitpid(child,&status,0),child);check("request_child_status",status,0);
 check("request_rollback",rt_kernel_rule_update(link,empty,rule),0);
 plt_request_run(out,a,"rollback",0,0,1);
 check("request_reselect",rt_kernel_rule_update(link,rule,empty),0);
 plt_request_run(out,a,"reselected",1,0,1);
 check("request_detach",bpf_link_detach(link),0);
 plt_request_run(out,a,"detached",0,0,1);
 struct l6_plt_file after=plt_file_info(probe,a,offset);
 check("request_native_table",after.table,before.table);check("request_native_method",after.method,before.method);
 check("request_no_file_binding",after.binding,0);
 fclose(out);close(link);close(rule);close(empty);close(body);close(a);close(b);close(probe);return 0;
}
