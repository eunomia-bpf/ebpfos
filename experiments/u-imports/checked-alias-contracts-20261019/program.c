// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
#define SEC(name) __attribute__((section(name),used))
struct Observation observation;
SEC("syscall") int entry(void *ctx) { fill_record(&observation); return observation.result; }
char _license[] SEC("license")="GPL";
