/* SPDX-License-Identifier: GPL-2.0-only */
/* Compile once for each caller graph. Both ordinary Linux calls are direct.
 * The independent entry reserves/completes the record outside this body. */
#include "switch_fixture.h"
extern unsigned int RT_SOURCE_FUNCTION(struct minmax *, unsigned int, unsigned int, unsigned int);
__attribute__((noinline)) int rt_version_segment(const struct rt_switch_request *request)
{
 if (request->slot >= RT_SWITCH_SLOTS) return -22;
 struct rt_switch_observation *o = &rt_switch_data.observations[request->slot];
 volatile ebpfos_u64 locals[4];
 for (unsigned int i = 0; i < 4; ++i) locals[i] = request->seed+i;
 o->first_version = RT_VERSION_INDEX;
 o->source.returned = RT_SOURCE_FUNCTION(&o->source.state, 16, 0xfffffff1U+request->seed, 99+request->seed);
 ++o->source.calls;
 __sync_fetch_and_or(&rt_switch_data.waiting, 1U << request->slot);
 if (request->operation != 11) {
  int error = rt_switch_hold(request->slot);
  if (error) return error;
 }
 o->source.returned = RT_SOURCE_FUNCTION(&o->source.state, 16, 17+request->seed, 94+request->seed);
 ++o->source.calls;
 o->second_version = RT_VERSION_INDEX;
 for (unsigned int i = 0; i < 4; ++i)
  if (locals[i] != request->seed+i) __sync_fetch_and_add(&rt_switch_data.local_errors, 1);
 return 0;
}
