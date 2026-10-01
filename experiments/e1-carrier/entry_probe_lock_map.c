/* SPDX-License-Identifier: GPL-2.0 */
#define SEC(x) __attribute__((section(x), used))
#define __uint(name, val) int (*name)[val]
#define __type(name, val) typeof(val) *name
#define __ksym __attribute__((section(".ksyms")))
struct bpf_res_spin_lock { unsigned int val; };
struct e1_lock_value { struct bpf_res_spin_lock lock; };
struct {
  __uint(type, 2); /* BPF_MAP_TYPE_ARRAY */
  __uint(max_entries, 1);
  __type(key, int);
  __type(value, struct e1_lock_value);
} locks SEC(".maps");
static void *(*bpf_map_lookup_elem)(void *, const void *) = (void *)1;
extern int bpf_res_spin_lock(struct bpf_res_spin_lock *) __ksym;
extern void bpf_res_spin_unlock(struct bpf_res_spin_lock *) __ksym;
SEC("syscall") int e1_res_lock_map(void *ctx)
{
  int key = 0;
  struct e1_lock_value *value = bpf_map_lookup_elem(&locks, &key);
  if (!value) return -1;
  struct bpf_res_spin_lock *lock = &value->lock;
  if (bpf_res_spin_lock(lock)) return -2;
  bpf_res_spin_unlock(lock);
  return 0;
}
char _license[] SEC("license") = "GPL";
