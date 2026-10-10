// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: collect completion from three remote writers. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/wait.h>
#include <linux/vmalloc.h>
#include <linux/mm.h>
#include <linux/ktime.h>
#include <linux/smp.h>
#include <asm/pgtable.h>

#define TRIALS 5000
#define WRITERS 3
#define WORDS 8
#define TOTAL_WORDS (WRITERS * WORDS)
#define STRIDE 8
#define SPINS 10000000
#define B_TAG 0xb000000000000000ULL
struct flag { unsigned int value; char padding[60]; };
struct sample { unsigned int generation, mask; u64 value[TOTAL_WORDS]; };
static struct page *page_a, *page_b;
static u64 *data, *new_data, *address;
static pte_t *ptep, original, target;
static struct task_struct *tasks[4];
static DECLARE_WAIT_QUEUE_HEAD(startq);
static DECLARE_WAIT_QUEUE_HEAD(doneq);
static atomic_t generation = ATOMIC_INIT(0), arrived = ATOMIC_INIT(0);
static atomic_t finished = ATOMIC_INIT(0);
static atomic_t remaining __aligned(64) = ATOMIC_INIT(0);
static struct flag warmed[4] __aligned(64), ready[4] __aligned(64);
static struct flag request __aligned(64), consumed __aligned(64);
static unsigned int mode, stopping, stale_trials, stale_words, unexpected_words;
static unsigned int sample_count, partial_stale, all_stale, stale_by_cpu[4];
static unsigned int warm_errors[4], probe_errors[4], post_errors[4];
static unsigned int timeouts[4], context_changes[4], cpu_errors[4];
static struct sample samples[8];

