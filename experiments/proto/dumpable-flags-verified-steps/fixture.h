// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 512
#define INPUT_WORDS 1024
#define ADDRESS_BASE 0x100000000ULL
struct Store { U64 frame[FRAME_WORDS], input[INPUT_WORDS], control[4]; };
