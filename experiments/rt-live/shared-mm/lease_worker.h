/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_MM_LEASE_WORKER_H
#define RT_MM_LEASE_WORKER_H
#include "worker.h"
struct rt_mm_lease_shared {
 struct rt_mm_shared calls;
 unsigned proceed[5], closed[2], child_pid, child_called, survivor_called;
};
struct rt_mm_lease_worker {
 struct rt_mm_worker base;
 struct rt_mm_lease_shared *lease;
};
#ifdef __cplusplus
extern "C" {
#endif
int rt_mm_lease_run(void *);
#ifdef __cplusplus
}
#endif
#endif
