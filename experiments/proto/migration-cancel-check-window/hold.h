/* SPDX-License-Identifier: GPL-2.0-only */
static __attribute__((always_inline)) inline __u64 load_word(__u64 *p) { return __sync_fetch_and_add(p, 0); }
static __attribute__((always_inline)) inline void store_word(__u64 *p, __u64 value) { __sync_lock_test_and_set(p, value); }
#ifdef PROTO_BPF
struct pause_context { struct hold_control *control; };
static long pause_visit(__u32 index, struct pause_context *context) {
 (void)index;
 return load_word(&context->control->release) != 0;
}
#endif
static __attribute__((always_inline)) inline void pause_prefix(struct hold_control *h) {
 store_word(&h->reached, 1);
 for (unsigned batch = 0; batch < 32; batch++) {
#ifdef PROTO_BPF
  struct pause_context context = { h };
  ((__s64 (*)(__u32, void *, void *, __u64))BPF_FUNC_loop)(4000000, pause_visit, &context, 0);
#else
  for (unsigned visit = 0; visit < 4000000; visit++) if (load_word(&h->release)) break;
#endif
  if (load_word(&h->release)) return;
 }
 __sync_fetch_and_add(&h->timeouts, 1);
}
