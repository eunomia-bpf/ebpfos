// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define ADDRESS_BASE 0x100000000ULL
#define INPUT_BYTES 71168
#define SHORT_OFFSET 16
#define LONG_OFFSET 272
#define INFO_OFFSET 512
#define NODE_OFFSET 4096
#define NODE_BYTES 128
struct Store {U64 frame[512];unsigned char input[INPUT_BYTES];U64 errors,events,trace[1024][3];};
