// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define INPUT_BYTES 8192
#define TRACE_EVENTS 512
#define MAX_HANDOFFS 128
struct Store {U64 frame[128];unsigned char input[INPUT_BYTES],accept[INPUT_BYTES];U64 control[8],trace[TRACE_EVENTS],handoff_events[MAX_HANDOFFS*4],ceiling;};

struct Record {U64 header[6],pointer[3];unsigned char byte[3];};
