/* SPDX-License-Identifier: GPL-2.0-only */
#include "link_fixture.h"
#define SEC(s) __attribute__((section(s), used))
struct rt_link_fixture rt_link_data;
SEC("syscall") int rt_link_entry(const struct rt_link_request *r)
{
 if (r->operation == 0) {
  ebpfos_link_begin(&rt_link_data.scan, &rt_link_data.required, r->handle);
  return 0;
 }
 if (r->operation == 1)
  return ebpfos_link_consider(&rt_link_data.scan, &rt_link_data.candidate, r->handle);
 if (r->operation == 2) return ebpfos_link_finish(&rt_link_data.scan);
 return -22;
}
char rt_link_license[] SEC("license") = "GPL";
