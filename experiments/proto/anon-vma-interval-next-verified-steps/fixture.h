/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define MAX_NODES 1023
#define NODE_WORD 8
#define NODE_WORDS 8
#define RB_WORD 4
#define VMA_WORD (NODE_WORD+NODE_WORDS*MAX_NODES)
#define VMA_WORDS 24
#define INPUT_WORDS (VMA_WORD+VMA_WORDS*MAX_NODES)
#define TRACE_EVENTS 16384
/* Configured anon_vma_chain: 64 bytes, vma at 0, RB node at 32,
 * subtree maximum at 56. Configured VMA: 192 bytes, start/end at 0/8,
 * pgoff at 80. Chain and VMA placement use independent permutations. */
struct __attribute__((aligned(64))) Store {U64 frame[FRAME_WORDS],input[INPUT_WORDS],control[8],trace[TRACE_EVENTS][3];};
