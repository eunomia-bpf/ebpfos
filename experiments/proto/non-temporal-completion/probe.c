// SPDX-License-Identifier: GPL-2.0
/* Native instruction-ordering diagnostic. All pages stay allocated. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/wait.h>
#include <linux/mm.h>
#include <linux/ktime.h>
#include <linux/smp.h>

#define TRIALS 10000
#define WORDS 8
#define STRIDE 8 /* one u64 in each distinct 64-byte line */
#define SPINS 10000000
struct sample {
 unsigned int generation, mask;
 u64 value[WORDS];
};
static struct page *data_page;
static u64 *data;
static struct task_struct *tasks[4];
static DECLARE_WAIT_QUEUE_HEAD(startq);
static DECLARE_WAIT_QUEUE_HEAD(doneq);
static atomic_t generation = ATOMIC_INIT(0);
static atomic_t arrived = ATOMIC_INIT(0);
static atomic_t finished = ATOMIC_INIT(0);
static atomic64_t noise = ATOMIC64_INIT(0);
struct flag { unsigned int value; };
static struct flag ready __aligned(64), consumed __aligned(64);
static unsigned int mode, stopping;
static unsigned int stale_trials, stale_words, unexpected_words, sample_count;
static unsigned int timeouts[4], context_changes[4], cpu_errors[4];
static struct sample samples[8];

static __always_inline bool await(unsigned int *flag)
{
 unsigned int spin;
 for (spin = 0; spin < SPINS; ++spin) {
  if (smp_load_acquire(flag))
   return true;
  cpu_relax();
 }
 return false;
}

static __always_inline void stream_words(u64 value)
{
 unsigned int word;
 for (word = 0; word < WORDS; ++word)
  asm volatile("movnti %1,%0" : "=m" (data[word * STRIDE]) : "r" (value) : "memory");
}

static int worker(void *arg)
{
 unsigned int id = (unsigned long)arg, seen = 0;
 for (;;) {
  unsigned int gen, word, pc;
  bool irq;
  wait_event(startq, READ_ONCE(stopping) || atomic_read(&generation) != seen);
  if (READ_ONCE(stopping))
   return 0;
  gen = atomic_read(&generation);
  preempt_disable();
  atomic_inc(&arrived);
  while (atomic_read(&arrived) != 4)
   cpu_relax();
  pc = preempt_count();
  irq = irqs_disabled();
  if (raw_smp_processor_id() != id)
   ++cpu_errors[id];
  if (id == 0) {
   if (mode == 4) {
    /* Wrong protocol control: the reader completes before any payload store. */
    smp_store_release(&ready.value, 1);
    if (!await(&consumed.value)) ++timeouts[id];
    stream_words(gen);
    wmb();
   } else {
    if (mode == 0) {
     for (word = 0; word < WORDS; ++word)
      WRITE_ONCE(data[word * STRIDE], gen);
    } else {
     stream_words(gen);
    }
    if (mode == 2)
     smp_wmb();
    else if (mode == 3)
     wmb();
    /* No function call, clock read or locked operation between stores/flag. */
    smp_store_release(&ready.value, 1);
    if (!await(&consumed.value)) ++timeouts[id];
    /* Drain relaxed trial stores only after the reader captured its result. */
    wmb();
   }
  } else if (id == 1) {
   unsigned int mask = 0, bad = 0;
   u64 values[WORDS];
   if (!await(&ready.value)) ++timeouts[id];
   for (word = 0; word < WORDS; ++word) {
    values[word] = READ_ONCE(data[word * STRIDE]);
    if (values[word] == 0) {
     mask |= 1U << word;
     ++stale_words;
    } else if (values[word] != gen) {
     ++bad;
    }
   }
   unexpected_words += bad;
   if (mask) {
    ++stale_trials;
    if (sample_count < ARRAY_SIZE(samples)) {
     struct sample *s = &samples[sample_count++];
     s->generation = gen;
     s->mask = mask;
     memcpy(s->value, values, sizeof(values));
    }
   }
   smp_store_release(&consumed.value, 1);
  } else {
   unsigned int i;
   for (i = 0; i < 32; ++i) {
    atomic64_inc(&noise);
    cpu_relax();
   }
  }
  if (pc != preempt_count() || irq != irqs_disabled())
   ++context_changes[id];
  preempt_enable();
  seen = gen;
  if (atomic_inc_return(&finished) == 4)
   wake_up(&doneq);
 }
}

