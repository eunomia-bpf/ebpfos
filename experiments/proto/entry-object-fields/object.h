/* SPDX-License-Identifier: GPL-2.0-only */
struct pair_state { __u64 id, left, right; struct bpf_refcount refs; };
struct state_slot { struct pair_state __attribute__((btf_type_tag("kptr"))) *object; };
void *bpf_obj_new_impl(__u64 type, void *meta) __attribute__((section(".ksyms")));
void bpf_obj_drop_impl(void *object, void *meta) __attribute__((section(".ksyms")));
void *bpf_refcount_acquire_impl(void *object, void *meta) __attribute__((section(".ksyms")));
static void *(*map_lookup)(void *, const void *) = (void *(*)(void *, const void *))BPF_FUNC_map_lookup_elem;
static void *(*kptr_exchange)(void *, void *) = (void *(*)(void *, void *))BPF_FUNC_kptr_xchg;
struct slot_map { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1]; __u32 *key; struct state_slot *value; };
struct slot_map slots __attribute__((section(".maps")));
static __attribute__((always_inline)) inline struct state_slot *object_slot(void) {
 __u32 key = 0; return map_lookup(&slots, &key);
}
static __attribute__((always_inline)) inline struct pair_state *object_acquire(void) {
 struct state_slot *slot = object_slot(); if (!slot) return NULL;
 struct pair_state *p = slot->object; if (!p) return NULL;
 return bpf_refcount_acquire_impl(p, NULL);
}
static __attribute__((always_inline)) inline void object_drop(struct pair_state *p) { bpf_obj_drop_impl(p, NULL); }
static __attribute__((always_inline)) inline unsigned object_publish(unsigned generation, unsigned mutate) {
 struct state_slot *slot = object_slot(); if (!slot) return 1;
 struct pair_state *p = bpf_obj_new_impl(__builtin_btf_type_id(*(struct pair_state *)0, 0), NULL);
 if (!p) return 1;
 p->id = generation; p->left = generation ? ED_NEW : ED_OLD; p->right = p->left ^ ED_PAIR_MASK;
 struct pair_state *old = kptr_exchange(&slot->object, p);
 if (old) {
  struct answer *a = body_answer(); a->removed_id = old->id;
  a->removed_left_before = old->left; a->removed_right_before = old->right;
  if (mutate) { *(volatile __u64 *)&old->left = ED_MUTATED; *(volatile __u64 *)&old->right = ED_MUTATED ^ ED_PAIR_MASK; }
  a->removed_left_after = old->left; a->removed_right_after = old->right; object_drop(old);
 }
 return 0;
}
static __attribute__((always_inline)) inline unsigned object_cleanup(void) {
 struct state_slot *slot = object_slot(); if (!slot) return 1;
 struct pair_state *p = kptr_exchange(&slot->object, NULL); if (p) object_drop(p); return 0;
}
