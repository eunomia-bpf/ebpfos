/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define MAX_NODES 1023
#define NODE_WORD 8
#define NODE_WORDS 24
#define RB_WORD 17
#define INPUT_WORDS (NODE_WORD+NODE_WORDS*MAX_NODES)
#define TRACE_EVENTS 16384
/* Original configured vm_area_struct is 192 bytes; vm_start/end are 0/8,
 * vm_pgoff 80, shared.rb 136 and shared.rb_subtree_last 160. */
struct __attribute__((aligned(64))) Store {U64 frame[FRAME_WORDS],input[INPUT_WORDS],control[8],trace[TRACE_EVENTS][3];};
