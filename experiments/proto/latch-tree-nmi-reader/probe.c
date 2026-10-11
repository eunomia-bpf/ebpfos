// SPDX-License-Identifier: GPL-2.0
/* Private trees only; Linux's latch reader/writer and real APIC NMIs. */
#include <linux/module.h>
#include <linux/interrupt.h>
#include <linux/rbtree_latch.h>
#include <linux/slab.h>
#include <asm/apic.h>
#include <asm/nmi.h>

#define TRACE_MAX 32
#define WATCHDOG 10000
struct item { struct latch_tree_node node; unsigned long key; };
struct trace { unsigned count, overflow; unsigned long keys[TRACE_MAX]; };
enum phase { START, WALK, VALIDATE, DONE };
struct cursor {
 struct rb_node *node;
 struct latch_tree_node *candidate;
 unsigned seq, phase;
};
struct outcome {
 long answer;
 unsigned calls, pending, actions, retries, trace_bad, early, watchdog;
};
struct measurement {
 unsigned id, size, op, repeat, stage, cpu, seq, writer;
 unsigned delivered, context_bad, seq_bad, writer_bad, odd_polls;
 unsigned source_visits;
 unsigned long key;
 long expected, source, wrong_copy;
 struct outcome step[3];
};
static struct latch_tree_root root;
static struct item nodes[129];
static struct trace source_trace, step_trace;
static struct trace *tracing;
static struct measurement measured;
static bool armed;
static unsigned writer_progress, deliveries, total_bad, comparisons, retry_rows;
static const unsigned budgets[] = {1, 4, 16};

