/* SPDX-License-Identifier: GPL-2.0-only */
#include "drain_fixture.h"
#define SEC(s) __attribute__((section(s), used))
extern unsigned int minmax_running_min(struct minmax *, unsigned int, unsigned int, unsigned int);
struct rt_drain_fixture rt_drain_data;
SEC("syscall") int rt_drain_entry(const struct rt_drain_request *r)
{
 if (r->operation == 0)
  return ebpfos_drain_begin(&rt_drain_data.scan, r->version, r->records, r->generation);
 if (r->operation == 1)
  return ebpfos_drain_consider(&rt_drain_data.scan, &rt_drain_data.record, r->generation);
 if (r->operation == 2) return ebpfos_drain_finish(&rt_drain_data.scan, r->generation);
 if (r->operation == 3) {
  rt_drain_data.observation.returned = minmax_running_min(&rt_drain_data.observation.state,
      r->window, r->time, r->measurement);
  ++rt_drain_data.observation.calls;
  return 0;
 }
 return -22;
}
char rt_drain_license[] SEC("license") = "GPL";
