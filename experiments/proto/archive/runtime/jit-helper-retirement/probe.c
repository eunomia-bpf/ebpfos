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
#include <linux/kprobes.h>
#include "abi.h"
#define CREATE_TRACE_POINTS
#include "rebind_trace.h"
static DEFINE_MUTEX(control_lock);
static struct rebind_request measurement;
static bool reached,released,active;
static DEFINE_SPINLOCK(watch_lock);
static struct retirement_watch watch;
struct free_instance { bool selected; };
static int free_entry(struct kretprobe_instance *instance,struct pt_regs *regs){
 struct free_instance *data=(void *)instance->data;
 u64 pointer=regs_get_kernel_argument(regs,0),size=regs_get_kernel_argument(regs,1),now;
 unsigned long flags;
 data->selected=false;
 spin_lock_irqsave(&watch_lock,flags);
 if(watch.code&&watch.code>=pointer&&watch.code-pointer<size){
  now=ktime_get_ns();data->selected=true;watch.entered++;watch.free_enter_ns=now;watch.block_bytes=size;
  watch.entered_before_release+=!READ_ONCE(released);
  watch.entered_before_caller_return+=!watch.caller_return_ns;
 }
 spin_unlock_irqrestore(&watch_lock,flags);return 0;
}
static int free_return(struct kretprobe_instance *instance,struct pt_regs *regs){
 struct free_instance *data=(void *)instance->data;unsigned long flags;
 if(data->selected){spin_lock_irqsave(&watch_lock,flags);watch.returned++;watch.free_return_ns=ktime_get_ns();spin_unlock_irqrestore(&watch_lock,flags);}
 return 0;
}
static struct kretprobe free_probe={.kp.symbol_name="bpf_prog_pack_free",.entry_handler=free_entry,.handler=free_return,.data_size=sizeof(struct free_instance),.maxactive=64};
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
 struct rebind_request input;struct retirement_watch snapshot;u64 code;u32 ready;long error=0;unsigned long flags;
 if(cmd==RETIRE_ARM){if(copy_from_user(&code,(void __user *)arg,sizeof(code)))return -EFAULT;spin_lock_irqsave(&watch_lock,flags);memset(&watch,0,sizeof(watch));watch.code=code;spin_unlock_irqrestore(&watch_lock,flags);return 0;}
 if(cmd==RETIRE_POLL){spin_lock_irqsave(&watch_lock,flags);snapshot=watch;snapshot.missed=READ_ONCE(free_probe.nmissed);spin_unlock_irqrestore(&watch_lock,flags);return copy_to_user((void __user *)arg,&snapshot,sizeof(snapshot))?-EFAULT:0;}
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
 if(input.compiled)trace_jit_retire_tp(input.seed);else rebind_body(input.seed);
 /* Timestamp after the compiled frames have returned, before RCU unlock. */
 spin_lock_irqsave(&watch_lock,flags);if(!watch.caller_return_ns)watch.caller_return_ns=ktime_get_ns();spin_unlock_irqrestore(&watch_lock,flags);
 preempt_enable();rcu_read_unlock();WRITE_ONCE(active,false);
 if(copy_to_user((void __user *)arg,&measurement,sizeof(measurement)))error=-EFAULT;
 mutex_unlock(&control_lock);return error;
}
static const struct file_operations operations={.owner=THIS_MODULE,.unlocked_ioctl=invoke};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="jit-helper-retirement",.fops=&operations};
static int __init start(void){int e=register_kretprobe(&free_probe);if(e)return e;e=register_btf_kfunc_id_set(BPF_PROG_TYPE_RAW_TRACEPOINT,&rebind_set);if(!e)e=misc_register(&device);if(e)unregister_kretprobe(&free_probe);return e;}
static void __exit stop(void){misc_deregister(&device);unregister_kretprobe(&free_probe);}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: observe stock JIT block freeing after a live helper returns");
