/* SPDX-License-Identifier: GPL-2.0-only */
/* Stable entry: no call into either replaceable management implementation.
 * The associated input inventory and its layout stay live across code epochs. */
#include "reference_fixture.h"
#include "reference_parking.h"
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_reference_data rt_reference_data;
#endif
#ifndef RT_PARKING_VARIANT
#define RT_PARKING_VARIANT 1
#endif
__attribute__((section("syscall"),used)) int rt_reference_park(struct rt_parking_request *request)
{
 if(request->index>=2)return -22;
#ifdef RT_PARKING_HANDOVER
 request->before=RT_PARKING_VARIANT;
#endif
 request->response=ebpfos_storage_arrival_accept(rt_reference_inventory(&rt_reference_data),
  &rt_reference_data.storage,&rt_reference_data.arrivals[request->index],request->operation,&request->arguments);
#ifdef RT_PARKING_HANDOVER
 request->after=RT_PARKING_VARIANT;
#endif
 return 0;
}
char rt_parking_license[] __attribute__((section("license"),used))="GPL";
