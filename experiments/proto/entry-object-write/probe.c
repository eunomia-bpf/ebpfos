/* SPDX-License-Identifier: GPL-2.0-only */
/* Test-only pause and separate native comparison; no compiled-path fallback. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/uaccess.h>
#include <linux/static_call.h>
#include <linux/rcupdate.h>
#include <linux/ktime.h>
#include <linux/refcount.h>
#include <linux/slab.h>
#include <linux/bpf.h>
#include <linux/btf_ids.h>
#include "abi.h"
static struct answer native_answer;
static bool reached, released;
static u64 timeouts;
struct native_counter_state { u64 id, value; refcount_t refs; };
static DEFINE_SPINLOCK(slot_lock);
static struct native_counter_state *native_slot;
static struct answer *body_answer(void) { return &native_answer; }
static struct native_counter_state *object_acquire(void) {
 struct native_counter_state *p; unsigned long flags;
 spin_lock_irqsave(&slot_lock, flags); p = native_slot;
 if (p && !refcount_inc_not_zero(&p->refs)) p = NULL;
 spin_unlock_irqrestore(&slot_lock, flags); return p;
}
static void object_drop(struct native_counter_state *p) { if (refcount_dec_and_test(&p->refs)) kfree(p); }
static unsigned object_publish(unsigned generation) {
 u64 initial = ED_INITIAL; struct native_counter_state *p, *old; unsigned long flags;
 if (generation) {
  struct native_counter_state *source = object_acquire(); if (!source) return 1;
  initial = READ_ONCE(source->value); object_drop(source);
 }
 p = kzalloc(sizeof(*p), GFP_ATOMIC); if (!p) return 1;
 p->id = generation; p->value = initial; refcount_set(&p->refs, 1);
 spin_lock_irqsave(&slot_lock, flags); old = native_slot; native_slot = p; spin_unlock_irqrestore(&slot_lock, flags);
 if (old) { native_answer.removed_id = old->id; native_answer.removed_value = READ_ONCE(old->value); object_drop(old); }
 native_answer.copied_value = initial; return 0;
}
static unsigned object_sample(void) {
 struct native_counter_state *p = object_acquire(); if (!p) return 1;
 native_answer.current_id = p->id; native_answer.current_value = READ_ONCE(p->value); object_drop(p); return 0;
}
static unsigned object_cleanup(void) {
 struct native_counter_state *p; unsigned long flags;
 spin_lock_irqsave(&slot_lock, flags); p = native_slot; native_slot = NULL; spin_unlock_irqrestore(&slot_lock, flags);
 if (p) object_drop(p);
 return 0;
}
#include "step.h"
static noinline unsigned old_a(u64 value) { return step_effect(value, 0, 0); }
static noinline unsigned old_b(u64 value) { return step_effect(value, 1, 0); }
static noinline unsigned new_a(u64 value) { return step_effect(value, 0, 1); }
static noinline unsigned new_b(u64 value) { return step_effect(value, 1, 1); }
DEFINE_STATIC_CALL(write_a, old_a);
DEFINE_STATIC_CALL(write_b, old_b);
static unsigned call_a(u64 value) { return static_call(write_a)(value); }
static unsigned call_b(u64 value) { return static_call(write_b)(value); }
__bpf_kfunc_start_defs();
__bpf_kfunc void entry_write_pause(void) {
 u64 deadline = ktime_get_ns() + 60ULL * NSEC_PER_SEC;
 smp_store_release(&reached, true);
 while (!smp_load_acquire(&released) && ktime_get_ns() < deadline) cpu_relax();
 if (!smp_load_acquire(&released)) timeouts++;
}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(pause_ids)
BTF_ID_FLAGS(func, entry_write_pause)
BTF_KFUNCS_END(pause_ids)
static const struct btf_kfunc_id_set pause_set = { .owner = THIS_MODULE, .set = &pause_ids };
#define counter_state native_counter_state
#define BODY_NOINLINE noinline
#define BODY_UNROLL
#define BODY_READ(x) READ_ONCE(x)
#include "body.h"
static long invoke(struct file *file, unsigned cmd, unsigned long arg) {
 struct request input; struct observation o; u32 ready;
 if (cmd == WRITE_ARM) { WRITE_ONCE(timeouts, 0); WRITE_ONCE(reached, false); WRITE_ONCE(released, false); return 0; }
 if (cmd == WRITE_POLL) { ready = smp_load_acquire(&reached); return copy_to_user((void __user *)arg, &ready, sizeof(ready)) ? -EFAULT : 0; }
 if (cmd == WRITE_RELEASE) { smp_store_release(&released, true); return 0; }
 if (cmd == WRITE_OBSERVE) { o.data = native_answer; o.timeouts = READ_ONCE(timeouts); return copy_to_user((void __user *)arg, &o, sizeof(o)) ? -EFAULT : 0; }
 if (cmd == WRITE_RESET) { memset(&native_answer, 0, sizeof(native_answer)); return 0; }
 if (cmd == WRITE_BIND) {
  if (arg > 1) return -EINVAL;
  static_call_update(write_a, arg ? new_a : old_a); static_call_update(write_b, arg ? new_b : old_b); return 0;
 }
 if (cmd != WRITE_RUN) return -EINVAL;
 if (copy_from_user(&input, (void __user *)arg, sizeof(input))) return -EFAULT;
 if (input.operation > ED_CLEANUP || input.pause > 1) return -EINVAL;
 rcu_read_lock(); preempt_disable(); entry_body(input.delta, input.operation, input.pause); preempt_enable(); rcu_read_unlock(); return 0;
}
static const struct file_operations operations = { .owner = THIS_MODULE, .unlocked_ioctl = invoke };
static struct miscdevice device = { .minor = MISC_DYNAMIC_MINOR, .name = "entry-object-write", .fops = &operations };
static int __init start(void) {
 int error = register_btf_kfunc_id_set(BPF_PROG_TYPE_SCHED_CLS, &pause_set);
 return error ? error : misc_register(&device);
}
static void __exit stop(void) { misc_deregister(&device); object_cleanup(); }
module_init(start); module_exit(stop); MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: writes through a reference held before a permit");
