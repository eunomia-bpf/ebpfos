// SPDX-License-Identifier: GPL-2.0-only
// Private immutable native trees. No BPF execution or verifier change.
#include <linux/module.h>
#include <linux/interval_tree_generic.h>
#include <linux/slab.h>

#define MAX_NODES 127
struct item { struct rb_node rb; unsigned long start, last, subtree; };
#define START(n) ((n)->start)
#define LAST(n) ((n)->last)
INTERVAL_TREE_DEFINE(struct item, rb, unsigned long, subtree, START, LAST, static __maybe_unused, oracle)

enum phase { BEGIN, DOWN, RIGHT, UP, CHECK, DONE };
// Only semantic state is carried. Statistics and output belong to the harness.
struct continuation {
 struct item *node;
 unsigned long start, last;
 enum phase phase;
};
struct counts { unsigned int actions, down, up, check, right, calls, pending, max_work, resets,
                            max_search_actions, max_search_calls; };

// Each dispatch performs at most one source loop visit or one parent edge.
// A match is returned separately from a pending step and a completed absence.
static noinline struct item *step(struct rb_root_cached *root, struct continuation *s,
                                 unsigned int budget, struct counts *c)
{
 unsigned int work;
 struct item *answer = NULL;
 ++c->calls;
 for (work = 0; work < budget && s->phase != DONE; ++work) {
  struct rb_node *rb, *prev;
  struct item *child;
  ++c->actions;
  switch (s->phase) {
  case BEGIN:
   rb = root->rb_root.rb_node;
   if (!rb) { s->phase = DONE; break; }
   s->node = rb_entry(rb, struct item, rb);
   child = rb_entry(root->rb_leftmost, struct item, rb);
   s->phase = s->node->subtree < s->start || child->start > s->last ? DONE : DOWN;
   break;
  case DOWN:
   ++c->down;
   rb = s->node->rb.rb_left;
   if (rb) {
    child = rb_entry(rb, struct item, rb);
    if (s->start <= child->subtree) { s->node = child; break; }
   }
   if (s->node->start > s->last) { s->phase = DONE; break; }
   if (s->start <= s->node->last) {
    answer = s->node; s->phase = RIGHT; goto yielded_match;
   }
   // Source invariant guarantees a suitable right subtree on this edge.
   s->node = rb_entry(s->node->rb.rb_right, struct item, rb);
   break;
  case RIGHT:
   ++c->right;
   rb = s->node->rb.rb_right;
   if (rb) {
    child = rb_entry(rb, struct item, rb);
    if (s->start <= child->subtree) { s->node = child; s->phase = DOWN; break; }
   }
   s->phase = UP;
   break;
  case UP:
   ++c->up;
   rb = rb_parent(&s->node->rb);
   if (!rb) { s->phase = DONE; break; }
   prev = &s->node->rb;
   s->node = rb_entry(rb, struct item, rb);
   s->phase = prev == s->node->rb.rb_right ? UP : CHECK;
   break;
  case CHECK:
   ++c->check;
   if (s->last < s->node->start) { s->phase = DONE; break; }
   s->phase = RIGHT;
   if (s->start <= s->node->last) { answer = s->node; goto yielded_match; }
   break;
  default: break;
  }
 }
 goto finish;
yielded_match:
 ++work;
finish:
 c->max_work = max(c->max_work, work);
 if (!answer && s->phase != DONE) ++c->pending;
 return answer;
}

// Parent links, sorted keys, exact augmentation and height, independently
// of the two search implementations. All objects remain allocated throughout.
static unsigned long validate(struct rb_node *rb, struct rb_node *parent,
                              unsigned int depth, unsigned int *height,
                              unsigned int *count, unsigned int *bad,
                              long lower, long upper)
{
 struct item *node;
 unsigned long last, left = 0, right = 0;
 if (!rb) return 0;
 if (depth > MAX_NODES) { ++*bad; return 0; }
 node = rb_entry(rb, struct item, rb); ++*count;
 *height = max(*height, depth);
 *bad += rb_parent(rb) != parent || (long)node->start <= lower || (long)node->start >= upper;
 if (rb->rb_left) left = validate(rb->rb_left, rb, depth + 1, height, count, bad, lower, node->start);
 if (rb->rb_right) right = validate(rb->rb_right, rb, depth + 1, height, count, bad, node->start, upper);
 last = max(node->last, max(left, right)); *bad += node->subtree != last;
 return last;
}

static unsigned int drive(struct rb_root_cached *root, unsigned long start, unsigned long last,
                          unsigned int budget, bool wrong, struct item **expected,
                          unsigned int expected_count, unsigned int size, struct counts *c,
                          unsigned int *observed, unsigned int *stalled)
{
 struct continuation storage[2] = { { .start = start, .last = last, .phase = BEGIN } };
 unsigned int slot = 0, bad = 0, search_actions = 0, search_calls = 0;
 *observed = *stalled = 0;
 while (storage[slot].phase != DONE && !bad) {
  struct item *answer = step(root, &storage[slot], budget, c);
  if (answer || storage[slot].phase == DONE) {
   c->max_search_actions = max(c->max_search_actions, c->actions - search_actions);
   c->max_search_calls = max(c->max_search_calls, c->calls - search_calls);
   search_actions = c->actions; search_calls = c->calls;
  }
  if (answer) {
   bad += *observed >= expected_count || answer != expected[*observed];
   ++*observed;
  }
  if (c->calls > 32 * size + 1024) { *stalled = 1; break; } // Harness diagnostic, never completion.
  if (storage[slot].phase != DONE) {
   // Relocate state and erase the old copy at every return, including matches.
   memcpy(&storage[slot ^ 1], &storage[slot], sizeof(storage[0]));
   memset(&storage[slot], 0, sizeof(storage[0])); slot ^= 1;
   if (wrong && !answer && storage[slot].phase == UP) {
    storage[slot].phase = RIGHT; ++c->resets;
   }
  }
 }
 return bad || *stalled || *observed != expected_count;
}

