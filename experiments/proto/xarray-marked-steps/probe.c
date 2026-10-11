// SPDX-License-Identifier: GPL-2.0-only
// Private native XArrays. Source walk from Linux lib/xarray.c, b809cfaaf37b.
#include <linux/module.h>
#include <linux/xarray.h>
#include <linux/slab.h>
#include <linux/smp.h>

enum { BEGIN, WALK, DONE };
struct event { unsigned long index, node; unsigned int offset, advance, kind; };
struct walk {
 struct xa_state xas;
 unsigned long max;
 xa_mark_t mark;
 bool advance;
 unsigned int phase, events, visits, ascents, descents, rewinds, same_index;
 unsigned int cpu, preempt, context_bad;
 void *answer;
 struct event trace[256];
};
static unsigned int get_offset(unsigned long index, struct xa_node *node)
{ return (index >> node->shift) & XA_CHUNK_MASK; }
static void xas_set_offset_local(struct xa_state *xas)
{ xas->xa_offset = get_offset(xas->xa_index, xas->xa_node); }
static void xas_move_index_local(struct xa_state *xas, unsigned long offset)
{
 unsigned int shift = xas->xa_node->shift;
 xas->xa_index &= ~XA_CHUNK_MASK << shift;
 xas->xa_index += offset << shift;
}
static unsigned long max_index_local(void *entry)
{ return xa_is_node(entry) ? (XA_CHUNK_SIZE << xa_to_node(entry)->shift) - 1 : 0; }
static bool track_free(struct xarray *xa)
{ return xa->xa_flags & XA_FLAGS_TRACK_FREE; }
static void note(struct walk *w, unsigned int kind)
{
 struct event e;
 memset(&e, 0, sizeof(e));
 e.index = w->xas.xa_index; e.node = (unsigned long)w->xas.xa_node;
 e.offset = w->xas.xa_offset; e.advance = w->advance; e.kind = kind;
 if (w->events < ARRAY_SIZE(w->trace)) w->trace[w->events] = e;
 ++w->events;
}
static void finish(struct walk *w, void *answer)
{ w->answer = answer; w->phase = DONE; note(w, 9); }
static void finish_out(struct walk *w)
{
 w->xas.xa_node = w->xas.xa_index > w->max ? XAS_RESTART : XAS_BOUNDS;
 finish(w, NULL);
}
// Unbounded source control: original decisions and accesses, plus observations.
static noinline void source_walk(struct walk *w)
{
 struct xa_state *xas = &w->xas;
 unsigned int offset;
 void *entry;
 w->advance = true;
 note(w, 0);
 if (xas_error(xas)) { finish(w, NULL); return; }
 if (xas->xa_index > w->max) goto max;
 if (!xas->xa_node) { xas->xa_index = 1; goto out; }
 else if (xas_top(xas->xa_node)) {
  w->advance = false;
  entry = xa_head(xas->xa); xas->xa_node = NULL;
  if (xas->xa_index > max_index_local(entry)) goto out;
  if (!xa_is_node(entry)) {
   if (xa_marked(xas->xa, w->mark)) { finish(w, entry); return; }
   xas->xa_index = 1; goto out;
  }
  xas->xa_node = xa_to_node(entry);
  xas->xa_offset = xas->xa_index >> xas->xa_node->shift;
 }
 w->phase = WALK;
 while (xas->xa_index <= w->max) {
  unsigned long before = xas->xa_index;
  ++w->visits; note(w, 1);
  if (unlikely(xas->xa_offset == XA_CHUNK_SIZE)) {
   xas->xa_offset = xas->xa_node->offset + 1;
   xas->xa_node = xa_parent(xas->xa, xas->xa_node); ++w->ascents; note(w, 2);
   if (!xas->xa_node) break;
   w->advance = false;
   ++w->same_index;
   continue;
  }
  if (!w->advance) {
   entry = xa_entry(xas->xa, xas->xa_node, xas->xa_offset);
   if (xa_is_sibling(entry)) {
    xas->xa_offset = xa_to_sibling(entry);
    xas_move_index_local(xas, xas->xa_offset); ++w->rewinds; note(w, 3);
   }
  }
  offset = xas_find_chunk(xas, w->advance, w->mark);
  if (offset > xas->xa_offset) {
   w->advance = false; xas_move_index_local(xas, offset); note(w, 4);
   if ((xas->xa_index - 1) >= w->max) goto max;
   xas->xa_offset = offset;
   if (offset == XA_CHUNK_SIZE) { w->same_index += before == xas->xa_index; continue; }
  }
  entry = xa_entry(xas->xa, xas->xa_node, xas->xa_offset);
  if (!entry && !(track_free(xas->xa) && w->mark == XA_FREE_MARK)) continue;
  if (xa_is_sibling(entry)) continue;
  if (!xa_is_node(entry)) { finish(w, entry); return; }
  xas->xa_node = xa_to_node(entry); xas_set_offset_local(xas);
  ++w->descents; w->same_index += before == xas->xa_index; note(w, 5);
 }
out:
 finish_out(w); return;
max:
 xas->xa_node = XAS_RESTART; finish(w, NULL);
}
// One initialization phase or one original loop visit per step. Pending is
// separate from a completed NULL and does not reset the iterator or RCU scope.
static noinline bool bounded_walk(struct walk *w, unsigned int quantum, bool wrong)
{
 struct xa_state *xas = &w->xas;
 unsigned int n;
 if (wrong && w->phase == WALK) w->advance = true; // Diagnostic negative control.
 for (n = 0; n < quantum && w->phase != DONE; ++n) {
  unsigned int offset;
  unsigned long before;
  void *entry;
  w->context_bad += smp_processor_id() != w->cpu || preempt_count() != w->preempt;
  if (w->phase == BEGIN) {
   w->advance = true; note(w, 0);
   if (xas_error(xas)) { finish(w, NULL); break; }
   if (xas->xa_index > w->max) { xas->xa_node = XAS_RESTART; finish(w, NULL); break; }
   if (!xas->xa_node) { xas->xa_index = 1; finish_out(w); break; }
   if (xas_top(xas->xa_node)) {
    w->advance = false; entry = xa_head(xas->xa); xas->xa_node = NULL;
    if (xas->xa_index > max_index_local(entry)) { finish_out(w); break; }
    if (!xa_is_node(entry)) {
     if (xa_marked(xas->xa, w->mark)) { finish(w, entry); break; }
     xas->xa_index = 1; finish_out(w); break;
    }
    xas->xa_node = xa_to_node(entry);
    xas->xa_offset = xas->xa_index >> xas->xa_node->shift;
   }
   w->phase = WALK; continue;
  }
  if (xas->xa_index > w->max) { finish_out(w); break; }
  before = xas->xa_index;
  ++w->visits; note(w, 1);
  if (unlikely(xas->xa_offset == XA_CHUNK_SIZE)) {
   xas->xa_offset = xas->xa_node->offset + 1;
   xas->xa_node = xa_parent(xas->xa, xas->xa_node); ++w->ascents; note(w, 2);
   if (!xas->xa_node) { finish_out(w); break; }
   w->advance = false; ++w->same_index; continue;
  }
  if (!w->advance) {
   entry = xa_entry(xas->xa, xas->xa_node, xas->xa_offset);
   if (xa_is_sibling(entry)) {
    xas->xa_offset = xa_to_sibling(entry);
    xas_move_index_local(xas, xas->xa_offset); ++w->rewinds; note(w, 3);
   }
  }
  offset = xas_find_chunk(xas, w->advance, w->mark);
  if (offset > xas->xa_offset) {
   w->advance = false; xas_move_index_local(xas, offset); note(w, 4);
   if ((xas->xa_index - 1) >= w->max) { xas->xa_node = XAS_RESTART; finish(w, NULL); break; }
   xas->xa_offset = offset;
   if (offset == XA_CHUNK_SIZE) { w->same_index += before == xas->xa_index; continue; }
  }
  entry = xa_entry(xas->xa, xas->xa_node, xas->xa_offset);
  if (!entry && !(track_free(xas->xa) && w->mark == XA_FREE_MARK)) continue;
  if (xa_is_sibling(entry)) continue;
  if (!xa_is_node(entry)) { finish(w, entry); break; }
  xas->xa_node = xa_to_node(entry); xas_set_offset_local(xas);
  ++w->descents; w->same_index += before == xas->xa_index; note(w, 5);
 }
 return w->phase == DONE;
}
static bool state_equal(struct xa_state *a, struct xa_state *b)
{ return !memcmp(a, b, sizeof(*a)); }
static unsigned int node_kind(struct xa_state *xas)
{ return xas->xa_node == XAS_BOUNDS ? 1 : xas->xa_node == XAS_RESTART ? 2 : xas_error(xas) ? 3 : xas->xa_node ? 4 : 0; }
static void init_walk(struct walk *w, struct xa_state *xas, unsigned long max, xa_mark_t mark)
{
 memset(w, 0, sizeof(*w)); w->xas = *xas; w->max = max; w->mark = mark;
 w->cpu = smp_processor_id(); w->preempt = preempt_count();
}
static int build(struct xarray *xa, unsigned int shape)
{
 static const unsigned long sparse[] = {0,63,64,65,4095,4096,4097,262143,262144,1UL<<40};
 unsigned int i, count = shape == 3 ? 257 : ARRAY_SIZE(sparse);
 xa_init_flags(xa, shape == 5 ? XA_FLAGS_TRACK_FREE : 0);
 if (!shape) return 0;
 if (shape == 1) {
  void *old = xa_store(xa, 0, xa_mk_value(11), GFP_KERNEL);
  if (xa_is_err(old)) return xa_err(old);
  xa_set_mark(xa, 0, XA_MARK_0); return 0;
 }
 for (i = 0; i < count; ++i) {
  unsigned long index = shape == 3 ? i : sparse[i];
  void *old;
  if (shape == 4 && (index == 65 || index == 4097)) continue;
  if (shape == 4 && (index == 0 || index == 64 || index == 4096 || index == 262144))
   old = xa_store_range(xa, index, index + (index ? 63 : 7), xa_mk_value(i + 11), GFP_KERNEL);
  else old = xa_store(xa, index, xa_mk_value(i + 11), GFP_KERNEL);
  if (xa_is_err(old)) return xa_err(old);
  if (shape != 5) xa_set_mark(xa, index, XA_MARK_0);
  if (i & 1) xa_set_mark(xa, index, XA_MARK_1);
 }
 return 0;
}
static int __init start(void)
{
 static const unsigned long starts[] = {0,1,7,63,64,4095,4096,4097,262144,1UL<<40};
 static const unsigned int quanta[] = {1,4,16};
 struct walk *source = kzalloc(sizeof(*source), GFP_KERNEL), *step = kzalloc(sizeof(*step), GFP_KERNEL), *wrong = kzalloc(sizeof(*wrong), GFP_KERNEL);
 struct xarray xa;
 unsigned int shape, m, s, limit, positioned, q, cases = 0, failures = 0, wrong_differences = 0;
 if (!source || !step || !wrong) { kfree(source); kfree(step); kfree(wrong); return -ENOMEM; }
 for (shape = 0; shape < 6; ++shape) {
  int rc = build(&xa, shape);
  if (rc) { xa_destroy(&xa); failures++; break; }
  for (m = 0; m < 2; ++m) for (s = 0; s < ARRAY_SIZE(starts); ++s)
   for (limit = 0; limit < 2; ++limit) for (positioned = 0; positioned < 2; ++positioned)
    for (q = 0; q < ARRAY_SIZE(quanta); ++q) {
     XA_STATE(initial, &xa, starts[s]);
     struct xa_state kernel;
     unsigned long max = limit ? ULONG_MAX : starts[s] + 65;
     unsigned int calls = 0, pending = 0, wrong_calls = 0, bad, trace_equal, kernel_equal, wrong_diff, first_pending = 0, first_node = 0;
     unsigned int height = 0;
     bool done, wrong_done;
     void *answer, *head;
     preempt_disable(); rcu_read_lock();
     head = xa_head(&xa); if (xa_is_node(head)) height = xa_to_node(head)->shift / XA_CHUNK_SHIFT + 1;
     if (positioned) xas_load(&initial);
     kernel = initial;
     init_walk(source, &initial, max, (xa_mark_t)m); init_walk(step, &initial, max, (xa_mark_t)m); init_walk(wrong, &initial, max, (xa_mark_t)m);
     source_walk(source); answer = xas_find_marked(&kernel, max, (xa_mark_t)m);
     do {
      done = bounded_walk(step, quanta[q], false); ++calls; pending += !done;
      if (calls == 1) { first_pending = !done; first_node = node_kind(&step->xas); }
     } while (!done && calls < 2048);
     do { wrong_done = bounded_walk(wrong, quanta[q], true); ++wrong_calls; } while (!wrong_done && wrong_calls < 2048);
     trace_equal = source->events <= ARRAY_SIZE(source->trace) && source->events == step->events && !memcmp(source->trace, step->trace, source->events * sizeof(source->trace[0]));
     kernel_equal = answer == source->answer && state_equal(&kernel, &source->xas);
     wrong_diff = !wrong_done || wrong->answer != answer || !state_equal(&kernel, &wrong->xas);
     bad = !done || !trace_equal || !kernel_equal || step->answer != answer || !state_equal(&kernel, &step->xas) || step->context_bad;
     rcu_read_unlock(); preempt_enable();
     ++cases; failures += bad; wrong_differences += wrong_diff;
     pr_info("PX_XA_CASE shape=%u mark=%u start=%lu limit=%u positioned=%u quantum=%u height=%u calls=%u pending=%u first_pending=%u first_node=%u answer=%lu index=%lu offset=%u node_kind=%u visits=%u ascents=%u descents=%u rewinds=%u same_index=%u events=%u trace_equal=%u kernel_equal=%u wrong_done=%u wrong_calls=%u wrong_diff=%u context_bad=%u bad=%u\n", shape,m,starts[s],limit,positioned,quanta[q],height,calls,pending,first_pending,first_node,(unsigned long)answer,step->xas.xa_index,step->xas.xa_offset,node_kind(&step->xas),step->visits,step->ascents,step->descents,step->rewinds,step->same_index,step->events,trace_equal,kernel_equal,wrong_done,wrong_calls,wrong_diff,step->context_bad,bad);
    }
  xa_destroy(&xa);
 }
 pr_info("PX_XA_RESULT cases=%u failures=%u wrong_differences=%u xa_state_bytes=%zu retained_logical_bytes=%zu\n",cases,failures,wrong_differences,sizeof(struct xa_state),sizeof(struct xa_state)+sizeof(unsigned long)+sizeof(xa_mark_t)+sizeof(bool)+sizeof(unsigned int));
 kfree(source); kfree(step); kfree(wrong);
 return failures ? -EINVAL : 0;
}
static void __exit stop(void) { rcu_barrier(); }
module_init(start); module_exit(stop);
MODULE_LICENSE("GPL"); MODULE_DESCRIPTION("Native XArray marked walk bounded phases");
