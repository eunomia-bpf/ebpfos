/* SPDX-License-Identifier: GPL-2.0 */
#include "pipe_shim.h"
#include "arena_entry.h"
struct e1_irq_state { unsigned long count; };
extern unsigned long bpf_ebpfos_effect_irq_cmpxchg(unsigned long, unsigned int,
                                                    unsigned long *, unsigned long,
                                                    unsigned long) __ksym;
SEC("syscall") int e1_probe_irq_arena(void *ctx)
{
  struct e1_irq_state __arena *state = e1_alloc(1);
  unsigned long __arena *value;
  if (!state) return -1;
  value = &state->count;
  E1_CAST_KERN(value);
  return bpf_ebpfos_effect_irq_cmpxchg(0xeffec7, 0,
           (unsigned long *)(unsigned long)value, 0, 1) == 0 ? 0 : -2;
}
char _license[] SEC("license") = "GPL";
