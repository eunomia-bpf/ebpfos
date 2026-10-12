/* SPDX-License-Identifier: GPL-2.0-only */
/* The raw and boundary-managed entries call this exact same ordinary-call
 * loop. No runtime binding read or record update occurs inside it. */
#include "switch_fixture.h"
extern unsigned int RT_SOURCE_FUNCTION(struct minmax *, unsigned int, unsigned int, unsigned int);
__attribute__((noinline)) int rt_version_bench(const struct rt_switch_request *request)
{
 struct rt_observation *o = &rt_switch_data.benchmarks[RT_VERSION_INDEX-1];
 for (unsigned int i = 0; i < 3; ++i) {
  o->state.s[i].t = 0; o->state.s[i].v = 100+request->seed;
 }
 for (unsigned int i = 0; i < 4096; ++i)
  o->returned = RT_SOURCE_FUNCTION(&o->state, 16, i+1, (i*13+request->seed)%257);
 o->calls = 4096;
 return 0;
}
