/* SPDX-License-Identifier: GPL-2.0-only */
/* A separate test caller component, with typed unresolved Linux imports. */
#include "minmax_fixture.h"
#define SEC(s) __attribute__((section(s), used))
extern unsigned int minmax_running_min(struct minmax *, unsigned int, unsigned int, unsigned int);
extern unsigned int minmax_running_max(struct minmax *, unsigned int, unsigned int, unsigned int);
struct rt_observation rt_caller_observation;
static void initialize(const struct rt_request *r)
{
 if (r->reset) {
  for (unsigned i = 0; i < 3; ++i) {
   rt_caller_observation.state.s[i].t = r->time;
   rt_caller_observation.state.s[i].v = r->measurement;
  }
  rt_caller_observation.calls = 0;
 }
}
SEC("syscall") int rt_caller_min(const struct rt_request *r)
{
 initialize(r);
 rt_caller_observation.returned = minmax_running_min(&rt_caller_observation.state, r->window, r->time, r->measurement);
 ++rt_caller_observation.calls; return 0;
}
SEC("syscall") int rt_caller_max(const struct rt_request *r)
{
 initialize(r);
 rt_caller_observation.returned = minmax_running_max(&rt_caller_observation.state, r->window, r->time, r->measurement);
 ++rt_caller_observation.calls; return 0;
}
char rt_caller_license[] SEC("license") = "GPL";
