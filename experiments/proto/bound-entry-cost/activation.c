// SPDX-License-Identifier: GPL-2.0-only
// Test carrier only: existing Linux text publication and Tasks RCU APIs.
#include <linux/module.h>
#include <linux/bpf.h>
#include <linux/filter.h>
#include <linux/btf_ids.h>
#include <linux/static_call.h>
#include <linux/rcupdate.h>
#include <linux/kthread.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include <linux/ktime.h>
#include <linux/delay.h>
#include "activation.h"
static unsigned long enter_address,exit_address;
module_param(enter_address,ulong,0400);module_param(exit_address,ulong,0400);
static u64 absent_enter(struct bpf_prog *p,struct bpf_tramp_run_ctx *ctx){return 0;}
static void absent_exit(struct bpf_prog *p,u64 time,struct bpf_tramp_run_ctx *ctx){}
static noinline unsigned native_leaf(const void *context,const struct bpf_insn *unused){const u64 *ctx=context;asm volatile("":::"memory");return ((ctx[0]+ctx[1])&65535U)|(1U<<16);}
DEFINE_STATIC_CALL(bound_entry,native_leaf);
DEFINE_STATIC_CALL(native_entry,native_leaf);
DEFINE_STATIC_CALL(guard_enter,absent_enter);
DEFINE_STATIC_CALL(guard_exit,absent_exit);
static noinline unsigned native_scalar(u64 a,u64 b){asm volatile("":::"memory");return ((a+b)&65535U)|(1U<<16);}
static noinline unsigned bound_scalar(u64 a,u64 b){u64 args[2]={a,b};return static_call(bound_entry)(args,NULL);}
static struct bpf_prog *bound;
static DEFINE_MUTEX(publish_lock);
static bool ready,released,patched_ready,drained;
static u64 expired;
__bpf_kfunc_start_defs();
__bpf_kfunc void entry_pause(void){u64 deadline=ktime_get_ns()+10ULL*NSEC_PER_SEC;smp_store_release(&ready,true);while(!smp_load_acquire(&released)&&ktime_get_ns()<deadline)cpu_relax();if(!smp_load_acquire(&released))WRITE_ONCE(expired,READ_ONCE(expired)+1);}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(entry_ids)
BTF_ID_FLAGS(func,entry_pause)
BTF_KFUNCS_END(entry_ids)
static const struct btf_kfunc_id_set entry_set={.owner=THIS_MODULE,.set=&entry_ids};
struct worker {struct task_struct *task;u64 calls[2],bad;};
static struct worker workers[4];
static int work(void *data){struct worker *w=data;u64 input[12]={1};while(!kthread_should_stop()){
 unsigned i;for(i=0;i<32;i++){unsigned out=static_call(bound_entry)(input,NULL),version=out>>16;if(version<1||version>2||(out&65535)!=(input[0]&65535))w->bad++;else w->calls[version-1]++;input[0]++;}
 cond_resched_tasks_rcu_qs();
 }return 0;}
