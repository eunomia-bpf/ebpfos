/* SPDX-License-Identifier: GPL-2.0-only */
struct counter_state { __u64 id, value; struct bpf_refcount refs; };
struct state_slots {
 struct counter_state __attribute__((btf_type_tag("kptr"))) *current;
 struct counter_state __attribute__((btf_type_tag("kptr"))) *exported;
};
void *bpf_obj_new_impl(__u64 type, void *meta) __attribute__((section(".ksyms")));
void bpf_obj_drop_impl(void *object, void *meta) __attribute__((section(".ksyms")));
void *bpf_refcount_acquire_impl(void *object, void *meta) __attribute__((section(".ksyms")));
static void *(*map_lookup)(void *, const void *) = (void *(*)(void *, const void *))BPF_FUNC_map_lookup_elem;
static void *(*kptr_exchange)(void *, void *) = (void *(*)(void *, void *))BPF_FUNC_kptr_xchg;
struct slot_map { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1]; __u32 *key; struct state_slots *value; };
struct slot_map slots __attribute__((section(".maps")));
static __attribute__((always_inline)) inline struct state_slots *object_slots(void) {
 __u32 key = 0; return map_lookup(&slots, &key);
}
static __attribute__((always_inline)) inline void object_drop(struct counter_state *p) { bpf_obj_drop_impl(p, NULL); }
static __attribute__((always_inline)) inline struct counter_state *object_acquire(void) {
 struct state_slots *slot = object_slots(); if (!slot) return NULL;
 struct counter_state *p = slot->current; if (!p) return NULL;
 return bpf_refcount_acquire_impl(p, NULL);
}
static __attribute__((always_inline)) inline unsigned object_export(void) {
 struct state_slots *slot = object_slots(); if (!slot) return 1;
 struct counter_state *p = slot->current; if (!p) return 1;
 p = bpf_refcount_acquire_impl(p, NULL); if (!p) return 1;
 struct counter_state *old = kptr_exchange(&slot->exported, p); if (old) object_drop(old); return 0;
}
static __attribute__((always_inline)) inline struct counter_state *object_consume(void) {
 struct state_slots *slot = object_slots(); if (!slot) return NULL;
 return kptr_exchange(&slot->exported, NULL);
}
static __attribute__((always_inline)) inline unsigned object_publish(unsigned generation) {
 __u64 initial = EO_INITIAL;
 if (generation) {
  struct counter_state *source = object_acquire(); if (!source) return 1;
  initial = *(volatile __u64 *)&source->value; object_drop(source);
 }
 struct state_slots *slot = object_slots(); if (!slot) return 1;
 struct counter_state *p = bpf_obj_new_impl(__builtin_btf_type_id(*(struct counter_state *)0, 0), NULL); if (!p) return 1;
 p->id = generation; p->value = initial;
 struct counter_state *old = kptr_exchange(&slot->current, p);
 if (old) { body_answer()->removed_id = old->id; body_answer()->removed_value = old->value; object_drop(old); }
 body_answer()->copied_value = initial; return 0;
}
static __attribute__((always_inline)) inline unsigned object_sample(void) {
 struct counter_state *p = object_acquire(); if (!p) return 1;
 body_answer()->current_id = p->id; body_answer()->current_value = *(volatile __u64 *)&p->value; object_drop(p);
 struct state_slots *slot = object_slots(); if (!slot) return 1;
 body_answer()->export_present = 0; body_answer()->export_id = 0; body_answer()->export_value = 0;
 p = slot->exported;
 if (p) {
  p = bpf_refcount_acquire_impl(p, NULL); if (!p) return 1;
  body_answer()->export_present = 1; body_answer()->export_id = p->id; body_answer()->export_value = *(volatile __u64 *)&p->value; object_drop(p);
 }
 return 0;
}
static __attribute__((always_inline)) inline unsigned object_cleanup(void) {
 struct state_slots *slot = object_slots(); if (!slot) return 1;
 struct counter_state *p = kptr_exchange(&slot->current, NULL); if (p) object_drop(p);
 p = kptr_exchange(&slot->exported, NULL); if (p) object_drop(p); return 0;
}
