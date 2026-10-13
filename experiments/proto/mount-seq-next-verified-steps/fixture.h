// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define MAX_NODES 65
#define MOUNT_OFFSET 1024
#define MOUNT_STRIDE 320
#define RB_OFFSET 64
#define ID_OFFSET 272
#define POS_OFFSET 16
#define INPUT_BYTES (MOUNT_OFFSET+MOUNT_STRIDE*MAX_NODES)
#define TRACE_EVENTS 512
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define POS_SENTINEL 0x9876543210abcdefULL
struct Store {U64 frame[FRAME_WORDS];unsigned char input[INPUT_BYTES];U64 control[2],trace[TRACE_EVENTS][3];};
