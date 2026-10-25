/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_DRAIN_FIXTURE_H
#define RT_DRAIN_FIXTURE_H
#include "../../runtime/link/compiled/drain.h"
#include "minmax_fixture.h"
struct rt_drain_request {
 unsigned int operation, window, time, measurement;
 ebpfos_u64 version, records, generation;
};
struct rt_drain_fixture {
 struct ebpfos_drain_scan scan;
 struct ebpfos_execution_record record;
 struct rt_observation observation;
};
extern struct rt_drain_fixture rt_drain_data;
int rt_drain_entry(const struct rt_drain_request *);
#endif
