/* SPDX-License-Identifier: GPL-2.0-only */
/* A test entry only. The Linux functions come unchanged from canonical IR. */
#include "minmax_fixture.h"
#define SEC(s) __attribute__((section(s), used))
extern unsigned int minmax_running_min(struct minmax *, unsigned int,
                                      unsigned int, unsigned int);
extern unsigned int minmax_running_max(struct minmax *, unsigned int,
                                      unsigned int, unsigned int);
struct rt_observation rt_observation;
SEC("syscall") int rt_minmax_entry(const struct rt_request *r)
{
 if (r->operation > 1) return -22;
 if (r->reset) {
  for (unsigned int i = 0; i < 3; ++i) {
   rt_observation.state.s[i].t = r->time;
   rt_observation.state.s[i].v = r->measurement;
  }
  rt_observation.calls = 0;
 }
 if (r->operation)
  rt_observation.returned = minmax_running_max(&rt_observation.state,
                           r->window, r->time, r->measurement);
 else
  rt_observation.returned = minmax_running_min(&rt_observation.state,
                           r->window, r->time, r->measurement);
 ++rt_observation.calls;
 return 0;
}
char rt_fixture_license[] SEC("license") = "GPL";