static int __init start(void)
{
 unsigned int id, trial, word, batch, failures = 0, completed = 0;
 int error = 0;
 if (num_online_cpus() != 4)
  return -ENODEV;
 data_page = alloc_page(GFP_KERNEL);
 if (!data_page)
  return -ENOMEM;
 data = page_address(data_page);
 for (id = 0; id < 4; ++id) {
  tasks[id] = kthread_create_on_cpu(worker, (void *)(unsigned long)id,
                                   id, "px3-stream/%u");
  if (IS_ERR(tasks[id])) {
   error = PTR_ERR(tasks[id]); tasks[id] = NULL; goto stop;
  }
  wake_up_process(tasks[id]);
 }
 for (batch = 0; batch < 3; ++batch)
  for (mode = 0; mode < 5; ++mode) {
   u64 begin = ktime_get_ns(), elapsed;
   unsigned int bad, timeout_count = 0, changed = 0, wrong_cpu = 0;
   stale_trials = stale_words = unexpected_words = sample_count = 0;
   memset(timeouts, 0, sizeof(timeouts));
   memset(context_changes, 0, sizeof(context_changes));
   memset(cpu_errors, 0, sizeof(cpu_errors));
   atomic64_set(&noise, 0);
   for (trial = 0; trial < TRIALS; ++trial) {
    for (word = 0; word < WORDS; ++word)
     WRITE_ONCE(data[word * STRIDE], 0);
    WRITE_ONCE(ready.value, 0);
    WRITE_ONCE(consumed.value, 0);
    atomic_set(&arrived, 0);
    atomic_set(&finished, 0);
    atomic_inc(&generation);
    wake_up_all(&startq);
    wait_event(doneq, atomic_read(&finished) == 4);
   }
   elapsed = ktime_get_ns() - begin;
   for (id = 0; id < 4; ++id) {
    timeout_count += timeouts[id];
    changed += context_changes[id];
    wrong_cpu += cpu_errors[id];
   }
   /* Unfenced MOVNTI outcomes are observations, not required failures. */
   bad = unexpected_words || timeout_count || changed || wrong_cpu ||
         atomic64_read(&noise) != TRIALS * 64 ||
         ((mode == 0 || mode == 3) && stale_trials) ||
         (mode == 4 && (stale_trials != TRIALS || stale_words != TRIALS * WORDS));
   pr_info("PX3_NT_BATCH batch=%u mode=%u trials=%u words=%u stale_trials=%u stale_words=%u unexpected_words=%u timeouts=%u context_changes=%u cpu_errors=%u noise=%lld elapsed_ns=%llu bad=%u\n",
           batch, mode, TRIALS, TRIALS * WORDS, stale_trials, stale_words,
           unexpected_words, timeout_count, changed, wrong_cpu,
           atomic64_read(&noise), elapsed, bad);
   for (id = 0; id < sample_count; ++id) {
    struct sample *s = &samples[id];
    pr_info("PX3_NT_SAMPLE batch=%u mode=%u sample=%u generation=%u mask=%u v0=%llu v1=%llu v2=%llu v3=%llu v4=%llu v5=%llu v6=%llu v7=%llu\n",
            batch, mode, id, s->generation, s->mask, s->value[0], s->value[1],
            s->value[2], s->value[3], s->value[4], s->value[5], s->value[6], s->value[7]);
   }
   failures += bad;
   completed += TRIALS;
  }
stop:
 WRITE_ONCE(stopping, 1);
 wake_up_all(&startq);
 for (id = 0; id < 4; ++id)
  if (tasks[id]) kthread_stop(tasks[id]);
 __free_page(data_page);
 pr_info("PX3_NT_RESULT trials=%u words=%u failures=%u error=%d\n",
         completed, completed * WORDS, failures, error);
 return error ? error : failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: non-temporal page stores before completion publication");
