/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_MM_LEASE_WORKER_H
#define RT_MM_LEASE_WORKER_H
#include "worker.h"
struct rt_mm_lease_shared {
 struct rt_mm_shared calls;
 unsigned proceed[5], closed[2], child_pid, child_called, survivor_called;
 /* Native fixture transport survives exec;never a source-program/view fd. */
 int exec_mode,control_fd,gate_read;
 /* Abrupt-death control blocks outside the selected memory exports. */
 int kill_mode,creator_version,peer_version;
};
struct rt_mm_lease_worker {
 struct rt_mm_worker base;
 struct rt_mm_lease_shared *lease;
};
#define RT_MM_EXEC_CONTROL 240
#define RT_MM_EXEC_GATE 241
#define RT_MM_EXEC_BACKING 242
#define RT_MM_EXEC_MAP 243
#define RT_MM_EXEC_PROGRAM 244
#ifdef __cplusplus
extern "C" {
#endif
int rt_mm_lease_run(void *);
#ifdef __cplusplus
}
#endif
#endif
