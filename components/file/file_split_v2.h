/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_FILE_SPLIT_V2_H
#define EBPFOS_FILE_SPLIT_V2_H

#include "ebpfos_bpf.h"

/*
 * Split-v2 is a real concrete-layout transition from file-v2: it stores the
 * same abstract byte string in 2-KiB extents instead of 1-KiB extents.  The
 * common provider implementation is parameterized below, while this header
 * owns the distinct map tuple, metadata identity, and concrete structs.
 */
#define EBPFOS_FILE_SPLIT_V2_SCHEMA_HASH 0x303244deb5c78866ULL
#define EBPFOS_FILE_SPLIT_V2_META_MAGIC 0x3253505346504245ULL

#define EBPFOS_FILE_SPLIT_V2_EXTENT_SHIFT 11U
#define EBPFOS_FILE_SPLIT_V2_KEY_SIZE 4U
#define EBPFOS_FILE_SPLIT_V2_EXTENT_SIZE \
	(1U << EBPFOS_FILE_SPLIT_V2_EXTENT_SHIFT)
#define EBPFOS_FILE_SPLIT_V2_DATA_EXTENTS 16384U
#define EBPFOS_FILE_SPLIT_V2_FORENSIC_KEY \
	(EBPFOS_FILE_SPLIT_V2_DATA_EXTENTS + 1U)
#define EBPFOS_FILE_SPLIT_V2_MAP_ENTRIES \
	(EBPFOS_FILE_SPLIT_V2_FORENSIC_KEY + 1U)
#define EBPFOS_FILE_SPLIT_V2_VALUE_SIZE 2080U
#define EBPFOS_FILE_SPLIT_V2_META_RESERVED_WORDS 252U
#define EBPFOS_FILE_SPLIT_V2_META_CLEAR_WORDS 124U
#define EBPFOS_FILE_SPLIT_V2_MAX_BYTES \
	((__u64)EBPFOS_FILE_SPLIT_V2_DATA_EXTENTS * \
	 EBPFOS_FILE_SPLIT_V2_EXTENT_SIZE)
/* An unaligned 1-KiB call can still cross one 2-KiB boundary. */
#define EBPFOS_FILE_SPLIT_V2_MAX_IO_EXTENTS 2U
#define EBPFOS_FILE_SPLIT_V2_FNV_OFFSET 0xcbf29ce484222325ULL
#define EBPFOS_FILE_SPLIT_V2_FNV_PRIME 0x100000001b3ULL

enum ebpfos_file_split_v2_phase {
	EBPFOS_FILE_SPLIT_V2_VIRGIN = 0,
	EBPFOS_FILE_SPLIT_V2_IMPORTING = 1,
	EBPFOS_FILE_SPLIT_V2_ACTIVE = 2,
};

enum ebpfos_file_split_v2_extent_kind {
	EBPFOS_FILE_SPLIT_V2_EXTENT_DATA = 1,
	EBPFOS_FILE_SPLIT_V2_EXTENT_FORENSIC = 2,
};

struct ebpfos_file_split_v2_meta {
	__u64 magic;
	__u64 schema_hash;
	__u64 generation;
	__u64 last_sequence;
	__u64 phase;
	__u64 logical_size;
	__u64 import_target;
	__u64 imported;
	__u64 reserved[EBPFOS_FILE_SPLIT_V2_META_RESERVED_WORDS];
};

struct ebpfos_file_split_v2_extent {
	__u64 logical_offset;
	__u64 checksum;
	__u64 generation;
	__u32 used;
	__u32 kind;
	__u8 bytes[EBPFOS_FILE_SPLIT_V2_EXTENT_SIZE];
};

/* Kept layout-compatible with the common non-fault provider source. */
struct ebpfos_file_split_v2_forensic {
	__u64 config_magic;
	__u64 config_version;
	__u64 fault_ordinal;
	__u64 foreground_writes;
	__u64 runtime_generation;
	__u64 route_id;
	__u64 epoch;
	__u64 sequence;
	__u64 file_cookie;
	__u64 visible_size;
	__u64 count;
	__u64 offset;
	__u64 payload_digest;
	__u64 runtime_magic;
	__u32 payload_size;
	__u32 flags;
	__u8 payload[96];
	__u8 reserved[1864];
};

union ebpfos_file_split_v2_value {
	struct ebpfos_file_split_v2_meta meta;
	struct ebpfos_file_split_v2_extent extent;
	struct ebpfos_file_split_v2_forensic forensic;
	__u8 opaque[EBPFOS_FILE_SPLIT_V2_VALUE_SIZE];
};

