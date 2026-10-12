/* SPDX-License-Identifier: GPL-2.0-only */
/* Test roots for two unchanged Linux exports in one component object. */
#include "minmax_fixture.h"
#define SEC(s) __attribute__((section(s), used))
extern unsigned int minmax_running_min(struct minmax *, unsigned int, unsigned int, unsigned int);
extern unsigned int minmax_running_max(struct minmax *, unsigned int, unsigned int, unsigned int);
struct rt_observation rt_observation;
static void initialize(const struct rt_request *r)
{
 if (r->reset) {
  for (unsigned int i = 0; i < 3; ++i) {
   rt_observation.state.s[i].t = r->time;
   rt_observation.state.s[i].v = r->measurement;
  }
  rt_observation.calls = 0;
 }
}
SEC("syscall") int rt_min_entry(const struct rt_request *r)
{
 initialize(r);
 rt_observation.returned = minmax_running_min(&rt_observation.state,
                           r->window, r->time, r->measurement);
 ++rt_observation.calls;
 return 0;
}
SEC("syscall") int rt_max_entry(const struct rt_request *r)
{
 initialize(r);
 rt_observation.returned = minmax_running_max(&rt_observation.state,
                           r->window, r->time, r->measurement);
 ++rt_observation.calls;
 return 0;
}
char rt_entries_license[] SEC("license") = "GPL";
