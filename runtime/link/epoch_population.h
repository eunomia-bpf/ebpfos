/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef RT_EPOCH_POPULATION_H
#define RT_EPOCH_POPULATION_H
/* Snapshot/commit buffers contain this header followed by count records.
 * Capacity is supplied by the source population contract. Native adapters
 * enumerate live objects afresh for APPLY and retain their rollback snapshot
 * only for the stopped transaction; saved addresses are not lifetime leases.
 */
struct rt_epoch_population_header { unsigned int count, reserved; };
enum { RT_EPOCH_APPLY=0, RT_EPOCH_UNDO=1,
 /* Internal phases let a grouped callback prepare every population before
  * publishing any. The kernel interface still uses APPLY and UNDO only. */
 RT_EPOCH_PREPARE_ONLY=2, RT_EPOCH_COMMIT_ONLY=3, RT_EPOCH_COLLECT_ONLY=4 };
#endif
