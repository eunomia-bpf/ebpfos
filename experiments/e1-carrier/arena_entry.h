/* SPDX-License-Identifier: GPL-2.0 */
/* BTF map definition and the stock bpf_arena_alloc_pages kfunc declaration. */
#define __uint(name, val) int (*name)[val]
#define __ulong(name, val) enum { ___bpf_##name = (val) } name
#define __ksym __attribute__((section(".ksyms")))
struct {
  __uint(type, 33); /* BPF_MAP_TYPE_ARENA in pinned 7.1.8 uapi */
  __uint(map_flags, 1 << 10); /* BPF_F_MMAPABLE */
  __uint(max_entries, 64);
} arena SEC(".maps");
extern void __arena *bpf_arena_alloc_pages(void *map, void __arena *addr,
                                           unsigned int count, int node, unsigned long flags) __ksym;
extern void bpf_arena_free_pages(void *map, void __arena *ptr, unsigned int count) __ksym;
static __attribute__((always_inline)) inline void __arena *e1_alloc(unsigned int pages) {
  void __arena *p = bpf_arena_alloc_pages(&arena, NULL, pages, -1, 0);
  E1_CAST_KERN(p);
  return p;
}
