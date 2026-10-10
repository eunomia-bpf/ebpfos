/* SPDX-License-Identifier: GPL-2.0 */
#ifndef PX3_COPY_PREFIX_ABI_H
#define PX3_COPY_PREFIX_ABI_H
#include <linux/types.h>
#define PX3_CASES 25
#define PX3_SLOTS 32
#define PX3_PHASES 2
#define PX3_CALLS 16
#define PX3_BUFFER 32
#define PX3_FILL 0xcc
struct px3_cell {
 __u64 calls, faults, errors, depth_error, rcu_error;
 __s64 status;
 __s32 before, after;
 __u8 data[PX3_BUFFER];
};
struct px3_compiled { struct px3_cell cell[2][PX3_PHASES][PX3_SLOTS]; };
struct px3_native_cell {
 __u64 calls, faults, errors, load_context_changed, entry_context_changed, hard, irq_disabled;
 __s64 status;
 __s32 before, after;
 __u8 data[PX3_BUFFER];
};
struct px3_request {
 struct px3_native_cell cell[2][PX3_PHASES][PX3_CASES];
 __u32 length, cpu, timeout, mapped, guard_unmapped;
 __s32 entry_depth, exit_depth;
};
#define PX3_RUN _IOWR(0xe6, 15, struct px3_request)
/* Completed source loads before the first failing 8/4/2/1-byte operation.
 * The fixture uses x86 CONFIG_HAVE_EFFICIENT_UNALIGNED_ACCESS. */
static inline unsigned px3_prefix(unsigned length, unsigned readable)
{
 unsigned offset = 0, width;
 for (width = 8; width; width >>= 1) {
  while (length - offset >= width) {
   if (readable - offset < width) return offset;
   offset += width;
  }
 }
 return offset;
}
#endif
