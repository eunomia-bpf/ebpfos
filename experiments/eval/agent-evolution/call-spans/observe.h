// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#define SPAN_STATES 20
#define SPAN_SAMPLES 64
struct span_bucket {unsigned long long total,omitted;unsigned count,pad;unsigned long long ns[SPAN_SAMPLES];};
struct span_counters {unsigned long long entries,exits,entry_lost,unpaired,migrated,switched;};
