// SPDX-License-Identifier: GPL-2.0-only
/* Native carrier and separately run Linux static-call comparison. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/bpf.h>
#include <linux/btf_ids.h>
#include <linux/rcupdate.h>
#include <linux/ktime.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include <linux/static_call.h>
#include "abi.h"
#define CREATE_TRACE_POINTS
#include "rebind_trace.h"
static DEFINE_MUTEX(control_lock);
static struct rebind_request measurement;
static bool reached,released,active;
static noinline unsigned old_step(u64 seed){measurement.answer.helper_result=step_value(seed,0);measurement.answer.helper_calls++;return 0;}
static unsigned new_step(u64 seed);
DEFINE_STATIC_CALL(rebind_step,old_step);
__bpf_kfunc_start_defs();
__bpf_kfunc void rebind_pause(void){
 u64 deadline;
 if(!READ_ONCE(active)||!measurement.pause||READ_ONCE(reached))return;
 deadline=ktime_get_ns()+10ULL*NSEC_PER_SEC;smp_store_release(&reached,true);
 while(!smp_load_acquire(&released)&&ktime_get_ns()<deadline)cpu_relax();
 if(!smp_load_acquire(&released))measurement.timeouts++;
}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(rebind_ids)
BTF_ID_FLAGS(func,rebind_pause)
BTF_KFUNCS_END(rebind_ids)
static const struct btf_kfunc_id_set rebind_set={.owner=THIS_MODULE,.set=&rebind_ids};
static struct rebind_answer *body_answer(void){return &measurement.answer;}
static unsigned call_step(u64 seed){return static_call(rebind_step)(seed);}
#define BODY_NOINLINE noinline
#define BODY_UNROLL
#include "helper.h"
static noinline unsigned new_step(u64 seed){return replacement_body(seed);}
#include "body.h"
static long invoke(struct file *file,unsigned cmd,unsigned long arg){
 struct rebind_request input;u32 ready;long error=0;
 if(cmd==REBIND_POLL){ready=smp_load_acquire(&reached);return copy_to_user((void __user *)arg,&ready,sizeof(ready))?-EFAULT:0;}
 if(cmd==REBIND_RELEASE){smp_store_release(&released,true);return 0;}
 if(cmd==REBIND_NATIVE_SET){if(arg>1)return -EINVAL;static_call_update(rebind_step,arg?new_step:old_step);return 0;}
 if(cmd!=REBIND_RUN)return -EINVAL;
 if(copy_from_user(&input,(void __user *)arg,sizeof(input)))return -EFAULT;
 if(input.compiled>1||input.pause>1)return -EINVAL;
 mutex_lock(&control_lock);memset(&measurement,0,sizeof(measurement));
 measurement.seed=input.seed;measurement.compiled=input.compiled;measurement.pause=input.pause;
 WRITE_ONCE(reached,false);WRITE_ONCE(released,false);WRITE_ONCE(active,true);
 /* IRQs stay enabled so native text publication can complete its CPU rendezvous. */
 rcu_read_lock();preempt_disable();
 if(input.compiled)trace_active_close_tp(input.seed);else rebind_body(input.seed);
 preempt_enable();rcu_read_unlock();WRITE_ONCE(active,false);
 if(copy_to_user((void __user *)arg,&measurement,sizeof(measurement)))error=-EFAULT;
 mutex_unlock(&control_lock);return error;
}
static const struct file_operations operations={.owner=THIS_MODULE,.unlocked_ioctl=invoke};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="active-helper-close",.fops=&operations};
static int __init start(void){int e=register_btf_kfunc_id_set(BPF_PROG_TYPE_RAW_TRACEPOINT,&rebind_set);return e?e:misc_register(&device);}
static void __exit stop(void){misc_deregister(&device);}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: close a compiled helper while its frame is active");
