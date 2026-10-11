// SPDX-License-Identifier: GPL-2.0-only
// Native Linux helpers on private trees; no concurrent reader or BPF execution.
#include <linux/module.h>
#include <linux/rbtree.h>
#include <linux/slab.h>

#define MAX_NODES 63
struct item { struct rb_node rb; int key; };
struct snapshot { int left, right, parent, empty; unsigned long pc; };
struct validation { struct item *items; unsigned int size, count, bad; u64 seen; };

static int identity(struct item *items, unsigned int size, const struct rb_node *node)
{
 unsigned int i;
 if (!node) return -1;
 for (i = 0; i <= size; ++i) if (node == &items[i].rb) return i;
 return -2;
}
static struct snapshot snapshot(struct item *items, unsigned int size, struct rb_node *node)
{
 struct snapshot s = { identity(items, size, node->rb_left),
  identity(items, size, node->rb_right), identity(items, size, rb_parent(node)),
  RB_EMPTY_NODE(node), node->__rb_parent_color };
 return s;
}
static int inspect(struct validation *v, struct rb_node *node, struct rb_node *parent,
                   int lower, int upper, unsigned int depth)
{
 int id = identity(v->items, v->size, node), left, right;
 unsigned int color;
 if (id == -1) return 1; // NULL contributes one black level.
 if (id < 0 || depth > MAX_NODES || (v->seen & BIT_ULL(id))) { ++v->bad; return 0; }
 v->seen |= BIT_ULL(id); ++v->count;
 color = node->__rb_parent_color & 1;
 v->bad += rb_parent(node) != parent || RB_EMPTY_NODE(node);
 v->bad += v->items[id].key <= lower || v->items[id].key >= upper;
 if (!color) {
  int l = identity(v->items, v->size, node->rb_left);
  int r = identity(v->items, v->size, node->rb_right);
  if (l >= 0) v->bad += !(v->items[l].rb.__rb_parent_color & 1);
  if (r >= 0) v->bad += !(v->items[r].rb.__rb_parent_color & 1);
 }
 left = inspect(v, node->rb_left, node, lower, v->items[id].key, depth + 1);
 right = inspect(v, node->rb_right, node, v->items[id].key, upper, depth + 1);
 v->bad += left != right;
 return left + color;
}
static unsigned int validate(struct rb_root *root, struct item *items, unsigned int size, u64 expected)
{
 struct validation v = { .items = items, .size = size };
 struct rb_node *node;
 unsigned int count = 0;
 int previous = -1, id;
 if (root->rb_node) {
  id = identity(items, size, root->rb_node);
  if (id < 0) return 1;
  v.bad += !(root->rb_node->__rb_parent_color & 1);
 }
 inspect(&v, root->rb_node, NULL, -1, size, 0);
 v.bad += v.seen != expected;
 // Independently check Linux's in-order walk only after the private graph is valid.
 if (v.bad) return v.bad;
 for (node = rb_first(root); node && count <= size; node = rb_next(node)) {
  id = identity(items, size, node);
  if (id < 0 || items[id].key <= previous) return 1;
  previous = items[id].key; ++count;
 }
 return node != NULL || count != v.count;
}
static int insert(struct rb_root *root, struct item *items, unsigned int size,
                  struct item *item, unsigned int *leaf_null, unsigned int *empty, int *parent_id)
{
 struct rb_node **link = &root->rb_node, *parent = NULL;
 unsigned int visits = 0;
 while (*link) {
  int id = identity(items, size, *link);
  if (id < 0 || ++visits > size) return 1;
  parent = *link;
  if (item->key == items[id].key) return 1;
  link = item->key < items[id].key ? &parent->rb_left : &parent->rb_right;
 }
 rb_link_node(&item->rb, parent, link);
 if (leaf_null) *leaf_null = !item->rb.rb_left && !item->rb.rb_right;
 if (empty) *empty = RB_EMPTY_NODE(&item->rb);
 if (parent_id) *parent_id = identity(items, size, rb_parent(&item->rb));
 rb_insert_color(&item->rb, root);
 return 0;
}
static void balanced_order(unsigned int *order, unsigned int *count, int first, int last)
{
 int middle;
 if (first >= last) return;
 middle = first + (last - first) / 2; order[(*count)++] = middle;
 balanced_order(order, count, first, middle);
 balanced_order(order, count, middle + 1, last);
}
static unsigned int run_one(unsigned int size, unsigned int order_kind,
                            unsigned int operation, unsigned int victim)
{
 struct item *items = kcalloc(size + 1, sizeof(*items), GFP_KERNEL);
 struct rb_root root = RB_ROOT;
 struct snapshot zero, before, detached, cleared, restored;
 unsigned int order[MAX_NODES], count = 0, i, bad = 0, checks = 0;
 unsigned int replacement_copy = 0, leaf_null = 0, link_empty = 0;
 unsigned int clear_next_null, clear_prev_null;
 int link_parent = -9;
 u64 initial = BIT_ULL(size) - 1, live_mask = initial & ~BIT_ULL(victim);
 if (!items) return 1;
 zero = snapshot(items, size, &items[victim].rb);
 for (i = 0; i <= size; ++i) { items[i].key = i; RB_CLEAR_NODE(&items[i].rb); }
 items[size].key = victim;
 if (order_kind == 2) balanced_order(order, &count, 0, size);
 else for (i = 0; i < size; ++i) order[count++] = order_kind ? size - 1 - i : i;
 for (i = 0; i < size; ++i) bad += insert(&root, items, size, &items[order[i]], NULL, NULL, NULL);
 bad += validate(&root, items, size, initial); ++checks;
 before = snapshot(items, size, &items[victim].rb);
 if (operation) {
  rb_replace_node(&items[victim].rb, &items[size].rb, &root);
  replacement_copy = items[size].rb.__rb_parent_color == before.pc &&
   identity(items, size, items[size].rb.rb_left) == before.left &&
   identity(items, size, items[size].rb.rb_right) == before.right;
  live_mask |= BIT_ULL(size);
 } else rb_erase(&items[victim].rb, &root);
 detached = snapshot(items, size, &items[victim].rb);
 bad += validate(&root, items, size, live_mask); ++checks;
 RB_CLEAR_NODE(&items[victim].rb);
 cleared = snapshot(items, size, &items[victim].rb);
 bad += validate(&root, items, size, live_mask); ++checks;
 // These walkers explicitly recognize the cleared marker before reading children.
 clear_next_null = rb_next(&items[victim].rb) == NULL;
 clear_prev_null = rb_prev(&items[victim].rb) == NULL;
 bad += !clear_next_null || !clear_prev_null;
 if (operation) rb_erase(&items[size].rb, &root);
 bad += insert(&root, items, size, &items[victim], &leaf_null, &link_empty, &link_parent);
 restored = snapshot(items, size, &items[victim].rb);
 bad += validate(&root, items, size, initial); ++checks;
 bad += zero.empty || zero.left != -1 || zero.right != -1 || zero.parent != -1;
 bad += before.empty || detached.empty || detached.pc != before.pc ||
  detached.left != before.left || detached.right != before.right;
 bad += !cleared.empty || cleared.parent != victim || cleared.left != detached.left ||
  cleared.right != detached.right || !leaf_null || link_empty || restored.empty;
 bad += operation && !replacement_copy;
 pr_info("PX_RB_REUSE size=%u order=%u operation=%u victim=%u zero_empty=%d zero_left=%d zero_right=%d zero_parent=%d before_empty=%d before_left=%d before_right=%d before_parent=%d before_color=%lu detached_empty=%d detached_left=%d detached_right=%d detached_parent=%d detached_pc_equal=%u cleared_empty=%d cleared_left=%d cleared_right=%d cleared_parent=%d clear_self=%u clear_children_equal=%u cleared_next_null=%u cleared_prev_null=%u replacement_copy=%u link_leaf_null=%u link_empty=%u link_parent=%d restored_empty=%d restored_left=%d restored_right=%d restored_parent=%d topology_checks=%u bad=%u\n",
  size, order_kind, operation, victim, zero.empty, zero.left, zero.right, zero.parent,
  before.empty, before.left, before.right, before.parent, before.pc & 1,
  detached.empty, detached.left, detached.right, detached.parent, detached.pc == before.pc,
  cleared.empty, cleared.left, cleared.right, cleared.parent,
  cleared.pc == (unsigned long)&items[victim].rb,
  cleared.left == detached.left && cleared.right == detached.right,
  clear_next_null, clear_prev_null,
  replacement_copy, leaf_null, link_empty, link_parent,
  restored.empty, restored.left, restored.right, restored.parent, checks, bad);
 kfree(items); return bad;
}
static int __init start(void)
{
 static const unsigned int sizes[] = {1, 2, 3, 7, 15, 31, 63};
 unsigned int s, order, op, victim, cases = 0, bad = 0;
 for (s = 0; s < ARRAY_SIZE(sizes); ++s)
  for (order = 0; order < 3; ++order)
   for (op = 0; op < 2; ++op)
    for (victim = 0; victim < sizes[s]; ++victim) {
     bad += run_one(sizes[s], order, op, victim); ++cases;
    }
 pr_info("PX_RB_REUSE_RESULT cases=%u failures=%u\n", cases, bad);
 return bad ? -EINVAL : 0;
}
static void __exit stop(void) {}
module_init(start); module_exit(stop);
MODULE_LICENSE("GPL"); MODULE_DESCRIPTION("Private red-black node membership and field reuse phases");
