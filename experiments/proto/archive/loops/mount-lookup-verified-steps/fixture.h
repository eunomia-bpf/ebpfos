// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define BUCKETS 32
#define BUCKET_OFFSET 64
#define PARENT_OFFSET 512
#define DENTRY_OFFSET 2048
#define NODE_OFFSET 528384
#define NODE_BYTES 320
#define MAX_NODES 1024
#define INPUT_WORDS ((NODE_OFFSET+NODE_BYTES*MAX_NODES)/8)
#define TRACE_EVENTS 8192
#define PARENT_FIELD 16
#define POINT_FIELD 24
#define MOUNT_FIELD 32
struct Store {U64 frame[FRAME_WORDS],input[INPUT_WORDS],control[8],trace[TRACE_EVENTS][4];};
