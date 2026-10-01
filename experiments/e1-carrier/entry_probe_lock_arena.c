/* SPDX-License-Identifier: GPL-2.0 */
#include "pipe_shim.h"
#include "arena_entry.h"
struct bpf_res_spin_lock { unsigned int val; };
struct e1_lock_page { struct bpf_res_spin_lock lock; };
extern int bpf_res_spin_lock(struct bpf_res_spin_lock *) __ksym;
extern void bpf_res_spin_unlock(struct bpf_res_spin_lock *) __ksym;
SEC("syscall") int e1_res_lock_arena(void *ctx)
{
  struct e1_lock_page __arena *page = e1_alloc(1);
  if (!page) return -1;
  unsigned long addr = (unsigned long)&page->lock;
  asm volatile("" : "+r"(addr));
  struct bpf_res_spin_lock *lock = (void *)addr;
  if (bpf_res_spin_lock(lock)) return -2;
  bpf_res_spin_unlock(lock);
  return 0;
}
char _license[] SEC("license") = "GPL";
