/* SPDX-License-Identifier: GPL-2.0-only */
/* Two hardware/test entries of one object; both call the same original Linux
 * component export directly. Linux source and owned mm layout are unchanged. */
#define RT_REFERENCE_HOLD_DELAY
#ifdef RT_REFERENCE_LAYOUT
#define rt_pcpu_reference rt_entry_a
#ifdef RT_REFERENCE_PERCPU
#include "pcpu_percpu_entry.c"
#else
#include "pcpu_reference_entry.c"
#endif
#else
#define rt_vm_reference rt_entry_a
#include "vm_reference_entry.c"
#endif
__attribute__((section("syscall"),used)) int rt_entry_b(struct rt_reference_call *request)
{
#ifdef RT_REFERENCE_PERCPU
 return rt_pcpu_worker(request);
#else
 return rt_entry_a(request);
#endif
}
