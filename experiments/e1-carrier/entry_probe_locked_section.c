/* SPDX-License-Identifier: GPL-2.0 */
/* Admission probe for the handle-keyed L1 IRQ-save scalar transaction. */
#include "pipe_shim.h"
#include "../../kernel/include/uapi/linux/ebpfos_locked_section.h"

#define __ksym __attribute__((section(".ksyms")))

extern int bpf_ebpfos_effect_locked_u64_irqsave(unsigned long handle,
    unsigned int slot, void *request, unsigned int request__sz) __ksym;

SEC("syscall") int e1_probe_locked_section(void *ctx)
{
  struct ebpfos_locked_u64_request request = {
    .expected = 0, .desired = 1,
  };
  int result = bpf_ebpfos_effect_locked_u64_irqsave(0xeffeca, 0,
                                                    &request, sizeof(request));

  return result < 0 ? result : request.observed == 0 ? 0 : 1;
}
char _license[] SEC("license") = "GPL";
