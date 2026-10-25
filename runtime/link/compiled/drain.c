/* SPDX-License-Identifier: GPL-2.0-only */
/* Passive execution-record inspection for a closed publication domain. */
#include "drain.h"
#include <linux/errno.h>

static int begin(struct ebpfos_drain_scan *scan, ebpfos_u64 version,
                  ebpfos_u64 records, ebpfos_u64 generation, int error)
{
 scan->retiring_version = version;
 scan->inventory_generation = generation;
 scan->remaining = records;
 scan->blockers = 0;
 scan->blocked_kinds = 0;
 scan->finished = 0;
 scan->error = error;
 return scan->error;
}

int ebpfos_drain_begin(struct ebpfos_drain_scan *scan, ebpfos_u64 version,
                       ebpfos_u64 records, ebpfos_u64 generation)
{
 return begin(scan,version,records,generation,version?0:-EINVAL);
}
int ebpfos_drain_begin_absent(struct ebpfos_drain_scan *scan, ebpfos_u64 records,
                              ebpfos_u64 generation)
{
 return begin(scan,0,records,generation,0);
}

int ebpfos_drain_consider(struct ebpfos_drain_scan *scan,
                          const struct ebpfos_execution_record *record,
                          ebpfos_u64 generation)
{
 if (scan->error) return scan->error;
 if (scan->finished || !scan->remaining) return -EBUSY;
 if (generation != scan->inventory_generation) return scan->error = -ESTALE;
 if (record->kind == EBPFOS_UNUSED_SEGMENT && !record->holders && !record->code_version) {
  --scan->remaining;
  return 0;
 }
 if (record->kind < EBPFOS_CPU_SEGMENT || record->kind > EBPFOS_DEVICE_SEGMENT)
  return scan->error = -EOPNOTSUPP;
 if (record->holders & ~(EBPFOS_EXECUTING | EBPFOS_SAVED_RETURN | EBPFOS_PENDING_ENTRY))
  return scan->error = -EOPNOTSUPP;
 if (record->holders && !record->code_version) return scan->error = -EINVAL;
 --scan->remaining;
 if (record->holders && (!scan->retiring_version || record->code_version == scan->retiring_version)) {
  ++scan->blockers;
  scan->blocked_kinds |= 1U << record->kind;
 }
 return 0;
}

int ebpfos_drain_finish(struct ebpfos_drain_scan *scan, ebpfos_u64 generation)
{
 if (scan->error) return scan->error;
 if (generation != scan->inventory_generation) return scan->error = -ESTALE;
 if (scan->remaining) return -EAGAIN;
 scan->finished = 1;
 return scan->blockers ? -EBUSY : 0;
}
