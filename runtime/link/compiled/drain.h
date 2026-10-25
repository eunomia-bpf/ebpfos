/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COMPILED_DRAIN_H
#define EBPFOS_COMPILED_DRAIN_H
#include "link.h"
#define EBPFOS_ABSENT_DRAIN 1

enum ebpfos_execution_kind {
 EBPFOS_UNUSED_SEGMENT = 0, EBPFOS_CPU_SEGMENT = 1, EBPFOS_TASK_SEGMENT, EBPFOS_HARDIRQ_SEGMENT,
 EBPFOS_SOFTIRQ_SEGMENT, EBPFOS_NMI_SEGMENT, EBPFOS_DEVICE_SEGMENT
};
enum ebpfos_execution_holder {
 EBPFOS_EXECUTING = 1, EBPFOS_SAVED_RETURN = 2, EBPFOS_PENDING_ENTRY = 4
};
struct ebpfos_execution_record {
 ebpfos_u64 code_version;
 unsigned int holders, kind;
};
/* All three fields zero represent a never-used slot. An unused kind with a
 * version or holder is not an empty slot and must refuse inspection. */
struct ebpfos_drain_scan {
 ebpfos_u64 retiring_version, inventory_generation, remaining, blockers;
 unsigned int blocked_kinds, finished;
 int error;
};

/* Cold inspection, never called from ordinary component calls. One manager
 * supplies a complete execution-record inventory after closing affected
 * entry admission. Entry/scheduling/re-entry code owns those records, including
 * suspended returns and entry preludes; an idle CPU is not a substitute for
 * its suspended tasks. No fixed inventory capacity is imposed here.
 *
 * Inventory membership and holder changes must advance its generation. The
 * producer must exclude mutation through final publication (and not reuse a
 * generation while a scan survives). This scan cannot acquire that exclusion
 * or establish complete enumeration; zero is an inspection result, not a
 * publication grant. Unknown holders, incomplete scans and changed snapshots
 * refuse. Code references, callbacks, devices and data aliases still require
 * their own lifetime/effect closure, beyond execution records alone.
 */
int ebpfos_drain_begin(struct ebpfos_drain_scan *, ebpfos_u64 retiring_version,
                       ebpfos_u64 record_count, ebpfos_u64 inventory_generation);
/* An absent entry has no retiring code version. Scan every holder in its
 * complete inventory, regardless of version, before activating typed entries.
 * Publication must still check that the binding is absent, closed and at this
 * unchanged inventory generation under its writer. This does not discard data
 * or establish that a new layout is compatible with retained objects. */
int ebpfos_drain_begin_absent(struct ebpfos_drain_scan *, ebpfos_u64 record_count,
                              ebpfos_u64 inventory_generation);
int ebpfos_drain_consider(struct ebpfos_drain_scan *,
                          const struct ebpfos_execution_record *, ebpfos_u64 generation);
int ebpfos_drain_finish(struct ebpfos_drain_scan *, ebpfos_u64 generation);
#endif
