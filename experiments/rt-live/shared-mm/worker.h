/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SHARED_MM_WORKER_H
#define RT_SHARED_MM_WORKER_H
#define RT_MM_CASES 256
struct rt_mm_row { long pid, pgid, group, phase, version, kind, input, expected, result, pass; };
struct rt_mm_shared {
 unsigned leaders[2], ready[2], selected[2], complete[2], transferred, fork_done[2];
 unsigned count[2], errors[2];
 unsigned long alias[2];
 unsigned collision_ready[2], collision_done[2], collision_read[2];
 unsigned transfer_done[2];
 long claim[2];
 struct rt_mm_row rows[2][RT_MM_CASES];
};
struct rt_mm_worker {
 unsigned group; int oracle, views[4], manager_map, manager_program, backing, socket, functional;
 struct rt_mm_shared *shared;
};
#ifdef __cplusplus
extern "C" {
#endif
extern int (*rt_mm_clock)(int,void *);
int rt_mm_worker_run(void *);
#ifdef __cplusplus
}
#endif
#endif
