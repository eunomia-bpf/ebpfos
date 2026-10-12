// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define INPUT_BYTES 8192
#define TRACE_EVENTS 256
struct Store {U64 frame[128];unsigned char input[INPUT_BYTES],option[INPUT_BYTES];U64 control[8],trace[TRACE_EVENTS];};
