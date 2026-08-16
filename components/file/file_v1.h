/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_FILE_V1_H
#define EBPFOS_FILE_V1_H

#include "ebpfos_bpf.h"

/*
 * This layout belongs to the V1 provider.  It is deliberately absent from
 * the kernel UAPI: the eBPFOS nucleus moves opaque bytes and never decodes a
 * provider's map values.
 */
#define EBPFOS_FILE_V1_SCHEMA_HASH 0xc63b53e891db458eULL
#define EBPFOS_FILE_V1_META_MAGIC 0x31564f5346504245ULL

#define EBPFOS_FILE_V1_BLOCK_SHIFT 8U
#define EBPFOS_FILE_V1_BLOCK_SIZE (1U << EBPFOS_FILE_V1_BLOCK_SHIFT)
#define EBPFOS_FILE_V1_DATA_BLOCKS 131072U
#define EBPFOS_FILE_V1_MAP_ENTRIES (EBPFOS_FILE_V1_DATA_BLOCKS + 1U)
#define EBPFOS_FILE_V1_MAX_BYTES \
	((__u64)EBPFOS_FILE_V1_DATA_BLOCKS * EBPFOS_FILE_V1_BLOCK_SIZE)
#define EBPFOS_FILE_V1_MAX_IO_BLOCKS \
	((EBPFOS_FILE_BPF_DATA_SIZE / EBPFOS_FILE_V1_BLOCK_SIZE) + 1U)

enum ebpfos_file_v1_phase {
	EBPFOS_FILE_V1_VIRGIN = 0,
	EBPFOS_FILE_V1_IMPORTING = 1,
	EBPFOS_FILE_V1_ACTIVE = 2,
};

struct ebpfos_file_v1_meta {
	__u64 magic;
	__u64 schema_hash;
	__u64 generation;
	__u64 last_sequence;
	__u64 phase;
	__u64 logical_size;
	__u64 import_target;
	__u64 imported;
	__u64 reserved[24];
};

struct ebpfos_file_v1_block {
	__u8 bytes[EBPFOS_FILE_V1_BLOCK_SIZE];
};

union ebpfos_file_v1_value {
	struct ebpfos_file_v1_meta meta;
	struct ebpfos_file_v1_block block;
	__u8 opaque[EBPFOS_FILE_V1_BLOCK_SIZE];
};

_Static_assert(sizeof(__u32) == 4, "V1 ARRAY key must be four bytes");
_Static_assert(EBPFOS_FILE_V1_BLOCK_SIZE == 256,
	       "V1 ARRAY values must be 256 bytes");
_Static_assert(sizeof(struct ebpfos_file_v1_meta) == 256,
	       "V1 metadata value drift");
_Static_assert(sizeof(struct ebpfos_file_v1_block) == 256,
	       "V1 data value drift");
_Static_assert(sizeof(union ebpfos_file_v1_value) == 256,
	       "V1 ARRAY value drift");
_Static_assert(_Alignof(union ebpfos_file_v1_value) == 8,
	       "V1 ARRAY value alignment drift");
_Static_assert(EBPFOS_FILE_V1_MAP_ENTRIES == 131073,
	       "V1 ARRAY entry count drift");
_Static_assert(EBPFOS_FILE_V1_MAX_BYTES == (32ULL * 1024ULL * 1024ULL),
	       "V1 capacity must match the declared file cap");
_Static_assert(EBPFOS_FILE_V1_MAX_IO_BLOCKS == 5,
	       "a 1-KiB unaligned transfer spans at most five V1 blocks");

#endif
