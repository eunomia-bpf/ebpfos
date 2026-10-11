/* SPDX-License-Identifier: GPL-2.0-only */
/* Used only in the separate native comparison boot. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/uaccess.h>
#include <linux/static_call.h>
#include <linux/rcupdate.h>
#include <linux/refcount.h>
#include <linux/slab.h>
#include "abi.h"
static struct answer native_answer;
struct native_counter_state { u64 id, value; refcount_t refs; };
static DEFINE_SPINLOCK(slot_lock);
static struct native_counter_state *native_current, *native_exported;
static struct answer *body_answer(void) { return &native_answer; }
static void object_drop(struct native_counter_state *p) { if (refcount_dec_and_test(&p->refs)) kfree(p); }
static struct native_counter_state *object_acquire(void) {
 struct native_counter_state *p; unsigned long flags;
 spin_lock_irqsave(&slot_lock, flags); p = native_current;
 if (p && !refcount_inc_not_zero(&p->refs)) p = NULL;
 spin_unlock_irqrestore(&slot_lock, flags); return p;
}
static unsigned object_export(void) {
 struct native_counter_state *p = object_acquire(), *old; unsigned long flags;
 if (!p) return 1;
 spin_lock_irqsave(&slot_lock, flags); old = native_exported; native_exported = p; spin_unlock_irqrestore(&slot_lock, flags);
 if (old) object_drop(old);
 return 0;
}
static struct native_counter_state *object_consume(void) {
 struct native_counter_state *p; unsigned long flags;
 spin_lock_irqsave(&slot_lock, flags); p = native_exported; native_exported = NULL; spin_unlock_irqrestore(&slot_lock, flags); return p;
}
static unsigned object_publish(unsigned generation) {
 u64 initial = EO_INITIAL; struct native_counter_state *p, *old; unsigned long flags;
 if (generation) { struct native_counter_state *source = object_acquire(); if (!source) return 1; initial = READ_ONCE(source->value); object_drop(source); }
 p = kzalloc(sizeof(*p), GFP_ATOMIC); if (!p) return 1;
 p->id = generation; p->value = initial; refcount_set(&p->refs, 1);
 spin_lock_irqsave(&slot_lock, flags); old = native_current; native_current = p; spin_unlock_irqrestore(&slot_lock, flags);
 if (old) { native_answer.removed_id = old->id; native_answer.removed_value = READ_ONCE(old->value); object_drop(old); }
 native_answer.copied_value = initial; return 0;
}
static unsigned object_sample(void) {
 struct native_counter_state *p = object_acquire(); unsigned long flags;
 if (!p) return 1;
 native_answer.current_id = p->id; native_answer.current_value = READ_ONCE(p->value); object_drop(p);
 native_answer.export_present = 0; native_answer.export_id = 0; native_answer.export_value = 0;
 spin_lock_irqsave(&slot_lock, flags); p = native_exported;
 if (p && !refcount_inc_not_zero(&p->refs)) p = NULL;
 spin_unlock_irqrestore(&slot_lock, flags);
 if (p) { native_answer.export_present = 1; native_answer.export_id = p->id; native_answer.export_value = READ_ONCE(p->value); object_drop(p); }
 return 0;
}
static unsigned object_cleanup(void) {
 struct native_counter_state *p, *q; unsigned long flags;
 spin_lock_irqsave(&slot_lock, flags); p = native_current; q = native_exported; native_current = NULL; native_exported = NULL; spin_unlock_irqrestore(&slot_lock, flags);
 if (p) object_drop(p);
 if (q) object_drop(q);
 return 0;
}
#include "step.h"
static noinline unsigned old_a(u64 value) { return step_effect(value, 0, 0); }
static noinline unsigned old_b(u64 value) { return step_effect(value, 1, 0); }
static noinline unsigned new_a(u64 value) { return step_effect(value, 0, 1); }
static noinline unsigned new_b(u64 value) { return step_effect(value, 1, 1); }
DEFINE_STATIC_CALL(export_a, old_a);
DEFINE_STATIC_CALL(export_b, old_b);
static unsigned call_a(u64 value) { return static_call(export_a)(value); }
static unsigned call_b(u64 value) { return static_call(export_b)(value); }
#define counter_state native_counter_state
#define BODY_NOINLINE noinline
#define BODY_READ(x) READ_ONCE(x)
#include "body.h"
static long invoke(struct file *file, unsigned cmd, unsigned long arg) {
 struct request r;
 if (cmd == OBJECT_RESET) { memset(&native_answer, 0, sizeof(native_answer)); return 0; }
 if (cmd == OBJECT_OBSERVE) return copy_to_user((void __user *)arg, &native_answer, sizeof(native_answer)) ? -EFAULT : 0;
 if (cmd == OBJECT_BIND) {
  if (arg > 1) return -EINVAL;
  static_call_update(export_a, arg ? new_a : old_a); static_call_update(export_b, arg ? new_b : old_b); return 0;
 }
 if (cmd != OBJECT_RUN) return -EINVAL;
 if (copy_from_user(&r, (void __user *)arg, sizeof(r))) return -EFAULT;
 if (r.operation > EO_CLEANUP || r.reserved) return -EINVAL;
 rcu_read_lock(); preempt_disable(); entry_body(r.delta, r.operation); preempt_enable(); rcu_read_unlock(); return 0;
}
static const struct file_operations operations = { .owner = THIS_MODULE, .unlocked_ioctl = invoke };
static struct miscdevice device = { .minor = MISC_DYNAMIC_MINOR, .name = "exported-object-write", .fops = &operations };
static int __init start(void) { return misc_register(&device); }
static void __exit stop(void) { misc_deregister(&device); object_cleanup(); }
module_init(start); module_exit(stop); MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Native control: owning references exported from a completed entry");
