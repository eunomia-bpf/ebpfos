/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_LINK_FIXTURE_H
#define RT_LINK_FIXTURE_H
#include "../../runtime/link/compiled/link.h"
struct rt_link_request { unsigned int operation; ebpfos_u64 handle; };
struct rt_link_fixture {
 struct ebpfos_link_contract required, candidate;
 struct ebpfos_link_scan scan;
};
extern struct rt_link_fixture rt_link_data;
#endif
