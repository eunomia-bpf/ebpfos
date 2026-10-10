// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: old-page stores around real remote INVLPG. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/wait.h>
#include <linux/vmalloc.h>
#include <linux/mm.h>
#include <linux/ktime.h>
#include <linux/smp.h>
#include <asm/pgtable.h>

#define TRIALS 5000
#define WORDS 8
#define STRIDE 8
#define SPINS 10000000
#define B_TAG 0xb000000000000000ULL
struct sample {
 unsigned int generation, mask;
 u64 value[WORDS];
};
static struct page *page_a, *page_b;
static u64 *data, *new_data, *address;
static pte_t *ptep, original, target;
static struct task_struct *tasks[4];
static DECLARE_WAIT_QUEUE_HEAD(startq);
static DECLARE_WAIT_QUEUE_HEAD(doneq);
static atomic_t generation = ATOMIC_INIT(0);
static atomic_t arrived = ATOMIC_INIT(0);
static atomic_t finished = ATOMIC_INIT(0);
static atomic64_t noise = ATOMIC64_INIT(0);
struct flag { unsigned int value; };
static struct flag warmed __aligned(64), request __aligned(64);
static struct flag ready __aligned(64), consumed __aligned(64);
static unsigned int mode, stopping;
static unsigned int stale_trials, stale_words, unexpected_words, sample_count;
static unsigned int warm_errors, probe_a, probe_b, probe_errors, post_errors;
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

static __always_inline void invalidate(void)
{
 asm volatile("invlpg (%0)" : : "r"(address) : "memory");
}

static void invalidate_all(void *unused) { invalidate(); }

static __always_inline void stream_words(u64 value)
{
 unsigned int word;
 for (word = 0; word < WORDS; ++word)
  asm volatile("movnti %1,%0" : "=m"(data[word * STRIDE]) : "r"(value) : "memory");
}

static int worker(void *arg)
{
 unsigned int id = (unsigned long)arg, seen = 0;
 for (;;) {
  unsigned int gen, word, pc;
  unsigned long flags;
  wait_event(startq, READ_ONCE(stopping) || atomic_read(&generation) != seen);
  if (READ_ONCE(stopping))
   return 0;
  gen = atomic_read(&generation);
  preempt_disable();
  local_irq_save(flags);
  atomic_inc(&arrived);
  while (atomic_read(&arrived) != 4)
   cpu_relax();
  pc = preempt_count();
  if (raw_smp_processor_id() != id)
   ++cpu_errors[id];
  if (id == 0) {
   if (!await(&warmed.value)) ++timeouts[id];
   /* Only CPU 1 dereferences this owned alias. */
   set_pte(ptep, target);
   asm volatile("mfence" : : : "memory");
   smp_store_release(&request.value, 1);
   if (!await(&consumed.value)) ++timeouts[id];
  } else if (id == 1) {
   u64 probe;
   invalidate();
   warm_errors += READ_ONCE(*address) != 0;
   smp_store_release(&warmed.value, 1);
   if (!await(&request.value)) ++timeouts[id];
   /* The tested page writes use its retained direct alias, not a possibly
    * evicted old translation. PTE publication cannot redirect these writes. */
   if (mode == 0) {
    for (word = 0; word < WORDS; ++word)
     WRITE_ONCE(data[word * STRIDE], gen);
    invalidate();
   } else if (mode == 1) {
    stream_words(gen);
   } else if (mode == 2) {
    stream_words(gen);
    invalidate();
   } else if (mode == 3) {
    invalidate();
    stream_words(gen);
   } else {
    stream_words(gen);
    wmb();
    invalidate();
   }
   /* No call, clock read or locked operation in the tested sequence. */
   smp_store_release(&ready.value, 1);
   if (!await(&consumed.value)) ++timeouts[id];
   /* Cleanup drains stores only after CPU 2 captures every word. */
   wmb();
   probe = READ_ONCE(*address);
   probe_a += probe == gen;
   probe_b += probe == (B_TAG | gen);
   probe_errors += probe != gen && probe != (B_TAG | gen);
   if (mode != 1)
    post_errors += probe != (B_TAG | gen);
   invalidate();
   post_errors += READ_ONCE(*address) != (B_TAG | gen);
  } else if (id == 2) {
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
   unsigned int spin;
   for (spin = 0; spin < SPINS; ++spin) {
    atomic64_inc(&noise);
    if (smp_load_acquire(&consumed.value))
     break;
    cpu_relax();
   }
   if (spin == SPINS) ++timeouts[id];
  }
  if (pc != preempt_count() || !irqs_disabled())
   ++context_changes[id];
  local_irq_restore(flags);
  preempt_enable();
  seen = gen;
  if (atomic_inc_return(&finished) == 4)
   wake_up(&doneq);
 }
}

