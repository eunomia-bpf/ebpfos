/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_FILE_V2_H
#define EBPFOS_FILE_V2_H

#include "ebpfos_bpf.h"

/*
 * V2's extent layout is provider-owned.  The eBPFOS nucleus sees only one
 * opaque ARRAY map and the stable file-provider context; it never decodes
 * these values or recomputes their checksums.
 */
#define EBPFOS_FILE_V2_SCHEMA_HASH 0xeee4a07cb179aee4ULL
#define EBPFOS_FILE_V2_META_MAGIC 0x32564f5346504245ULL

#define EBPFOS_FILE_V2_EXTENT_SHIFT 10U
#define EBPFOS_FILE_V2_EXTENT_SIZE (1U << EBPFOS_FILE_V2_EXTENT_SHIFT)
#define EBPFOS_FILE_V2_DATA_EXTENTS 32768U
#define EBPFOS_FILE_V2_FORENSIC_KEY (EBPFOS_FILE_V2_DATA_EXTENTS + 1U)
#define EBPFOS_FILE_V2_MAP_ENTRIES (EBPFOS_FILE_V2_FORENSIC_KEY + 1U)
#define EBPFOS_FILE_V2_VALUE_SIZE 1056U
#define EBPFOS_FILE_V2_META_RESERVED_WORDS 124U
#define EBPFOS_FILE_V2_META_CLEAR_WORDS 124U
#define EBPFOS_FILE_V2_MAX_BYTES \
	((__u64)EBPFOS_FILE_V2_DATA_EXTENTS * EBPFOS_FILE_V2_EXTENT_SIZE)
#define EBPFOS_FILE_V2_MAX_IO_EXTENTS \
	((EBPFOS_FILE_BPF_DATA_SIZE / EBPFOS_FILE_V2_EXTENT_SIZE) + 1U)

#define EBPFOS_FILE_V2_FNV_OFFSET 0xcbf29ce484222325ULL
#define EBPFOS_FILE_V2_FNV_PRIME 0x100000001b3ULL

/*
 * E3's last ARRAY element is provider-private forensic state.  Userspace
 * creates this element before loading/freezing the map by writing the three
 * configuration words and zeroing every runtime byte.  The faulting provider
 * publishes a complete witness with one aligned atomic-exchange of
 * runtime_magic; a post-drain map dump uses it as the witness-valid marker.
 */
#define EBPFOS_FILE_V2_FORENSIC_CONFIG_MAGIC 0x334746434f534642ULL
#define EBPFOS_FILE_V2_FORENSIC_CONFIG_VERSION 1ULL
#define EBPFOS_FILE_V2_FORENSIC_RUNTIME_MAGIC 0x334e55524f534642ULL
#define EBPFOS_FILE_V2_FAULT_REASON 0x0e3f0001U
#define EBPFOS_FILE_V2_FORENSIC_PAYLOAD_SIZE 96U

enum ebpfos_file_v2_phase {
	EBPFOS_FILE_V2_VIRGIN = 0,
	EBPFOS_FILE_V2_IMPORTING = 1,
	EBPFOS_FILE_V2_ACTIVE = 2,
};

enum ebpfos_file_v2_extent_kind {
	EBPFOS_FILE_V2_EXTENT_DATA = 1,
	EBPFOS_FILE_V2_EXTENT_FORENSIC = 2,
};

struct ebpfos_file_v2_meta {
	__u64 magic;
	__u64 schema_hash;
	__u64 generation;
	__u64 last_sequence;
	__u64 phase;
	__u64 logical_size;
	__u64 import_target;
	__u64 imported;
	__u64 reserved[EBPFOS_FILE_V2_META_RESERVED_WORDS];
};

struct ebpfos_file_v2_extent {
	__u64 logical_offset;
	/* FNV-1a64 over exactly bytes[0..used); unused bytes are opaque. */
	__u64 checksum;
	__u64 generation;
	__u32 used;
	__u32 kind;
	__u8 bytes[EBPFOS_FILE_V2_EXTENT_SIZE];
};

struct ebpfos_file_v2_forensic {
	/* Load-time configuration; immutable after the map is frozen. */
	__u64 config_magic;
	__u64 config_version;
	/* One-based valid foreground-WRITE ordinal. */
	__u64 fault_ordinal;

	/* Runtime witness.  runtime_magic is stored last by the faulting call. */
	/* Includes the faulting call; it stops changing once runtime_magic is set. */
	__u64 foreground_writes;
	__u64 runtime_generation;
	__u64 route_id;
	__u64 epoch;
	__u64 sequence;
	__u64 file_cookie;
	__u64 visible_size;
	__u64 count;
	__u64 offset;
	/* FNV-1a64 over the complete validated WRITE input. */
	__u64 payload_digest;
	__u64 runtime_magic;
	/* min(count, 96); payload is zero-filled after payload_size. */
	__u32 payload_size;
	__u32 flags;
	__u8 payload[EBPFOS_FILE_V2_FORENSIC_PAYLOAD_SIZE];
	__u8 reserved[840];
};

union ebpfos_file_v2_value {
	struct ebpfos_file_v2_meta meta;
	struct ebpfos_file_v2_extent extent;
	struct ebpfos_file_v2_forensic forensic;
	__u8 opaque[EBPFOS_FILE_V2_VALUE_SIZE];
};

