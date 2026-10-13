// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define MAX_NODES 257
#define FROM_OFFSET 64
#define MP_OFFSET 448
#define DENTRY_OFFSET 512
#define OTHER_DENTRY_OFFSET 576
#define MOUNT_OFFSET 1024
#define MOUNT_STRIDE 320
#define ROOT_OFFSET 32
#define MASTER_OFFSET 224
#define FLAGS_OFFSET 264
#define GROUP_OFFSET 280
#define INPUT_BYTES (MOUNT_OFFSET+MOUNT_STRIDE*MAX_NODES)
#define TRACE_EVENTS 2048
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
struct Store {U64 frame[FRAME_WORDS];unsigned char input[INPUT_BYTES];U64 control[2],trace[TRACE_EVENTS][3];};
