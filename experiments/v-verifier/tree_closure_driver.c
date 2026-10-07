// SPDX-License-Identifier: GPL-2.0-only
// Private source-layout fixtures, not an implementation of tree traversal.
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
#ifdef TREE_EXPANDED
#define TREE_CASES 1024
#else
#define TREE_CASES 256
#endif
extern struct rb_node *rb_first_postorder(const struct rb_root *);
extern struct rb_node *rb_next_postorder(const struct rb_node *);
struct request { unsigned int function, seed; unsigned long long state[40]; };

static __attribute__((always_inline)) inline unsigned int identity(
    const struct rb_node *pointer, const struct rb_node *a,
    const struct rb_node *b, const struct rb_node *c, const struct rb_node *d) {
  return !pointer ? 0 : pointer == a ? 1 : pointer == b ? 2 :
         pointer == c ? 3 : pointer == d ? 4 : 5;
}

static __attribute__((noinline)) unsigned int tree_fixture(
    unsigned int seed, struct request *request) {
  struct rb_node a = {}, b = {}, c = {}, d = {};
  struct rb_root root = {};
  // Eight acyclic child topologies: leaves, either single edge, two-level
  // chains and both subtrees. Nodes are distinct whole source allocations.
  unsigned int shape = seed & 7;
  // Bank zero preserves the original fixture. Other banks put the deepest
  // node on either side of either subtree, including the successor's sibling.
  unsigned int bank = (seed >> 8) & 3;
  unsigned long color = (seed >> 3) & 1;
  unsigned int parent_b = 0, parent_c = 0, parent_d = 0;
  a.__rb_parent_color = color;
  b.__rb_parent_color = color;
  c.__rb_parent_color = color;
  d.__rb_parent_color = color;
  if (shape & 1) {
    a.rb_left = &b;
    b.__rb_parent_color = (unsigned long)&a + color;
    parent_b = 1;
  }
  if (shape & 2) {
    a.rb_right = &c;
    c.__rb_parent_color = (unsigned long)&a + color;
    parent_c = 1;
  }
  if (shape & 4) {
    if ((bank == 1 || bank == 2) && (shape & 2)) {
      if (bank == 2) c.rb_right = &d;
      else c.rb_left = &d;
      d.__rb_parent_color = (unsigned long)&c + color;
      parent_d = 3;
    } else if (shape & 1) {
      if (bank == 3) b.rb_left = &d;
      else b.rb_right = &d;
      d.__rb_parent_color = (unsigned long)&b + color;
      parent_d = 2;
    } else if (shape & 2) {
      c.rb_left = &d;
      d.__rb_parent_color = (unsigned long)&c + color;
      parent_d = 3;
    }
  }
  if (!(seed & 16)) root.rb_node = &a;
  const struct rb_node *input = seed & 32 ? &d :
                              seed & 64 ? &c : seed & 128 ? &b : &a;
  unsigned long saved_a = a.__rb_parent_color, saved_b = b.__rb_parent_color;
  unsigned long saved_c = c.__rb_parent_color, saved_d = d.__rb_parent_color;
#ifdef TREE_NEXT
  // A NULL input is a documented source path for postorder successor.
  if (seed & 16) input = 0;
  struct rb_node *result = rb_next_postorder(input);
#else
  struct rb_node *result = rb_first_postorder(&root);
#endif
  unsigned int value = identity(result, &a, &b, &c, &d);
  request->state[0] = identity(root.rb_node, &a, &b, &c, &d);
  request->state[1] = identity(input, &a, &b, &c, &d);
  request->state[2] = value;
  request->state[3] = shape;
  request->state[4] = color;
  request->state[5] = bank;
  // Both source readers are readonly. Compare every full parent/color word
  // against its saved input, then report the known fixture parent identity.
  // This observes unchanged bytes without a second decoder in the reporter;
  // the source successor's own mask is retained in the original closure.
#define STATE_NODE(node, index, parent, saved) do { \
  request->state[index] = identity(node.rb_left, &a, &b, &c, &d); \
  request->state[index + 1] = identity(node.rb_right, &a, &b, &c, &d); \
  request->state[index + 2] = parent; \
  request->state[index + 3] = color; \
  /* Keep this observation executable despite the source reader's readonly */ \
  /* contract. It is fixture instrumentation, not a source algorithm change. */ \
  request->state[24 + (index - 8) / 4] = \
      *(volatile unsigned long *)&node.__rb_parent_color == saved; \
} while (0)
  STATE_NODE(a, 8, 0, saved_a);
  STATE_NODE(b, 12, parent_b, saved_b);
  STATE_NODE(c, 16, parent_c, saved_c);
  STATE_NODE(d, 20, parent_d, saved_d);
#undef STATE_NODE
  return value;
}

SEC("syscall") int tree_closure_driver(struct request *request) {
  for (unsigned int word = 0; word < 40; ++word) request->state[word] = 0;
  return tree_fixture(request->seed & (TREE_CASES - 1), request);
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license") = "GPL";
#else
int main(void) {
  for (unsigned int seed = 0; seed < TREE_CASES; ++seed) {
    struct request request = {.seed = seed};
    unsigned int result = tree_closure_driver(&request);
    printf("CASE 0 %u %u\n", seed, result);
    printf("STATE 0 %u", seed);
    for (unsigned int word = 0; word < 40; ++word)
      printf(" %016llx", request.state[word]);
    putchar('\n');
  }
  return 0;
}
#endif