static void stop_workers(void){unsigned i;for(i=0;i<4;i++)if(workers[i].task){kthread_stop(workers[i].task);workers[i].task=NULL;}}
static long command(struct file *file,unsigned cmd,unsigned long arg){
 if(cmd==ENTRY_RELEASE){smp_store_release(&released,true);return 0;}
 if(cmd==ENTRY_RESET){WRITE_ONCE(ready,false);WRITE_ONCE(released,false);return 0;}
 if(cmd==ENTRY_HOLD){u64 input[12]={123};return static_call(bound_entry)(input,NULL);}
 if(cmd==ENTRY_STATUS){struct entry_status s={.ready=smp_load_acquire(&ready),.released=smp_load_acquire(&released),.expired=READ_ONCE(expired),.patched=smp_load_acquire(&patched_ready),.drained=smp_load_acquire(&drained)};unsigned i;for(i=0;i<4;i++){s.old_calls+=READ_ONCE(workers[i].calls[0]);s.new_calls+=READ_ONCE(workers[i].calls[1]);s.bad+=READ_ONCE(workers[i].bad);}return copy_to_user((void __user*)arg,&s,sizeof(s))?-EFAULT:0;}
 if(cmd==ENTRY_START){unsigned i;for(i=0;i<4;i++){if(workers[i].task)return -EBUSY;workers[i].task=kthread_create(work,&workers[i],"px2-bound/%u",i);if(IS_ERR(workers[i].task)){workers[i].task=NULL;stop_workers();return -ENOMEM;}kthread_bind(workers[i].task,i);wake_up_process(workers[i].task);}return 0;}
 if(cmd==ENTRY_STOP){stop_workers();return 0;}
 if(cmd==ENTRY_BIND){struct entry_binding r;struct bpf_prog *next=NULL,*old;u64 start,patched;
  if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;
  if(r.fd>=0){next=bpf_prog_get_type_dev(r.fd,BPF_PROG_TYPE_RAW_TRACEPOINT,false);if(IS_ERR(next))return PTR_ERR(next);if(!next->jited||next->sleepable||next->aux->max_ctx_offset>16){bpf_prog_put(next);return -EINVAL;}}
  mutex_lock(&publish_lock);old=bound;WRITE_ONCE(patched_ready,false);WRITE_ONCE(drained,false);start=ktime_get_ns();
  static_call_update(bound_entry,next?next->bpf_func:native_leaf);patched=ktime_get_ns();
  smp_store_release(&patched_ready,true);
  // All fixture entries are task-context and non-sleeping. A voluntary task
  // quiescent state after publication therefore follows every old invocation.
  // No read-side marker, lock, counter or binding lookup is emitted per call.
  synchronize_rcu_tasks();r.patch_ns=patched-start;r.grace_ns=ktime_get_ns()-patched;bound=next;smp_store_release(&drained,true);
  if(old)bpf_prog_put(old);
  mutex_unlock(&publish_lock);return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;
 }
 if(cmd==ENTRY_RUN){struct entry_trial r;u64 input[12]={0},start,sum=0;unsigned i;
  if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;
  if(r.repetitions<1||r.repetitions>4096||r.mode>5)return -EINVAL;
  input[0]=r.seed;mutex_lock(&publish_lock);
  if((r.mode==2||r.mode==3||r.mode==5)&&!bound){mutex_unlock(&publish_lock);return -ENOENT;}
  start=ktime_get_ns();
  if(r.mode==0)for(i=0;i<r.repetitions;i++)sum+=native_leaf(input,NULL);
  else if(r.mode==1)for(i=0;i<r.repetitions;i++)sum+=static_call(native_entry)(input,NULL);
  else if(r.mode==2)for(i=0;i<r.repetitions;i++)sum+=static_call(bound_entry)(input,NULL);
  else if(r.mode==3)for(i=0;i<r.repetitions;i++){struct bpf_tramp_run_ctx run={};u64 time=static_call(guard_enter)(bound,&run);if(time)sum+=static_call(bound_entry)(input,NULL);static_call(guard_exit)(bound,time,&run);}
  else if(r.mode==4)for(i=0;i<r.repetitions;i++)sum+=native_scalar(r.seed,7);
  else for(i=0;i<r.repetitions;i++)sum+=bound_scalar(r.seed,7);
  r.elapsed=ktime_get_ns()-start;r.result=sum;mutex_unlock(&publish_lock);
  return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;
 }
 return -ENOTTY;
}
static const struct file_operations ops={.owner=THIS_MODULE,.unlocked_ioctl=command};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="px2-bound-entry",.fops=&ops};
static int __init start(void){int error;if(!enter_address||!exit_address)return -EINVAL;static_call_update(guard_enter,(typeof(&absent_enter))enter_address);static_call_update(guard_exit,(typeof(&absent_exit))exit_address);error=register_btf_kfunc_id_set(BPF_PROG_TYPE_RAW_TRACEPOINT,&entry_set);return error?error:misc_register(&device);}
static void __exit finish(void){misc_deregister(&device);stop_workers();static_call_update(bound_entry,native_leaf);synchronize_rcu_tasks();if(bound)bpf_prog_put(bound);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: bound stock-JIT entry with external task draining");
