// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/bpf.h>
#include <linux/filter.h>
#include <linux/skbuff.h>
#include <linux/kthread.h>
#include <linux/wait.h>
#include <linux/ktime.h>
#include <linux/smp.h>
#include <linux/rcupdate.h>
#include <linux/uaccess.h>
#include <linux/delay.h>
#include <linux/mutex.h>
#include "abi.h"

struct cell { u64 value; char pad[56]; } __aligned(64);
static struct { struct cell data, ready; } native_state;
static struct bpf_prog *component;
static struct task_struct *threads[4];
static DECLARE_WAIT_QUEUE_HEAD(startq);
static DECLARE_WAIT_QUEUE_HEAD(doneq);
static DEFINE_MUTEX(control_lock);
static atomic_t generation = ATOMIC_INIT(0), arrived = ATOMIC_INIT(0);
static atomic_t finished = ATOMIC_INIT(0);
static atomic64_t noise = ATOMIC64_INIT(0);
static bool exiting, compiled;
static unsigned int mode, observed;

static noinline u32 native_op(unsigned int op)
{
 u64 ready;
 switch (op) {
 case 0:
  WRITE_ONCE(native_state.data.value, 0);
  WRITE_ONCE(native_state.ready.value, 0);
  return 0;
 case 1:
  WRITE_ONCE(native_state.data.value, 1);
  smp_store_release(&native_state.ready.value, 1);
  return 0;
 case 2:
  ready = smp_load_acquire(&native_state.ready.value);
  return ready ? (READ_ONCE(native_state.data.value) ? 1 : 2) : 0;
 case 3:
  WRITE_ONCE(native_state.data.value, 1);
  barrier();
  WRITE_ONCE(native_state.ready.value, 1);
  return 0;
 case 4:
  ready = READ_ONCE(native_state.ready.value);
  barrier();
  return ready ? (READ_ONCE(native_state.data.value) ? 1 : 2) : 0;
 case 5: WRITE_ONCE(native_state.ready.value, 1); return 0;
 case 6: WRITE_ONCE(native_state.data.value, 1); return 0;
 }
 return 0;
}

static u32 execute(unsigned int op)
{
 struct sk_buff skb = {};
 u32 result;
 skb.len = op;
 rcu_read_lock();
 preempt_disable();
 result = compiled ? bpf_prog_run(component, &skb) : native_op(op);
 preempt_enable();
 rcu_read_unlock();
 return result;
}

static int worker(void *arg)
{
 unsigned int id = (unsigned long)arg, seen = 0;
 for (;;) {
  unsigned int gen, i;
  wait_event(startq, READ_ONCE(exiting) || atomic_read(&generation) != seen);
  if (READ_ONCE(exiting)) return 0;
  gen = atomic_read(&generation);
  preempt_disable();
  atomic_inc(&arrived);
  while (atomic_read(&arrived) != 4) cpu_relax();
  /* Start synchronization precedes the operations under study. */
  if (id == 0) {
   if (mode == 2) {
    execute(5);
    udelay(10); /* Hold the deliberately reversed publication window open. */
    execute(6);
   } else {
    execute(mode ? 1 : 3);
   }
  } else if (id == 1) {
   observed = execute(mode ? 2 : 4);
  } else {
   for (i = 0; i < 16; i++) { atomic64_inc(&noise); cpu_relax(); }
  }
  preempt_enable();
  seen = gen;
  if (atomic_inc_return(&finished) == 4) wake_up(&doneq);
 }
}

static void stop_workers(unsigned int count)
{
 unsigned int i;
 WRITE_ONCE(exiting, true);
 wake_up_all(&startq);
 for (i = 0; i < count; i++) kthread_stop(threads[i]);
}

static int experiment(struct px3_request *request)
{
 unsigned int i;
 int err = 0;
 compiled = request->compiled;
 WRITE_ONCE(exiting, false);
 atomic_set(&generation, 0);
 for (i = 0; i < 4; i++) {
  threads[i] = kthread_create(worker, (void *)(unsigned long)i, "px3-message/%u", i);
  if (IS_ERR(threads[i])) {
   err = PTR_ERR(threads[i]); stop_workers(i); return err;
  }
  kthread_bind(threads[i], i);
  wake_up_process(threads[i]);
 }
 for (mode = 0; mode < PX3_MODES; mode++) {
  struct px3_measure *m = &request->measurements[mode];
  u64 start = ktime_get_ns();
  atomic64_set(&noise, 0);
  for (i = 0; i < PX3_TRIALS; i++) {
   execute(0);
   atomic_set(&arrived, 0);
   atomic_set(&finished, 0);
   atomic_inc(&generation);
   wake_up_all(&startq);
   wait_event(doneq, atomic_read(&finished) == 4);
   if (observed == 0) m->not_ready++;
   else if (observed == 1) m->published++;
   else if (observed == 2) m->stale++;
   else { err = -EINVAL; goto stop; }
  }
  m->elapsed_ns = ktime_get_ns() - start;
  m->noise = atomic64_read(&noise);
 }
stop:
 stop_workers(4);
 return err;
}

static long invoke(struct file *file, unsigned int cmd, unsigned long arg)
{
 struct px3_request request = {};
 long err;
 if (cmd != PX3_RUN) return -EINVAL;
 if (copy_from_user(&request, (void __user *)arg, sizeof(request))) return -EFAULT;
 if (request.compiled > 1 || num_online_cpus() < 4) return -EINVAL;
 memset(request.measurements, 0, sizeof(request.measurements));
 mutex_lock(&control_lock);
 component = bpf_prog_get_type(request.program_fd, BPF_PROG_TYPE_SOCKET_FILTER);
 if (IS_ERR(component)) { err = PTR_ERR(component); component = NULL; goto out; }
 if (!component->jited) { err = -EINVAL; goto release; }
 err = experiment(&request);
 if (!err && copy_to_user((void __user *)arg, &request, sizeof(request))) err = -EFAULT;
release:
 bpf_prog_put(component); component = NULL;
out:
 mutex_unlock(&control_lock);
 return err;
}
static const struct file_operations operations = {
 .owner = THIS_MODULE, .unlocked_ioctl = invoke,
};
static struct miscdevice device = {
 .minor = MISC_DYNAMIC_MINOR, .name = "px3-message", .fops = &operations,
};
static int __init start(void) { return misc_register(&device); }
static void __exit stop(void) { misc_deregister(&device); }
module_init(start); module_exit(stop);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: native acquire/release and compiled message publication");
