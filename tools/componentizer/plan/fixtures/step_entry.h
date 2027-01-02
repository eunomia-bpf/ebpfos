/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef STEP_ENTRY_FIXTURE_H
#define STEP_ENTRY_FIXTURE_H
#include <stdint.h>

/* Host model storage, supplied directly by the differential harness. */
struct step_context {
	volatile uint64_t *a, *b;
	uint64_t seed, stop;
};
int step_fixture_entry(struct step_context *ctx);
void step_fixture_publish(uint64_t value);
#endif
