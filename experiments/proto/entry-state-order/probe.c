// SPDX-License-Identifier: GPL-2.0-only
/* Test-only concurrent entry carrier, pause and separate Linux comparison. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/uaccess.h>
#include <linux/static_call.h>
#include <linux/rcupdate.h>
#include <linux/ktime.h>
#include <linux/bpf.h>
#include <linux/btf_ids.h>
#include "abi.h"
#define CREATE_TRACE_POINTS
#include "publication_trace.h"
static struct publication_answer native_answer;
static bool reached,released;
static u64 timeouts;
static struct publication_answer *body_answer(void){return &native_answer;}
#include "step.h"
static noinline unsigned old_a(u64 seed){return step_effect(seed,0,0);}
static noinline unsigned old_b(u64 seed){return step_effect(seed,1,0);}
static noinline unsigned new_a(u64 seed){return step_effect(seed,0,1);}
static noinline unsigned new_b(u64 seed){return step_effect(seed,1,1);}
DEFINE_STATIC_CALL(publication_a,old_a);
DEFINE_STATIC_CALL(publication_b,old_b);
static unsigned call_a(u64 seed){return static_call(publication_a)(seed);}
static unsigned call_b(u64 seed){return static_call(publication_b)(seed);}
__bpf_kfunc_start_defs();
__bpf_kfunc void entry_state_pause(void){
 u64 deadline=ktime_get_ns()+10ULL*NSEC_PER_SEC;
 smp_store_release(&reached,true);
 while(!smp_load_acquire(&released)&&ktime_get_ns()<deadline)cpu_relax();
 if(!smp_load_acquire(&released))timeouts++;
}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(pause_ids)
BTF_ID_FLAGS(func,entry_state_pause)
BTF_KFUNCS_END(pause_ids)
static const struct btf_kfunc_id_set pause_set={.owner=THIS_MODULE,.set=&pause_ids};
#define BODY_NOINLINE noinline
#define BODY_UNROLL
#include "body.h"
static long invoke(struct file *file,unsigned cmd,unsigned long arg){
 struct gate_request input;struct gate_observation observation;u32 ready;
 if(cmd==GATE_ARM){WRITE_ONCE(timeouts,0);WRITE_ONCE(reached,false);WRITE_ONCE(released,false);return 0;}
 if(cmd==GATE_POLL){ready=smp_load_acquire(&reached);return copy_to_user((void __user *)arg,&ready,sizeof(ready))?-EFAULT:0;}
 if(cmd==GATE_RELEASE){smp_store_release(&released,true);return 0;}
 if(cmd==GATE_OBSERVE){observation.answer=native_answer;observation.timeouts=READ_ONCE(timeouts);return copy_to_user((void __user *)arg,&observation,sizeof(observation))?-EFAULT:0;}
 if(cmd==GATE_RESET){memset(&native_answer,0,sizeof(native_answer));native_answer.version_state=ED_OLD_STATE;return 0;}
 if(cmd==GATE_NATIVE_SET){
  if(arg>3)return -EINVAL;
  static_call_update(publication_a,(arg&1)?new_a:old_a);
  static_call_update(publication_b,(arg&2)?new_b:old_b);return 0;
 }
 if(cmd!=GATE_RUN)return -EINVAL;
 if(copy_from_user(&input,(void __user *)arg,sizeof(input)))return -EFAULT;
 if(input.compiled>1||input.operation>ED_CALL_LATE||input.pause>1||input.reserved)return -EINVAL;
 /* No carrier lock excludes concurrent entries. IRQs stay enabled for text patching. */
 rcu_read_lock();preempt_disable();
 if(input.compiled)trace_entry_state_tp(input.seed,input.operation,input.pause);
 else publication_body(input.seed,input.operation,input.pause);
 preempt_enable();rcu_read_unlock();return 0;
}
static const struct file_operations operations={.owner=THIS_MODULE,.unlocked_ioctl=invoke};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="entry-state-order",.fops=&operations};
static int __init start(void){int e=register_btf_kfunc_id_set(BPF_PROG_TYPE_RAW_TRACEPOINT,&pause_set);return e?e:misc_register(&device);}
static void __exit stop(void){misc_deregister(&device);}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: state selection before or after the entry permit");
