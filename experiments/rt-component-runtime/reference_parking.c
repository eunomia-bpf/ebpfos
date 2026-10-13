/* SPDX-License-Identifier: GPL-2.0-only */
/* Stable entry: no call into either replaceable management implementation.
 * The associated input inventory and its layout stay live across code epochs. */
#include "reference_fixture.h"
#include "reference_parking.h"
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_reference_data rt_reference_data;
#endif
__attribute__((section("syscall"),used)) int rt_reference_park(struct rt_parking_request *request)
{
 if(request->index>=2)return -22;
 request->response=ebpfos_storage_arrival_accept(rt_reference_inventory(&rt_reference_data),
  &rt_reference_data.storage,&rt_reference_data.arrivals[request->index],request->operation,&request->arguments);
 return 0;
}
char rt_parking_license[] __attribute__((section("license"),used))="GPL";
