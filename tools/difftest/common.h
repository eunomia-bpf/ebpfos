/* tools/difftest/common.h - shared payload, CRC, logging, comparison helpers.
 * SPDX-License-Identifier: MIT */
#ifndef DIFFTEST_COMMON_H
#define DIFFTEST_COMMON_H

#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

#define DT_HEX_CHUNK 32		/* bytes per `D` log line */

/* Deterministic CRC-32 (reflected, poly 0xEDB88320). */
uint32_t dt_crc32(const void *p, size_t n);

/* Random write payload for operation `op` of a trace seeded with `seed`.
 * Both sides of a differential run derive identical bytes this way, so the
 * payload need not travel through the trace file. */
void dt_payload(uint64_t seed, unsigned op, void *buf, size_t len);

/* Parse `seed=<n>` from a trace header line; returns the seed, or 0. */
uint64_t dt_trace_seed(const char *line);

/* Append the produced byte stream to the log as `D<idx> <hex>` lines. */
void dt_log_bytes(FILE *out, unsigned idx, const unsigned char *p, size_t n);

/* Compare two logs line for line; print and return 1 at the first
 * divergence, 0 when identical. */
int dt_first_divergence(FILE *a, FILE *b);

#endif
