/* SPDX-License-Identifier: GPL-2.0-only */
/* Use the Linux io_uring ABI directly; no second loader or rule system. */
#include <linux/posix_types.h>
#include <linux/io_uring.h>
#include <sys/mman.h>
#include <dirent.h>
struct plt_ring {
 int fd;struct io_uring_params p;void *sq,*cq;struct io_uring_sqe *sqes;
 size_t sq_size,cq_size;
};
static struct plt_ring plt_ring_open_entries(unsigned flags,unsigned entries)
{
 struct plt_ring r={.p.flags=flags};
 r.fd=syscall(SYS_io_uring_setup,entries,&r.p);check("worker_ring_setup",r.fd>=0,1);
 r.sq_size=r.p.sq_off.array+r.p.sq_entries*sizeof(unsigned);
 r.cq_size=r.p.cq_off.cqes+r.p.cq_entries*sizeof(struct io_uring_cqe);
 if(r.p.features&IORING_FEAT_SINGLE_MMAP)r.sq_size=r.cq_size=r.sq_size>r.cq_size?r.sq_size:r.cq_size;
 r.sq=mmap(NULL,r.sq_size,PROT_READ|PROT_WRITE,MAP_SHARED,r.fd,IORING_OFF_SQ_RING);
 check("worker_sq_map",r.sq!=MAP_FAILED,1);
 r.cq=r.p.features&IORING_FEAT_SINGLE_MMAP?r.sq:mmap(NULL,r.cq_size,PROT_READ|PROT_WRITE,MAP_SHARED,r.fd,IORING_OFF_CQ_RING);
 check("worker_cq_map",r.cq!=MAP_FAILED,1);
 r.sqes=mmap(NULL,r.p.sq_entries*sizeof(*r.sqes),PROT_READ|PROT_WRITE,MAP_SHARED,r.fd,IORING_OFF_SQES);
 check("worker_sqes_map",r.sqes!=MAP_FAILED,1);return r;
}
static struct plt_ring plt_ring_open(unsigned flags)
{ return plt_ring_open_entries(flags,8); }
static void plt_ring_close(struct plt_ring *r)
{
 munmap(r->sqes,r->p.sq_entries*sizeof(*r->sqes));
 if(r->cq!=r->sq)munmap(r->cq,r->cq_size);
 munmap(r->sq,r->sq_size);close(r->fd);
}
static void plt_workers_gone(void)
{
 unsigned tasks=0;uint64_t start=plt_clock();
 do {
  DIR *dir=opendir("/proc/self/task");check("worker_task_list",!!dir,1);
  struct dirent *entry;tasks=0;
  while((entry=readdir(dir)))if(entry->d_name[0]>='0'&&entry->d_name[0]<='9')++tasks;
  closedir(dir);if(tasks==1)break;usleep(1000);
 }while(plt_clock()-start<30000000000ULL);
 check("worker_threads_reaped",tasks,1);
}
static void plt_ring_submit(struct plt_ring *r,const struct io_uring_sqe *entries,
 unsigned count,struct io_uring_cqe *results)
{
 unsigned *tail=r->sq+r->p.sq_off.tail,*mask=r->sq+r->p.sq_off.ring_mask;
 unsigned *array=r->sq+r->p.sq_off.array,*flags=r->sq+r->p.sq_off.flags;
 unsigned next=*tail;
 for(unsigned i=0;i<count;++i) {
  unsigned index=(next+i)&*mask;r->sqes[index]=entries[i];array[index]=index;
 }
 __atomic_store_n(tail,next+count,__ATOMIC_RELEASE);
 __atomic_thread_fence(__ATOMIC_SEQ_CST);
 for(unsigned submitted=0;submitted<count;) {
  unsigned enter=(*flags&IORING_SQ_NEED_WAKEUP)?IORING_ENTER_SQ_WAKEUP:0;
  long ret=syscall(SYS_io_uring_enter,r->fd,count-submitted,0,enter,NULL,0);
  if(ret<0&&errno==EINTR)continue;
  if(ret<0){perror("io_uring submit");exit(2);}submitted+=ret;
 }
 unsigned *head=r->cq+r->p.cq_off.head,*cqtail=r->cq+r->p.cq_off.tail;
 unsigned *cmask=r->cq+r->p.cq_off.ring_mask;
 struct io_uring_cqe *cqes=r->cq+r->p.cq_off.cqes;
 for(unsigned i=0;i<count;++i) {
  while(*head==__atomic_load_n(cqtail,__ATOMIC_ACQUIRE)) {
   long ret=syscall(SYS_io_uring_enter,r->fd,0,1,IORING_ENTER_GETEVENTS,NULL,0);
   if(ret<0&&errno!=EINTR){perror("io_uring wait");exit(2);}
  }
  results[i]=cqes[*head&*cmask];__atomic_store_n(head,*head+1,__ATOMIC_RELEASE);
 }
}
static long plt_ring_call(struct plt_ring *r,int fd,int async,int deferred,int expected)
{
 struct io_uring_sqe sqe={.opcode=IORING_OP_URING_CMD,.fd=fd,
  .flags=async?IOSQE_ASYNC:0,.cmd_op=deferred,.user_data=123};
 struct l6_plt_work_payload input={1000000,expected,0};memcpy(sqe.cmd,&input,sizeof(input));
 struct io_uring_cqe result;plt_ring_submit(r,&sqe,1,&result);
 check("worker_ring_identity",result.user_data,123);return result.res;
}
/* Existing task rule only: deferred execution receives no special policy. */
static int plt_worker_rule(int parent)
{
 struct bpf_insn insns[]={
  INS(BPF_LDX|BPF_MEM|BPF_DW,2,1,offsetof(struct bpf_kernel_rule_ctx,task),0),
  INS(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0),
  INS(BPF_JMP|BPF_JNE|BPF_K,2,0,1,parent),
  INS(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,1),
  INS(BPF_JMP|BPF_EXIT,0,0,0,0)};
 return rt_kernel_rule_load(insns,sizeof(insns)/sizeof(insns[0]),NULL,0,"worker_select");
}
static void plt_worker_record(FILE *out,int fd,const char *phase,const char *name,unsigned kind)
{
 struct l6_plt_work r={.kind=kind};
 check("worker_stats",ioctl(fd,L6_PLT_WORK_STATS,&r),0);
 check("worker_calls",r.calls,1000000);check("worker_other_returns",r.other_calls,0);
 fprintf(out,"%s,%s,%llu,%llu,%llu,%llu,%llu,%llu,%d,%llu,%llu,%llu,%d,%llu,%llu,%llu\n",
  phase,name,(unsigned long long)r.calls,(unsigned long long)r.wrong,
  (unsigned long long)r.flags,(unsigned long long)r.token,
  (unsigned long long)r.execution,(unsigned long long)r.ns,r.expected,
  (unsigned long long)r.instructions,(unsigned long long)r.enabled,
  (unsigned long long)r.running,r.perf_error,(unsigned long long)r.native_calls,
  (unsigned long long)r.selected_calls,(unsigned long long)r.other_calls);fflush(out);
}
static int plt_worker_checks(struct btf *types,int btf)
{
 unsigned target=btf__find_by_name_kind(types,"l6_plt_target",BTF_KIND_FUNC);
 int fd=object(),body=plt_body(btf,target,101),parent=syscall(SYS_gettid);
 int selected=plt_worker_rule(parent),empty=plt_worker_rule(0),link=-1;
 check("worker_rule_selected",selected>=0,1);check("worker_rule_empty",empty>=0,1);
 struct bpf_kernel_rule_function fn={.btf_obj_fd=btf,.btf_id=target,.prog_fd=body};
 struct bpf_kernel_rule_version version={.function_count=1,.function_btf_ids=(uintptr_t)&fn};
 FILE *out=fopen("/output/workers.csv","w");check("worker_output",!!out,1);
 fputs("phase,case,calls,wrong,task_flags,token,execution,nanoseconds,expected,retired_instructions,enabled,running,perf_error,native_calls,selected_calls,other_calls\n",out);
 const char *phases[]={"no_rule","selected","rollback","reselected","detached_inherited_workers"};
 struct plt_ring normal={.fd=-1},sqpoll={.fd=-1},local={.fd=-1};
 for(unsigned phase=0;phase<5;++phase) {
  if(phase==1){link=rt_kernel_rule_link(selected,&version,1,0);check("worker_link",link>=0,1);}
  if(phase==2)check("worker_rollback",rt_kernel_rule_update(link,empty,selected),0);
  if(phase==3)check("worker_reselect",rt_kernel_rule_update(link,selected,empty),0);
  if(phase==4)check("worker_detach",bpf_link_detach(link),0);
  syscall(SYS_gettid);int ordinary=phase==1||phase==3?101:17;
  check("worker_parent",ioctl(fd,L6_PLT_CALL,0),ordinary);
  if(phase!=4) {
   normal=plt_ring_open(0);sqpoll=plt_ring_open(IORING_SETUP_SQPOLL);
   local=plt_ring_open(IORING_SETUP_SINGLE_ISSUER|IORING_SETUP_DEFER_TASKRUN);
  }
  /* Queued-work default is the old stated limit; record violations instead
   * of installing a production check or asserting that this limit holds. */
  struct l6_plt_work input={.iterations=1000000,.expected=17};
  check("worker_queue_fput",ioctl(fd,L6_PLT_WORK,&input),0);
  plt_worker_record(out,fd,phases[phase],"fput_task_work",0);
  plt_ring_call(&normal,fd,0,0,ordinary);
  plt_worker_record(out,fd,phases[phase],"inline",1);
  plt_ring_call(&sqpoll,fd,0,0,17);
  plt_worker_record(out,fd,phases[phase],"sqpoll",1);
  plt_ring_call(&normal,fd,1,0,17);
  plt_worker_record(out,fd,phases[phase],"io_worker",1);
  plt_ring_call(&normal,fd,0,1,17);
  plt_worker_record(out,fd,phases[phase],"uring_task_work",2);
  plt_ring_call(&local,fd,0,1,17);
  plt_worker_record(out,fd,phases[phase],"uring_local_work",2);
  check("worker_parent_after",ioctl(fd,L6_PLT_CALL,0),ordinary);
  if(phase!=3) {
   plt_ring_close(&normal);plt_ring_close(&sqpoll);plt_ring_close(&local);plt_workers_gone();
  }
 }
 fclose(out);close(link);close(fd);close(selected);close(empty);close(body);return 0;
}