static bool less(struct latch_tree_node *a, struct latch_tree_node *b)
{
 return container_of(a, struct item, node)->key < container_of(b, struct item, node)->key;
}
static int comp(void *key, struct latch_tree_node *node)
{
 unsigned long a = (unsigned long)key, b = container_of(node, struct item, node)->key;
 if (tracing) {
  if (tracing->count < TRACE_MAX) tracing->keys[tracing->count] = b;
  else tracing->overflow++;
  tracing->count++;
 }
 return (a > b) - (a < b);
}
static const struct latch_tree_ops ops = {.less = less, .comp = comp};
static long answer(struct latch_tree_node *node)
{
 return node ? (long)container_of(node, struct item, node)->key : -1;
}
static noinline struct latch_tree_node *source_find(unsigned long key)
{
 return latch_tree_find((void *)key, &root, &ops);
}
/* Each action keeps the source copy index, candidate and full sequence. */
static noinline bool quantum(struct cursor *c, unsigned long key, unsigned budget,
                            struct outcome *o)
{
 unsigned i;
 for (i = 0; i < budget && c->phase != DONE; i++) {
  o->actions++;
  switch (c->phase) {
  case START:
   c->seq = read_seqcount_latch(&root.seq);
   c->node = rcu_dereference_raw(root.tree[c->seq & 1].rb_node);
   c->candidate = NULL;
   c->phase = WALK;
   break;
  case WALK:
   if (!c->node) c->phase = VALIDATE;
   else {
    struct latch_tree_node *ltn = __lt_from_rb(c->node, c->seq & 1);
    int cmp = comp((void *)key, ltn);
    if (!cmp) { c->candidate = ltn; c->phase = VALIDATE; }
    else if (cmp < 0) c->node = rcu_dereference_raw(c->node->rb_left);
    else c->node = rcu_dereference_raw(c->node->rb_right);
   }
   break;
  case VALIDATE:
   if (read_seqcount_latch_retry(&root.seq, c->seq)) {
    c->phase = START; o->retries++;
   } else c->phase = DONE;
   break;
  default: break;
  }
 }
 return c->phase == DONE;
}
static void finish(struct cursor *c, unsigned long key, unsigned budget, struct outcome *o)
{
 for (; o->calls < WATCHDOG;) {
  bool done;
  o->calls++;
  done = quantum(c, key, budget, o);
  if (done) { o->answer = answer(c->candidate); return; }
  o->pending++;
  o->early += o->answer != -999;
 }
 o->watchdog++;
}
static int callback(unsigned int type, struct pt_regs *regs)
{
 unsigned pc, i, seq, writer;
 int nesting;
 bool irq;
 if (!READ_ONCE(armed) || raw_smp_processor_id() != measured.cpu) return NMI_DONE;
 pc = preempt_count(); nesting = rcu_preempt_depth(); irq = irqs_disabled();
 seq = raw_read_seqcount_latch(&root.seq); writer = READ_ONCE(writer_progress);
 measured.context_bad += !in_nmi() || !irq || !regs;
 memset(&source_trace, 0, sizeof(source_trace)); tracing = &source_trace;
 measured.source = answer(source_find(measured.key));
 measured.source_visits = source_trace.count;
 for (i = 0; i < ARRAY_SIZE(budgets); i++) {
  struct cursor c = {0};
  struct outcome *o = &measured.step[i];
  memset(&step_trace, 0, sizeof(step_trace)); tracing = &step_trace;
  o->answer = -999;
  finish(&c, measured.key, budgets[i], o);
  o->trace_bad = source_trace.overflow || step_trace.overflow ||
   source_trace.count != step_trace.count ||
   memcmp(source_trace.keys, step_trace.keys, sizeof(source_trace.keys));
 }
 tracing = NULL;
 measured.wrong_copy = answer(__lt_find((void *)measured.key, &root, (seq & 1) ^ 1, comp));
 /* A finite diagnostic for the erroneous ordinary-seqcount odd wait. */
 if (seq & 1)
  for (i = 0; i < 64; i++) {
   if (!(raw_read_seqcount_latch(&root.seq) & 1)) break;
   measured.odd_polls++;
   cpu_relax();
  }
 measured.seq_bad = raw_read_seqcount_latch(&root.seq) != seq;
 measured.writer_bad = READ_ONCE(writer_progress) != writer;
 measured.context_bad += pc != preempt_count() || nesting != rcu_preempt_depth() || irq != irqs_disabled();
 measured.delivered++;
 WRITE_ONCE(armed, false);
 return NMI_HANDLED;
}
static void setup(unsigned n)
{
 unsigned i;
 memset(&root, 0, sizeof(root)); memset(nodes, 0, sizeof(nodes));
 seqcount_latch_init(&root.seq);
 for (i = 1; i <= n + 1; i++) nodes[i].key = i;
 for (i = 1; i <= n; i++) latch_tree_insert(&nodes[i].node, &root, &ops);
 writer_progress = 0;
}
static void modify_copy(unsigned n, unsigned op, unsigned copy)
{
 if (!op) __lt_insert(&nodes[n + 1].node, &root, copy, less);
 else __lt_erase(&nodes[n / 2 + 1].node, &root, copy);
 writer_progress++;
}
static long expected(unsigned n, unsigned op, unsigned stage, unsigned long key)
{
 bool present = key >= 1 && key <= n;
 if (stage >= 3) {
  if (!op && key == n + 1) present = true;
  if (op && key == n / 2 + 1) present = false;
 }
 return present ? (long)key : -1;
}
static int deliver(void)
{
 unsigned long flags;
 unsigned spin, i;
 rcu_read_lock(); preempt_disable(); local_irq_save(flags);
 measured.cpu = raw_smp_processor_id();
 measured.seq = raw_read_seqcount_latch(&root.seq);
 measured.writer = writer_progress;
 WRITE_ONCE(armed, true);
 apic->send_IPI(measured.cpu, NMI_VECTOR);
 for (spin = 0; spin < 1000000 && READ_ONCE(armed); spin++) cpu_relax();
 WRITE_ONCE(armed, false);
 local_irq_restore(flags); preempt_enable(); rcu_read_unlock();
 deliveries += measured.delivered;
 if (!measured.delivered) return -ETIMEDOUT;
 for (i = 0; i < ARRAY_SIZE(budgets); i++) {
  struct outcome *o = &measured.step[i];
  unsigned bad = measured.source != measured.expected || o->answer != measured.source ||
   o->trace_bad || o->watchdog || o->early || o->retries || measured.context_bad ||
   measured.seq_bad || measured.writer_bad;
  total_bad += bad; comparisons++;
  pr_info("PX_LATCH_NMI,%u,%u,%u,%u,%u,%u,%lu,%u,%u,%u,%ld,%ld,%ld,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%ld,%u\n",
   measured.id, measured.size, measured.op, measured.repeat, measured.stage, measured.cpu,
   measured.key, budgets[i], measured.seq, measured.seq & 1, measured.expected, measured.source,
   o->answer, measured.source_visits, o->calls, o->pending, o->actions, o->retries,
   o->trace_bad, o->early, o->watchdog, measured.context_bad, measured.seq_bad,
   measured.writer_bad, measured.odd_polls, measured.writer, measured.wrong_copy, bad);
 }
 return 0;
}
static void validation_case(unsigned n, unsigned op, unsigned budget)
{
 struct cursor c = {0};
 struct outcome o = {.answer = -999};
 unsigned old_seq, new_seq, calls_to_validate = 0;
 unsigned long key = op ? n / 2 + 1 : n + 1;
 long old_answer, source, parity_answer;
 unsigned bad;
 setup(n);
 rcu_read_lock();
 while (c.phase != VALIDATE && calls_to_validate < WATCHDOG) {
  quantum(&c, key, 1, &o); calls_to_validate++;
 }
 old_seq = c.seq; old_answer = answer(c.candidate);
 write_seqcount_latch_begin(&root.seq); modify_copy(n, op, 0);
 write_seqcount_latch(&root.seq); modify_copy(n, op, 1);
 write_seqcount_latch_end(&root.seq);
 new_seq = raw_read_seqcount_latch(&root.seq);
 /* Wrong control: full sequence changed, but selected-copy bit did not. */
 parity_answer = ((old_seq ^ new_seq) & 1) ? -999 : old_answer;
 source = answer(source_find(key));
 finish(&c, key, budget, &o);
 rcu_read_unlock();
 bad = c.phase != DONE || o.answer != source || o.retries != 1 || o.watchdog || o.early;
 total_bad += bad; retry_rows++;
 pr_info("PX_LATCH_RETRY,%u,%u,%lu,%u,%u,%u,%ld,%ld,%ld,%ld,%u,%u,%u,%u,%u,%u,%u,%u\n",
  n, op, key, budget, old_seq, new_seq, old_answer, source, o.answer, parity_answer,
  calls_to_validate, o.calls, o.pending, o.actions, o.retries, o.early, o.watchdog, bad);
}
static int __init probe_init(void)
{
 const unsigned sizes[] = {1, 7, 31, 127};
 unsigned s, op, rep, stage, k, id = 0, b;
 int rc;
 rc = register_nmi_handler(NMI_LOCAL, callback, NMI_FLAG_FIRST, "px-latch-reader");
 if (rc) return rc;
 pr_info("PX_LATCH_META,%zu,%u,%u\n", sizeof(struct cursor), TRACE_MAX, WATCHDOG);
 for (s = 0; s < ARRAY_SIZE(sizes); s++) for (op = 0; op < 2; op++) for (rep = 0; rep < 2; rep++) {
  unsigned n = sizes[s];
  unsigned long keys[] = {0, 1, n / 2 + 1, n, n + 1, n + 2, ULONG_MAX};
  setup(n);
  for (stage = 0; stage < 6; stage++) {
   if (stage == 1) { write_seqcount_latch_begin(&root.seq); writer_progress++; }
   if (stage == 2) modify_copy(n, op, 0);
   if (stage == 3) { write_seqcount_latch(&root.seq); writer_progress++; }
   if (stage == 4) modify_copy(n, op, 1);
   if (stage == 5) write_seqcount_latch_end(&root.seq);
   for (k = 0; k < ARRAY_SIZE(keys); k++) {
    memset(&measured, 0, sizeof(measured));
    measured.id = id++; measured.size = n; measured.op = op; measured.repeat = rep;
    measured.stage = stage; measured.key = keys[k]; measured.expected = expected(n, op, stage, keys[k]);
    rc = deliver();
    if (rc) { unregister_nmi_handler(NMI_LOCAL, "px-latch-reader"); return rc; }
   }
  }
 }
 for (s = 0; s < ARRAY_SIZE(sizes); s++) for (op = 0; op < 2; op++)
  for (b = 0; b < ARRAY_SIZE(budgets); b++) validation_case(sizes[s], op, budgets[b]);
 unregister_nmi_handler(NMI_LOCAL, "px-latch-reader");
 pr_info("PX_LATCH_COMPLETE,%u,%u,%u,%u\n", deliveries, comparisons, retry_rows, total_bad);
 return 0;
}
static void __exit probe_exit(void) {}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