static int __init probe_init(void)
{
 static const unsigned int sizes[] = { 0, 1, 3, 7, 15, 31, 63, 127 };
 static const unsigned int budgets[] = { 1, 2, 4, 8 };
 unsigned int si, order, pattern, query, bi, cases = 0, failures = 0;
 struct item *items = kcalloc(MAX_NODES, sizeof(*items), GFP_KERNEL);
 struct item **expected = kcalloc(MAX_NODES, sizeof(*expected), GFP_KERNEL);
 if (!items || !expected) { kfree(items); kfree(expected); return -ENOMEM; }
 for (si = 0; si < ARRAY_SIZE(sizes); ++si)
 for (order = 0; order < 3; ++order)
 for (pattern = 0; pattern < 3; ++pattern) {
  unsigned int n = sizes[si], i, count = 0, height = 0, graph_bad = 0;
  struct rb_root_cached root = RB_ROOT_CACHED;
  memset(items, 0, MAX_NODES * sizeof(*items));
  for (i = 0; i < n; ++i) {
   items[i].start = pattern == 1 ? i : 4 * i;
   items[i].last = pattern == 1 ? 4 * n - i : 4 * i + (pattern == 0 ? 1 : i % 7);
  }
  for (i = 0; i < n; ++i) {
   unsigned int id = order == 0 ? i : order == 1 ? n - i - 1 : (i * 37) % n;
   oracle_insert(&items[id], &root);
  }
  validate(root.rb_root.rb_node, NULL, 1, &height, &count, &graph_bad, -1, LONG_MAX);
  graph_bad += count != n;
  for (query = 0; query < 12; ++query) {
   unsigned long start, last;
   unsigned int expected_count = 0, linear_count = 0, oracle_bad = graph_bad;
   struct item *node;
   switch (query) {
   case 0: start = 0; last = ULONG_MAX; break;
   case 1: start = last = 0; break;
   case 2: start = last = 1; break;
   case 3: start = last = 4 * n + 1; break;
   case 4: start = last = 2 * n; break;
   case 5: start = 2 * n; last = 3 * n; break;
   case 6: start = 3; last = 4 * n / 3; break;
   case 7: start = 4 * n / 3; last = 3 * n + 2; break;
   case 8: start = last = 4 * n - (n != 0); break;
   case 9: start = 1; last = ULONG_MAX; break;
   case 10: start = ULONG_MAX - 1; last = ULONG_MAX; break;
   default: start = last = ULONG_MAX; break;
   }
   for (node = oracle_iter_first(&root, start, last); node; node = oracle_iter_next(node, start, last)) {
    if (expected_count >= n) { ++oracle_bad; break; }
    expected[expected_count++] = node;
   }
   // Linear endpoint oracle verifies every element, independently of pruning.
   for (i = 0; i < n; ++i) if (items[i].start <= last && start <= items[i].last) {
    oracle_bad += linear_count >= expected_count || expected[linear_count] != &items[i]; ++linear_count;
   }
   oracle_bad += linear_count != expected_count;
   for (bi = 0; bi < ARRAY_SIZE(budgets); ++bi) {
    struct counts c = {}, negative = {};
    unsigned int observed, stalled, wrong_observed, wrong_stalled;
    unsigned int bad = oracle_bad + drive(&root, start, last, budgets[bi], false,
                   expected, expected_count, n, &c, &observed, &stalled);
    unsigned int wrong_bad = drive(&root, start, last, budgets[bi], true,
                   expected, expected_count, n, &negative, &wrong_observed, &wrong_stalled);
    bad += c.max_work > budgets[bi]; ++cases; failures += bad;
    pr_info("PX_INTERVAL size=%u order=%u pattern=%u query=%u budget=%u start=%lu last=%lu height=%u expected=%u observed=%u actions=%u down=%u right=%u up=%u check=%u calls=%u pending=%u max_work=%u max_search_actions=%u max_search_calls=%u state_bytes=%zu wrong_bad=%u wrong_resets=%u wrong_stalled=%u bad=%u\n",
      n, order, pattern, query, budgets[bi], start, last, height, expected_count, observed,
      c.actions, c.down, c.right, c.up, c.check, c.calls, c.pending, c.max_work,
      c.max_search_actions, c.max_search_calls, sizeof(struct continuation),
      wrong_bad, negative.resets, wrong_stalled, bad);
   }
  }
 }
 kfree(expected); kfree(items);
 pr_info("PX_INTERVAL_RESULT cases=%u failures=%u\n", cases, failures);
 return failures ? -EINVAL : 0;
}
static void __exit probe_exit(void) {}
module_init(probe_init); module_exit(probe_exit); MODULE_LICENSE("GPL");
