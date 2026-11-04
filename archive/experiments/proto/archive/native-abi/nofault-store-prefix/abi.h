/* SPDX-License-Identifier: GPL-2.0 */
#ifndef PX3_STORE_PREFIX_ABI_H
#define PX3_STORE_PREFIX_ABI_H
#include <linux/types.h>
#define PX3_CASES 25
#define PX3_SLOTS 32
#define PX3_PHASES 2
#define PX3_CALLS 16
#define PX3_BUFFER 32
#define PX3_FILL 0xcc
struct px3_cell {
 __u64 calls, errors, depth_error, rcu_error;
 __s64 status;
 __s32 before, after;
};
struct px3_compiled { struct px3_cell cell[2][PX3_PHASES][PX3_SLOTS]; };
struct px3_native_cell {
 __u64 calls, faults, errors, load_context_changed, entry_context_changed, hard, irq_disabled;
 __s64 status;
 __s32 before, after;
 __u8 data[PX3_BUFFER], compiled_data[PX3_BUFFER];
};
struct px3_request {
 struct px3_native_cell cell[2][PX3_PHASES][PX3_CASES];
 __u32 variant, cpu, timeout, mapped, guard_unmapped;
 __s32 entry_depth, exit_depth;
};
#define PX3_RUN _IOWR(0xe6, 16, struct px3_request)
static inline unsigned px3_length(unsigned variant)
{
 const unsigned lengths[6] = {1, 2, 4, 8, 15, 24};
 return lengths[variant];
}
/* Expected completed stores, excluding the failing instruction's effects. */
static inline unsigned px3_prefix(unsigned variant, unsigned writable)
{
 unsigned length = px3_length(variant), offset = 0, width;
 if (variant < 4) return writable < length ? 0 : length;
 for (width = 8; width; width >>= 1) {
  while (length - offset >= width) {
   if (writable - offset < width) return offset;
   offset += width;
  }
 }
 return offset;
}
#endif
