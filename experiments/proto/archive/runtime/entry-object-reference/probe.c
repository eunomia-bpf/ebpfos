// SPDX-License-Identifier: GPL-2.0-only
/* Test-only concurrent entry carrier, pause and separate Linux comparison. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/uaccess.h>
#include <linux/static_call.h>
#include <linux/rcupdate.h>
#include <linux/ktime.h>
#include <linux/refcount.h>
#include <linux/slab.h>
#include <linux/kprobes.h>
#include <linux/bpf.h>
#include <linux/btf_ids.h>
#include "abi.h"
#define CREATE_TRACE_POINTS
#include "publication_trace.h"
static struct publication_answer native_answer;
static bool reached,released;
static u64 timeouts;
static DEFINE_SPINLOCK(watch_lock);
static struct lifetime_watch lifetime;
static pid_t watch_owner;
static DEFINE_PER_CPU(bool,in_compiled_entry);
struct native_state_object { u64 id,value; refcount_t refs; };
static DEFINE_SPINLOCK(slot_lock);
static struct native_state_object *native_slot;
static void note_acquire(u64 id){
 unsigned long flags;spin_lock_irqsave(&watch_lock,flags);
 if(id==0)lifetime.old_acquires++;else if(id==1)lifetime.new_acquires++;
 spin_unlock_irqrestore(&watch_lock,flags);
}
static void note_drop(u64 id,unsigned count){
 unsigned long flags;spin_lock_irqsave(&watch_lock,flags);
 if(id==0){lifetime.old_drop_two+=count==2;lifetime.old_drop_one+=count==1;}
 else if(id==1){lifetime.new_drop_two+=count==2;lifetime.new_drop_one+=count==1;}
 spin_unlock_irqrestore(&watch_lock,flags);
}
static void note_final(u64 id){
 unsigned long flags;spin_lock_irqsave(&watch_lock,flags);
 if(id==0){lifetime.old_final++;lifetime.old_final_before_release+=!smp_load_acquire(&released);}
 else if(id==1){lifetime.new_final++;lifetime.new_final_before_release+=!smp_load_acquire(&released);}
 spin_unlock_irqrestore(&watch_lock,flags);
}
static bool watched(void){return current->tgid==READ_ONCE(watch_owner);}
static int acquire_probe_entry(struct kprobe *kp,struct pt_regs *regs){
 struct native_state_object *p=(void *)regs_get_kernel_argument(regs,0);
 if(watched()&&p)note_acquire(READ_ONCE(p->id));
 return 0;
}
static int drop_probe_entry(struct kprobe *kp,struct pt_regs *regs){
 struct native_state_object *p=(void *)regs_get_kernel_argument(regs,0);
 if(watched()&&p)note_drop(READ_ONCE(p->id),refcount_read(&p->refs));
 return 0;
}
static int final_probe_entry(struct kprobe *kp,struct pt_regs *regs){
 struct native_state_object *p=(void *)regs_get_kernel_argument(regs,1);
 if(watched()&&p)note_final(READ_ONCE(p->id));
 return 0;
}
static struct kprobe watch_probes[]={
 {.symbol_name="bpf_refcount_acquire_impl",.pre_handler=acquire_probe_entry},
 {.symbol_name="bpf_obj_drop_impl",.pre_handler=drop_probe_entry},
 {.symbol_name="bpf_mem_free_rcu",.pre_handler=final_probe_entry},
};
static struct publication_answer *body_answer(void){return &native_answer;}
static struct native_state_object *object_acquire(void){
 struct native_state_object *p;unsigned long flags;
 spin_lock_irqsave(&slot_lock,flags);p=native_slot;
 if(p&&!refcount_inc_not_zero(&p->refs))p=NULL;
 spin_unlock_irqrestore(&slot_lock,flags);if(p)note_acquire(p->id);return p;
}
static void object_drop(struct native_state_object *p){
 note_drop(p->id,refcount_read(&p->refs));
 if(refcount_dec_and_test(&p->refs)){note_final(p->id);kfree(p);}
}
static unsigned object_publish(unsigned generation){
 struct native_state_object *p,*old;unsigned long flags;
 p=kzalloc(sizeof(*p),GFP_ATOMIC);if(!p)return 1;
 p->id=generation;p->value=generation?ED_NEW_STATE:ED_OLD_STATE;refcount_set(&p->refs,1);
 spin_lock_irqsave(&slot_lock,flags);old=native_slot;native_slot=p;spin_unlock_irqrestore(&slot_lock,flags);
 if(old){native_answer.owner_removed_id=old->id;native_answer.owner_removed_value=old->value;object_drop(old);}
 native_answer.version_state=p->value;return 0;
}
static unsigned object_cleanup(void){
 struct native_state_object *p;unsigned long flags;
 spin_lock_irqsave(&slot_lock,flags);p=native_slot;native_slot=NULL;spin_unlock_irqrestore(&slot_lock,flags);
 if(p)object_drop(p);
 return 0;
}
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
__bpf_kfunc void entry_object_pause(void){
 u64 deadline=ktime_get_ns()+60ULL*NSEC_PER_SEC;
 smp_store_release(&reached,true);
 while(!smp_load_acquire(&released)&&ktime_get_ns()<deadline)cpu_relax();
 if(!smp_load_acquire(&released))timeouts++;
}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(pause_ids)
BTF_ID_FLAGS(func,entry_object_pause)
BTF_KFUNCS_END(pause_ids)
static const struct btf_kfunc_id_set pause_set={.owner=THIS_MODULE,.set=&pause_ids};
#define BODY_NOINLINE noinline
#define BODY_UNROLL
#define referenced_state native_state_object
#include "body.h"
static long invoke(struct file *file,unsigned cmd,unsigned long arg){
 struct gate_request input;struct gate_observation observation;u32 ready;unsigned long flags;
 if(cmd==GATE_WATCH_ARM){spin_lock_irqsave(&watch_lock,flags);memset(&lifetime,0,sizeof(lifetime));watch_owner=current->tgid;spin_unlock_irqrestore(&watch_lock,flags);return 0;}
 if(cmd==GATE_ARM){WRITE_ONCE(timeouts,0);WRITE_ONCE(reached,false);WRITE_ONCE(released,false);return 0;}
 if(cmd==GATE_POLL){ready=smp_load_acquire(&reached);return copy_to_user((void __user *)arg,&ready,sizeof(ready))?-EFAULT:0;}
 if(cmd==GATE_RELEASE){smp_store_release(&released,true);return 0;}
 if(cmd==GATE_OBSERVE){observation.answer=native_answer;observation.timeouts=READ_ONCE(timeouts);spin_lock_irqsave(&watch_lock,flags);observation.lifetime=lifetime;observation.lifetime.missed=watch_probes[0].nmissed+watch_probes[1].nmissed+watch_probes[2].nmissed;spin_unlock_irqrestore(&watch_lock,flags);return copy_to_user((void __user *)arg,&observation,sizeof(observation))?-EFAULT:0;}
 if(cmd==GATE_RESET){memset(&native_answer,0,sizeof(native_answer));native_answer.version_state=ED_OLD_STATE;return 0;}
 if(cmd==GATE_NATIVE_SET){
  if(arg>3)return -EINVAL;
  static_call_update(publication_a,(arg&1)?new_a:old_a);
  static_call_update(publication_b,(arg&2)?new_b:old_b);return 0;
 }
 if(cmd!=GATE_RUN)return -EINVAL;
 if(copy_from_user(&input,(void __user *)arg,sizeof(input)))return -EFAULT;
 if(input.compiled>1||input.operation>ED_CLEANUP||input.pause>1||input.reserved)return -EINVAL;
 /* No carrier lock excludes concurrent entries. IRQs stay enabled for text patching. */
 rcu_read_lock();preempt_disable();
 if(input.compiled){this_cpu_write(in_compiled_entry,true);trace_entry_object_tp(input.seed,input.operation,input.pause);this_cpu_write(in_compiled_entry,false);}
 else publication_body(input.seed,input.operation,input.pause);
 preempt_enable();rcu_read_unlock();return 0;
}
static const struct file_operations operations={.owner=THIS_MODULE,.unlocked_ioctl=invoke};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="entry-object-reference",.fops=&operations};
static int __init start(void){int e,i;for(i=0;i<ARRAY_SIZE(watch_probes);i++){e=register_kprobe(&watch_probes[i]);if(e)goto fail;}e=register_btf_kfunc_id_set(BPF_PROG_TYPE_SCHED_CLS,&pause_set);if(!e)e=misc_register(&device);if(!e)return 0;fail:while(i--)unregister_kprobe(&watch_probes[i]);return e;}
static void __exit stop(void){int i;misc_deregister(&device);object_cleanup();for(i=0;i<ARRAY_SIZE(watch_probes);i++)unregister_kprobe(&watch_probes[i]);}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: stock object references held across entry closure");
