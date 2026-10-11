/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef LAYOUT_USER_PUBLICATION_ABI
#define LAYOUT_USER_PUBLICATION_ABI
#include <linux/types.h>
struct observations {
 __u64 writer_before, writer_after, writer_return, reader_counter, reader_return;
 __u64 writer_generation, reader_generation, writer_calls, reader_calls, migrations;
};
struct wire_state { __u64 first, second, sum, calls; };
#endif
