/* SPDX-License-Identifier: GPL-2.0 */
#ifndef PX3_MESSAGE_ABI_H
#define PX3_MESSAGE_ABI_H
#include <linux/types.h>
#define PX3_TRIALS 10000
#define PX3_MODES 3
struct px3_measure {
 __u64 not_ready, published, stale, elapsed_ns, noise;
};
struct px3_request {
 __s32 program_fd;
 __u32 compiled;
 struct px3_measure measurements[PX3_MODES];
};
#define PX3_RUN _IOWR(0xe5, 1, struct px3_request)
#endif
