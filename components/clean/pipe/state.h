/* SPDX-License-Identifier: MIT */
#ifndef EBPFOS_CLEAN_PIPE_STATE_H
#define EBPFOS_CLEAN_PIPE_STATE_H

#define EBPFOS_PIPE_CAPACITY 65536U
#define EBPFOS_PIPE_HALF (EBPFOS_PIPE_CAPACITY / 2)
#define EBPFOS_PIPE_V1_MAGIC 0x45503131U
#define EBPFOS_PIPE_V2_MAGIC 0x45503232U

/* Abstract state is the ordered byte stream from tail to head. */
struct ebpfos_pipe_v1_state {
	unsigned int magic;
	unsigned int head;
	unsigned int tail;
	unsigned int readers;
	unsigned int writers;
	unsigned char bytes[EBPFOS_PIPE_CAPACITY];
};

/* Same abstract state, different counter widths, field order and byte layout. */
struct ebpfos_pipe_v2_state {
	unsigned int magic;
	unsigned int writers;
	unsigned int readers;
	unsigned int reserved;
	unsigned long long tail;
	unsigned long long head;
	unsigned char upper[EBPFOS_PIPE_HALF];
	unsigned char lower[EBPFOS_PIPE_HALF];
};

#endif
