// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
// Padding keeps the private folio and the PTE table page aligned. It does
// not change the generic cut's record layout or spill encoding.
#define FRAME_WORDS 512
#define PTE_WORD 512
#define INPUT_WORDS 1024
#define TRACE_EVENTS 1024
struct __attribute__((aligned(4096))) Store {U64 frame[FRAME_WORDS],input[INPUT_WORDS],control[8],trace[TRACE_EVENTS][3];};
