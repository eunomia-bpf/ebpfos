/* SPDX-License-Identifier: GPL-2.0-only */
static __attribute__((always_inline)) inline __u64 load_word(__u64 *p) { return __sync_fetch_and_add(p,0); }
static __attribute__((always_inline)) inline void store_word(__u64 *p,__u64 value) { __sync_lock_test_and_set(p,value); }
#ifdef PROTO_BPF
struct pause_context { struct hold_control *control; __u64 stage; };
static long pause_visit(__u32 index,struct pause_context *context) {
 (void)index;
 return load_word(&context->control->release)>=context->stage;
}
#endif
static __attribute__((always_inline)) inline void pause_cleanup(struct hold_control *h,__u64 stage) {
 store_word(&h->reached,stage);
 for (unsigned batch=0;batch<32;batch++) {
#ifdef PROTO_BPF
  struct pause_context context={h,stage};
  ((__s64 (*)(__u32,void *,void *,__u64))BPF_FUNC_loop)(4000000,pause_visit,&context,0);
#else
  for (unsigned visit=0;visit<4000000;visit++) if (load_word(&h->release)>=stage) break;
#endif
  if (load_word(&h->release)>=stage) return;
 }
 __sync_fetch_and_add(&h->timeouts,1);
}
