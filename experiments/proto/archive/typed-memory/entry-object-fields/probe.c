/* SPDX-License-Identifier: GPL-2.0-only */
/* Native comparison and a test-only pause; no BPF execution fallback. */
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
struct native_pair_state { u64 id, left, right; refcount_t refs; };
static DEFINE_SPINLOCK(slot_lock);
static struct native_pair_state *native_slot;
static struct answer *body_answer(void) { return &native_answer; }
static struct native_pair_state *object_acquire(void) {
 struct native_pair_state *p; unsigned long flags;
 spin_lock_irqsave(&slot_lock, flags); p = native_slot;
 if (p && !refcount_inc_not_zero(&p->refs)) p = NULL;
 spin_unlock_irqrestore(&slot_lock, flags); return p;
}
static void object_drop(struct native_pair_state *p) { if (refcount_dec_and_test(&p->refs)) kfree(p); }
static unsigned object_publish(unsigned generation, unsigned mutate) {
 struct native_pair_state *p, *old; unsigned long flags;
 p = kzalloc(sizeof(*p), GFP_ATOMIC); if (!p) return 1;
 p->id = generation; p->left = generation ? ED_NEW : ED_OLD; p->right = p->left ^ ED_PAIR_MASK;
 refcount_set(&p->refs, 1);
 spin_lock_irqsave(&slot_lock, flags); old = native_slot; native_slot = p; spin_unlock_irqrestore(&slot_lock, flags);
 if (old) {
  native_answer.removed_id = old->id;
  native_answer.removed_left_before = READ_ONCE(old->left); native_answer.removed_right_before = READ_ONCE(old->right);
  if (mutate) { WRITE_ONCE(old->left, ED_MUTATED); WRITE_ONCE(old->right, ED_MUTATED ^ ED_PAIR_MASK); }
  native_answer.removed_left_after = READ_ONCE(old->left); native_answer.removed_right_after = READ_ONCE(old->right);
  object_drop(old);
 }
 return 0;
}
static unsigned object_cleanup(void) {
 struct native_pair_state *p; unsigned long flags;
 spin_lock_irqsave(&slot_lock, flags); p = native_slot; native_slot = NULL; spin_unlock_irqrestore(&slot_lock, flags);
 if (p) object_drop(p);
 return 0;
}
#include "step.h"
static noinline unsigned old_a(u64 seed) { return step_effect(seed, 0, 0); }
static noinline unsigned old_b(u64 seed) { return step_effect(seed, 1, 0); }
static noinline unsigned new_a(u64 seed) { return step_effect(seed, 0, 1); }
static noinline unsigned new_b(u64 seed) { return step_effect(seed, 1, 1); }
DEFINE_STATIC_CALL(fields_a, old_a);
DEFINE_STATIC_CALL(fields_b, old_b);
static unsigned call_a(u64 seed) { return static_call(fields_a)(seed); }
static unsigned call_b(u64 seed) { return static_call(fields_b)(seed); }
__bpf_kfunc_start_defs();
__bpf_kfunc void entry_fields_pause(void) {
 u64 deadline = ktime_get_ns() + 60ULL * NSEC_PER_SEC;
 smp_store_release(&reached, true);
 while (!smp_load_acquire(&released) && ktime_get_ns() < deadline) cpu_relax();
 if (!smp_load_acquire(&released)) timeouts++;
}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(pause_ids)
BTF_ID_FLAGS(func, entry_fields_pause)
BTF_KFUNCS_END(pause_ids)
static const struct btf_kfunc_id_set pause_set = { .owner = THIS_MODULE, .set = &pause_ids };
#define pair_state native_pair_state
#define BODY_NOINLINE noinline
#define BODY_UNROLL
#define BODY_READ(x) READ_ONCE(x)
#include "body.h"
static long invoke(struct file *file, unsigned cmd, unsigned long arg) {
 struct request input; struct observation o; u32 ready;
 if (cmd == FIELD_ARM) { WRITE_ONCE(timeouts, 0); WRITE_ONCE(reached, false); WRITE_ONCE(released, false); return 0; }
 if (cmd == FIELD_POLL) { ready = smp_load_acquire(&reached); return copy_to_user((void __user *)arg, &ready, sizeof(ready)) ? -EFAULT : 0; }
 if (cmd == FIELD_RELEASE) { smp_store_release(&released, true); return 0; }
 if (cmd == FIELD_OBSERVE) { o.data = native_answer; o.timeouts = READ_ONCE(timeouts); return copy_to_user((void __user *)arg, &o, sizeof(o)) ? -EFAULT : 0; }
 if (cmd == FIELD_RESET) { memset(&native_answer, 0, sizeof(native_answer)); return 0; }
 if (cmd == FIELD_BIND) {
  if (arg > 1) return -EINVAL;
  static_call_update(fields_a, arg ? new_a : old_a); static_call_update(fields_b, arg ? new_b : old_b); return 0;
 }
 if (cmd != FIELD_RUN) return -EINVAL;
 if (copy_from_user(&input, (void __user *)arg, sizeof(input))) return -EFAULT;
 if (input.operation > ED_CLEANUP || input.pause > 1) return -EINVAL;
 rcu_read_lock(); preempt_disable(); entry_body(input.seed, input.operation, input.pause); preempt_enable(); rcu_read_unlock(); return 0;
}
static const struct file_operations operations = { .owner = THIS_MODULE, .unlocked_ioctl = invoke };
static struct miscdevice device = { .minor = MISC_DYNAMIC_MINOR, .name = "entry-object-fields", .fops = &operations };
static int __init start(void) {
 int error = register_btf_kfunc_id_set(BPF_PROG_TYPE_SCHED_CLS, &pause_set);
 return error ? error : misc_register(&device);
}
static void __exit stop(void) { misc_deregister(&device); object_cleanup(); }
module_init(start); module_exit(stop); MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: field reads through an owned removed object");
