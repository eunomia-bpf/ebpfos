// SPDX-License-Identifier: GPL-2.0-only
// Fixtures and post-state serialization only; Linux callbacks come from IR.
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
#define NOINLINE __attribute__((noinline))
struct request { unsigned int function, seed; unsigned long long state[40]; };
extern void free_vmap_area_rb_augment_cb_rotate(struct rb_node *, struct rb_node *);
extern void __anon_vma_interval_tree_augment_rotate(struct rb_node *, struct rb_node *);
static const struct vm_area_struct vmas[4] __attribute__((aligned(64))) = {
  {.vm_start = 4096, .vm_end = 8192, .vm_pgoff = 0},
  {.vm_start = 4096, .vm_end = 12288, .vm_pgoff = 17},
  {.vm_start = 4096, .vm_end = 8192, .vm_pgoff = 0x8000000000000000UL},
  {.vm_start = 4096, .vm_end = 8192, .vm_pgoff = 0xfffffffffffffffeUL}
};
static __attribute__((always_inline)) inline unsigned long magnitude(unsigned int i) {
  switch (i & 3) {
  case 0: return 1;
  case 1: return 8192;
  case 2: return 0x8000000000000000UL;
  default: return ~0UL;
  }
}
static __attribute__((always_inline)) inline unsigned long maximum(unsigned long a,
                                                                  unsigned long b) {
  return a > b ? a : b;
}
// Pointer words are normalized to their expected fixture identities. All
// scalar words retain their full width; no digest or truncated return is used.
static __attribute__((always_inline)) inline void save_vmap(unsigned long long *out,
    struct vmap_area *area, struct rb_node *left, struct rb_node *right) {
  out[0] = area->va_start; out[1] = area->va_end;
  out[2] = area->rb_node.__rb_parent_color;
  out[3] = area->rb_node.rb_right == right;
  out[4] = area->rb_node.rb_left == left;
  out[5] = area->list.next == &area->list;
  out[6] = area->list.prev == &area->list;
  out[7] = area->subtree_max_size; out[8] = area->flags;
}
static NOINLINE void vmap_fixture(struct request *request) {
  unsigned int seed = request->seed;
  struct vmap_area old = {}, next = {}, left = {}, right = {};
  old.va_end = magnitude(seed >> 2); next.va_end = magnitude(seed >> 4);
  left.va_end = left.subtree_max_size = magnitude(seed >> 6);
  right.va_end = right.subtree_max_size = magnitude(seed >> 8);
  old.list.next = old.list.prev = &old.list;
  next.list.next = next.list.prev = &next.list;
  left.list.next = left.list.prev = &left.list;
  right.list.next = right.list.prev = &right.list;
  old.flags = 0; next.flags = 0;
  struct rb_node *l = seed & 1 ? &left.rb_node : 0;
  struct rb_node *r = seed & 2 ? &right.rb_node : 0;
  old.rb_node.rb_left = l; old.rb_node.rb_right = r;
  next.rb_node.rb_left = &old.rb_node;
  // Initialize the whole pre-rotation aggregate; the callback computes the
  // old node's post-rotation aggregate and copies this value into the new one.
  old.subtree_max_size = maximum(old.va_end, next.va_end);
  if (l) old.subtree_max_size = maximum(old.subtree_max_size, left.subtree_max_size);
  if (r) old.subtree_max_size = maximum(old.subtree_max_size, right.subtree_max_size);
  next.subtree_max_size = 0;
  free_vmap_area_rb_augment_cb_rotate(&old.rb_node, &next.rb_node);
  save_vmap(request->state, &old, l, r);
  save_vmap(request->state + 9, &next, &old.rb_node, 0);
  save_vmap(request->state + 18, &left, 0, 0);
  save_vmap(request->state + 27, &right, 0, 0);
}
static __attribute__((always_inline)) inline void save_avc(unsigned long long *out,
    struct anon_vma_chain *chain, struct rb_node *left, struct rb_node *right,
    const struct vm_area_struct *vma) {
  out[0] = chain->vma == (__typeof__(chain->vma))vma;
  out[1] = chain->anon_vma == 0;
  out[2] = chain->same_vma.next == &chain->same_vma;
  out[3] = chain->same_vma.prev == &chain->same_vma;
  out[4] = chain->rb.__rb_parent_color;
  out[5] = chain->rb.rb_right == right; out[6] = chain->rb.rb_left == left;
  out[7] = chain->rb_subtree_last;
}
static NOINLINE void avc_fixture(struct request *request) {
  unsigned int seed = request->seed;
  const struct vm_area_struct *vma = &vmas[(seed >> 2) & 3];
  struct anon_vma_chain old = {}, next = {}, left = {}, right = {};
  old.vma = next.vma = left.vma = right.vma = (__typeof__(old.vma))vma;
  old.same_vma.next = old.same_vma.prev = &old.same_vma;
  next.same_vma.next = next.same_vma.prev = &next.same_vma;
  left.same_vma.next = left.same_vma.prev = &left.same_vma;
  right.same_vma.next = right.same_vma.prev = &right.same_vma;
  unsigned long last = vma->vm_pgoff + (vma->vm_end - vma->vm_start) / 4096 - 1;
  left.rb_subtree_last = maximum(last, magnitude(seed >> 4));
  right.rb_subtree_last = maximum(last, magnitude(seed >> 6));
  struct rb_node *l = seed & 1 ? &left.rb : 0;
  struct rb_node *r = seed & 2 ? &right.rb : 0;
  old.rb.rb_left = l; old.rb.rb_right = r;
  next.rb.rb_left = &old.rb;
  old.rb_subtree_last = maximum(last, magnitude(seed >> 8));
  if (l) old.rb_subtree_last = maximum(old.rb_subtree_last, left.rb_subtree_last);
  if (r) old.rb_subtree_last = maximum(old.rb_subtree_last, right.rb_subtree_last);
  __anon_vma_interval_tree_augment_rotate(&old.rb, &next.rb);
  save_avc(request->state, &old, l, r, vma);
  save_avc(request->state + 8, &next, &old.rb, 0, vma);
  save_avc(request->state + 16, &left, 0, 0, vma);
  save_avc(request->state + 24, &right, 0, 0, vma);
  request->state[32] = vma->vm_start; request->state[33] = vma->vm_end;
  request->state[34] = vma->vm_pgoff;
}
SEC("syscall") int container_closure_driver(struct request *request) {
  request->function &= 1; request->seed &= 1023;
  for (unsigned int i = 0; i < 40; ++i) request->state[i] = 0;
  if (request->function) avc_fixture(request); else vmap_fixture(request);
  return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license") = "GPL";
#else
int main(void) {
  for (unsigned int function = 0; function < 2; ++function)
    for (unsigned int seed = 0; seed < 1024; ++seed) {
      struct request request = {.function = function, .seed = seed};
      int result = container_closure_driver(&request);
      printf("CASE %u %u %d\n", function, seed, result);
      printf("STATE %u %u", function, seed);
      for (unsigned int word = 0; word < 40; ++word)
        printf(" %016llx", request.state[word]);
      putchar('\n');
    }
  return 0;
}
#endif