_Static_assert(sizeof(__u32) == 4, "V2 ARRAY key must be four bytes");
_Static_assert(EBPFOS_FILE_V2_EXTENT_SIZE == 1024,
	       "V2 extent payload must be one KiB");
_Static_assert(sizeof(struct ebpfos_file_v2_meta) ==
	       EBPFOS_FILE_V2_VALUE_SIZE, "V2 metadata value drift");
_Static_assert(sizeof(struct ebpfos_file_v2_extent) ==
	       EBPFOS_FILE_V2_VALUE_SIZE, "V2 extent value drift");
_Static_assert(sizeof(struct ebpfos_file_v2_forensic) ==
	       EBPFOS_FILE_V2_VALUE_SIZE, "V2 forensic value drift");
_Static_assert(__builtin_offsetof(struct ebpfos_file_v2_forensic,
				  config_magic) == 0,
	       "V2 forensic config-magic offset drift");
_Static_assert(__builtin_offsetof(struct ebpfos_file_v2_forensic,
				  config_version) == 8,
	       "V2 forensic config-version offset drift");
_Static_assert(__builtin_offsetof(struct ebpfos_file_v2_forensic,
				  fault_ordinal) == 16,
	       "V2 forensic fault-ordinal offset drift");
_Static_assert(__builtin_offsetof(struct ebpfos_file_v2_forensic,
				  foreground_writes) == 24,
	       "V2 forensic foreground count offset drift");
_Static_assert(__builtin_offsetof(struct ebpfos_file_v2_forensic,
				  runtime_generation) == 32,
	       "V2 forensic runtime-generation offset drift");
_Static_assert(__builtin_offsetof(struct ebpfos_file_v2_forensic,
				  route_id) == 40,
	       "V2 forensic route offset drift");
_Static_assert(__builtin_offsetof(struct ebpfos_file_v2_forensic, epoch) == 48,
	       "V2 forensic epoch offset drift");
_Static_assert(__builtin_offsetof(struct ebpfos_file_v2_forensic,
				  sequence) == 56,
	       "V2 forensic sequence offset drift");
_Static_assert(__builtin_offsetof(struct ebpfos_file_v2_forensic,
				  file_cookie) == 64,
	       "V2 forensic cookie offset drift");
_Static_assert(__builtin_offsetof(struct ebpfos_file_v2_forensic,
				  visible_size) == 72,
	       "V2 forensic visible-size offset drift");
_Static_assert(__builtin_offsetof(struct ebpfos_file_v2_forensic, count) == 80,
	       "V2 forensic count offset drift");
_Static_assert(__builtin_offsetof(struct ebpfos_file_v2_forensic, offset) == 88,
	       "V2 forensic offset offset drift");
_Static_assert(__builtin_offsetof(struct ebpfos_file_v2_forensic,
				  payload_digest) == 96,
	       "V2 forensic digest offset drift");
_Static_assert(__builtin_offsetof(struct ebpfos_file_v2_extent,
				  logical_offset) == 0,
	       "V2 logical-offset field drift");
_Static_assert(__builtin_offsetof(struct ebpfos_file_v2_extent, checksum) == 8,
	       "V2 checksum field drift");
_Static_assert(__builtin_offsetof(struct ebpfos_file_v2_extent,
				  generation) == 16,
	       "V2 generation field drift");
_Static_assert(__builtin_offsetof(struct ebpfos_file_v2_extent, used) == 24,
	       "V2 used-length field drift");
_Static_assert(__builtin_offsetof(struct ebpfos_file_v2_extent, kind) == 28,
	       "V2 extent-kind field drift");
_Static_assert(__builtin_offsetof(struct ebpfos_file_v2_extent, bytes) == 32,
	       "V2 extent payload offset drift");
_Static_assert(__builtin_offsetof(struct ebpfos_file_v2_forensic,
				  runtime_magic) == 104,
	       "V2 forensic publication marker offset drift");
_Static_assert((__builtin_offsetof(struct ebpfos_file_v2_forensic,
				   runtime_magic) & 7U) == 0,
	       "V2 forensic publication marker must be naturally aligned");
_Static_assert(__builtin_offsetof(struct ebpfos_file_v2_forensic,
				  payload) == 120,
	       "V2 forensic payload offset drift");
_Static_assert(__builtin_offsetof(struct ebpfos_file_v2_forensic,
				  reserved) == 216,
	       "V2 forensic reserved offset drift");
_Static_assert(EBPFOS_FILE_V2_FAULT_REASON <=
	       EBPFOS_CALL_RETURN_PAYLOAD_MASK,
	       "V2 fault reason exceeds the typed-return payload");
_Static_assert(sizeof(union ebpfos_file_v2_value) ==
	       EBPFOS_FILE_V2_VALUE_SIZE, "V2 ARRAY value drift");
_Static_assert(_Alignof(union ebpfos_file_v2_value) == 8,
	       "V2 ARRAY value alignment drift");
_Static_assert(EBPFOS_FILE_V2_MAP_ENTRIES == 32770,
	       "V2 ARRAY entry count drift");
_Static_assert(EBPFOS_FILE_V2_FORENSIC_KEY == 32769,
	       "V2 forensic element key drift");
_Static_assert(EBPFOS_FILE_V2_MAX_BYTES == (32ULL * 1024ULL * 1024ULL),
	       "V2 capacity must match the declared file cap");
_Static_assert(EBPFOS_FILE_V2_MAX_IO_EXTENTS == 2,
	       "an unaligned 1-KiB transfer spans at most two V2 extents");

#endif
