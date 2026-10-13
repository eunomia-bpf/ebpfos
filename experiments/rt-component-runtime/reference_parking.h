/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_REFERENCE_PARKING_H
#define RT_REFERENCE_PARKING_H
struct rt_parking_request {
 unsigned int index,pad;
 ebpfos_u64 operation;
 struct ebpfos_arrival_arguments arguments;
 long long response;
#ifdef RT_PARKING_HANDOVER
 unsigned int before,after;
#endif
};
int rt_reference_park(struct rt_parking_request *);
#endif
