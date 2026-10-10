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
#include <linux/mutex.h>
#include <linux/slab.h>
#include "abi.h"

static struct px3_memory native_memory = PX3_MEMORY_INIT;
static struct bpf_prog *component;
static struct task_struct *threads[4];
static struct { struct px3_worker_result result; } __aligned(64) measured[4];
static DECLARE_WAIT_QUEUE_HEAD(startq);
static DECLARE_WAIT_QUEUE_HEAD(doneq);
static DEFINE_MUTEX(control_lock);
static atomic_t generation = ATOMIC_INIT(0), arrived = ATOMIC_INIT(0);
static atomic_t finished = ATOMIC_INIT(0);
static bool exiting, compiled;
static unsigned int active, variant;

static noinline u32 native_op(unsigned int which, unsigned int index)
{
 u64 *word;
 switch (which) {
 case 0: word = &native_memory.common.value; break;
 case 1: word = &native_memory.packed[index]; break;
 default: word = &native_memory.separate[index].value; break;
 }
 asm volatile("lock; orq $0, %0" : "+m"(*word) : : "cc", "memory");
 return 0;
}

static int worker(void *arg)
{
 unsigned int id = (unsigned long)arg, seen = 0;
 for (;;) {
  unsigned int gen, i;
  struct sk_buff skb = {};
  struct px3_worker_result *r = &measured[id].result;
  wait_event(startq, READ_ONCE(exiting) || atomic_read(&generation) != seen);
  if (READ_ONCE(exiting)) return 0;
  gen = atomic_read(&generation);
  skb.len = variant; skb.mark = id;
  preempt_disable();
  atomic_inc(&arrived);
  while (atomic_read(&arrived) != 4) cpu_relax();
  if (id < active) {
   rcu_read_lock();
   r->cpu_before = smp_processor_id();
   r->start_ns = ktime_get_ns();
   if (compiled) {
    for (i = 0; i < PX3_CALLS; i++) r->errors += bpf_prog_run(component, &skb) != 0;
   } else {
    for (i = 0; i < PX3_CALLS; i++) r->errors += native_op(variant, id) != 0;
   }
   r->end_ns = ktime_get_ns();
   r->cpu_after = smp_processor_id();
   r->calls = i;
   rcu_read_unlock();
  }
  preempt_enable();
  seen = gen;
  if (atomic_inc_return(&finished) == 4) wake_up(&doneq);
 }
}

static void stop_workers(unsigned int count)
{
 unsigned int i;
 WRITE_ONCE(exiting, true); wake_up_all(&startq);
 for (i = 0; i < count; i++) kthread_stop(threads[i]);
}

static unsigned int changed(const struct px3_memory *memory)
{
 unsigned int i, bad = READ_ONCE(memory->common.value) != 0x11;
 for (i = 0; i < 4; i++) {
  bad += READ_ONCE(memory->packed[i]) != 0x21 + i;
  bad += READ_ONCE(memory->separate[i].value) != 0x31 + i;
 }
 return bad;
}

static int experiment(struct px3_request *request, const struct px3_memory *memory)
{
 unsigned int i, n = 0, round, position;
 int err;
 compiled = request->compiled;
 request->base_mod64 = (unsigned long)memory & 63;
 request->values_changed = changed(memory);
 WRITE_ONCE(exiting, false); atomic_set(&generation, 0);
 for (i = 0; i < 4; i++) {
  threads[i] = kthread_create(worker, (void *)(unsigned long)i, "px3-scratch/%u", i);
  if (IS_ERR(threads[i])) { err = PTR_ERR(threads[i]); stop_workers(i); return err; }
  kthread_bind(threads[i], i); wake_up_process(threads[i]);
 }
 for (active = 1; active <= 4; active += 3) {
  for (round = 0; round < PX3_ROUNDS; round++) {
   for (position = 0; position < PX3_VARIANTS; position++) {
    struct px3_sample *sample = &request->samples[n++];
    /* Rotate and reverse order across rounds, including the first round. */
    variant = (round + ((round & 1) ? 2 - position : position)) % 3;
    memset(measured, 0, sizeof(measured));
    atomic_set(&arrived, 0); atomic_set(&finished, 0);
    atomic_inc(&generation); wake_up_all(&startq);
    wait_event(doneq, atomic_read(&finished) == 4);
    sample->active = active; sample->variant = variant; sample->round = round;
    for (i = 0; i < 4; i++) sample->worker[i] = measured[i].result;
    request->values_changed += changed(memory);
   }
  }
 }
 stop_workers(4);
 return 0;
}

static long invoke(struct file *file, unsigned int cmd, unsigned long arg)
{
 struct px3_request *request;
 struct bpf_map *map = NULL;
 const struct px3_memory *memory = &native_memory;
 u32 key = 0;
 long err;
 if (cmd != PX3_RUN || num_online_cpus() < 4) return -EINVAL;
 request = kzalloc(sizeof(*request), GFP_KERNEL);
 if (!request) return -ENOMEM;
 if (copy_from_user(request, (void __user *)arg, sizeof(*request))) { err = -EFAULT; goto free; }
 if (request->compiled > 1) { err = -EINVAL; goto free; }
 memset(request->samples, 0, sizeof(request->samples));
 mutex_lock(&control_lock);
 component = bpf_prog_get_type(request->program_fd, BPF_PROG_TYPE_SOCKET_FILTER);
 if (IS_ERR(component)) { err = PTR_ERR(component); component = NULL; goto unlock; }
 if (!component->jited) { err = -EINVAL; goto release; }
 if (request->compiled) {
  map = bpf_map_get(request->map_fd);
  if (IS_ERR(map)) { err = PTR_ERR(map); map = NULL; goto release; }
  /* Bound the native observer's reads of this private fixture. */
  if (map->map_type != BPF_MAP_TYPE_ARRAY || map->value_size != sizeof(*memory)) {
   err = -EINVAL; goto release;
  }
  memory = map->ops->map_lookup_elem(map, &key);
  if (!memory) { err = -ENOENT; goto release; }
 }
 err = experiment(request, memory);
 if (!err && copy_to_user((void __user *)arg, request, sizeof(*request))) err = -EFAULT;
release:
 if (map) bpf_map_put(map);
 bpf_prog_put(component); component = NULL;
unlock:
 mutex_unlock(&control_lock);
free:
 kfree(request);
 return err;
}
static const struct file_operations operations = {.owner = THIS_MODULE, .unlocked_ioctl = invoke};
static struct miscdevice device = {.minor = MISC_DYNAMIC_MINOR, .name = "px3-scratch", .fops = &operations};
static int __init start(void) { return misc_register(&device); }
static void __exit stop(void) { misc_deregister(&device); }
module_init(start); module_exit(stop); MODULE_LICENSE("GPL");
MODULE_IMPORT_NS("BPF_INTERNAL");
MODULE_DESCRIPTION("Prototype: cache-line sharing in locked barrier scratch");
