/* SPDX-License-Identifier: MIT */
#ifndef EBPFOS_E3_PIPE_STATE_H
#define EBPFOS_E3_PIPE_STATE_H

#include <stdint.h>

/* Abstract pipe bytes are ordered tail to head, independent of page layout. */
#define EBPFOS_E3_PIPE_STATE_VERSION 1U
#define EBPFOS_E3_PIPE_MAX_BYTES 65536U
struct ebpfos_e3_pipe_state {
	uint32_t version;
	uint32_t capacity;
	uint32_t length;
	uint32_t readers;
	uint32_t writers;
	uint32_t flags;
	uint8_t bytes[EBPFOS_E3_PIPE_MAX_BYTES];
};

/* V2 stores the same abstract stream in two segments with reversed metadata. */
struct ebpfos_e3_pipe_state_v2 {
	uint32_t version;
	uint32_t readers;
	uint32_t writers;
	uint32_t capacity;
	uint32_t first_length;
	uint32_t second_length;
	uint8_t second[EBPFOS_E3_PIPE_MAX_BYTES / 2];
	uint8_t first[EBPFOS_E3_PIPE_MAX_BYTES / 2];
};

#endif
