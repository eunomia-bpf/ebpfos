// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "lifecycle.h"
struct ev_stream_sample {
 uint64_t phase,worker,pid,arena,begin_ns,end_ns,updates,cow_checks,checksum;
 int64_t locked_kb,remaining,data_ok,cpu_begin,cpu_end;
};