static int __init start(void)
{
 unsigned int id, trial, word, batch, level, failures = 0, completed = 0;
 int error = 0;
 if (num_online_cpus() != 4)
  return -ENODEV;
 page_a = alloc_page(GFP_KERNEL);
 page_b = alloc_page(GFP_KERNEL);
 if (!page_a || !page_b) {
  error = -ENOMEM; goto stop;
 }
 data = page_address(page_a);
 new_data = page_address(page_b);
 address = vmap(&page_a, 1, VM_MAP, PAGE_KERNEL);
 if (!address) {
  error = -ENOMEM; goto stop;
 }
 ptep = lookup_address((unsigned long)address, &level);
 if (!ptep || level != PG_LEVEL_4K || !pte_present(*ptep) ||
     !pte_write(*ptep) || pte_pfn(*ptep) != page_to_pfn(page_a)) {
  error = -EINVAL; ptep = NULL; goto stop;
 }
 original = READ_ONCE(*ptep);
 target = pfn_pte(page_to_pfn(page_b), PAGE_KERNEL);
 pr_info("PX3_INVC_MAP address=%lu pfn_a=%lu pfn_b=%lu original_pte=%llu target_pte=%llu\n",
         (unsigned long)address, page_to_pfn(page_a), page_to_pfn(page_b),
         (u64)pte_val(original), (u64)pte_val(target));
 for (id = 0; id < 4; ++id) {
  tasks[id] = kthread_create_on_cpu(worker, (void *)(unsigned long)id,
                                   id, "px3-invc/%u");
  if (IS_ERR(tasks[id])) {
   error = PTR_ERR(tasks[id]); tasks[id] = NULL; goto stop;
  }
  wake_up_process(tasks[id]);
 }
 for (batch = 0; batch < 3; ++batch)
  for (mode = 0; mode < 5; ++mode) {
   u64 begin = ktime_get_ns(), elapsed;
   unsigned int bad, timeout_count = 0, changed = 0, wrong_cpu = 0, b_changed = 0;
   stale_trials = stale_words = unexpected_words = sample_count = 0;
   warm_errors = probe_a = probe_b = probe_errors = post_errors = 0;
   memset(timeouts, 0, sizeof(timeouts));
   memset(context_changes, 0, sizeof(context_changes));
   memset(cpu_errors, 0, sizeof(cpu_errors));
   atomic64_set(&noise, 0);
   for (trial = 0; trial < TRIALS; ++trial) {
    unsigned int gen = atomic_read(&generation) + 1;
    set_pte(ptep, original);
    for (word = 0; word < WORDS; ++word) {
     WRITE_ONCE(data[word * STRIDE], 0);
     WRITE_ONCE(new_data[word * STRIDE], B_TAG | gen);
    }
    WRITE_ONCE(warmed.value, 0);
    WRITE_ONCE(request.value, 0);
    WRITE_ONCE(ready.value, 0);
    WRITE_ONCE(consumed.value, 0);
    atomic_set(&arrived, 0);
    atomic_set(&finished, 0);
    atomic_inc(&generation);
    wake_up_all(&startq);
    wait_event(doneq, atomic_read(&finished) == 4);
    for (word = 0; word < WORDS; ++word)
     b_changed += READ_ONCE(new_data[word * STRIDE]) != (B_TAG | gen);
   }
   elapsed = ktime_get_ns() - begin;
   for (id = 0; id < 4; ++id) {
    timeout_count += timeouts[id];
    changed += context_changes[id];
    wrong_cpu += cpu_errors[id];
   }
   /* Weak variants are observations, not required negative outcomes. */
   bad = unexpected_words || warm_errors || probe_errors || post_errors ||
         b_changed || timeout_count || changed || wrong_cpu ||
         probe_a + probe_b != TRIALS ||
         ((mode == 0 || mode == 2 || mode == 4) && stale_trials);
   pr_info("PX3_INVC_BATCH batch=%u mode=%u trials=%u words=%u stale_trials=%u stale_words=%u unexpected_words=%u warm_errors=%u probe_a=%u probe_b=%u probe_errors=%u post_errors=%u b_changed=%u timeouts=%u context_changes=%u cpu_errors=%u noise=%lld elapsed_ns=%llu bad=%u\n",
           batch, mode, TRIALS, TRIALS * WORDS, stale_trials, stale_words,
           unexpected_words, warm_errors, probe_a, probe_b, probe_errors,
           post_errors, b_changed, timeout_count, changed, wrong_cpu,
           atomic64_read(&noise), elapsed, bad);
   for (id = 0; id < sample_count; ++id) {
    struct sample *s = &samples[id];
    pr_info("PX3_INVC_SAMPLE batch=%u mode=%u sample=%u generation=%u mask=%u v0=%llu v1=%llu v2=%llu v3=%llu v4=%llu v5=%llu v6=%llu v7=%llu\n",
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
 if (ptep) {
  set_pte(ptep, original);
  on_each_cpu(invalidate_all, NULL, 1);
 }
 if (address) vunmap(address);
 if (page_a) __free_page(page_a);
 if (page_b) __free_page(page_b);
 pr_info("PX3_INVC_RESULT trials=%u words=%u failures=%u error=%d\n",
         completed, completed * WORDS, failures, error);
 return error ? error : failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: real INVLPG placement around non-temporal completion");