static __always_inline bool await(unsigned int *flag)
{
 unsigned int spin;
 for (spin = 0; spin < SPINS; ++spin) {
  if (smp_load_acquire(flag)) return true;
  cpu_relax();
 }
 return false;
}
static __always_inline void invalidate(void)
{
 asm volatile("invlpg (%0)" : : "r"(address) : "memory");
}
static void invalidate_all(void *unused) { invalidate(); }
static __always_inline void stream_words(unsigned int base, u64 value)
{
 unsigned int word;
 for (word = 0; word < WORDS; ++word)
  asm volatile("movnti %1,%0" : "=m"(data[(base + word) * STRIDE])
               : "r"(value) : "memory");
}
static int worker(void *arg)
{
 unsigned int id = (unsigned long)arg, seen = 0;
 for (;;) {
  unsigned int gen, word, pc;
  unsigned long flags;
  wait_event(startq, READ_ONCE(stopping) || atomic_read(&generation) != seen);
  if (READ_ONCE(stopping)) return 0;
  gen = atomic_read(&generation);
  preempt_disable();
  local_irq_save(flags);
  atomic_inc(&arrived);
  while (atomic_read(&arrived) != 4) cpu_relax();
  pc = preempt_count();
  if (raw_smp_processor_id() != id) ++cpu_errors[id];
  if (id == 0) {
   unsigned int cpu, mask = 0;
   u64 values[TOTAL_WORDS];
   for (cpu = 1; cpu <= WRITERS; ++cpu)
    if (!await(&warmed[cpu].value)) ++timeouts[id];
   set_pte(ptep, target);
   asm volatile("mfence" : : : "memory");
   smp_store_release(&request.value, 1);
   if (mode == 5) {
    unsigned int spin;
    for (spin = 0; spin < SPINS; ++spin) {
     if (!atomic_read_acquire(&remaining)) break;
     cpu_relax();
    }
    if (spin == SPINS) ++timeouts[id];
   } else {
    for (cpu = 1; cpu <= WRITERS; ++cpu)
     if (!await(&ready[cpu].value)) ++timeouts[id];
   }
   if (mode == 2) asm volatile("mfence" : : : "memory");
   for (word = 0; word < TOTAL_WORDS; ++word) {
    values[word] = READ_ONCE(data[word * STRIDE]);
    if (values[word] == 0) { mask |= 1U << word; ++stale_words; }
    else if (values[word] != gen) ++unexpected_words;
   }
   if (mask) {
    unsigned int writers = 0;
    ++stale_trials;
    for (cpu = 1; cpu <= WRITERS; ++cpu)
     if (mask & (255U << ((cpu - 1) * WORDS))) {
      ++stale_by_cpu[cpu]; ++writers;
     }
    partial_stale += writers != WRITERS;
    all_stale += writers == WRITERS;
    if (sample_count < ARRAY_SIZE(samples)) {
     struct sample *s = &samples[sample_count++];
     s->generation = gen; s->mask = mask;
     memcpy(s->value, values, sizeof(values));
    }
   }
   smp_store_release(&consumed.value, 1);
  } else {
   unsigned int base = (id - 1) * WORDS;
   invalidate();
   warm_errors[id] += READ_ONCE(address[base * STRIDE]) != 0;
   smp_store_release(&warmed[id].value, 1);
   if (!await(&request.value)) ++timeouts[id];
   /* Direct aliases retain physical A even if its old TLB entry is evicted. */
   if (mode == 0) {
    for (word = 0; word < WORDS; ++word)
     WRITE_ONCE(data[(base + word) * STRIDE], gen);
    invalidate();
   } else if (mode == 4) {
    stream_words(base, gen);
    invalidate();
   } else {
    invalidate();
    stream_words(base, gen);
    if (mode == 3) wmb();
   }
   /* No call or locked operation here except the tested mode-5 decrement. */
   if (mode == 5) atomic_dec(&remaining);
   else smp_store_release(&ready[id].value, 1);
   if (!await(&consumed.value)) ++timeouts[id];
   /* Only after the complete reader snapshot: drain and check the mapping. */
   wmb();
   probe_errors[id] += READ_ONCE(address[base * STRIDE]) != (B_TAG | gen);
   invalidate();
   post_errors[id] += READ_ONCE(address[base * STRIDE]) != (B_TAG | gen);
  }
  if (pc != preempt_count() || !irqs_disabled()) ++context_changes[id];
  local_irq_restore(flags);
  preempt_enable();
  seen = gen;
  if (atomic_inc_return(&finished) == 4) wake_up(&doneq);
 }
}
static int __init start(void)
{
 unsigned int id, trial, word, batch, level, failures = 0, completed = 0;
 int error = 0;
 if (num_online_cpus() != 4) return -ENODEV;
 page_a = alloc_page(GFP_KERNEL); page_b = alloc_page(GFP_KERNEL);
 if (!page_a || !page_b) { error = -ENOMEM; goto stop; }
 data = page_address(page_a); new_data = page_address(page_b);
 address = vmap(&page_a, 1, VM_MAP, PAGE_KERNEL);
 if (!address) { error = -ENOMEM; goto stop; }
 ptep = lookup_address((unsigned long)address, &level);
 if (!ptep || level != PG_LEVEL_4K || !pte_present(*ptep) ||
     !pte_write(*ptep) || pte_pfn(*ptep) != page_to_pfn(page_a)) {
  error = -EINVAL; ptep = NULL; goto stop;
 }
 original = READ_ONCE(*ptep); target = pfn_pte(page_to_pfn(page_b), PAGE_KERNEL);
 pr_info("PX3_MULTIC_MAP address=%lu pfn_a=%lu pfn_b=%lu original_pte=%llu target_pte=%llu\n",
         (unsigned long)address, page_to_pfn(page_a), page_to_pfn(page_b),
         (u64)pte_val(original), (u64)pte_val(target));
 for (id = 0; id < 4; ++id) {
  tasks[id] = kthread_create_on_cpu(worker, (void *)(unsigned long)id, id, "px3-multic/%u");
  if (IS_ERR(tasks[id])) { error = PTR_ERR(tasks[id]); tasks[id] = NULL; goto stop; }
  wake_up_process(tasks[id]);
 }
 for (batch = 0; batch < 3; ++batch)
  for (mode = 0; mode < 6; ++mode) {
   u64 begin = ktime_get_ns(), elapsed;
   unsigned int bad, warm = 0, probe = 0, post = 0, b_changed = 0;
   unsigned int timeout_count = 0, changed = 0, wrong_cpu = 0;
   stale_trials = stale_words = unexpected_words = sample_count = 0;
   partial_stale = all_stale = 0;
   memset(stale_by_cpu, 0, sizeof(stale_by_cpu));
   memset(warm_errors, 0, sizeof(warm_errors));
   memset(probe_errors, 0, sizeof(probe_errors));
   memset(post_errors, 0, sizeof(post_errors));
   memset(timeouts, 0, sizeof(timeouts));
   memset(context_changes, 0, sizeof(context_changes));
   memset(cpu_errors, 0, sizeof(cpu_errors));
   for (trial = 0; trial < TRIALS; ++trial) {
    unsigned int gen = atomic_read(&generation) + 1;
    set_pte(ptep, original);
    for (word = 0; word < TOTAL_WORDS; ++word) {
     WRITE_ONCE(data[word * STRIDE], 0);
     WRITE_ONCE(new_data[word * STRIDE], B_TAG | gen);
    }
    for (id = 0; id < 4; ++id) { warmed[id].value = 0; ready[id].value = 0; }
    WRITE_ONCE(request.value, 0); WRITE_ONCE(consumed.value, 0);
    atomic_set(&remaining, WRITERS); atomic_set(&arrived, 0); atomic_set(&finished, 0);
    atomic_inc(&generation); wake_up_all(&startq);
    wait_event(doneq, atomic_read(&finished) == 4);
    for (word = 0; word < TOTAL_WORDS; ++word)
     b_changed += READ_ONCE(new_data[word * STRIDE]) != (B_TAG | gen);
   }
   elapsed = ktime_get_ns() - begin;
   for (id = 0; id < 4; ++id) {
    warm += warm_errors[id]; probe += probe_errors[id]; post += post_errors[id];
    timeout_count += timeouts[id]; changed += context_changes[id]; wrong_cpu += cpu_errors[id];
   }
   /* Weak variants need no negative outcome; strong variants are controls. */
   bad = unexpected_words || warm || probe || post || b_changed || timeout_count ||
         changed || wrong_cpu || ((mode == 0 || mode >= 3) && stale_trials);
   pr_info("PX3_MULTIC_BATCH batch=%u mode=%u trials=%u words=%u stale_trials=%u stale_words=%u partial_stale=%u all_stale=%u cpu1_stale=%u cpu2_stale=%u cpu3_stale=%u unexpected_words=%u warm_errors=%u probe_errors=%u post_errors=%u b_changed=%u timeouts=%u context_changes=%u cpu_errors=%u elapsed_ns=%llu bad=%u\n",
           batch, mode, TRIALS, TRIALS * TOTAL_WORDS, stale_trials, stale_words,
           partial_stale, all_stale, stale_by_cpu[1], stale_by_cpu[2], stale_by_cpu[3],
           unexpected_words, warm, probe, post, b_changed, timeout_count, changed,
           wrong_cpu, elapsed, bad);
   for (id = 0; id < sample_count; ++id) {
    struct sample *s = &samples[id];
    pr_info("PX3_MULTIC_SAMPLE batch=%u mode=%u sample=%u generation=%u mask=%u v0=%llu v1=%llu v2=%llu v3=%llu v4=%llu v5=%llu v6=%llu v7=%llu v8=%llu v9=%llu v10=%llu v11=%llu v12=%llu v13=%llu v14=%llu v15=%llu v16=%llu v17=%llu v18=%llu v19=%llu v20=%llu v21=%llu v22=%llu v23=%llu\n",
            batch, mode, id, s->generation, s->mask, s->value[0], s->value[1],
            s->value[2], s->value[3], s->value[4], s->value[5], s->value[6], s->value[7],
            s->value[8], s->value[9], s->value[10], s->value[11], s->value[12], s->value[13],
            s->value[14], s->value[15], s->value[16], s->value[17], s->value[18], s->value[19],
            s->value[20], s->value[21], s->value[22], s->value[23]);
   }
   failures += bad; completed += TRIALS;
  }
stop:
 WRITE_ONCE(stopping, 1); wake_up_all(&startq);
 for (id = 0; id < 4; ++id) if (tasks[id]) kthread_stop(tasks[id]);
 if (ptep) { set_pte(ptep, original); on_each_cpu(invalidate_all, NULL, 1); }
 if (address) vunmap(address);
 if (page_a) __free_page(page_a);
 if (page_b) __free_page(page_b);
 pr_info("PX3_MULTIC_RESULT trials=%u words=%u failures=%u error=%d\n",
         completed, completed * TOTAL_WORDS, failures, error);
 return error ? error : failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: collect remote invalidation and store completion from three CPUs");