_Static_assert(sizeof(struct ebpfos_file_split_v2_meta) ==
	       EBPFOS_FILE_SPLIT_V2_VALUE_SIZE, "split-v2 metadata drift");
_Static_assert(sizeof(struct ebpfos_file_split_v2_extent) ==
	       EBPFOS_FILE_SPLIT_V2_VALUE_SIZE, "split-v2 extent drift");
_Static_assert(sizeof(struct ebpfos_file_split_v2_forensic) ==
	       EBPFOS_FILE_SPLIT_V2_VALUE_SIZE, "split-v2 forensic drift");
_Static_assert(sizeof(union ebpfos_file_split_v2_value) ==
	       EBPFOS_FILE_SPLIT_V2_VALUE_SIZE, "split-v2 ARRAY value drift");
_Static_assert(_Alignof(union ebpfos_file_split_v2_value) == 8,
	       "split-v2 ARRAY alignment drift");
_Static_assert(EBPFOS_FILE_SPLIT_V2_MAX_BYTES ==
	       (32ULL * 1024ULL * 1024ULL), "split-v2 capacity drift");
_Static_assert(EBPFOS_FILE_SPLIT_V2_MAP_ENTRIES == 16386,
	       "split-v2 ARRAY entry count drift");

/* Parameterize the verifier-audited common provider implementation. */
#ifdef EBPFOS_FILE_SPLIT_V2_PROVIDER
#define EBPFOS_FILE_V2_SCHEMA_HASH EBPFOS_FILE_SPLIT_V2_SCHEMA_HASH
#define EBPFOS_FILE_V2_META_MAGIC EBPFOS_FILE_SPLIT_V2_META_MAGIC
#define EBPFOS_FILE_V2_EXTENT_SHIFT EBPFOS_FILE_SPLIT_V2_EXTENT_SHIFT
#define EBPFOS_FILE_V2_EXTENT_SIZE EBPFOS_FILE_SPLIT_V2_EXTENT_SIZE
#define EBPFOS_FILE_V2_DATA_EXTENTS EBPFOS_FILE_SPLIT_V2_DATA_EXTENTS
#define EBPFOS_FILE_V2_FORENSIC_KEY EBPFOS_FILE_SPLIT_V2_FORENSIC_KEY
#define EBPFOS_FILE_V2_MAP_ENTRIES EBPFOS_FILE_SPLIT_V2_MAP_ENTRIES
#define EBPFOS_FILE_V2_VALUE_SIZE EBPFOS_FILE_SPLIT_V2_VALUE_SIZE
#define EBPFOS_FILE_V2_META_RESERVED_WORDS \
	EBPFOS_FILE_SPLIT_V2_META_RESERVED_WORDS
#define EBPFOS_FILE_V2_META_CLEAR_WORDS EBPFOS_FILE_SPLIT_V2_META_CLEAR_WORDS
#define EBPFOS_FILE_V2_MAX_BYTES EBPFOS_FILE_SPLIT_V2_MAX_BYTES
#define EBPFOS_FILE_V2_MAX_IO_EXTENTS EBPFOS_FILE_SPLIT_V2_MAX_IO_EXTENTS
#define EBPFOS_FILE_V2_FNV_OFFSET EBPFOS_FILE_SPLIT_V2_FNV_OFFSET
#define EBPFOS_FILE_V2_FNV_PRIME EBPFOS_FILE_SPLIT_V2_FNV_PRIME
#define EBPFOS_FILE_V2_VIRGIN EBPFOS_FILE_SPLIT_V2_VIRGIN
#define EBPFOS_FILE_V2_IMPORTING EBPFOS_FILE_SPLIT_V2_IMPORTING
#define EBPFOS_FILE_V2_ACTIVE EBPFOS_FILE_SPLIT_V2_ACTIVE
#define EBPFOS_FILE_V2_EXTENT_DATA EBPFOS_FILE_SPLIT_V2_EXTENT_DATA
#define EBPFOS_FILE_V2_EXTENT_FORENSIC EBPFOS_FILE_SPLIT_V2_EXTENT_FORENSIC
#define ebpfos_file_v2_meta ebpfos_file_split_v2_meta
#define ebpfos_file_v2_extent ebpfos_file_split_v2_extent
#define ebpfos_file_v2_forensic ebpfos_file_split_v2_forensic
#define ebpfos_file_v2_value ebpfos_file_split_v2_value
#endif

#endif
