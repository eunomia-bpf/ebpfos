// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#ifdef EBPFOS_SIGNED_FAULT_TEST
#include "ebpfos-package.h"
#include "ebpfos-sha256.h"
#endif
#include "ebpfos_uapi.h"

#ifdef EBPFOS_SIGNED_FAULT_TEST
#include <endian.h>
#endif
#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <sched.h>
#include <signal.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/ptrace.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/user.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#ifndef BPF_F_SLEEPABLE
#define BPF_F_SLEEPABLE (1U << 4)
#endif
#ifndef EBPFOS_BUSYBOX_SHA256
#define EBPFOS_BUSYBOX_SHA256 "unrecorded"
#endif
#ifndef __WALL
#define __WALL 0x40000000
#endif

#ifdef EBPFOS_SIGNED_FAULT_TEST
#define FIRST_PROVIDER_SCHEMA EBPFOS_FILE_SCHEMA_V2
#define EMPTY_CATCHUP_WITNESS 0U
#define EBPFOS_ADMISSION_PACKAGE_PATH "/opt/admission"
#define EBPFOS_ADMISSION_PROFILE "fault-test"
#define EBPFOS_ADMISSION_REALM "44306f2b7acc4442b4ea2e690c9e18d5"
#define EBPFOS_ADMISSION_ROOT "file-provider-fault-test-root-v1"
#define EBPFOS_ADMISSION_KERNEL_ABI \
	"sha256:30fc0136de419c62cf4a21257c2188d382af4b02a1506865889a8089803df83b"
#define EBPFOS_SPLIT_READER_USE 6U
#define EBPFOS_SPLIT_WRITER_USE 7U
#define EBPFOS_SPLIT_V2_READER_USE 8U
#define EBPFOS_SPLIT_V2_WRITER_USE 9U
#define EBPFOS_SPLIT_TRANSITION_ID 0x201ULL
#define EBPFOS_SPLIT_V2_READER_PROVIDER_TYPE 6ULL
#define EBPFOS_SPLIT_V2_WRITER_PROVIDER_TYPE 7ULL
#define EBPFOS_SPLIT_V2_VALUE_SIZE 2080U
#define EBPFOS_SPLIT_V2_MAP_ENTRIES 16386U
#define EBPFOS_SPLIT_GRAPH_SHAPE 2U
#define EBPFOS_BPF_ID_RETIRE_ATTEMPTS 5000U
#define EBPFOS_FILE_CHECKPOINT_MAGIC "EBPFSCP1"
#define EBPFOS_FILE_CHECKPOINT_FORMAT_V1 1U
#define EBPFOS_FILE_CHECKPOINT_SEAL 1U
#define EBPFOS_FILE_CHECKPOINT_RESTORE 2U
#define EBPFOS_FILE_CHECKPOINT_F_FAIL_AFTER_READER_IMPORT (1U << 0)
#define EBPFOS_FILE_CHECKPOINT_F_FAIL_AFTER_REPLY_COPYOUT (1U << 1)
#define EBPFOS_FILE_SPLIT_CONVERT_F_FAIL_AFTER_READER_CHUNK (1U << 0)
#define EBPFOS_FILE_SPLIT_CONVERT_F_FAIL_AFTER_WRITER_CHUNK (1U << 1)
#define EBPFOS_FILE_SPLIT_HOT_PUBLISH_F_FAIL_BEFORE_COMMIT (1U << 0)
#define EBPFOS_SPLIT_V2_EXTENT_SIZE 2048U
#define EBPFOS_SPLIT_V2_META_MAGIC 0x3253505346504245ULL
#define EBPFOS_SPLIT_V2_PHASE_IMPORTING 1U
#define EBPFOS_SPLIT_V2_PHASE_ACTIVE 2U
#define EBPFOS_SPLIT_V2_EXTENT_DATA 1U

static int emit_atomic_marker(const char *format, ...)
	__attribute__((format(printf, 1, 2)));

static int emit_atomic_marker(const char *format, ...)
{
	char record[512];
	va_list arguments;
	ssize_t written;
	int length;
	int fd;

	va_start(arguments, format);
	length = vsnprintf(record, sizeof(record), format, arguments);
	va_end(arguments);
	if (length < 0 || (size_t)length >= sizeof(record)) {
		errno = EOVERFLOW;
		return -1;
	}
	fd = open("/dev/kmsg", O_WRONLY | O_CLOEXEC);
	if (fd < 0)
		return -1;
	written = write(fd, record, (size_t)length);
	if (written != length) {
		int saved_errno = written < 0 ? errno : EIO;

		close(fd);
		errno = saved_errno;
		return -1;
	}
	if (close(fd))
		return -1;
	return 0;
}

/* Mirror of the kernel-private experiment ABI; deliberately not public UAPI. */
struct ebpfos_ioc_file_split_publish_experimental {
	int32_t file_fd;
	int32_t reader_admission_fd;
	int32_t writer_admission_fd;
	uint32_t flags;
	uint64_t expected_route_id;
	uint64_t expected_provider_id;
	uint64_t expected_epoch;
	uint8_t expected_active_content_digest[32];
	uint64_t route_id;
	uint64_t implementation_provider_id;
	uint64_t graph_epoch;
	uint64_t publish_frontier;
	uint64_t reader_provider_id;
	uint64_t writer_provider_id;
	uint64_t transition_id;
	uint64_t reader_grant_id;
	uint64_t writer_grant_id;
	uint32_t graph_shape;
	uint32_t reader_state;
	uint32_t writer_state;
	uint32_t reserved0;
	uint32_t reader_prog_id;
	uint32_t reader_map_id;
	uint32_t writer_prog_id;
	uint32_t writer_map_id;
	uint8_t reader_content_digest[32];
	uint8_t writer_content_digest[32];
};

#define EBPFOS_IOC_FILE_SPLIT_PUBLISH_EXPERIMENTAL \
	_IOWR(EBPFOS_IOC_MAGIC, 0x38, \
	      struct ebpfos_ioc_file_split_publish_experimental)

#define EBPFOS_FILE_SPLIT_CONTROL_STATUS 0U
#define EBPFOS_FILE_SPLIT_CONTROL_ARM_REPLAY_FAULT 1U
#define EBPFOS_FILE_SPLIT_CONTROL_REPAIR_READER 2U
#define EBPFOS_FILE_SPLIT_CONTROL_RETIRE_LINEAGE 3U
#define EBPFOS_FILE_SPLIT_CONTROL_F_CORRUPT_IMPORT (1U << 0)

struct ebpfos_ioc_file_split_control_experimental {
	int32_t file_fd;
	uint32_t operation;
	uint32_t flags;
	uint32_t reserved0;
	uint64_t expected_route_id;
	uint64_t expected_graph_epoch;
	uint64_t expected_reader_frontier;
	uint64_t expected_writer_frontier;
	uint64_t route_id;
	uint64_t graph_epoch;
	uint64_t reader_frontier;
	uint64_t writer_frontier;
	uint64_t pending_sequence;
	uint64_t pending_file_cookie;
	uint64_t pending_visible_before;
	uint64_t pending_visible_after;
	uint64_t pending_size;
	uint64_t pending_digest;
	uint64_t visible_size;
	uint64_t repaired_bytes;
	uint64_t lineage_provider_id;
	uint64_t lineage_acquires;
	uint64_t lineage_acquires_at_retire;
	uint32_t route_state;
	uint32_t admission_gate;
	uint32_t repair_pending;
	uint32_t replay_fault_armed;
	uint32_t lineage_prog_id;
	uint32_t lineage_map_id;
	uint32_t lineage_retired;
	uint32_t reserved1;
	uint64_t reader_provider_id;
	uint64_t writer_provider_id;
	uint64_t read_calls;
	uint64_t write_calls;
	uint64_t read_bytes;
	uint64_t write_bytes;
	uint64_t reader_dispatches;
	uint64_t writer_dispatches;
	uint64_t retired_reader_dispatches;
	uint64_t retired_writer_dispatches;
	uint64_t hot_publications;
	uint64_t publish_frontier;
	uint32_t reader_prog_id;
	uint32_t reader_map_id;
	uint32_t writer_prog_id;
	uint32_t writer_map_id;
	uint32_t acquired_calls;
	uint32_t last_publish_drained_calls;
};

#define EBPFOS_IOC_FILE_SPLIT_CONTROL_EXPERIMENTAL \
	_IOWR(EBPFOS_IOC_MAGIC, 0x39, \
	      struct ebpfos_ioc_file_split_control_experimental)

struct ebpfos_file_checkpoint_manifest_v1_experimental {
	uint8_t magic[8];
	uint16_t format_version;
	uint16_t manifest_size;
	uint64_t checkpoint_id;
	uint64_t route_id;
	uint64_t source_graph_epoch;
	uint64_t restore_generation;
	uint64_t provider_lineage_id;
	uint64_t schema_hash;
	uint64_t transition_id;
	uint64_t frontier;
	uint64_t visible_size;
	uint64_t last_sequence;
	uint64_t lineage_acquires_at_retire;
	uint64_t lineage_policy_generation;
	uint8_t lineage_policy_digest[32];
	uint8_t lineage_content_digest[32];
	uint8_t reader_content_digest[32];
	uint8_t writer_content_digest[32];
	uint8_t image_sha256[32];
	uint8_t record_sha256[32];
} __attribute__((packed));

struct ebpfos_ioc_file_checkpoint_experimental {
	int32_t file_fd;
	int32_t reader_admission_fd;
	int32_t writer_admission_fd;
	uint32_t operation;
	uint32_t flags;
	uint32_t reserved0;
	uint64_t expected_route_id;
	uint64_t expected_graph_epoch;
	uint64_t expected_frontier;
	uint64_t expected_visible_size;
	uint64_t expected_lineage_acquires_at_retire;
	uint64_t image;
	uint64_t image_capacity;
	struct ebpfos_file_checkpoint_manifest_v1_experimental manifest;
	uint64_t reader_provider_id;
	uint64_t writer_provider_id;
	uint32_t reader_prog_id;
	uint32_t reader_map_id;
	uint32_t writer_prog_id;
	uint32_t writer_map_id;
	uint32_t route_state;
	uint32_t admission_gate;
	uint32_t checkpointed;
	uint32_t reserved1;
	uint64_t graph_epoch;
	uint64_t restore_generation;
};

#define EBPFOS_IOC_FILE_CHECKPOINT_EXPERIMENTAL \
	_IOWR(EBPFOS_IOC_MAGIC, 0x3a, \
	      struct ebpfos_ioc_file_checkpoint_experimental)

struct ebpfos_ioc_state_adapter_target_pair_experimental {
	int32_t adapter_fd;
	int32_t reader_admission_fd;
	int32_t writer_admission_fd;
	uint32_t flags;
	uint32_t reader_state;
	uint32_t writer_state;
	uint64_t reader_grant_id;
	uint64_t writer_grant_id;
	uint32_t reader_prog_id;
	uint32_t reader_map_id;
	uint32_t writer_prog_id;
	uint32_t writer_map_id;
	uint8_t adapter_content_digest[32];
	uint8_t reader_content_digest[32];
	uint8_t writer_content_digest[32];
};

#define EBPFOS_IOC_STATE_ADAPTER_TARGET_PAIR_EXPERIMENTAL \
	_IOWR(EBPFOS_IOC_MAGIC, 0x3d, \
	      struct ebpfos_ioc_state_adapter_target_pair_experimental)

struct ebpfos_ioc_file_split_private_convert_experimental {
	int32_t file_fd;
	int32_t adapter_fd;
	int32_t reader_admission_fd;
	int32_t writer_admission_fd;
	uint32_t flags;
	uint32_t reader_state;
	uint32_t writer_state;
	uint32_t adapter_state;
	uint32_t graph_shape;
	uint32_t reserved0;
	uint64_t expected_route_id;
	uint64_t expected_graph_epoch;
	uint64_t expected_frontier;
	uint64_t expected_visible_size;
	uint64_t route_id;
	uint64_t graph_epoch;
	uint64_t target_epoch;
	uint64_t frontier;
	uint64_t visible_size;
	uint64_t reader_grant_id;
	uint64_t writer_grant_id;
	uint32_t source_reader_prog_id;
	uint32_t source_reader_map_id;
	uint32_t source_writer_prog_id;
	uint32_t source_writer_map_id;
	uint32_t reader_prog_id;
	uint32_t reader_map_id;
	uint32_t writer_prog_id;
	uint32_t writer_map_id;
	uint64_t source_schema;
	uint64_t target_schema;
	uint64_t alpha_size;
	uint64_t alpha_sequence;
	uint8_t alpha_sha256[32];
	uint8_t adapter_content_digest[32];
};

#define EBPFOS_IOC_FILE_SPLIT_PRIVATE_CONVERT_EXPERIMENTAL \
	_IOWR(EBPFOS_IOC_MAGIC, 0x3e, \
	      struct ebpfos_ioc_file_split_private_convert_experimental)

struct ebpfos_ioc_file_split_hot_publish_experimental {
	int32_t file_fd;
	int32_t adapter_fd;
	int32_t reader_admission_fd;
	int32_t writer_admission_fd;
	uint32_t flags;
	uint32_t reserved0;
	uint64_t expected_route_id;
	uint64_t expected_graph_epoch;
	uint64_t minimum_frontier;
	uint64_t minimum_visible_size;
	uint64_t expected_target_epoch;
	uint32_t expected_source_reader_prog_id;
	uint32_t expected_source_reader_map_id;
	uint32_t expected_source_writer_prog_id;
	uint32_t expected_source_writer_map_id;
	uint64_t expected_reader_grant_id;
	uint64_t expected_writer_grant_id;
	uint32_t expected_reader_prog_id;
	uint32_t expected_reader_map_id;
	uint32_t expected_writer_prog_id;
	uint32_t expected_writer_map_id;
	uint8_t expected_adapter_content_digest[32];
	uint8_t expected_source_reader_content_digest[32];
	uint8_t expected_source_writer_content_digest[32];
	uint8_t expected_reader_content_digest[32];
	uint8_t expected_writer_content_digest[32];
};

#define EBPFOS_IOC_FILE_SPLIT_HOT_PUBLISH_EXPERIMENTAL \
	_IOW(EBPFOS_IOC_MAGIC, 0x3f, \
	     struct ebpfos_ioc_file_split_hot_publish_experimental)

_Static_assert(sizeof(struct ebpfos_ioc_file_split_publish_experimental) ==
	       240, "experimental split publish ABI drift");
_Static_assert(sizeof(struct ebpfos_ioc_file_split_control_experimental) ==
	       320, "experimental split control ABI drift");
_Static_assert(sizeof(struct ebpfos_file_checkpoint_manifest_v1_experimental) ==
	       300, "experimental checkpoint manifest ABI drift");
_Static_assert(sizeof(struct ebpfos_ioc_file_checkpoint_experimental) == 448,
	       "experimental checkpoint ioctl ABI drift");
_Static_assert(
	sizeof(struct ebpfos_ioc_state_adapter_target_pair_experimental) == 152,
	"experimental state-adapter target-pair ioctl ABI drift");
_Static_assert(
	sizeof(struct ebpfos_ioc_file_split_private_convert_experimental) == 256,
	"experimental private-conversion ioctl ABI drift");
_Static_assert(
	sizeof(struct ebpfos_ioc_file_split_hot_publish_experimental) == 272,
	"experimental hot-publication ioctl ABI drift");
#else
#define FIRST_PROVIDER_SCHEMA EBPFOS_FILE_SCHEMA_V1
#define EMPTY_CATCHUP_WITNESS 1U
#endif

#define PREFIX_SIZE (16U * 1024U * 1024U)
#define RECORD_SIZE 96U
#define HOT_IO_OPS 1024U
#define HOT_IO_PRE_OPS 8U
#define WRITER_COUNT 4U
#define RECORDS_PER_WRITER 4096U
#define TOTAL_RECORDS (WRITER_COUNT * RECORDS_PER_WRITER)
#define FIRST_PHASE_RECORDS (RECORDS_PER_WRITER / 2U)
#define V1_POST_RECORDS 64U
#define E2_POST_RECORDS 64U
#define V1_STAGE_END (FIRST_PHASE_RECORDS + V1_POST_RECORDS)
#define E2_STAGE_END (V1_STAGE_END + E2_POST_RECORDS)
#define MIN_STREAMED_CAPTURE 4096U
#define CATCHUP_MAX_BATCHES 1U
#define WAIT_ATTEMPTS 100000U
#define V1_META_MAGIC 0x31564f5346504245ULL
#define V1_PHASE_ACTIVE 2ULL
#define V1_BLOCK_SIZE 256U
#define V2_META_MAGIC 0x32564f5346504245ULL
#define V2_PHASE_ACTIVE 2ULL
#define V2_EXTENT_SIZE 1024U
#define V2_EXTENT_DATA 1U
#define V2_FORENSIC_KEY 32769U
#define V2_FORENSIC_CONFIG_MAGIC 0x334746434f534642ULL
#define V2_FORENSIC_CONFIG_VERSION 1ULL
#define V2_FORENSIC_RUNTIME_MAGIC 0x334e55524f534642ULL
#define V2_FAULT_REASON 0x0e3f0001U
#define V2_FORENSIC_PAYLOAD_SIZE 96U
#define RECOVERY_FAULT_ORDINAL 1ULL
#define RECOVERY_LOG_CAPACITY 16U

static const char test_path[] = "/tmp/ebpfos-streaming-migration";
#ifndef EBPFOS_SIGNED_FAULT_TEST
static const char provider_path[] = "/opt/components/file_v1.bpf.o";
static const char provider_section[] = "syscall/ebpfos_file_v1";
static const char provider_map_symbol[] = "ebpfos_file_v1_state";
static const char v2_provider_path[] = "/opt/components/file_v2.bpf.o";
static const char v2_provider_section[] = "syscall/ebpfos_file_v2";
static const char v2_provider_map_symbol[] = "ebpfos_file_v2_state";
static const char fault_provider_path[] =
	"/opt/components/file_v2_fault.bpf.o";
static const char fault_provider_section[] =
	"syscall/ebpfos_file_v2_fault";
static const char fault_provider_map_symbol[] =
	"ebpfos_file_v2_fault_state";
#endif
static const char busybox_path[] = "/bin/busybox";

enum feeder_command {
	FEEDER_COMMAND_V1 = 1,
	FEEDER_COMMAND_E2 = 2,
	FEEDER_COMMAND_RECOVERY_PREPARE = 3,
	FEEDER_COMMAND_RECOVERY_GO = 4,
};

enum feeder_event_kind {
	FEEDER_EVENT_NATIVE_V1_DONE = 1,
	FEEDER_EVENT_V1_DONE = 2,
	FEEDER_EVENT_E2_DONE = 3,
	FEEDER_EVENT_RECOVERY_READY = 4,
	FEEDER_EVENT_RECOVERY_DONE = 5,
};

struct feeder_event {
	uint32_t kind;
	uint32_t writer;
};

struct v1_meta_oracle {
	uint64_t magic;
	uint64_t schema_hash;
	uint64_t generation;
	uint64_t last_sequence;
	uint64_t phase;
	uint64_t logical_size;
	uint64_t import_target;
	uint64_t imported;
	uint64_t reserved[24];
};

union v1_value_oracle {
	struct v1_meta_oracle meta;
	unsigned char bytes[V1_BLOCK_SIZE];
};

struct v2_meta_oracle {
	uint64_t magic;
	uint64_t schema_hash;
	uint64_t generation;
	uint64_t last_sequence;
	uint64_t phase;
	uint64_t logical_size;
	uint64_t import_target;
	uint64_t imported;
	uint64_t reserved[124];
};

struct v2_extent_oracle {
	uint64_t logical_offset;
	uint64_t checksum;
	uint64_t generation;
	uint32_t used;
	uint32_t kind;
	unsigned char bytes[V2_EXTENT_SIZE];
};

struct v2_forensic_oracle {
	uint64_t config_magic;
	uint64_t config_version;
	uint64_t fault_ordinal;
	uint64_t foreground_writes;
	uint64_t runtime_generation;
	uint64_t route_id;
	uint64_t epoch;
	uint64_t sequence;
	uint64_t file_cookie;
	uint64_t visible_size;
	uint64_t count;
	uint64_t offset;
	uint64_t payload_digest;
	uint64_t runtime_magic;
	uint32_t payload_size;
	uint32_t flags;
	unsigned char payload[V2_FORENSIC_PAYLOAD_SIZE];
	unsigned char reserved[840];
};

union v2_value_oracle {
	struct v2_meta_oracle meta;
	struct v2_extent_oracle extent;
	struct v2_forensic_oracle forensic;
	unsigned char bytes[EBPFOS_FILE_V2_VALUE_SIZE];
};

#ifdef EBPFOS_SIGNED_FAULT_TEST
struct split_v2_meta_oracle {
	uint64_t magic;
	uint64_t schema_hash;
	uint64_t generation;
	uint64_t last_sequence;
	uint64_t phase;
	uint64_t logical_size;
	uint64_t import_target;
	uint64_t imported;
	uint64_t reserved[252];
};

struct split_v2_extent_oracle {
	uint64_t logical_offset;
	uint64_t checksum;
	uint64_t generation;
	uint32_t used;
	uint32_t kind;
	unsigned char bytes[EBPFOS_SPLIT_V2_EXTENT_SIZE];
};

union split_v2_value_oracle {
	struct split_v2_meta_oracle meta;
	struct split_v2_extent_oracle extent;
	unsigned char bytes[EBPFOS_SPLIT_V2_VALUE_SIZE];
};
#endif

struct writer {
	int file_fd;
	int input_fd;
	pid_t pid;
	int traced;
	int reaped;
	int wait_status;
	uint64_t cookie;
	struct ebpfos_ioc_file_status initial_status;
	pid_t feeder_pid;
	int feeder_release_fd;
	int feeder_witness_fd;
	int feeder_reaped;
	int feeder_wait_status;
	uint32_t feeder_witness_phase;
};

_Static_assert(sizeof(union v1_value_oracle) == EBPFOS_FILE_V1_VALUE_SIZE,
	       "V1 oracle value layout drift");
_Static_assert(sizeof(union v2_value_oracle) == EBPFOS_FILE_V2_VALUE_SIZE,
	       "V2 oracle value layout drift");
#ifdef EBPFOS_SIGNED_FAULT_TEST
_Static_assert(sizeof(union split_v2_value_oracle) ==
	       EBPFOS_SPLIT_V2_VALUE_SIZE,
	       "split-v2 oracle value layout drift");
#endif
_Static_assert(V2_FORENSIC_PAYLOAD_SIZE == RECORD_SIZE,
	       "the forensic witness must retain one whole workload record");
_Static_assert(TOTAL_RECORDS >= 16384U, "streaming load is too small");
_Static_assert(E2_STAGE_END < RECORDS_PER_WRITER,
	       "the recovery stage must contain foreground writes");
_Static_assert(RECORD_SIZE <= EBPFOS_FILE_BPF_DATA_SIZE,
	       "one append must fit the provider context");
_Static_assert(EBPFOS_FILE_BPF_DATA_SIZE == 1024U,
	       "private-conversion witness requires one exact 1-KiB chunk");

static uint64_t digest_bytes(const unsigned char *bytes, size_t size)
{
	uint64_t digest = 0xcbf29ce484222325ULL;
	size_t index;

	for (index = 0; index < size; index++)
		digest = (digest ^ bytes[index]) * 0x100000001b3ULL;
	return digest;
}

#ifdef EBPFOS_SIGNED_FAULT_TEST
static int bpf_fd_by_id(enum bpf_cmd command, uint32_t id)
{
	union bpf_attr attr = {};

	if (command == BPF_PROG_GET_FD_BY_ID)
		attr.prog_id = id;
	else if (command == BPF_MAP_GET_FD_BY_ID)
		attr.map_id = id;
	else {
		errno = EINVAL;
		return -1;
	}
	return syscall(__NR_bpf, command, &attr, sizeof(attr));
}

static int wait_bpf_id_retired(enum bpf_cmd command, uint32_t id)
{
	unsigned int attempt;

	for (attempt = 0; attempt < EBPFOS_BPF_ID_RETIRE_ATTEMPTS; attempt++) {
		int fd;

		errno = 0;
		fd = bpf_fd_by_id(command, id);
		if (fd < 0)
			return errno == ENOENT ? 0 : -1;
		if (close(fd))
			return -1;
		usleep(1000);
	}
	errno = ETIMEDOUT;
	return -1;
}

static int close_component_fds_keep_identity(
	struct ebpfos_admitted_component *component)
{
	if (component->admission_fd >= 0 && close(component->admission_fd))
		return -1;
	component->admission_fd = -1;
	if (component->prog_fd >= 0 && close(component->prog_fd))
		return -1;
	component->prog_fd = -1;
	if (component->map_fd >= 0 && close(component->map_fd))
		return -1;
	component->map_fd = -1;
	return 0;
}

static int close_component_pair_and_wait_ids(
	struct ebpfos_admitted_component *reader,
	struct ebpfos_admitted_component *writer)
{
	uint32_t reader_prog_id = reader->prog_id;
	uint32_t reader_map_id = reader->map_id;
	uint32_t writer_prog_id = writer->prog_id;
	uint32_t writer_map_id = writer->map_id;

	if (close_component_fds_keep_identity(reader) ||
	    close_component_fds_keep_identity(writer) ||
	    wait_bpf_id_retired(BPF_PROG_GET_FD_BY_ID, reader_prog_id) ||
	    wait_bpf_id_retired(BPF_MAP_GET_FD_BY_ID, reader_map_id) ||
	    wait_bpf_id_retired(BPF_PROG_GET_FD_BY_ID, writer_prog_id) ||
	    wait_bpf_id_retired(BPF_MAP_GET_FD_BY_ID, writer_map_id))
		return -1;
	return 0;
}
#endif

static int make_record(unsigned char record[RECORD_SIZE], unsigned int writer,
		       unsigned int local)
{
	char formatted[RECORD_SIZE + 1U];
	unsigned int unique = writer * RECORDS_PER_WRITER + local;
	unsigned int checksum = unique * 131U + writer * 17U + local * 7U;
	int length;

	length = snprintf(formatted, sizeof(formatted),
			  "E%01u:%08u:%08u:%074u\n", writer, unique,
			  local, checksum);
	if (length != (int)RECORD_SIZE)
		return -1;
	memcpy(record, formatted, RECORD_SIZE);
	return 0;
}

static int write_all(int fd, const void *buffer, size_t size)
{
	const unsigned char *cursor = buffer;

	while (size) {
		ssize_t written = write(fd, cursor, size);

		if (written < 0) {
			if (errno == EINTR)
				continue;
			return -1;
		}
		if (!written) {
			errno = EIO;
			return -1;
		}
		cursor += written;
		size -= (size_t)written;
	}
	return 0;
}

static int read_all(int fd, void *buffer, size_t size)
{
	unsigned char *cursor = buffer;

	while (size) {
		ssize_t received = read(fd, cursor, size);

		if (received < 0) {
			if (errno == EINTR)
				continue;
			return -1;
		}
		if (!received) {
			errno = EPIPE;
			return -1;
		}
		cursor += received;
		size -= (size_t)received;
	}
	return 0;
}

#ifdef EBPFOS_SIGNED_FAULT_TEST
enum hot_worker_kind {
	HOT_WORKER_APPEND = 1,
	HOT_WORKER_READ = 2,
};

struct hot_worker_progress {
	uint32_t kind;
	int32_t error;
};

struct hot_worker_report {
	uint32_t kind;
	uint32_t completed;
	uint64_t bytes;
	uint64_t first_start_ns;
	uint64_t last_end_ns;
	uint64_t max_latency_ns;
	int32_t error;
	uint32_t reserved0;
};

static uint64_t monotonic_ns(void)
{
	struct timespec now;

	if (clock_gettime(CLOCK_MONOTONIC, &now))
		return 0;
	return (uint64_t)now.tv_sec * 1000000000ULL + (uint64_t)now.tv_nsec;
}

static void run_hot_worker(enum hot_worker_kind kind, int file, int start_fd,
			   int progress_fd, int report_fd,
			   const unsigned char expected_prefix[RECORD_SIZE],
			   unsigned int append_ordinal)
{
	struct hot_worker_report report = { .kind = kind };
	struct hot_worker_progress progress = { .kind = kind };
	unsigned char bytes[RECORD_SIZE];
	unsigned char token;
	unsigned int index;
	int progress_sent = 0;

	if (read_all(start_fd, &token, sizeof(token))) {
		report.error = errno ? errno : EIO;
		goto out;
	}
	for (index = 0; index < HOT_IO_OPS; index++) {
		uint64_t start = monotonic_ns();
		uint64_t end;
		ssize_t result;

		if (!start) {
			report.error = EIO;
			break;
		}
		if (!report.first_start_ns)
			report.first_start_ns = start;
		if (kind == HOT_WORKER_APPEND) {
			if (make_record(bytes, 7U, append_ordinal + index)) {
				report.error = EUCLEAN;
				break;
			}
			result = write(file, bytes, sizeof(bytes));
		} else {
			result = pread(file, bytes, sizeof(bytes), 0);
		}
		end = monotonic_ns();
		if (!end || end < start) {
			report.error = EIO;
			break;
		}
		if (result != (ssize_t)sizeof(bytes) ||
		    (kind == HOT_WORKER_READ &&
		     memcmp(bytes, expected_prefix, sizeof(bytes)))) {
			report.error = result < 0 && errno ? errno : EUCLEAN;
			break;
		}
		report.completed++;
		report.bytes += sizeof(bytes);
		report.last_end_ns = end;
		if (end - start > report.max_latency_ns)
			report.max_latency_ns = end - start;
		if (!progress_sent && report.completed == HOT_IO_PRE_OPS) {
			if (write_all(progress_fd, &progress, sizeof(progress))) {
				report.error = errno ? errno : EIO;
				break;
			}
			progress_sent = 1;
		}
	}
out:
	if (!progress_sent) {
		progress.error = report.error ? report.error : EIO;
		(void)write_all(progress_fd, &progress, sizeof(progress));
	}
	(void)write_all(report_fd, &report, sizeof(report));
}
#endif

static int file_status(int control, int file,
		       struct ebpfos_ioc_file_status *status)
{
	memset(status, 0, sizeof(*status));
	status->file_fd = file;
	return ioctl(control, EBPFOS_IOC_FILE_STATUS, status);
}

#ifdef EBPFOS_SIGNED_FAULT_TEST
static int digest_nonzero(const unsigned char digest[32])
{
	size_t index;

	for (index = 0; index < 32; index++)
		if (digest[index])
			return 1;
	return 0;
}

static int map_image_sha256(int map_fd, uint32_t max_entries,
			    size_t value_size, unsigned char digest[32])
{
	struct ebpfos_sha256 context;
	unsigned char *value;
	uint32_t key;
	int saved_errno;

	value = calloc(1, value_size);
	if (!value)
		return -1;

	ebpfos_sha256_init(&context);
	for (key = 0; key < max_entries; key++) {
		if (ebpfos_map_lookup(map_fd, &key, value)) {
			saved_errno = errno;
			free(value);
			errno = saved_errno;
			return -1;
		}
		ebpfos_sha256_update(&context, &key, sizeof(key));
		ebpfos_sha256_update(&context, value, value_size);
	}
	ebpfos_sha256_final(&context, digest);
	free(value);
	return 0;
}

static int v2_map_image_sha256(int map_fd, unsigned char digest[32])
{
	return map_image_sha256(map_fd, EBPFOS_FILE_V2_MAX_ENTRIES,
				EBPFOS_FILE_V2_VALUE_SIZE, digest);
}

static void image_sha256(const unsigned char *image, size_t image_size,
			 unsigned char digest[EBPFOS_SHA256_SIZE])
{
	struct ebpfos_sha256 context;

	ebpfos_sha256_init(&context);
	ebpfos_sha256_update(&context, image, image_size);
	ebpfos_sha256_final(&context, digest);
}

static int checkpoint_record_valid(
	const struct ebpfos_file_checkpoint_manifest_v1_experimental *manifest,
	const unsigned char *image, size_t image_size)
{
	static const unsigned char domain[] =
		"eBPFOS-split-checkpoint-v1";
	struct ebpfos_file_checkpoint_manifest_v1_experimental canonical =
		*manifest;
	struct ebpfos_sha256 context;
	unsigned char image_digest[EBPFOS_SHA256_SIZE];
	unsigned char record_digest[EBPFOS_SHA256_SIZE];

	ebpfos_sha256_init(&context);
	ebpfos_sha256_update(&context, image, image_size);
	ebpfos_sha256_final(&context, image_digest);
	if (memcmp(image_digest, manifest->image_sha256,
		   sizeof(image_digest)))
		return 0;
	memset(canonical.record_sha256, 0,
	       sizeof(canonical.record_sha256));
	ebpfos_sha256_init(&context);
	ebpfos_sha256_update(&context, domain, sizeof(domain) - 1U);
	ebpfos_sha256_update(&context, &canonical, sizeof(canonical));
	ebpfos_sha256_update(&context, image, image_size);
	ebpfos_sha256_final(&context, record_digest);
	return !memcmp(record_digest, manifest->record_sha256,
		       sizeof(record_digest));
}

static void checkpoint_record_rehash(
	struct ebpfos_file_checkpoint_manifest_v1_experimental *manifest,
	const unsigned char *image, size_t image_size)
{
	static const unsigned char domain[] =
		"eBPFOS-split-checkpoint-v1";
	struct ebpfos_sha256 context;

	ebpfos_sha256_init(&context);
	ebpfos_sha256_update(&context, image, image_size);
	ebpfos_sha256_final(&context, manifest->image_sha256);
	memset(manifest->record_sha256, 0,
	       sizeof(manifest->record_sha256));
	ebpfos_sha256_init(&context);
	ebpfos_sha256_update(&context, domain, sizeof(domain) - 1U);
	ebpfos_sha256_update(&context, manifest, sizeof(*manifest));
	ebpfos_sha256_update(&context, image, image_size);
	ebpfos_sha256_final(&context, manifest->record_sha256);
}

static void digest_hex(const unsigned char digest[32], char output[65])
{
	static const char digits[] = "0123456789abcdef";
	size_t index;

	for (index = 0; index < 32; index++) {
		output[index * 2U] = digits[digest[index] >> 4];
		output[index * 2U + 1U] = digits[digest[index] & 0xfU];
	}
	output[64] = '\0';
}

static int policy_status(int control, struct ebpfos_ioc_policy_status *status)
{
	memset(status, 0, sizeof(*status));
	return ioctl(control, EBPFOS_IOC_POLICY_STATUS, status);
}

static int file_admission_status(
	int control, int file, uint64_t route_id,
	struct ebpfos_ioc_file_admission_status *status)
{
	memset(status, 0, sizeof(*status));
	status->file_fd = file;
	status->expected_route_id = route_id;
	return ioctl(control, EBPFOS_IOC_FILE_ADMISSION_STATUS, status);
}

static int admitted_component_status(
	int control, const struct ebpfos_admitted_component *component,
	uint32_t expected_state, uint64_t expected_generation,
	struct ebpfos_ioc_admission_info *info)
{
	memset(info, 0, sizeof(*info));
	info->admission_fd = component->admission_fd;
	if (ioctl(control, EBPFOS_IOC_ADMISSION_INFO, info))
		return -1;
	if (info->admission_state != expected_state ||
	    info->grant_id != component->grant_id ||
	    info->prog_id != component->prog_id ||
	    info->map_id != component->map_id ||
	    le64toh(info->descriptor.policy_generation) != expected_generation ||
	    memcmp(info->content_digest, component->content_digest, 32) ||
	    memcmp(info->program_digest, component->program_digest, 32) ||
	    memcmp(info->map_digest, component->map_digest, 32)) {
		errno = EPROTO;
		return -1;
	}
	return 0;
}
#endif

static int replacement_status(
	int control, int file, uint64_t route_id,
	struct ebpfos_ioc_file_replace_status *status)
{
	memset(status, 0, sizeof(*status));
	status->file_fd = file;
	status->expected_route_id = route_id;
	return ioctl(control, EBPFOS_IOC_FILE_REPLACE_STATUS, status);
}

static int catchup(int control,
		   const struct ebpfos_ioc_file_replace_begin *begin)
{
	struct ebpfos_ioc_file_replace_catchup request = {
		.file_fd = begin->file_fd,
		.max_batches = CATCHUP_MAX_BATCHES,
		.txn_id = begin->txn_id,
		.expected_route_id = begin->expected_route_id,
		.expected_epoch = begin->expected_epoch,
		.expected_schema_hash = begin->expected_schema_hash,
	};

	if (ioctl(control, EBPFOS_IOC_FILE_REPLACE_CATCHUP, &request))
		return -1;
	return 0;
}

static int capture_phase_counts_valid(
	const struct ebpfos_ioc_file_replace_status *status)
{
	return status->snapshotting_captured_deltas +
		       status->importing_captured_deltas +
		       status->catching_up_captured_deltas ==
		       status->captured_deltas &&
	       status->snapshotting_captured_deltas +
		       status->importing_captured_deltas >
		       0;
}

static void dump_catchup_status(
	const char *label, const struct ebpfos_ioc_file_replace_status *status)
{
	fprintf(stderr,
		"CATCHUP_STATUS %s captured=%llu phases=%llu,%llu,%llu "
		"dequeued=%llu replayed=%llu verified=%llu batches=%llu "
		"bytes=%llu,%llu,%llu,%llu visible=%llu,%llu,%llu "
		"sequence=%llu,%llu,%llu ring=%llu inflight=%u/%u "
		"busy=%u fatal=%d\n",
		label,
		(unsigned long long)status->captured_deltas,
		(unsigned long long)status->snapshotting_captured_deltas,
		(unsigned long long)status->importing_captured_deltas,
		(unsigned long long)status->catching_up_captured_deltas,
		(unsigned long long)status->dequeued_deltas,
		(unsigned long long)status->replayed_deltas,
		(unsigned long long)status->verified_deltas,
		(unsigned long long)status->replay_batches,
		(unsigned long long)status->captured_delta_bytes,
		(unsigned long long)status->dequeued_delta_bytes,
		(unsigned long long)status->replayed_delta_bytes,
		(unsigned long long)status->verified_delta_bytes,
		(unsigned long long)status->dequeue_visible,
		(unsigned long long)status->candidate_visible,
		(unsigned long long)status->verified_visible,
		(unsigned long long)status->dequeue_last_write_sequence,
		(unsigned long long)status->candidate_last_write_sequence,
		(unsigned long long)status->verified_last_write_sequence,
		(unsigned long long)status->queued_deltas,
		status->inflight_batch_count,
		status->inflight_batch_applied,
		status->candidate_busy, status->fatal_error);
}

static int verify_one_batch_catchup(
	const struct ebpfos_ioc_file_replace_status *before,
	const struct ebpfos_ioc_file_replace_status *after)
{
	uint64_t verified;
	uint64_t bytes;

	if (!capture_phase_counts_valid(before) ||
	    !capture_phase_counts_valid(after) ||
	    after->captured_deltas < before->captured_deltas ||
	    after->snapshotting_captured_deltas !=
		before->snapshotting_captured_deltas ||
	    after->importing_captured_deltas !=
		before->importing_captured_deltas ||
	    after->catching_up_captured_deltas <
		before->catching_up_captured_deltas ||
	    after->catching_up_captured_deltas -
		before->catching_up_captured_deltas !=
		after->captured_deltas - before->captured_deltas ||
	    after->replay_batches != before->replay_batches + 1U ||
	    after->dequeued_deltas < before->dequeued_deltas ||
	    after->replayed_deltas < before->replayed_deltas ||
	    after->verified_deltas < before->verified_deltas ||
	    after->dequeued_delta_bytes < before->dequeued_delta_bytes ||
	    after->replayed_delta_bytes < before->replayed_delta_bytes ||
	    after->verified_delta_bytes < before->verified_delta_bytes) {
		dump_catchup_status("before", before);
		dump_catchup_status("after", after);
		return -1;
	}
	if (after->verified_visible < before->verified_visible ||
	    after->verified_last_write_sequence <
		before->verified_last_write_sequence) {
		dump_catchup_status("before", before);
		dump_catchup_status("after", after);
		return -1;
	}
	verified = after->verified_deltas - before->verified_deltas;
	bytes = after->verified_delta_bytes - before->verified_delta_bytes;
	if (!verified || verified > EBPFOS_FILE_CATCHUP_BATCH ||
	    bytes != verified * RECORD_SIZE ||
	    after->dequeued_deltas - before->dequeued_deltas != verified ||
	    after->replayed_deltas - before->replayed_deltas != verified ||
	    after->dequeued_delta_bytes - before->dequeued_delta_bytes != bytes ||
	    after->replayed_delta_bytes - before->replayed_delta_bytes != bytes ||
	    after->verified_visible - before->verified_visible != bytes ||
	    after->candidate_visible != after->verified_visible ||
	    after->verified_last_write_sequence -
		before->verified_last_write_sequence != verified ||
	    after->candidate_last_write_sequence !=
		after->verified_last_write_sequence ||
	    after->inflight_batch_count || after->inflight_batch_applied ||
	    after->candidate_busy || after->fatal_error) {
		dump_catchup_status("before", before);
		dump_catchup_status("after", after);
		return -1;
	}
	return 0;
}

static int spawn_writer(struct writer *writer)
{
	int input[2] = { -1, -1 };
	pid_t child;

	if (pipe2(input, O_CLOEXEC))
		return -1;
	child = fork();
	if (child < 0) {
		close(input[0]);
		close(input[1]);
		return -1;
	}
	if (!child) {
		if (dup2(input[0], STDIN_FILENO) < 0 ||
		    dup2(writer->file_fd, STDOUT_FILENO) < 0)
			_exit(126);
		close(input[0]);
		close(input[1]);
		execl(busybox_path, "busybox", "dd", "bs=96", "count=4096",
		      "iflag=fullblock", "oflag=append", "status=none",
		      (char *)NULL);
		_exit(127);
	}
	close(input[0]);
	writer->input_fd = input[1];
	writer->pid = child;
	return 0;
}

static int refresh_writer(struct writer *writer)
{
	pid_t result;

	if (writer->reaped)
		return 0;
	result = waitpid(writer->pid, &writer->wait_status, WNOHANG);
	if (result < 0) {
		if (errno == EINTR)
			return 1;
		return -1;
	}
	if (!result)
		return 1;
	writer->reaped = 1;
	return 0;
}

static int all_writers_live(struct writer writers[WRITER_COUNT])
{
	unsigned int index;

	for (index = 0; index < WRITER_COUNT; index++) {
		int live = refresh_writer(&writers[index]);

		if (live != 1)
			return 0;
	}
	return 1;
}

static int wait_for_trace_stop(pid_t pid, int *status_out)
{
	int status;

	for (;;) {
		pid_t result = waitpid(pid, &status, __WALL);

		if (result == pid)
			break;
		if (result < 0 && errno == EINTR)
			continue;
		return -1;
	}
	if (!WIFSTOPPED(status)) {
		errno = ECHILD;
		return -1;
	}
	*status_out = status;
	return 0;
}

static int trace_interrupt_writer(struct writer *writer)
{
	int status;

	if (ptrace(PTRACE_SEIZE, writer->pid, NULL,
		   (void *)(uintptr_t)PTRACE_O_TRACESYSGOOD))
		return -1;
	writer->traced = 1;
	if (ptrace(PTRACE_INTERRUPT, writer->pid, NULL, NULL) ||
	    wait_for_trace_stop(writer->pid, &status))
		return -1;
	return 0;
}

static int trace_to_append_entry(struct writer *writer)
{
#if defined(__x86_64__)
	unsigned int attempt;

	for (attempt = 0; attempt < WAIT_ATTEMPTS; attempt++) {
		struct user_regs_struct regs;
		int status;

		if (ptrace(PTRACE_SYSCALL, writer->pid, NULL, NULL) ||
		    wait_for_trace_stop(writer->pid, &status))
			return -1;
		if (WSTOPSIG(status) != (SIGTRAP | 0x80)) {
			errno = EINTR;
			return -1;
		}
		if (ptrace(PTRACE_GETREGS, writer->pid, NULL, &regs))
			return -1;
		if (regs.orig_rax == SYS_write &&
		    (int64_t)regs.rax == -ENOSYS &&
		    regs.rdi == STDOUT_FILENO && regs.rdx == RECORD_SIZE)
			return 0;
	}
	errno = ETIMEDOUT;
	return -1;
#else
	(void)writer;
	errno = EOPNOTSUPP;
	return -1;
#endif
}

static int set_recovery_affinity(pid_t pid, unsigned int cpu)
{
	cpu_set_t affinity;
	cpu_set_t observed;

	CPU_ZERO(&affinity);
	CPU_SET(cpu, &affinity);
	if (sched_setaffinity(pid, sizeof(affinity), &affinity) ||
	    sched_getaffinity(pid, sizeof(observed), &observed))
		return -1;
	if (CPU_COUNT(&observed) != 1 || !CPU_ISSET(cpu, &observed)) {
		errno = EPROTO;
		return -1;
	}
	return 0;
}

static int configure_recovery_writer(struct writer *writer,
				     unsigned int cpu, int contender)
{
	struct sched_param parameters = {
		.sched_priority = contender ? 1 : 0,
	};
	struct sched_param observed_parameters;
	int expected_policy = contender ? SCHED_FIFO : SCHED_OTHER;
	int observed_policy;

	if (set_recovery_affinity(writer->pid, cpu) ||
	    sched_setscheduler(writer->pid, expected_policy, &parameters) ||
	    sched_getparam(writer->pid, &observed_parameters))
		return -1;
	observed_policy = sched_getscheduler(writer->pid);
	if (observed_policy < 0)
		return -1;
	if (observed_policy != expected_policy ||
	    observed_parameters.sched_priority != parameters.sched_priority) {
		errno = EPROTO;
		return -1;
	}
	return 0;
}

static int feed_records(struct writer *writer, unsigned int writer_index,
			unsigned int first, unsigned int end)
{
	unsigned char record[RECORD_SIZE];
	unsigned int local;

	for (local = first; local < end; local++) {
		if (make_record(record, writer_index, local) ||
		    write_all(writer->input_fd, record, sizeof(record)))
			return -1;
		usleep(50);
	}
	return 0;
}

static int send_feeder_event(int fd, unsigned int writer_index,
			     uint32_t kind)
{
	struct feeder_event event = {
		.kind = kind,
		.writer = writer_index,
	};

	return write_all(fd, &event, sizeof(event));
}

static int expect_feeder_command(int fd, uint32_t expected)
{
	uint32_t command;

	if (read_all(fd, &command, sizeof(command)))
		return -1;
	if (command != expected) {
		errno = EPROTO;
		return -1;
	}
	return 0;
}

static int feeder_main(struct writer writers[WRITER_COUNT],
		       unsigned int writer_index, int release_fd,
		       int witness_fd)
{
	struct ebpfos_ioc_file_status status;
	uint32_t phase = EBPFOS_FILE_MIGRATION_IDLE;
	unsigned int attempt;
	unsigned int index;
	int control;

	for (index = 0; index < WRITER_COUNT; index++) {
		if (index != writer_index && writers[index].input_fd >= 0)
			close(writers[index].input_fd);
		if (index != writer_index && writers[index].file_fd >= 0)
			close(writers[index].file_fd);
		if (writers[index].feeder_release_fd >= 0)
			close(writers[index].feeder_release_fd);
		if (writers[index].feeder_witness_fd >= 0)
			close(writers[index].feeder_witness_fd);
	}
	control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	if (control < 0)
		return 1;
	for (attempt = 0; attempt < WAIT_ATTEMPTS; attempt++) {
		if (file_status(control, writers[writer_index].file_fd, &status))
			return 1;
		phase = status.migration_phase;
		if (phase == EBPFOS_FILE_MIGRATION_SNAPSHOTTING ||
		    phase == EBPFOS_FILE_MIGRATION_IMPORTING)
			break;
		if (phase != EBPFOS_FILE_MIGRATION_IDLE)
			return 1;
		usleep(50);
	}
	close(control);
	close(writers[writer_index].file_fd);
	if (attempt == WAIT_ATTEMPTS ||
	    write_all(witness_fd, &phase, sizeof(phase)))
		return 1;
	if (feed_records(&writers[writer_index], writer_index, 0,
			 FIRST_PHASE_RECORDS) ||
	    send_feeder_event(witness_fd, writer_index,
			      FEEDER_EVENT_NATIVE_V1_DONE) ||
	    expect_feeder_command(release_fd, FEEDER_COMMAND_V1) ||
	    feed_records(&writers[writer_index], writer_index,
			 FIRST_PHASE_RECORDS, V1_STAGE_END) ||
	    send_feeder_event(witness_fd, writer_index,
			      FEEDER_EVENT_V1_DONE) ||
	    expect_feeder_command(release_fd, FEEDER_COMMAND_E2) ||
	    feed_records(&writers[writer_index], writer_index, V1_STAGE_END,
			 E2_STAGE_END) ||
	    send_feeder_event(witness_fd, writer_index,
			      FEEDER_EVENT_E2_DONE) ||
	    expect_feeder_command(release_fd,
				  FEEDER_COMMAND_RECOVERY_PREPARE) ||
	    send_feeder_event(witness_fd, writer_index,
			      FEEDER_EVENT_RECOVERY_READY) ||
	    expect_feeder_command(release_fd, FEEDER_COMMAND_RECOVERY_GO) ||
	    feed_records(&writers[writer_index], writer_index, E2_STAGE_END,
			 RECORDS_PER_WRITER) ||
	    send_feeder_event(witness_fd, writer_index,
			      FEEDER_EVENT_RECOVERY_DONE))
		return 1;
	close(release_fd);
	close(witness_fd);
	close(writers[writer_index].input_fd);
	return 0;
}

static int spawn_feeder(struct writer writers[WRITER_COUNT],
			unsigned int writer_index)
{
	int release_pipe[2] = { -1, -1 };
	int witness_pipe[2] = { -1, -1 };
	pid_t child;

	if (pipe2(release_pipe, O_CLOEXEC) ||
	    pipe2(witness_pipe, O_CLOEXEC)) {
		if (release_pipe[0] >= 0) {
			close(release_pipe[0]);
			close(release_pipe[1]);
		}
		return -1;
	}
	child = fork();
	if (child < 0) {
		close(release_pipe[0]);
		close(release_pipe[1]);
		close(witness_pipe[0]);
		close(witness_pipe[1]);
		return -1;
	}
	if (!child) {
		int status;

		close(release_pipe[1]);
		close(witness_pipe[0]);
		status = feeder_main(writers, writer_index, release_pipe[0],
				     witness_pipe[1]);
		_exit(status);
	}
	close(release_pipe[0]);
	close(witness_pipe[1]);
	writers[writer_index].feeder_pid = child;
	writers[writer_index].feeder_release_fd = release_pipe[1];
	writers[writer_index].feeder_witness_fd = witness_pipe[0];
	close(writers[writer_index].input_fd);
	writers[writer_index].input_fd = -1;
	return 0;
}

static int refresh_feeder(struct writer *writer)
{
	pid_t result;

	if (writer->feeder_reaped)
		return 0;
	result = waitpid(writer->feeder_pid, &writer->feeder_wait_status,
			 WNOHANG);
	if (result < 0) {
		if (errno == EINTR)
			return 1;
		return -1;
	}
	if (!result)
		return 1;
	writer->feeder_reaped = 1;
	return 0;
}

static int all_feeders_live(struct writer writers[WRITER_COUNT])
{
	unsigned int index;

	for (index = 0; index < WRITER_COUNT; index++) {
		int live = refresh_feeder(&writers[index]);

		if (live != 1)
			return 0;
	}
	return 1;
}

static int collect_feeder_witnesses(struct writer writers[WRITER_COUNT])
{
	unsigned int index;

	for (index = 0; index < WRITER_COUNT; index++) {
		if (read_all(writers[index].feeder_witness_fd,
			     &writers[index].feeder_witness_phase,
			     sizeof(writers[index].feeder_witness_phase)))
			return -1;
		if (writers[index].feeder_witness_phase !=
			    EBPFOS_FILE_MIGRATION_SNAPSHOTTING &&
		    writers[index].feeder_witness_phase !=
			    EBPFOS_FILE_MIGRATION_IMPORTING) {
			errno = EPROTO;
			return -1;
		}
	}
	return 0;
}

static int collect_feeder_events(struct writer writers[WRITER_COUNT],
				 uint32_t expected)
{
	unsigned int index;

	for (index = 0; index < WRITER_COUNT; index++) {
		struct feeder_event event;

		if (read_all(writers[index].feeder_witness_fd, &event,
			     sizeof(event)))
			return -1;
		if (event.kind != expected || event.writer != index) {
			errno = EPROTO;
			return -1;
		}
	}
	return 0;
}

static int command_feeders(struct writer writers[WRITER_COUNT],
			   uint32_t command)
{
	unsigned int index;

	for (index = 0; index < WRITER_COUNT; index++) {
		if (write_all(writers[index].feeder_release_fd, &command,
			      sizeof(command)))
			return -1;
	}
	return 0;
}

static int command_one_feeder(struct writer *writer, uint32_t command)
{
	return write_all(writer->feeder_release_fd, &command,
			 sizeof(command));
}

static int finish_feeders(struct writer writers[WRITER_COUNT])
{
	unsigned int index;
	int failed = 0;

	for (index = 0; index < WRITER_COUNT; index++) {
		if (!writers[index].feeder_reaped) {
			while (waitpid(writers[index].feeder_pid,
				       &writers[index].feeder_wait_status, 0) < 0) {
				if (errno != EINTR) {
					failed = 1;
					break;
				}
			}
			writers[index].feeder_reaped = 1;
		}
		if (!WIFEXITED(writers[index].feeder_wait_status) ||
		    WEXITSTATUS(writers[index].feeder_wait_status))
			failed = 1;
		if (writers[index].feeder_release_fd >= 0) {
			close(writers[index].feeder_release_fd);
			writers[index].feeder_release_fd = -1;
		}
		if (writers[index].feeder_witness_fd >= 0) {
			close(writers[index].feeder_witness_fd);
			writers[index].feeder_witness_fd = -1;
		}
	}
	return failed ? -1 : 0;
}

static int wait_for_writes(int control, int file, uint64_t expected,
			   struct ebpfos_ioc_file_status *status)
{
	unsigned int attempt;

	for (attempt = 0; attempt < WAIT_ATTEMPTS; attempt++) {
		if (file_status(control, file, status))
			return -1;
		if (status->write_calls == expected)
			return 0;
		if (status->write_calls > expected) {
			errno = ERANGE;
			return -1;
		}
		usleep(100);
	}
	errno = ETIMEDOUT;
	return -1;
}

static int finish_writers(struct writer writers[WRITER_COUNT])
{
	unsigned int index;
	int failed = 0;

	for (index = 0; index < WRITER_COUNT; index++) {
		if (writers[index].input_fd >= 0) {
			close(writers[index].input_fd);
			writers[index].input_fd = -1;
		}
	}
	for (index = 0; index < WRITER_COUNT; index++) {
		if (!writers[index].pid || writers[index].reaped)
			continue;
		while (waitpid(writers[index].pid, &writers[index].wait_status, 0) <
		       0) {
			if (errno != EINTR) {
				failed = 1;
				break;
			}
		}
		writers[index].reaped = 1;
	}
	for (index = 0; index < WRITER_COUNT; index++) {
		if (!writers[index].pid || !writers[index].reaped ||
		    !WIFEXITED(writers[index].wait_status) ||
		    WEXITSTATUS(writers[index].wait_status))
			failed = 1;
	}
	return failed ? -1 : 0;
}

static void kill_feeders(struct writer writers[WRITER_COUNT])
{
	unsigned int index;

	for (index = 0; index < WRITER_COUNT; index++) {
		if (writers[index].feeder_release_fd >= 0) {
			close(writers[index].feeder_release_fd);
			writers[index].feeder_release_fd = -1;
		}
		if (writers[index].feeder_witness_fd >= 0) {
			close(writers[index].feeder_witness_fd);
			writers[index].feeder_witness_fd = -1;
		}
		if (writers[index].feeder_pid > 0 &&
		    !writers[index].feeder_reaped)
			kill(writers[index].feeder_pid, SIGKILL);
	}
	for (index = 0; index < WRITER_COUNT; index++) {
		if (writers[index].feeder_pid > 0 &&
		    !writers[index].feeder_reaped)
			while (waitpid(writers[index].feeder_pid, NULL, 0) < 0 &&
			       errno == EINTR)
				;
		writers[index].feeder_reaped = 1;
	}
}

static void kill_writers(struct writer writers[WRITER_COUNT])
{
	unsigned int index;

	for (index = 0; index < WRITER_COUNT; index++) {
		if (writers[index].input_fd >= 0) {
			close(writers[index].input_fd);
			writers[index].input_fd = -1;
		}
		if (writers[index].pid > 0 && !writers[index].reaped)
			kill(writers[index].pid, SIGKILL);
	}
	for (index = 0; index < WRITER_COUNT; index++) {
		if (writers[index].pid > 0 && !writers[index].reaped)
			for (;;) {
				int status;
				pid_t result = waitpid(writers[index].pid, &status,
						       __WALL);

				if (result < 0 && errno == EINTR)
					continue;
				if (result < 0 || WIFEXITED(status) ||
				    WIFSIGNALED(status))
					break;
				if (WIFSTOPPED(status))
					(void)ptrace(PTRACE_CONT,
						     writers[index].pid, NULL,
						     (void *)(uintptr_t)SIGKILL);
			}
		writers[index].traced = 0;
		writers[index].reaped = 1;
	}
}

static int parse_eight_digits(const unsigned char *digits,
			      unsigned int *value)
{
	unsigned int result = 0;
	unsigned int index;

	for (index = 0; index < 8U; index++) {
		if (digits[index] < '0' || digits[index] > '9')
			return -1;
		result = result * 10U + (unsigned int)(digits[index] - '0');
	}
	*value = result;
	return 0;
}

static int verify_record_model(const unsigned char *observed,
			       const unsigned char prefix[PREFIX_SIZE],
			       unsigned int records_per_writer)
{
	unsigned char candidate[RECORD_SIZE];
	unsigned char seen[WRITER_COUNT][RECORDS_PER_WRITER];
	unsigned int next_local[WRITER_COUNT] = {};
	unsigned int total = WRITER_COUNT * records_per_writer;
	unsigned int slot;

	if (records_per_writer > RECORDS_PER_WRITER)
		return -1;

	if (memcmp(observed, prefix, PREFIX_SIZE)) {
		fprintf(stderr, "streaming prefix changed\n");
		return -1;
	}
	memset(seen, 0, sizeof(seen));
	for (slot = 0; slot < total; slot++) {
		const unsigned char *record =
			observed + PREFIX_SIZE + (size_t)slot * RECORD_SIZE;
		unsigned int unique;
		unsigned int writer_index;
		unsigned int local;

		if (record[0] != 'E' || record[1] < '0' ||
		    record[1] >= '0' + WRITER_COUNT || record[2] != ':' ||
		    record[11] != ':' || record[20] != ':' ||
		    record[RECORD_SIZE - 1U] != '\n' ||
		    parse_eight_digits(record + 3U, &unique) ||
		    parse_eight_digits(record + 12U, &local)) {
			fprintf(stderr, "malformed streaming record at slot %u\n",
				slot);
			return -1;
		}
		writer_index = (unsigned int)(record[1] - '0');
		if (local >= records_per_writer ||
		    unique != writer_index * RECORDS_PER_WRITER + local ||
		    seen[writer_index][local] ||
		    local != next_local[writer_index] ||
		    make_record(candidate, writer_index, local) ||
		    memcmp(record, candidate, RECORD_SIZE)) {
			fprintf(stderr,
				"streaming record model mismatch slot=%u writer=%u local=%u\n",
				slot, writer_index, local);
			return -1;
		}
		seen[writer_index][local] = 1;
		next_local[writer_index]++;
	}
	for (slot = 0; slot < WRITER_COUNT; slot++) {
		if (next_local[slot] != records_per_writer) {
			fprintf(stderr, "writer %u record count mismatch\n", slot);
			return -1;
		}
	}
	return 0;
}

#ifndef EBPFOS_SIGNED_FAULT_TEST
static int read_v1_map(int map_fd, unsigned char *observed,
		       size_t expected_size, uint64_t expected_last_write)
{
	union v1_value_oracle value;
	size_t offset;
	uint32_t key;

	key = 0;
	if (ebpfos_map_lookup(map_fd, &key, &value)) {
		perror("lookup streaming V1 metadata");
		return -1;
	}
	if (value.meta.magic != V1_META_MAGIC ||
	    value.meta.schema_hash != EBPFOS_FILE_SCHEMA_V1 ||
	    !value.meta.generation || value.meta.phase != V1_PHASE_ACTIVE ||
	    value.meta.logical_size != expected_size ||
	    value.meta.import_target != expected_size ||
	    value.meta.imported != expected_size ||
	    value.meta.last_sequence != expected_last_write) {
		fprintf(stderr, "streaming V1 metadata oracle mismatch\n");
		return -1;
	}
	for (offset = 0; offset < expected_size; offset += V1_BLOCK_SIZE) {
		size_t count = expected_size - offset;

		if (count > V1_BLOCK_SIZE)
			count = V1_BLOCK_SIZE;
		key = 1U + (uint32_t)(offset / V1_BLOCK_SIZE);
		if (ebpfos_map_lookup(map_fd, &key, &value)) {
			perror("lookup streaming V1 data block");
			return -1;
		}
		memcpy(observed + offset, value.bytes, count);
	}
	return 0;
}
#endif

static int read_v2_map(int map_fd, unsigned char *observed,
		       size_t expected_size, uint64_t expected_last_write)
{
	union v2_value_oracle value;
	uint64_t generation;
	size_t offset;
	uint32_t key = 0;

	if (ebpfos_map_lookup(map_fd, &key, &value)) {
		perror("lookup V2 metadata");
		return -1;
	}
	generation = value.meta.generation;
	if (value.meta.magic != V2_META_MAGIC ||
	    value.meta.schema_hash != EBPFOS_FILE_SCHEMA_V2 || !generation ||
	    value.meta.last_sequence != expected_last_write ||
	    value.meta.phase != V2_PHASE_ACTIVE ||
	    value.meta.logical_size != expected_size ||
	    value.meta.import_target != expected_size ||
	    value.meta.imported != expected_size) {
		fprintf(stderr,
			"V2 metadata mismatch size=%llu sequence=%llu generation=%llu\n",
			(unsigned long long)value.meta.logical_size,
			(unsigned long long)value.meta.last_sequence,
			(unsigned long long)generation);
		return -1;
	}
	for (offset = 0; offset < expected_size; offset += V2_EXTENT_SIZE) {
		size_t used = expected_size - offset;

		if (used > V2_EXTENT_SIZE)
			used = V2_EXTENT_SIZE;
		key = 1U + (uint32_t)(offset / V2_EXTENT_SIZE);
		if (ebpfos_map_lookup(map_fd, &key, &value)) {
			perror("lookup V2 data extent");
			return -1;
		}
		if (value.extent.logical_offset != offset ||
		    value.extent.used != used ||
		    value.extent.kind != V2_EXTENT_DATA ||
		    !value.extent.generation ||
		    value.extent.generation > generation ||
		    value.extent.checksum !=
			digest_bytes(value.extent.bytes, used)) {
			fprintf(stderr, "V2 raw extent mismatch key=%u\n", key);
			return -1;
		}
		memcpy(observed + offset, value.extent.bytes, used);
	}
	return 0;
}

static int verify_v2_map(int map_fd, const unsigned char *expected,
			 size_t expected_size, uint64_t expected_last_write)
{
	unsigned char *observed;
	int failed = -1;

	observed = malloc(expected_size ? expected_size : 1U);
	if (!observed)
		return -1;
	if (read_v2_map(map_fd, observed, expected_size,
			expected_last_write))
		goto out;
	if (memcmp(observed, expected, expected_size)) {
		fprintf(stderr, "V2 raw map/application-history mismatch\n");
		goto out;
	}
	failed = 0;
out:
	free(observed);
	return failed;
}

#ifdef EBPFOS_SIGNED_FAULT_TEST
static int verify_split_v2_map(int map_fd, const unsigned char *expected,
			       size_t expected_size,
			       uint64_t expected_last_write)
{
	union split_v2_value_oracle value;
	unsigned char *observed;
	uint64_t generation;
	size_t offset;
	uint32_t key = 0;
	int failed = -1;

	observed = malloc(expected_size ? expected_size : 1U);
	if (!observed)
		return -1;
	if (ebpfos_map_lookup(map_fd, &key, &value)) {
		perror("lookup split-v2 metadata");
		goto out;
	}
	generation = value.meta.generation;
	if (value.meta.magic != EBPFOS_SPLIT_V2_META_MAGIC ||
	    value.meta.schema_hash != EBPFOS_STATE_ADAPTER_SPLIT_V2_SCHEMA ||
	    !generation || value.meta.last_sequence != expected_last_write ||
	    value.meta.phase != EBPFOS_SPLIT_V2_PHASE_ACTIVE ||
	    value.meta.logical_size != expected_size ||
	    value.meta.import_target != expected_size ||
	    value.meta.imported != expected_size) {
		fprintf(stderr,
			"split-v2 metadata mismatch size=%llu sequence=%llu generation=%llu\n",
			(unsigned long long)value.meta.logical_size,
			(unsigned long long)value.meta.last_sequence,
			(unsigned long long)generation);
		goto out;
	}
	for (offset = 0; offset < expected_size;
	     offset += EBPFOS_SPLIT_V2_EXTENT_SIZE) {
		size_t used = expected_size - offset;

		if (used > EBPFOS_SPLIT_V2_EXTENT_SIZE)
			used = EBPFOS_SPLIT_V2_EXTENT_SIZE;
		key = 1U + (uint32_t)(offset / EBPFOS_SPLIT_V2_EXTENT_SIZE);
		if (ebpfos_map_lookup(map_fd, &key, &value)) {
			perror("lookup split-v2 data extent");
			goto out;
		}
		if (value.extent.logical_offset != offset ||
		    value.extent.used != used ||
		    value.extent.kind != EBPFOS_SPLIT_V2_EXTENT_DATA ||
		    !value.extent.generation ||
		    value.extent.generation > generation ||
		    value.extent.checksum !=
			digest_bytes(value.extent.bytes, used)) {
			fprintf(stderr, "split-v2 raw extent mismatch key=%u\n", key);
			goto out;
		}
		memcpy(observed + offset, value.extent.bytes, used);
	}
	if (memcmp(observed, expected, expected_size)) {
		fprintf(stderr,
			"split-v2 raw map/application-history mismatch\n");
		goto out;
	}
	failed = 0;
out:
	free(observed);
	return failed;
}

static int bytes_all_zero(const unsigned char *bytes, size_t size)
{
	size_t index;

	for (index = 0; index < size; index++)
		if (bytes[index])
			return 0;
	return 1;
}

static int verify_split_v2_virgin_map(int map_fd)
{
	union split_v2_value_oracle value;
	uint32_t key;

	for (key = 0; key < EBPFOS_SPLIT_V2_MAP_ENTRIES; key++) {
		if (ebpfos_map_lookup(map_fd, &key, &value)) {
			perror("lookup split-v2 virgin raw value");
			return -1;
		}
		if (!bytes_all_zero(value.bytes, sizeof(value.bytes))) {
			fprintf(stderr,
				"split-v2 target was not virgin at key=%u\n", key);
			return -1;
		}
	}
	return 0;
}

static int verify_split_v2_first_chunk(int map_fd,
				       const unsigned char *expected,
				       size_t expected_size,
				       uint64_t expected_frontier)
{
	union split_v2_value_oracle value;
	struct split_v2_meta_oracle meta;
	uint32_t key = 0;

	if (expected_size < EBPFOS_FILE_BPF_DATA_SIZE) {
		errno = EINVAL;
		return -1;
	}
	if (ebpfos_map_lookup(map_fd, &key, &value)) {
		perror("lookup split-v2 partial metadata");
		return -1;
	}
	meta = value.meta;
	if (meta.magic != EBPFOS_SPLIT_V2_META_MAGIC ||
	    meta.schema_hash != EBPFOS_STATE_ADAPTER_SPLIT_V2_SCHEMA ||
	    meta.generation != 2U ||
	    meta.last_sequence != expected_frontier ||
	    meta.phase != EBPFOS_SPLIT_V2_PHASE_IMPORTING ||
	    meta.logical_size || meta.import_target != expected_size ||
	    meta.imported != EBPFOS_FILE_BPF_DATA_SIZE) {
		fprintf(stderr,
			"split-v2 partial metadata mismatch phase=%llu imported=%llu generation=%llu\n",
			(unsigned long long)meta.phase,
			(unsigned long long)meta.imported,
			(unsigned long long)meta.generation);
		return -1;
	}
	key = 1U;
	if (ebpfos_map_lookup(map_fd, &key, &value)) {
		perror("lookup split-v2 partial first extent");
		return -1;
	}
	if (value.extent.logical_offset ||
	    value.extent.checksum !=
		digest_bytes(expected, EBPFOS_FILE_BPF_DATA_SIZE) ||
	    value.extent.generation != meta.generation ||
	    value.extent.used != EBPFOS_FILE_BPF_DATA_SIZE ||
	    value.extent.kind != EBPFOS_SPLIT_V2_EXTENT_DATA ||
	    memcmp(value.extent.bytes, expected, EBPFOS_FILE_BPF_DATA_SIZE) ||
	    !bytes_all_zero(value.extent.bytes + EBPFOS_FILE_BPF_DATA_SIZE,
			    EBPFOS_SPLIT_V2_EXTENT_SIZE -
				EBPFOS_FILE_BPF_DATA_SIZE)) {
		fprintf(stderr, "split-v2 partial first extent mismatch\n");
		return -1;
	}
	for (key = 2U; key < EBPFOS_SPLIT_V2_MAP_ENTRIES; key++) {
		if (ebpfos_map_lookup(map_fd, &key, &value)) {
			perror("lookup split-v2 untouched raw value");
			return -1;
		}
		if (!bytes_all_zero(value.bytes, sizeof(value.bytes))) {
			fprintf(stderr,
				"split-v2 partial target mutated extra key=%u\n",
				key);
			return -1;
		}
	}
	return 0;
}
#endif

static int read_v2_forensic(int map_fd,
			    struct v2_forensic_oracle *forensic)
{
	union v2_value_oracle value;
	uint32_t key = V2_FORENSIC_KEY;

	if (ebpfos_map_lookup(map_fd, &key, &value)) {
		perror("lookup V2 forensic element");
		return -1;
	}
	*forensic = value.forensic;
	return 0;
}

#ifndef EBPFOS_SIGNED_FAULT_TEST
static int load_v2_provider(int faulting, uint64_t fault_ordinal,
			    int *map_out, int *prog_out)
{
	const char *path = faulting ? fault_provider_path : v2_provider_path;
	const char *section = faulting ? fault_provider_section :
		v2_provider_section;
	const char *symbol = faulting ? fault_provider_map_symbol :
		v2_provider_map_symbol;
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_PROVIDER,
		.map_symbol = symbol,
		.map_fd = -1,
	};
	union v2_value_oracle value = {};
	uint32_t key = V2_FORENSIC_KEY;
	int map_fd;
	int prog_fd;

	map_fd = ebpfos_create_array_map(EBPFOS_FILE_V2_KEY_SIZE,
					 EBPFOS_FILE_V2_VALUE_SIZE,
					 EBPFOS_FILE_V2_MAX_ENTRIES, 0);
	if (map_fd < 0)
		return -1;
	if (faulting) {
		value.forensic.config_magic = V2_FORENSIC_CONFIG_MAGIC;
		value.forensic.config_version = V2_FORENSIC_CONFIG_VERSION;
		value.forensic.fault_ordinal = fault_ordinal;
		if (ebpfos_map_update(map_fd, &key, &value, BPF_ANY)) {
			perror("initialize E3 forensic element");
			close(map_fd);
			return -1;
		}
	}
	if (ebpfos_map_freeze(map_fd)) {
		perror("freeze V2 provider map");
		close(map_fd);
		return -1;
	}
	opts.map_fd = map_fd;
	prog_fd = ebpfos_load_program(path, section, &opts);
	if (prog_fd < 0) {
		close(map_fd);
		return -1;
	}
	*map_out = map_fd;
	*prog_out = prog_fd;
	return 0;
}
#endif

static int recovery_status(int control, int file, uint64_t route_id,
			   struct ebpfos_ioc_file_recovery_status *status)
{
	memset(status, 0, sizeof(*status));
	status->file_fd = file;
	status->expected_route_id = route_id;
	return ioctl(control, EBPFOS_IOC_FILE_RECOVERY_STATUS, status);
}

static int stable_route_identity(const struct ebpfos_ioc_file_status *before,
				 const struct ebpfos_ioc_file_status *after)
{
	return before->route_id == after->route_id &&
	       before->file_cookie == after->file_cookie &&
	       before->inode_number == after->inode_number &&
	       before->device == after->device &&
	       before->inode_mode == after->inode_mode &&
	       before->inode_uid == after->inode_uid &&
	       before->inode_gid == after->inode_gid &&
	       before->file_flags == after->file_flags &&
	       before->file_mode == after->file_mode &&
	       before->file_cred_uid == after->file_cred_uid &&
	       before->file_cred_gid == after->file_cred_gid;
}

#ifdef EBPFOS_SIGNED_FAULT_TEST
static void private_conversion_request(
	struct ebpfos_ioc_file_split_private_convert_experimental *request,
	int file, int adapter_fd,
	const struct ebpfos_admitted_component *reader,
	const struct ebpfos_admitted_component *writer, uint64_t route_id,
	uint64_t graph_epoch, uint64_t frontier, uint64_t visible_size,
	uint32_t flags)
{
	memset(request, 0, sizeof(*request));
	request->file_fd = file;
	request->adapter_fd = adapter_fd;
	request->reader_admission_fd = reader->admission_fd;
	request->writer_admission_fd = writer->admission_fd;
	request->flags = flags;
	request->expected_route_id = route_id;
	request->expected_graph_epoch = graph_epoch;
	request->expected_frontier = frontier;
	request->expected_visible_size = visible_size;
}

static int private_conversion_gate_reopened(int control, int file,
					    uint64_t route_id,
					    uint64_t graph_epoch,
					    uint64_t frontier,
					    uint64_t visible_size)
{
	struct ebpfos_ioc_file_split_control_experimental status = {
		.file_fd = file,
		.operation = EBPFOS_FILE_SPLIT_CONTROL_STATUS,
		.expected_route_id = route_id,
		.expected_graph_epoch = graph_epoch,
		.expected_reader_frontier = frontier,
		.expected_writer_frontier = frontier,
	};

	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_CONTROL_EXPERIMENTAL,
		  &status))
		return -1;
	if (status.route_id != route_id || status.graph_epoch != graph_epoch ||
	    status.reader_frontier != frontier ||
	    status.writer_frontier != frontier ||
	    status.visible_size != visible_size || status.pending_sequence ||
	    status.pending_size || status.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    status.admission_gate != EBPFOS_FILE_ADMISSION_BPF_OPEN ||
	    status.repair_pending || status.replay_fault_armed) {
		errno = EUCLEAN;
		return -1;
	}
	return 0;
}

static void split_hot_publish_request(
	struct ebpfos_ioc_file_split_hot_publish_experimental *request,
	int file, int adapter_fd,
	const struct ebpfos_admitted_component *source_reader,
	const struct ebpfos_admitted_component *source_writer,
	const struct ebpfos_admitted_component *target_reader,
	const struct ebpfos_admitted_component *target_writer,
	const struct ebpfos_admitted_state_adapter *adapter, uint64_t route_id,
	uint64_t graph_epoch, uint64_t minimum_frontier,
	uint64_t minimum_visible_size, uint32_t flags)
{
	memset(request, 0, sizeof(*request));
	request->file_fd = file;
	request->adapter_fd = adapter_fd;
	request->reader_admission_fd = target_reader->admission_fd;
	request->writer_admission_fd = target_writer->admission_fd;
	request->flags = flags;
	request->expected_route_id = route_id;
	request->expected_graph_epoch = graph_epoch;
	request->minimum_frontier = minimum_frontier;
	request->minimum_visible_size = minimum_visible_size;
	request->expected_target_epoch = graph_epoch + 1U;
	request->expected_source_reader_prog_id = source_reader->prog_id;
	request->expected_source_reader_map_id = source_reader->map_id;
	request->expected_source_writer_prog_id = source_writer->prog_id;
	request->expected_source_writer_map_id = source_writer->map_id;
	request->expected_reader_grant_id = target_reader->grant_id;
	request->expected_writer_grant_id = target_writer->grant_id;
	request->expected_reader_prog_id = target_reader->prog_id;
	request->expected_reader_map_id = target_reader->map_id;
	request->expected_writer_prog_id = target_writer->prog_id;
	request->expected_writer_map_id = target_writer->map_id;
	memcpy(request->expected_adapter_content_digest,
	       adapter->content_digest,
	       sizeof(request->expected_adapter_content_digest));
	memcpy(request->expected_source_reader_content_digest,
	       source_reader->content_digest,
	       sizeof(request->expected_source_reader_content_digest));
	memcpy(request->expected_source_writer_content_digest,
	       source_writer->content_digest,
	       sizeof(request->expected_source_writer_content_digest));
	memcpy(request->expected_reader_content_digest,
	       target_reader->content_digest,
	       sizeof(request->expected_reader_content_digest));
	memcpy(request->expected_writer_content_digest,
	       target_writer->content_digest,
	       sizeof(request->expected_writer_content_digest));
}

static int split_control_status(
	int control, int file, uint64_t route_id, uint64_t graph_epoch,
	uint64_t frontier,
	struct ebpfos_ioc_file_split_control_experimental *status)
{
	memset(status, 0, sizeof(*status));
	status->file_fd = file;
	status->operation = EBPFOS_FILE_SPLIT_CONTROL_STATUS;
	status->expected_route_id = route_id;
	status->expected_graph_epoch = graph_epoch;
	status->expected_reader_frontier = frontier;
	status->expected_writer_frontier = frontier;
	return ioctl(control, EBPFOS_IOC_FILE_SPLIT_CONTROL_EXPERIMENTAL,
		     status);
}

static void checkpoint_restore_request(
	struct ebpfos_ioc_file_checkpoint_experimental *restore,
	const struct ebpfos_ioc_file_checkpoint_experimental *checkpoint,
	const struct ebpfos_admitted_component *reader,
	const struct ebpfos_admitted_component *writer, uint32_t flags)
{
	*restore = *checkpoint;
	restore->operation = EBPFOS_FILE_CHECKPOINT_RESTORE;
	restore->flags = flags;
	restore->reader_admission_fd = reader->admission_fd;
	restore->writer_admission_fd = writer->admission_fd;
	restore->reader_provider_id = 0;
	restore->writer_provider_id = 0;
	restore->reader_prog_id = 0;
	restore->reader_map_id = 0;
	restore->writer_prog_id = 0;
	restore->writer_map_id = 0;
	restore->route_state = 0;
	restore->admission_gate = 0;
	restore->checkpointed = 0;
	restore->reserved1 = 0;
	restore->graph_epoch = 0;
	restore->restore_generation = 0;
}

static int checkpoint_dormant_fds(
	const char *stage, int control, int file,
	const struct writer writers[WRITER_COUNT],
	const struct ebpfos_ioc_file_status *expected,
	const unsigned char record[RECORD_SIZE],
	struct ebpfos_ioc_file_status *observed)
{
	unsigned char scratch[RECORD_SIZE];
	unsigned int index;

	errno = 0;
	if (pread(file, scratch, sizeof(scratch), 0) != -1 ||
	    errno != ESHUTDOWN) {
		fprintf(stderr, "%s parent read did not remain closed errno=%d\n",
			stage, errno);
		return -1;
	}
	errno = 0;
	if (write(file, record, RECORD_SIZE) != -1 || errno != ESHUTDOWN) {
		fprintf(stderr, "%s parent append did not remain closed errno=%d\n",
			stage, errno);
		return -1;
	}
	for (index = 0; index < WRITER_COUNT; index++) {
		errno = 0;
		if (write(writers[index].file_fd, record, RECORD_SIZE) != -1 ||
		    errno != ESHUTDOWN) {
			fprintf(stderr,
				"%s writer %u did not remain closed errno=%d\n",
				stage, index, errno);
			return -1;
		}
	}
	if (file_status(control, file, observed) ||
	    observed->provider_id != expected->provider_id ||
	    observed->epoch != expected->epoch ||
	    observed->visible_size != expected->visible_size ||
	    observed->native_backing_size != expected->native_backing_size ||
	    observed->snapshot_size != expected->snapshot_size ||
	    observed->snapshot_digest != expected->snapshot_digest ||
	    observed->last_sequence != expected->last_sequence ||
	    observed->read_calls != expected->read_calls ||
	    observed->write_calls != expected->write_calls ||
	    observed->read_bytes != expected->read_bytes ||
	    observed->write_bytes != expected->write_bytes ||
	    observed->native_read_body_calls !=
		    expected->native_read_body_calls ||
	    observed->native_write_body_calls !=
		    expected->native_write_body_calls ||
	    observed->route_state != expected->route_state ||
	    observed->provider_kind != expected->provider_kind ||
	    observed->active_schema_hash != expected->active_schema_hash ||
	    observed->fault_count != expected->fault_count ||
	    observed->active_prog_id || observed->active_map_id ||
	    observed->migration_txn_id != expected->migration_txn_id ||
	    observed->candidate_provider_id != expected->candidate_provider_id ||
	    observed->migration_phase != expected->migration_phase ||
	    observed->candidate_ready != expected->candidate_ready ||
	    observed->native_retired != expected->native_retired ||
	    !stable_route_identity(expected, observed)) {
		fprintf(stderr, "%s dormant abstract-state oracle mismatch errno=%d\n",
			stage, errno);
		fprintf(stderr,
			"DORMANT_STATUS provider=%llu/%llu epoch=%llu/%llu "
			"visible=%llu/%llu backing=%llu/%llu snapshot=%llu/%llu "
			"snapshot_digest=%016llx/%016llx sequence=%llu/%llu "
			"calls=%llu,%llu/%llu,%llu bytes=%llu,%llu/%llu,%llu "
			"native=%llu,%llu/%llu,%llu state=%u/%u kind=%u/%u "
			"schema=%016llx/%016llx fault=%llu/%llu active=%u,%u/%u,%u "
			"migration=%llu,%llu,%u,%u/%llu,%llu,%u,%u "
			"retired=%u/%u identity=%d\n",
			(unsigned long long)observed->provider_id,
			(unsigned long long)expected->provider_id,
			(unsigned long long)observed->epoch,
			(unsigned long long)expected->epoch,
			(unsigned long long)observed->visible_size,
			(unsigned long long)expected->visible_size,
			(unsigned long long)observed->native_backing_size,
			(unsigned long long)expected->native_backing_size,
			(unsigned long long)observed->snapshot_size,
			(unsigned long long)expected->snapshot_size,
			(unsigned long long)observed->snapshot_digest,
			(unsigned long long)expected->snapshot_digest,
			(unsigned long long)observed->last_sequence,
			(unsigned long long)expected->last_sequence,
			(unsigned long long)observed->read_calls,
			(unsigned long long)observed->write_calls,
			(unsigned long long)expected->read_calls,
			(unsigned long long)expected->write_calls,
			(unsigned long long)observed->read_bytes,
			(unsigned long long)observed->write_bytes,
			(unsigned long long)expected->read_bytes,
			(unsigned long long)expected->write_bytes,
			(unsigned long long)observed->native_read_body_calls,
			(unsigned long long)observed->native_write_body_calls,
			(unsigned long long)expected->native_read_body_calls,
			(unsigned long long)expected->native_write_body_calls,
			observed->route_state, expected->route_state,
			observed->provider_kind, expected->provider_kind,
			(unsigned long long)observed->active_schema_hash,
			(unsigned long long)expected->active_schema_hash,
			(unsigned long long)observed->fault_count,
			(unsigned long long)expected->fault_count,
			observed->active_prog_id, observed->active_map_id,
			expected->active_prog_id, expected->active_map_id,
			(unsigned long long)observed->migration_txn_id,
			(unsigned long long)observed->candidate_provider_id,
			observed->migration_phase, observed->candidate_ready,
			(unsigned long long)expected->migration_txn_id,
			(unsigned long long)expected->candidate_provider_id,
			expected->migration_phase, expected->candidate_ready,
			observed->native_retired, expected->native_retired,
			stable_route_identity(expected, observed));
		return -1;
	}
	return 0;
}
#endif

int main(void)
{
#ifndef EBPFOS_SIGNED_FAULT_TEST
	struct ebpfos_program_load_opts load_opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_PROVIDER,
		.map_symbol = provider_map_symbol,
		.map_fd = -1,
	};
#endif
	struct ebpfos_ioc_file_replace_begin begin = {
		.file_fd = -1,
		.prog_fd = -1,
		.map_fd = -1,
	};
	struct ebpfos_ioc_file_replace_end end = { .file_fd = -1 };
#ifndef EBPFOS_SIGNED_FAULT_TEST
	struct ebpfos_ioc_file_replace_begin v2_begin = {
		.file_fd = -1,
		.prog_fd = -1,
		.map_fd = -1,
	};
	struct ebpfos_ioc_file_replace_end v2_end = { .file_fd = -1 };
#endif
	struct ebpfos_ioc_file_recovery_begin recovery_begin = {
		.file_fd = -1,
		.e3_prog_fd = -1,
		.e3_map_fd = -1,
		.e4_prog_fd = -1,
		.e4_map_fd = -1,
	};
	struct ebpfos_ioc_file_recovery_end recovery_end = { .file_fd = -1 };
#ifdef EBPFOS_SIGNED_FAULT_TEST
	struct ebpfos_ioc_file_replace_begin_v2 signed_begin = {
		.file_fd = -1,
		.admission_fd = -1,
	};
	struct ebpfos_ioc_file_recovery_begin_v2 signed_recovery_begin = {
		.file_fd = -1,
		.e3_admission_fd = -1,
		.e4_admission_fd = -1,
	};
	struct ebpfos_ioc_file_recovery_arm_v2 signed_recovery_arm = {
		.file_fd = -1,
	};
	struct ebpfos_package_expectation package_expectation = {
		.profile = EBPFOS_ADMISSION_PROFILE,
		.realm_id = EBPFOS_ADMISSION_REALM,
		.root_bundle_id = EBPFOS_ADMISSION_ROOT,
		.kernel_abi_sha256 = EBPFOS_ADMISSION_KERNEL_ABI,
	};
	struct ebpfos_package *admission_package = NULL;
	struct ebpfos_prepared_state_adapter *prepared_state_adapter = NULL;
	struct ebpfos_admitted_state_adapter state_adapter = {
		.adapter_fd = -1,
	};
	struct ebpfos_admitted_component e2_component = {
		.admission_fd = -1, .prog_fd = -1, .map_fd = -1,
	};
	struct ebpfos_admitted_component e3_component = {
		.admission_fd = -1, .prog_fd = -1, .map_fd = -1,
	};
	struct ebpfos_admitted_component e4_component = {
		.admission_fd = -1, .prog_fd = -1, .map_fd = -1,
	};
	struct ebpfos_admitted_component split_reader_component = {
		.admission_fd = -1, .prog_fd = -1, .map_fd = -1,
	};
	struct ebpfos_admitted_component split_writer_component = {
		.admission_fd = -1, .prog_fd = -1, .map_fd = -1,
	};
	struct ebpfos_admitted_component target_reader_component = {
		.admission_fd = -1, .prog_fd = -1, .map_fd = -1,
	};
	struct ebpfos_admitted_component target_writer_component = {
		.admission_fd = -1, .prog_fd = -1, .map_fd = -1,
	};
	struct ebpfos_admitted_component writer_fail_target_reader_component = {
		.admission_fd = -1, .prog_fd = -1, .map_fd = -1,
	};
	struct ebpfos_admitted_component writer_fail_target_writer_component = {
		.admission_fd = -1, .prog_fd = -1, .map_fd = -1,
	};
	struct ebpfos_admitted_component converted_target_reader_component = {
		.admission_fd = -1, .prog_fd = -1, .map_fd = -1,
	};
	struct ebpfos_admitted_component converted_target_writer_component = {
		.admission_fd = -1, .prog_fd = -1, .map_fd = -1,
	};
	struct ebpfos_admitted_component hot_fail_reader_component = {
		.admission_fd = -1, .prog_fd = -1, .map_fd = -1,
	};
	struct ebpfos_admitted_component hot_fail_writer_component = {
		.admission_fd = -1, .prog_fd = -1, .map_fd = -1,
	};
	struct ebpfos_admitted_component convert_copyout_reader_component = {
		.admission_fd = -1, .prog_fd = -1, .map_fd = -1,
	};
	struct ebpfos_admitted_component convert_copyout_writer_component = {
		.admission_fd = -1, .prog_fd = -1, .map_fd = -1,
	};
	struct ebpfos_admitted_component restore_reader_component = {
		.admission_fd = -1, .prog_fd = -1, .map_fd = -1,
	};
	struct ebpfos_admitted_component restore_writer_component = {
		.admission_fd = -1, .prog_fd = -1, .map_fd = -1,
	};
	struct ebpfos_admitted_component import_fail_reader_component = {
		.admission_fd = -1, .prog_fd = -1, .map_fd = -1,
	};
	struct ebpfos_admitted_component import_fail_writer_component = {
		.admission_fd = -1, .prog_fd = -1, .map_fd = -1,
	};
	struct ebpfos_admitted_component copyout_fail_reader_component = {
		.admission_fd = -1, .prog_fd = -1, .map_fd = -1,
	};
	struct ebpfos_admitted_component copyout_fail_writer_component = {
		.admission_fd = -1, .prog_fd = -1, .map_fd = -1,
	};
	struct ebpfos_ioc_policy_status policy_g1;
	struct ebpfos_ioc_policy_status policy_g2;
	struct ebpfos_ioc_file_admission_status native_admission;
	struct ebpfos_ioc_file_admission_status e2_admission;
	struct ebpfos_ioc_file_admission_status e2_after_g2;
	struct ebpfos_ioc_file_admission_status e3_admission;
	struct ebpfos_ioc_file_admission_status e4_admission;
	struct ebpfos_ioc_admission_info e2_info;
	struct ebpfos_ioc_admission_info e3_info;
	struct ebpfos_ioc_admission_info e4_info;
	struct ebpfos_ioc_admission_info split_reader_info;
	struct ebpfos_ioc_admission_info split_writer_info;
	struct ebpfos_ioc_admission_info split_reader_consumed_info;
	struct ebpfos_ioc_admission_info split_writer_consumed_info;
	struct ebpfos_ioc_admission_info target_reader_info;
	struct ebpfos_ioc_admission_info target_writer_info;
	struct ebpfos_ioc_admission_info target_reader_after_info;
	struct ebpfos_ioc_admission_info target_writer_after_info;
	struct ebpfos_ioc_admission_info convert_reader_fail_reader_info;
	struct ebpfos_ioc_admission_info convert_reader_fail_writer_info;
	struct ebpfos_ioc_admission_info convert_writer_fail_reader_info;
	struct ebpfos_ioc_admission_info convert_writer_fail_writer_info;
	struct ebpfos_ioc_admission_info converted_reader_info;
	struct ebpfos_ioc_admission_info converted_writer_info;
	struct ebpfos_ioc_admission_info hot_fail_reader_info;
	struct ebpfos_ioc_admission_info hot_fail_writer_info;
	struct ebpfos_ioc_admission_info convert_copyout_reader_info;
	struct ebpfos_ioc_admission_info convert_copyout_writer_info;
	struct ebpfos_ioc_state_adapter_seal state_adapter_request;
	struct ebpfos_ioc_state_adapter_info state_adapter_info = {
		.adapter_fd = -1,
	};
	struct ebpfos_ioc_state_adapter_target_pair_experimental target_pair = {
		.adapter_fd = -1,
		.reader_admission_fd = -1,
		.writer_admission_fd = -1,
	};
	struct ebpfos_ioc_state_adapter_target_pair_experimental
		target_pair_swapped = {
			.adapter_fd = -1,
			.reader_admission_fd = -1,
			.writer_admission_fd = -1,
		};
	struct ebpfos_ioc_file_split_private_convert_experimental
		convert_reader_fail = {
			.file_fd = -1,
			.adapter_fd = -1,
			.reader_admission_fd = -1,
			.writer_admission_fd = -1,
		};
	struct ebpfos_ioc_file_split_private_convert_experimental
		convert_writer_fail = {
			.file_fd = -1,
			.adapter_fd = -1,
			.reader_admission_fd = -1,
			.writer_admission_fd = -1,
		};
	struct ebpfos_ioc_file_split_private_convert_experimental
		private_conversion = {
			.file_fd = -1,
			.adapter_fd = -1,
			.reader_admission_fd = -1,
			.writer_admission_fd = -1,
		};
	struct ebpfos_ioc_file_split_private_convert_experimental
		hot_fail_conversion = {
			.file_fd = -1,
			.adapter_fd = -1,
			.reader_admission_fd = -1,
			.writer_admission_fd = -1,
		};
	struct ebpfos_ioc_file_split_hot_publish_experimental hot_fail_publish = {
		.file_fd = -1,
		.adapter_fd = -1,
		.reader_admission_fd = -1,
		.writer_admission_fd = -1,
	};
	struct ebpfos_ioc_file_split_hot_publish_experimental hot_publish = {
		.file_fd = -1,
		.adapter_fd = -1,
		.reader_admission_fd = -1,
		.writer_admission_fd = -1,
	};
	struct ebpfos_ioc_file_split_private_convert_experimental
		*convert_copyout_request = MAP_FAILED;
	struct ebpfos_ioc_admission_info restore_reader_info;
	struct ebpfos_ioc_admission_info restore_writer_info;
	struct ebpfos_ioc_file_split_publish_experimental split_publish = {
		.file_fd = -1,
		.reader_admission_fd = -1,
		.writer_admission_fd = -1,
	};
	struct ebpfos_ioc_file_split_control_experimental split_arm = {
		.file_fd = -1,
	};
	struct ebpfos_ioc_file_split_control_experimental split_writer_ahead;
	struct ebpfos_ioc_file_split_control_experimental split_failed_repair;
	struct ebpfos_ioc_file_split_control_experimental split_repaired;
	struct ebpfos_ioc_file_split_control_experimental split_stale_retire;
	struct ebpfos_ioc_file_split_control_experimental split_pre_retire;
	struct ebpfos_ioc_file_split_control_experimental split_retired;
	struct ebpfos_ioc_file_split_control_experimental split_post_arm;
	struct ebpfos_ioc_file_split_control_experimental split_post_ahead;
	struct ebpfos_ioc_file_split_control_experimental split_post_repaired;
	struct ebpfos_ioc_file_split_control_experimental hot_fail_split_before;
	struct ebpfos_ioc_file_split_control_experimental hot_fail_split_after;
	struct ebpfos_ioc_file_split_control_experimental hot_split_before;
	struct ebpfos_ioc_file_split_control_experimental hot_split_after;
	struct ebpfos_ioc_file_split_control_experimental hot_split_later;
	struct ebpfos_ioc_file_checkpoint_experimental split_checkpoint = {
		.file_fd = -1,
		.reader_admission_fd = -1,
		.writer_admission_fd = -1,
	};
	struct ebpfos_ioc_file_checkpoint_experimental split_failed_checkpoint = {
		.file_fd = -1,
		.reader_admission_fd = -1,
		.writer_admission_fd = -1,
	};
	struct ebpfos_ioc_file_checkpoint_experimental split_restore;
	struct ebpfos_ioc_file_checkpoint_experimental split_bad_restore;
	struct ebpfos_ioc_file_status split_status;
	struct ebpfos_ioc_file_status split_fenced_status;
	struct ebpfos_ioc_file_status split_failed_status;
	struct ebpfos_ioc_file_status split_repaired_status;
	struct ebpfos_ioc_file_status split_retired_status;
	struct ebpfos_ioc_file_status split_post_status;
	struct ebpfos_ioc_file_status split_post_fenced_status;
	struct ebpfos_ioc_file_status split_post_repaired_status;
	struct ebpfos_ioc_file_status split_convert_before_status;
	struct ebpfos_ioc_file_status split_convert_reader_fail_status;
	struct ebpfos_ioc_file_status split_convert_writer_fail_status;
	struct ebpfos_ioc_file_status split_convert_copyout_fail_status;
	struct ebpfos_ioc_file_status split_converted_status;
	struct ebpfos_ioc_file_status split_checkpoint_rollback_status;
	struct ebpfos_ioc_file_status split_checkpoint_status;
	struct ebpfos_ioc_file_status split_checkpoint_failed_io_status;
	struct ebpfos_ioc_file_status split_restore_rejected_status;
	struct ebpfos_ioc_file_status split_import_fail_status;
	struct ebpfos_ioc_file_status split_import_cleanup_status;
	struct ebpfos_ioc_file_status split_copyout_fail_status;
	struct ebpfos_ioc_file_status split_copyout_cleanup_status;
	struct ebpfos_ioc_file_status split_restored_status;
	struct ebpfos_ioc_file_status split_restore_post_status;
	struct ebpfos_ioc_file_status split_restore_fenced_status;
	struct ebpfos_ioc_file_status split_restore_repaired_status;
	struct ebpfos_ioc_file_status hot_fail_before_status;
	struct ebpfos_ioc_file_status hot_fail_after_status;
	struct ebpfos_ioc_file_status hot_before_status;
	struct ebpfos_ioc_file_status hot_after_status;
	struct ebpfos_ioc_file_status hot_later_status;
	struct v2_forensic_oracle split_reader_forensic;
	struct v2_forensic_oracle split_writer_forensic;
#endif
	struct ebpfos_ioc_file_recovery_retire recovery_retire = {
		.file_fd = -1,
	};
	struct ebpfos_ioc_file_recovery_status recovery;
	struct ebpfos_ioc_file_recovery_status absent_recovery;
	struct ebpfos_ioc_file_replace_status streaming;
	struct ebpfos_ioc_file_replace_status catchup_before;
#ifndef EBPFOS_SIGNED_FAULT_TEST
	struct ebpfos_ioc_file_replace_status empty_catchup_before;
	struct ebpfos_ioc_file_replace_status empty_catchup_after;
#endif
	struct ebpfos_ioc_file_replace_status cutover_replace;
#ifndef EBPFOS_SIGNED_FAULT_TEST
	struct ebpfos_ioc_file_replace_status v2_replace;
#endif
	struct ebpfos_ioc_file_enroll enroll = { .file_fd = -1 };
	struct ebpfos_ioc_file_status before;
	struct ebpfos_ioc_file_status cutover;
	struct ebpfos_ioc_file_status v1_steady;
	struct ebpfos_ioc_file_status e2_cutover;
	struct ebpfos_ioc_file_status e2_base;
	struct ebpfos_ioc_file_status e3_armed;
	struct ebpfos_ioc_file_status after;
	struct ebpfos_ioc_file_status after_read;
	struct ebpfos_ioc_file_status retired_status;
	struct v2_forensic_oracle forensic;
	struct v2_forensic_oracle e4_forensic;
	const struct v2_forensic_oracle zero_forensic = {};
	struct writer writers[WRITER_COUNT];
	const size_t expected_size =
		PREFIX_SIZE + (size_t)TOTAL_RECORDS * RECORD_SIZE;
	const uint64_t first_stage_writes =
		(uint64_t)WRITER_COUNT * FIRST_PHASE_RECORDS;
	const uint64_t v1_stage_writes =
		(uint64_t)WRITER_COUNT * V1_STAGE_END;
	const uint64_t e2_stage_writes =
		(uint64_t)WRITER_COUNT * E2_STAGE_END;
	const size_t v1_stage_size =
		PREFIX_SIZE + (size_t)v1_stage_writes * RECORD_SIZE;
	const size_t e2_stage_size =
		PREFIX_SIZE + (size_t)e2_stage_writes * RECORD_SIZE;
	size_t cutover_size = 0;
	size_t e3_size = 0;
	size_t fault_commit_offset = 0;
	unsigned char *prefix = NULL;
	unsigned char *observed = NULL;
	unsigned char *e2_base_bytes = NULL;
	unsigned char post_retire[RECORD_SIZE];
#ifdef EBPFOS_SIGNED_FAULT_TEST
	unsigned char split_record[RECORD_SIZE];
	unsigned char split_tail[RECORD_SIZE];
	unsigned char repair_record[RECORD_SIZE];
	unsigned char repair_tail[RECORD_SIZE];
	unsigned char post_retire_record[RECORD_SIZE];
	unsigned char post_retire_tail[RECORD_SIZE];
	unsigned char post_retire_repair_record[RECORD_SIZE];
	unsigned char *corrupt_reader = NULL;
	unsigned char *checkpoint_image = NULL;
	unsigned char restore_record[RECORD_SIZE];
	unsigned char restore_repair_record[RECORD_SIZE];
	unsigned char restore_tail[RECORD_SIZE];
	char checkpoint_image_sha256[65];
	char state_adapter_content_sha256[65];
	char state_adapter_program_sha256[65];
	char conversion_alpha_sha256[65];
	unsigned char split_map_sha256_before[2][EBPFOS_SHA256_SIZE];
	unsigned char split_map_sha256_after[2][EBPFOS_SHA256_SIZE];
	unsigned char target_map_sha256_before[2][EBPFOS_SHA256_SIZE];
	unsigned char target_map_sha256_after[2][EBPFOS_SHA256_SIZE];
	unsigned char convert_source_sha256_before[2][EBPFOS_SHA256_SIZE];
	unsigned char convert_source_sha256_after[2][EBPFOS_SHA256_SIZE];
	unsigned char convert_reader_target_sha256_before[2][EBPFOS_SHA256_SIZE];
	unsigned char convert_reader_target_sha256_after[2][EBPFOS_SHA256_SIZE];
	unsigned char convert_writer_target_sha256_before[2][EBPFOS_SHA256_SIZE];
	unsigned char convert_writer_target_sha256_after[2][EBPFOS_SHA256_SIZE];
	unsigned char convert_copyout_target_sha256_before[2][EBPFOS_SHA256_SIZE];
	unsigned char convert_copyout_target_sha256_after[2][EBPFOS_SHA256_SIZE];
	unsigned char converted_target_sha256[2][EBPFOS_SHA256_SIZE];
	unsigned char hot_fail_source_sha256_before[2][EBPFOS_SHA256_SIZE];
	unsigned char hot_fail_source_sha256_after[2][EBPFOS_SHA256_SIZE];
	unsigned char expected_alpha_sha256[EBPFOS_SHA256_SIZE];
	unsigned char hot_settle_record[RECORD_SIZE];
	unsigned char hot_later_record[RECORD_SIZE];
	unsigned char hot_read_scratch[RECORD_SIZE];
	struct hot_worker_progress hot_progress[2];
	struct hot_worker_report hot_reports[2];
	size_t split_size = 0;
	size_t repair_size = 0;
	size_t post_retire_size = 0;
	size_t post_retire_repair_size = 0;
	size_t restore_size = 0;
	size_t restore_repair_size = 0;
	size_t hot_worker_size = 0;
	size_t hot_settle_size = 0;
	size_t hot_later_size = 0;
	uint64_t lineage_acquires_at_retire = 0;
	uint32_t checkpoint_reader_prog_id = 0;
	uint32_t checkpoint_reader_map_id = 0;
	uint32_t checkpoint_writer_prog_id = 0;
	uint32_t checkpoint_writer_map_id = 0;
	uint32_t restore_reader_prog_id = 0;
	uint32_t restore_reader_map_id = 0;
	uint32_t restore_writer_prog_id = 0;
	uint32_t restore_writer_map_id = 0;
	size_t convert_copyout_request_size = 0;
	uint64_t hot_publish_start_ns = 0;
	uint64_t hot_publish_end_ns = 0;
	uint64_t hot_old_write_delta = 0;
	uint32_t hot_old_reader_prog_id = 0;
	uint32_t hot_old_reader_map_id = 0;
	uint32_t hot_old_writer_prog_id = 0;
	uint32_t hot_old_writer_map_id = 0;
	pid_t hot_append_pid = -1;
	pid_t hot_read_pid = -1;
	int hot_start_pipe[2] = { -1, -1 };
	int hot_progress_pipe[2] = { -1, -1 };
	int hot_report_pipe[2] = { -1, -1 };
	int hot_workers_finished = 0;
#endif
	uint64_t retired_native_reads = 0;
	uint64_t retired_native_writes = 0;
	uint64_t retired_backing_size = 0;
	uint64_t cutover_captured = 0;
	uint64_t e3_arm_acquire_id = 0;
	uint64_t recovery_suffix = 0;
	cpu_set_t recovery_controller_affinity;
	struct sched_param recovery_controller_parameters;
	int recovery_controller_policy = -1;
	unsigned int catchup_calls = 0;
	unsigned int idle_attempts = 0;
	unsigned int attempt;
	unsigned int index;
	int control = -1;
	int file = -1;
	int map_fd = -1;
	int prog_fd = -1;
	int v2_map_fd = -1;
	int v2_prog_fd = -1;
	int e3_map_fd = -1;
	int e3_prog_fd = -1;
	int e4_map_fd = -1;
	int e4_prog_fd = -1;
	int transaction_active = 0;
#ifndef EBPFOS_SIGNED_FAULT_TEST
	int v2_transaction_active = 0;
#endif
	int recovery_transaction_active = 0;
	int feeders_finished = 0;
	int workers_finished = 0;
	int marker_observed = 0;
	int recovery_controller_pinned = 0;
	int recovery_controller_realtime = 0;
	int failed = 1;

	memset(writers, 0, sizeof(writers));
	for (index = 0; index < WRITER_COUNT; index++) {
		writers[index].file_fd = -1;
		writers[index].input_fd = -1;
		writers[index].feeder_release_fd = -1;
		writers[index].feeder_witness_fd = -1;
	}
	if (signal(SIGPIPE, SIG_IGN) == SIG_ERR) {
		perror("ignore SIGPIPE");
		goto out;
	}
	prefix = malloc(PREFIX_SIZE);
	observed = malloc(expected_size);
	e2_base_bytes = malloc(e2_stage_size);
	if (!prefix || !observed || !e2_base_bytes) {
		perror("allocate streaming model");
		goto out;
	}
	for (index = 0; index < PREFIX_SIZE; index++)
		prefix[index] = (unsigned char)((index * 29U + 7U) & 0xffU);

	file = open(test_path,
		    O_CREAT | O_EXCL | O_RDWR | O_APPEND | O_CLOEXEC, 0600);
	if (file < 0 || write(file, prefix, PREFIX_SIZE) != PREFIX_SIZE) {
		perror("initialize streaming file");
		goto out;
	}
	control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	if (control < 0) {
		perror("open /dev/ebpfos for streaming");
		goto out;
	}
#ifdef EBPFOS_SIGNED_FAULT_TEST
	if (policy_status(control, &policy_g1)) {
		perror("query clean policy state");
		goto out;
	}
	if (policy_g1.state != EBPFOS_POLICY_INACTIVE ||
	    policy_g1.staged_grants || policy_g1.legacy_bindings) {
		fprintf(stderr,
			"unclean policy state before activation: state=%u staged=%llu legacy=%llu\n",
			policy_g1.state,
			(unsigned long long)policy_g1.staged_grants,
			(unsigned long long)policy_g1.legacy_bindings);
		goto out;
	}
	if (ebpfos_package_open(EBPFOS_ADMISSION_PACKAGE_PATH,
				&package_expectation, &admission_package) ||
	    ebpfos_package_verify(admission_package, 1) ||
	    ebpfos_package_activate_policy(admission_package, control, 1) ||
	    policy_status(control, &policy_g1)) {
		perror("activate signed file policy generation 1");
		goto out;
	}
	if (policy_g1.state != EBPFOS_POLICY_ACTIVE ||
	    policy_g1.generation != 1 ||
	    !digest_nonzero(policy_g1.policy_record_digest)) {
		fprintf(stderr, "policy generation 1 status mismatch\n");
		goto out;
	}
#endif
	enroll.file_fd = file;
	if (ioctl(control, EBPFOS_IOC_FILE_ENROLL, &enroll) ||
	    file_status(control, file, &before)) {
		perror("enroll streaming file");
		goto out;
	}
	if (!enroll.route_id || !enroll.provider_id || !enroll.file_cookie ||
	    enroll.epoch || enroll.snapshot_size != PREFIX_SIZE ||
	    enroll.snapshot_digest != digest_bytes(prefix, PREFIX_SIZE) ||
	    before.provider_kind != EBPFOS_PROVIDER_NATIVE ||
	    before.active_schema_hash != EBPFOS_FILE_SCHEMA_NATIVE ||
	    before.write_calls || before.native_write_body_calls) {
		fprintf(stderr, "streaming enrollment oracle mismatch\n");
		goto out;
	}
#ifdef EBPFOS_SIGNED_FAULT_TEST
	if (file_admission_status(control, file, enroll.route_id,
				  &native_admission)) {
		perror("query signed native admission");
		goto out;
	}
	if (native_admission.route_id != enroll.route_id ||
	    !native_admission.active_present ||
	    native_admission.candidate_present ||
	    native_admission.active.binding_kind !=
		    EBPFOS_ADMITTED_BINDING_NATIVE ||
	    native_admission.active.admission_state != EBPFOS_ADMISSION_NONE ||
	    native_admission.active.policy_generation != 1 ||
	    memcmp(native_admission.active.policy_record_digest,
		   policy_g1.policy_record_digest, 32) ||
	    !digest_nonzero(native_admission.active.content_digest)) {
		fprintf(stderr, "signed native binding oracle mismatch\n");
		goto out;
	}
#endif

	for (index = 0; index < WRITER_COUNT; index++) {
		struct ebpfos_ioc_file_status first_cookie;
		struct ebpfos_ioc_file_status second_cookie;
		unsigned int other;

		writers[index].file_fd =
			open(test_path, O_WRONLY | O_APPEND | O_CLOEXEC);
		if (writers[index].file_fd < 0 ||
		    file_status(control, writers[index].file_fd, &first_cookie) ||
		    file_status(control, writers[index].file_fd, &second_cookie)) {
			perror("open/query independent streaming OFD");
			goto out;
		}
		writers[index].cookie = first_cookie.file_cookie;
		writers[index].initial_status = first_cookie;
		if (!writers[index].cookie ||
		    writers[index].cookie != second_cookie.file_cookie ||
		    writers[index].cookie == enroll.file_cookie ||
		    first_cookie.route_id != enroll.route_id ||
		    !(first_cookie.file_flags & O_APPEND)) {
			fprintf(stderr, "unstable streaming OFD cookie %u\n", index);
			goto out;
		}
		for (other = 0; other < index; other++) {
			if (writers[other].cookie == writers[index].cookie) {
				fprintf(stderr, "aliased streaming OFD cookies\n");
				goto out;
			}
		}
	}

#ifdef EBPFOS_SIGNED_FAULT_TEST
	if (ebpfos_package_seal_component(admission_package, control,
					  "recovery-e2", &e2_component) ||
	    admitted_component_status(control, &e2_component,
				      EBPFOS_ADMISSION_FRESH, 1, &e2_info)) {
		perror("seal signed E2 component");
		goto out;
	}
	map_fd = e2_component.map_fd;
	prog_fd = e2_component.prog_fd;
	e2_component.map_fd = -1;
	e2_component.prog_fd = -1;
#else
	map_fd = ebpfos_create_array_map(EBPFOS_FILE_V1_KEY_SIZE,
					 EBPFOS_FILE_V1_VALUE_SIZE,
					 EBPFOS_FILE_V1_MAX_ENTRIES, 0);
	if (map_fd < 0 || ebpfos_map_freeze(map_fd)) {
		perror("create/freeze streaming V1 map");
		goto out;
	}
	load_opts.map_fd = map_fd;
	prog_fd = ebpfos_load_program(provider_path, provider_section,
				      &load_opts);
	if (prog_fd < 0)
		goto out;
#endif

	/* The stock utilities are already alive, holding four distinct OFDs. */
	for (index = 0; index < WRITER_COUNT; index++) {
		if (spawn_writer(&writers[index])) {
			perror("spawn stock BusyBox dd writer");
			goto out;
		}
	}
	if (!all_writers_live(writers)) {
		fprintf(stderr, "BusyBox writers did not remain live before BEGIN\n");
		goto out;
	}
	for (index = 0; index < WRITER_COUNT; index++) {
		if (spawn_feeder(writers, index)) {
			perror("spawn concurrent BusyBox feeder");
			goto out;
		}
	}
	if (!all_feeders_live(writers)) {
		fprintf(stderr, "feeders did not wait for BEGIN migration phase\n");
		goto out;
	}

	begin.file_fd = file;
	begin.prog_fd = prog_fd;
	begin.map_fd = map_fd;
	begin.expected_route_id = enroll.route_id;
	begin.expected_epoch = enroll.epoch;
	begin.expected_schema_hash = EBPFOS_FILE_SCHEMA_NATIVE;
	begin.target_schema_hash = FIRST_PROVIDER_SCHEMA;
#ifdef EBPFOS_SIGNED_FAULT_TEST
	signed_begin.file_fd = file;
	signed_begin.admission_fd = e2_component.admission_fd;
	signed_begin.expected_route_id = enroll.route_id;
	signed_begin.expected_epoch = enroll.epoch;
	memcpy(signed_begin.expected_active_content_digest,
	       native_admission.active.content_digest, 32);
	if (ioctl(control, EBPFOS_IOC_FILE_REPLACE_BEGIN_V2, &signed_begin)) {
		perror("begin signed streaming native-to-E2 replacement");
		goto out;
	}
	begin.txn_id = signed_begin.txn_id;
	begin.candidate_provider_id = signed_begin.candidate_provider_id;
	begin.snapshot_sequence = signed_begin.snapshot_sequence;
	begin.snapshot_size = signed_begin.snapshot_size;
	begin.snapshot_digest = signed_begin.snapshot_digest;
	begin.candidate_prog_id = signed_begin.candidate_prog_id;
	begin.candidate_map_id = signed_begin.candidate_map_id;
#else
	if (ioctl(control, EBPFOS_IOC_FILE_REPLACE_BEGIN, &begin)) {
		perror("begin streaming native-to-V1 replacement");
		goto out;
	}
#endif
	transaction_active = 1;
	end.file_fd = file;
	end.txn_id = begin.txn_id;
	end.expected_route_id = enroll.route_id;
	end.expected_epoch = enroll.epoch;
	end.expected_schema_hash = EBPFOS_FILE_SCHEMA_NATIVE;

	/*
	 * Four independent feeders now race through four long-lived BusyBox dd
	 * processes.  Withhold CATCHUP until the physical ring is full and real
	 * foreground writers are sleeping on kernel backpressure.
	 */
	if (collect_feeder_witnesses(writers)) {
		perror("collect SNAPSHOTTING/IMPORTING feeder witnesses");
		goto out;
	}
	for (attempt = 0; attempt < WAIT_ATTEMPTS; attempt++) {
		if (replacement_status(control, file, enroll.route_id,
				       &streaming)) {
			perror("query initial streaming backpressure");
			goto out;
		}
		if (streaming.ring_high_water == EBPFOS_FILE_DELTA_CAPACITY &&
		    streaming.queued_deltas == EBPFOS_FILE_DELTA_CAPACITY &&
		    streaming.backpressure_waits &&
		    streaming.backpressure_waiters == WRITER_COUNT)
			break;
		if (!all_writers_live(writers) || !all_feeders_live(writers)) {
			fprintf(stderr, "streaming producer exited before ring fill\n");
			goto out;
		}
		usleep(100);
	}
	if (attempt == WAIT_ATTEMPTS ||
	    streaming.captured_deltas != EBPFOS_FILE_DELTA_CAPACITY ||
	    streaming.pending_deltas != EBPFOS_FILE_DELTA_CAPACITY ||
	    streaming.captured_delta_bytes !=
		EBPFOS_FILE_DELTA_CAPACITY * RECORD_SIZE ||
	    streaming.pending_delta_bytes !=
		EBPFOS_FILE_DELTA_CAPACITY * RECORD_SIZE ||
	    !capture_phase_counts_valid(&streaming) ||
	    streaming.inflight_batch_count || streaming.fatal_error) {
		fprintf(stderr, "full-ring backpressure oracle mismatch\n");
		goto out;
	}

	/* One nonempty bounded batch per call; producers refill concurrently. */
	for (attempt = 0; attempt < WAIT_ATTEMPTS;) {
		if (replacement_status(control, file, enroll.route_id,
				       &streaming)) {
			perror("query queued streaming work");
			goto out;
		}
		if (!streaming.queued_deltas) {
			if (streaming.migration_phase !=
					EBPFOS_FILE_MIGRATION_CATCHING_UP ||
			    !streaming.candidate_ready ||
			    streaming.inflight_batch_count ||
			    streaming.candidate_busy || streaming.fatal_error ||
			    !all_writers_live(writers) ||
			    !all_feeders_live(writers)) {
				fprintf(stderr,
					"invalid idle streaming catch-up state\n");
				goto out;
			}
			if (++idle_attempts == WAIT_ATTEMPTS) {
				fprintf(stderr,
					"streaming producers made no progress\n");
				goto out;
			}
			usleep(100);
			continue;
		}
		idle_attempts = 0;
		catchup_before = streaming;
		if (catchup(control, &begin)) {
			if (errno == EAGAIN)
				fprintf(stderr,
					"nonempty CATCHUP returned EAGAIN\n");
			else
				perror("streaming one-batch CATCHUP");
			goto out;
		}
		sched_yield();
		if (replacement_status(control, file, enroll.route_id,
				       &streaming)) {
			perror("query streaming catch-up frontier");
			goto out;
		}
		if (verify_one_batch_catchup(&catchup_before, &streaming)) {
			fprintf(stderr, "CATCHUP batch progress mismatch\n");
			goto out;
		}
		catchup_calls++;
		attempt++;
		if (streaming.captured_deltas >= MIN_STREAMED_CAPTURE &&
		    streaming.ring_wraps >= 3U)
			break;
		if (!all_writers_live(writers) || !all_feeders_live(writers)) {
			fprintf(stderr, "streaming producer exited during catch-up\n");
			goto out;
		}
	}
	if (attempt == WAIT_ATTEMPTS) {
		fprintf(stderr, "streaming ring never wrapped three times\n");
		goto out;
	}

	/* Refill to a full ring so COMMIT observes waiters and a nonzero tail. */
	for (attempt = 0; attempt < WAIT_ATTEMPTS; attempt++) {
		if (replacement_status(control, file, enroll.route_id,
				       &streaming)) {
			perror("query streaming admission frontier");
			goto out;
		}
		if (streaming.queued_deltas == EBPFOS_FILE_DELTA_CAPACITY &&
		    streaming.pending_deltas == EBPFOS_FILE_DELTA_CAPACITY &&
		    streaming.backpressure_waiters == WRITER_COUNT)
			break;
		if (!all_writers_live(writers) || !all_feeders_live(writers)) {
			fprintf(stderr, "producer exited before commit admission\n");
			goto out;
		}
		usleep(100);
	}
	if (attempt == WAIT_ATTEMPTS ||
	    streaming.captured_deltas < MIN_STREAMED_CAPTURE ||
	    streaming.captured_deltas >= TOTAL_RECORDS ||
	    !capture_phase_counts_valid(&streaming) ||
	    streaming.captured_deltas !=
		streaming.verified_deltas + streaming.pending_deltas ||
	    streaming.captured_delta_bytes !=
		streaming.verified_delta_bytes + streaming.pending_delta_bytes ||
	    streaming.dequeued_deltas != streaming.replayed_deltas ||
	    streaming.replayed_deltas != streaming.verified_deltas ||
	    streaming.dequeued_delta_bytes != streaming.replayed_delta_bytes ||
	    streaming.replayed_delta_bytes != streaming.verified_delta_bytes ||
	    streaming.ring_high_water != EBPFOS_FILE_DELTA_CAPACITY ||
	    streaming.ring_wraps < 3U || !streaming.backpressure_waits ||
	    streaming.backpressure_waiters != WRITER_COUNT ||
	    !streaming.replay_batches ||
	    streaming.inflight_batch_count || streaming.candidate_busy ||
	    streaming.fatal_error ||
	    streaming.queue_tail_visible !=
		PREFIX_SIZE + streaming.captured_delta_bytes ||
	    streaming.verified_visible !=
		PREFIX_SIZE + streaming.verified_delta_bytes ||
	    streaming.candidate_visible != streaming.verified_visible ||
	    streaming.queue_last_write_sequence != streaming.captured_deltas ||
	    streaming.verified_last_write_sequence !=
		streaming.verified_deltas ||
	    streaming.candidate_last_write_sequence !=
		streaming.verified_last_write_sequence ||
	    streaming.migration_phase != EBPFOS_FILE_MIGRATION_CATCHING_UP ||
	    !streaming.candidate_ready || streaming.candidate_bytes_validated ||
	    !all_writers_live(writers) || !all_feeders_live(writers)) {
		fprintf(stderr, "concurrent streaming catch-up oracle mismatch\n");
		goto out;
	}

	if (ioctl(control, EBPFOS_IOC_FILE_REPLACE_COMMIT, &end)) {
		perror("commit streaming first-provider replacement");
		goto out;
	}
	transaction_active = 0;
	if (file_status(control, file, &cutover) ||
	    replacement_status(control, file, enroll.route_id,
			       &cutover_replace)) {
		perror("query streaming cutover");
		goto out;
	}
	cutover_captured = cutover_replace.captured_deltas;
	cutover_size = (size_t)cutover_replace.freeze_visible;
	if (cutover_captured < MIN_STREAMED_CAPTURE ||
	    cutover_captured >= TOTAL_RECORDS ||
	    !capture_phase_counts_valid(&cutover_replace) ||
	    cutover_size !=
		PREFIX_SIZE + (size_t)cutover_captured * RECORD_SIZE ||
	    cutover.provider_id != begin.candidate_provider_id ||
	    cutover.epoch != enroll.epoch + 1U ||
	    cutover.active_schema_hash != FIRST_PROVIDER_SCHEMA ||
	    cutover.provider_kind != EBPFOS_PROVIDER_BPF ||
	    !cutover.native_retired || cutover.visible_size < cutover_size ||
	    cutover.visible_size > expected_size ||
	    cutover.last_sequence < cutover_captured ||
	    cutover.last_sequence > TOTAL_RECORDS ||
	    cutover.native_backing_size != cutover_size ||
	    cutover.native_write_body_calls != cutover_captured ||
	    cutover_replace.migration_phase != EBPFOS_FILE_MIGRATION_IDLE ||
	    cutover_replace.dequeued_deltas != cutover_captured ||
	    cutover_replace.replayed_deltas != cutover_captured ||
	    cutover_replace.verified_deltas != cutover_captured ||
	    cutover_replace.captured_delta_bytes !=
		cutover_captured * RECORD_SIZE ||
	    cutover_replace.dequeued_delta_bytes !=
		cutover_replace.captured_delta_bytes ||
	    cutover_replace.replayed_delta_bytes !=
		cutover_replace.captured_delta_bytes ||
	    cutover_replace.verified_delta_bytes !=
		cutover_replace.captured_delta_bytes ||
	    cutover_replace.pending_deltas || cutover_replace.queued_deltas ||
	    cutover_replace.inflight_batch_count ||
	    cutover_replace.freeze_tail_deltas > EBPFOS_FILE_COMMIT_TAIL ||
	    cutover_replace.quiesce_captured_deltas != cutover_captured ||
	    cutover_replace.quiesce_pending_deltas !=
		EBPFOS_FILE_DELTA_CAPACITY ||
	    cutover_replace.quiesce_waiters != WRITER_COUNT ||
	    cutover_replace.ring_high_water != EBPFOS_FILE_DELTA_CAPACITY ||
	    cutover_replace.ring_wraps < 3U ||
	    !cutover_replace.backpressure_waits ||
	    cutover_replace.freeze_route_sequence != cutover_captured ||
	    cutover_replace.freeze_visible != cutover_size ||
	    !cutover_replace.candidate_bytes_validated ||
	    cutover_replace.candidate_validated_bytes != cutover_size ||
	    cutover_replace.fatal_error || !all_writers_live(writers) ||
	    !all_feeders_live(writers)) {
		fprintf(stderr, "bounded-freeze cutover oracle mismatch\n");
		goto out;
	}
#ifdef EBPFOS_SIGNED_FAULT_TEST
	if (admitted_component_status(control, &e2_component,
				      EBPFOS_ADMISSION_CONSUMED, 1, &e2_info) ||
	    file_admission_status(control, file, enroll.route_id,
				  &e2_admission)) {
		perror("query published signed E2 identity");
		goto out;
	}
	if (!e2_admission.active_present || e2_admission.candidate_present ||
	    e2_admission.active.binding_kind != EBPFOS_ADMITTED_BINDING_BPF ||
	    e2_admission.active.admission_state != EBPFOS_ADMISSION_CONSUMED ||
	    e2_admission.active.policy_generation != 1 ||
	    e2_admission.active.grant_id != e2_component.grant_id ||
	    e2_admission.active.prog_id != e2_component.prog_id ||
	    e2_admission.active.map_id != e2_component.map_id ||
	    memcmp(e2_admission.active.policy_record_digest,
		   policy_g1.policy_record_digest, 32) ||
	    memcmp(e2_admission.active.content_digest,
		   e2_component.content_digest, 32)) {
		fprintf(stderr, "published signed E2 identity mismatch\n");
		goto out;
	}
#endif
	retired_native_reads = cutover.native_read_body_calls;
	retired_native_writes = cutover.native_write_body_calls;
	retired_backing_size = cutover.native_backing_size;

	/* Finish the native->V1 tranche, then keep every dd and OFD alive. */
	if (collect_feeder_events(writers, FEEDER_EVENT_NATIVE_V1_DONE) ||
	    wait_for_writes(control, file, first_stage_writes, &v1_steady)) {
		perror("finish native-to-V1 feeder tranche");
		goto out;
	}
	if (command_feeders(writers, FEEDER_COMMAND_V1) ||
	    collect_feeder_events(writers, FEEDER_EVENT_V1_DONE) ||
	    wait_for_writes(control, file, v1_stage_writes, &v1_steady)) {
		perror("run V1 feeder tranche");
		goto out;
	}
	if (!all_writers_live(writers) || !all_feeders_live(writers) ||
	    v1_steady.visible_size != v1_stage_size ||
	    v1_steady.last_sequence != v1_stage_writes ||
	    v1_steady.provider_id != begin.candidate_provider_id ||
	    v1_steady.epoch != cutover.epoch ||
	    v1_steady.active_schema_hash != FIRST_PROVIDER_SCHEMA ||
	    v1_steady.provider_kind != EBPFOS_PROVIDER_BPF ||
	    !v1_steady.native_retired ||
	    v1_steady.native_backing_size != retired_backing_size ||
	    v1_steady.native_read_body_calls != retired_native_reads ||
	    v1_steady.native_write_body_calls != retired_native_writes ||
	    !stable_route_identity(&before, &v1_steady)) {
		fprintf(stderr, "first-provider live-application checkpoint mismatch\n");
		goto out;
	}
#ifdef EBPFOS_SIGNED_FAULT_TEST
	if (read_v2_map(map_fd, observed, v1_stage_size, v1_stage_writes) ||
	    verify_record_model(observed, prefix, V1_STAGE_END)) {
		fprintf(stderr, "signed E2 raw-map application history mismatch\n");
		goto out;
	}
#else
	if (read_v1_map(map_fd, observed, v1_stage_size,
			v1_stage_writes) ||
	    verify_record_model(observed, prefix, V1_STAGE_END)) {
		fprintf(stderr, "V1 raw-map application history mismatch\n");
		goto out;
	}
#endif

#ifndef EBPFOS_SIGNED_FAULT_TEST
	/* Ordinary C->BPF V2 is E2; migrate to it while the same dd PIDs wait. */
	if (load_v2_provider(0, 0, &v2_map_fd, &v2_prog_fd)) {
		fprintf(stderr, "load faithful V2 provider failed\n");
		goto out;
	}
	v2_begin.file_fd = file;
	v2_begin.prog_fd = v2_prog_fd;
	v2_begin.map_fd = v2_map_fd;
	v2_begin.expected_route_id = enroll.route_id;
	v2_begin.expected_epoch = v1_steady.epoch;
	v2_begin.expected_schema_hash = EBPFOS_FILE_SCHEMA_V1;
	v2_begin.target_schema_hash = EBPFOS_FILE_SCHEMA_V2;
	if (ioctl(control, EBPFOS_IOC_FILE_REPLACE_BEGIN, &v2_begin)) {
		perror("begin live V1-to-V2 replacement");
		goto out;
	}
	v2_transaction_active = 1;
	v2_end.file_fd = file;
	v2_end.txn_id = v2_begin.txn_id;
	v2_end.expected_route_id = enroll.route_id;
	v2_end.expected_epoch = v1_steady.epoch;
	v2_end.expected_schema_hash = EBPFOS_FILE_SCHEMA_V1;
	/*
	 * The feeders are parked between tranches, so this is a deterministic
	 * empty CATCHUP.  EAGAIN is the ABI witness that no batch completed; the
	 * complete status image must remain unchanged.
	 */
	if (replacement_status(control, file, enroll.route_id,
			       &empty_catchup_before) ||
	    empty_catchup_before.migration_phase !=
		EBPFOS_FILE_MIGRATION_CATCHING_UP ||
	    !empty_catchup_before.candidate_ready ||
	    empty_catchup_before.pending_deltas ||
	    empty_catchup_before.queued_deltas ||
	    empty_catchup_before.inflight_batch_count ||
	    empty_catchup_before.candidate_busy ||
	    empty_catchup_before.fatal_error) {
		fprintf(stderr, "empty CATCHUP precondition mismatch\n");
		goto out;
	}
	errno = 0;
	if (!catchup(control, &v2_begin) || errno != EAGAIN) {
		fprintf(stderr, "empty CATCHUP did not return EAGAIN errno=%d\n",
			errno);
		goto out;
	}
	if (replacement_status(control, file, enroll.route_id,
			       &empty_catchup_after) ||
	    memcmp(&empty_catchup_before, &empty_catchup_after,
		   sizeof(empty_catchup_before))) {
		fprintf(stderr, "empty EAGAIN CATCHUP changed transaction state\n");
		goto out;
	}
	if (ioctl(control, EBPFOS_IOC_FILE_REPLACE_COMMIT, &v2_end)) {
		perror("commit live V1-to-V2 replacement");
		goto out;
	}
	v2_transaction_active = 0;
	if (file_status(control, file, &e2_cutover) ||
	    replacement_status(control, file, enroll.route_id, &v2_replace)) {
		perror("query E2 cutover");
		goto out;
	}
	if (!all_writers_live(writers) || !all_feeders_live(writers) ||
	    v2_begin.snapshot_sequence != v1_stage_writes ||
	    v2_begin.snapshot_size != v1_stage_size ||
	    v2_begin.snapshot_digest != digest_bytes(observed, v1_stage_size) ||
	    e2_cutover.provider_id != v2_begin.candidate_provider_id ||
	    e2_cutover.epoch != v1_steady.epoch + 1U ||
	    e2_cutover.active_schema_hash != EBPFOS_FILE_SCHEMA_V2 ||
	    e2_cutover.active_prog_id != v2_begin.candidate_prog_id ||
	    e2_cutover.active_map_id != v2_begin.candidate_map_id ||
	    e2_cutover.visible_size != v1_stage_size ||
	    e2_cutover.last_sequence != v1_stage_writes ||
	    e2_cutover.provider_kind != EBPFOS_PROVIDER_BPF ||
	    !e2_cutover.native_retired ||
	    e2_cutover.native_backing_size != retired_backing_size ||
	    e2_cutover.native_read_body_calls != retired_native_reads ||
	    e2_cutover.native_write_body_calls != retired_native_writes ||
	    !stable_route_identity(&before, &e2_cutover) ||
	    v2_replace.active_provider_id != e2_cutover.provider_id ||
	    v2_replace.active_epoch != e2_cutover.epoch ||
	    v2_replace.active_schema_hash != EBPFOS_FILE_SCHEMA_V2 ||
	    v2_replace.captured_deltas || v2_replace.pending_deltas ||
	    v2_replace.queued_deltas || v2_replace.fatal_error ||
	    !v2_replace.candidate_bytes_validated ||
	    v2_replace.candidate_validated_bytes != v1_stage_size ||
	    verify_v2_map(v2_map_fd, observed, v1_stage_size,
			  v1_stage_writes)) {
		fprintf(stderr, "V1-to-V2 refinement/cutover oracle mismatch\n");
		goto out;
	}
	close(prog_fd);
	prog_fd = -1;
	close(map_fd);
	map_fd = -1;
#else
	e2_cutover = v1_steady;
	v2_map_fd = map_fd;
	v2_prog_fd = prog_fd;
	map_fd = -1;
	prog_fd = -1;
#endif

	/* Establish a real E2 write history before freezing its canonical base. */
	if (command_feeders(writers, FEEDER_COMMAND_E2) ||
	    collect_feeder_events(writers, FEEDER_EVENT_E2_DONE) ||
	    wait_for_writes(control, file, e2_stage_writes, &e2_base)) {
		perror("run E2 feeder tranche");
		goto out;
	}
	if (!all_writers_live(writers) || !all_feeders_live(writers) ||
	    e2_base.visible_size != e2_stage_size ||
	    e2_base.last_sequence != e2_stage_writes ||
	    e2_base.provider_id != e2_cutover.provider_id ||
	    e2_base.epoch != e2_cutover.epoch ||
	    e2_base.active_schema_hash != EBPFOS_FILE_SCHEMA_V2 ||
	    e2_base.native_backing_size != retired_backing_size ||
	    e2_base.native_read_body_calls != retired_native_reads ||
	    e2_base.native_write_body_calls != retired_native_writes ||
	    !stable_route_identity(&before, &e2_base) ||
	    read_v2_map(v2_map_fd, e2_base_bytes, e2_stage_size,
			 e2_stage_writes) ||
	    verify_record_model(e2_base_bytes, prefix, E2_STAGE_END)) {
		fprintf(stderr, "E2 base/application-history oracle mismatch\n");
		goto out;
	}

#ifdef EBPFOS_SIGNED_FAULT_TEST
	/* Rotation drains g1 routes; recovery below is the admitted g2 handoff. */
	if (ebpfos_package_activate_policy(admission_package, control, 2) ||
	    policy_status(control, &policy_g2) ||
	    file_admission_status(control, file, enroll.route_id,
				  &e2_after_g2)) {
		perror("activate signed file policy generation 2");
		goto out;
	}
	if (policy_g2.state != EBPFOS_POLICY_ACTIVE ||
	    policy_g2.generation != 2 ||
	    !digest_nonzero(policy_g2.policy_record_digest) ||
	    !e2_after_g2.active_present || e2_after_g2.candidate_present ||
	    e2_after_g2.provider_id != e2_cutover.provider_id ||
	    e2_after_g2.epoch != e2_cutover.epoch ||
	    e2_after_g2.active.binding_kind != EBPFOS_ADMITTED_BINDING_BPF ||
	    e2_after_g2.active.admission_state != EBPFOS_ADMISSION_CONSUMED ||
	    e2_after_g2.active.policy_generation != 1 ||
	    e2_after_g2.active.grant_id != e2_component.grant_id ||
	    memcmp(e2_after_g2.active.policy_record_digest,
		   policy_g1.policy_record_digest, 32) ||
	    memcmp(e2_after_g2.active.content_digest,
		   e2_component.content_digest, 32)) {
		fprintf(stderr, "E2 identity changed across policy generation 2\n");
		goto out;
	}
#endif

	/* E3 has one private poison marker; E4 is a distinct faithful instance. */
#ifdef EBPFOS_SIGNED_FAULT_TEST
	if (ebpfos_package_seal_component(admission_package, control,
					  "recovery-e3-fault", &e3_component) ||
	    ebpfos_package_seal_component(admission_package, control,
					  "recovery-e4", &e4_component) ||
	    ebpfos_package_seal_component(admission_package, control,
					  "split-reader", &split_reader_component) ||
	    ebpfos_package_seal_component(admission_package, control,
					  "split-writer", &split_writer_component) ||
	    admitted_component_status(control, &e3_component,
				      EBPFOS_ADMISSION_FRESH, 2, &e3_info) ||
	    admitted_component_status(control, &e4_component,
				      EBPFOS_ADMISSION_FRESH, 2, &e4_info) ||
	    admitted_component_status(control, &split_reader_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &split_reader_info) ||
	    admitted_component_status(control, &split_writer_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &split_writer_info)) {
		perror("seal signed E3/E4 and split-pair components");
		goto out;
	}
	if (le32toh(split_reader_info.descriptor.use) !=
			EBPFOS_SPLIT_READER_USE ||
	    le32toh(split_writer_info.descriptor.use) !=
			EBPFOS_SPLIT_WRITER_USE ||
	    le64toh(split_reader_info.descriptor.provider_type_id) != 4 ||
	    le64toh(split_writer_info.descriptor.provider_type_id) != 5 ||
	    le64toh(split_reader_info.descriptor.transition_id) !=
			EBPFOS_SPLIT_TRANSITION_ID ||
	    le64toh(split_writer_info.descriptor.transition_id) !=
			EBPFOS_SPLIT_TRANSITION_ID ||
	    le64toh(split_reader_info.descriptor.capability_mask) !=
			(EBPFOS_CAP_FILE_READ | EBPFOS_CAP_FILE_MIGRATE) ||
	    le64toh(split_writer_info.descriptor.capability_mask) !=
			(EBPFOS_CAP_FILE_APPEND | EBPFOS_CAP_FILE_MIGRATE) ||
	    le64toh(split_reader_info.descriptor.effect_mask) !=
			EBPFOS_EFFECT_FILE_PROVIDER_ALL ||
	    le64toh(split_writer_info.descriptor.effect_mask) !=
			EBPFOS_EFFECT_FILE_PROVIDER_ALL ||
	    le64toh(split_reader_info.descriptor.predecessor_policy_generation) !=
			2 ||
	    le64toh(split_writer_info.descriptor.predecessor_policy_generation) !=
			2 ||
	    memcmp(split_reader_info.descriptor.predecessor_policy_digest,
		   e4_info.descriptor.policy_record_digest, 32) ||
	    memcmp(split_writer_info.descriptor.predecessor_policy_digest,
		   e4_info.descriptor.policy_record_digest, 32) ||
	    memcmp(split_reader_info.descriptor.predecessor_content_digest,
		   e4_component.content_digest, 32) ||
	    memcmp(split_writer_info.descriptor.predecessor_content_digest,
		   e4_component.content_digest, 32) ||
	    split_reader_component.grant_id == split_writer_component.grant_id ||
	    !memcmp(split_reader_component.content_digest,
		    split_writer_component.content_digest, 32)) {
		fprintf(stderr, "signed split-pair descriptor oracle mismatch\n");
		goto out;
	}
	if (v2_map_image_sha256(split_reader_component.map_fd,
				split_map_sha256_before[0]) ||
	    v2_map_image_sha256(split_writer_component.map_fd,
				 split_map_sha256_before[1]) ||
	    ebpfos_package_prepare_state_adapter(
		admission_package, "split-v1-to-v2",
		split_reader_component.admission_fd,
		split_writer_component.admission_fd,
		&prepared_state_adapter) ||
	    ebpfos_prepared_state_adapter_build_seal(
		prepared_state_adapter, &state_adapter_request)) {
		perror("prepare signed split state adapter");
		goto out;
	}
	digest_hex(state_adapter_request.record.program_sha256,
		   state_adapter_program_sha256);
	state_adapter_request.record.program_sha256[0] ^= 1U;
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_STATE_ADAPTER_SEAL,
		  &state_adapter_request) != -1 || errno != EBADMSG ||
	    state_adapter_request.adapter_fd != -1) {
		fprintf(stderr,
			"state adapter program-digest mutant was not rejected atomically errno=%d\n",
			errno);
		goto out;
	}
	if (ebpfos_prepared_state_adapter_build_seal(
		prepared_state_adapter, &state_adapter_request)) {
		perror("rebuild split state adapter after digest mutant");
		goto out;
	}
	state_adapter_request.record.target_runtime_schema_u64 =
		htole64(EBPFOS_STATE_ADAPTER_SPLIT_V2_SCHEMA ^ 1ULL);
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_STATE_ADAPTER_SEAL,
		  &state_adapter_request) != -1 || errno != EPROTO ||
	    state_adapter_request.adapter_fd != -1) {
		fprintf(stderr,
			"state adapter schema mutant was not rejected atomically errno=%d\n",
			errno);
		goto out;
	}
	if (ebpfos_prepared_state_adapter_build_seal(
		prepared_state_adapter, &state_adapter_request)) {
		perror("rebuild split state adapter after schema mutant");
		goto out;
	}
	state_adapter_request.record.target_reader.capability_mask = htole64(
		EBPFOS_CAP_FILE_READ | EBPFOS_CAP_FILE_APPEND |
		EBPFOS_CAP_FILE_MIGRATE);
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_STATE_ADAPTER_SEAL,
		  &state_adapter_request) != -1 || errno != EACCES ||
	    state_adapter_request.adapter_fd != -1) {
		fprintf(stderr,
			"state adapter authority mutant was not rejected atomically errno=%d\n",
			errno);
		goto out;
	}
	if (ebpfos_package_seal_prepared_state_adapter(
		prepared_state_adapter, control, &state_adapter)) {
		perror("seal signed split state adapter");
		goto out;
	}
	ebpfos_prepared_state_adapter_close(prepared_state_adapter);
	prepared_state_adapter = NULL;
	state_adapter_info.adapter_fd = state_adapter.adapter_fd;
	if (ioctl(control, EBPFOS_IOC_STATE_ADAPTER_INFO,
		  &state_adapter_info) ||
	    state_adapter_info.adapter_state != EBPFOS_STATE_ADAPTER_SEALED ||
	    memcmp(state_adapter_info.content_digest,
		   state_adapter.content_digest, 32) ||
	    v2_map_image_sha256(split_reader_component.map_fd,
				 split_map_sha256_after[0]) ||
	    v2_map_image_sha256(split_writer_component.map_fd,
				 split_map_sha256_after[1]) ||
	    memcmp(split_map_sha256_before, split_map_sha256_after,
		   sizeof(split_map_sha256_before)) ||
	    admitted_component_status(control, &split_reader_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &split_reader_consumed_info) ||
	    admitted_component_status(control, &split_writer_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &split_writer_consumed_info)) {
		fprintf(stderr,
			"sealed state adapter or pre-publication atomicity oracle mismatch errno=%d\n",
			errno);
		goto out;
	}
	digest_hex(state_adapter.content_digest,
		   state_adapter_content_sha256);
	if (ebpfos_package_seal_component(admission_package, control,
					  "split-v2-reader",
					  &target_reader_component) ||
	    ebpfos_package_seal_component(admission_package, control,
					  "split-v2-writer",
					  &target_writer_component) ||
	    admitted_component_status(control, &target_reader_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &target_reader_info) ||
	    admitted_component_status(control, &target_writer_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &target_writer_info)) {
		perror("seal signed split-v2 target pair");
		goto out;
	}
	if (le32toh(target_reader_info.descriptor.use) !=
			EBPFOS_SPLIT_V2_READER_USE ||
	    le32toh(target_writer_info.descriptor.use) !=
			EBPFOS_SPLIT_V2_WRITER_USE ||
	    le64toh(target_reader_info.descriptor.provider_type_id) !=
			EBPFOS_SPLIT_V2_READER_PROVIDER_TYPE ||
	    le64toh(target_writer_info.descriptor.provider_type_id) !=
			EBPFOS_SPLIT_V2_WRITER_PROVIDER_TYPE ||
	    le64toh(target_reader_info.descriptor.transition_id) !=
			EBPFOS_STATE_ADAPTER_SPLIT_TRANSITION_ID ||
	    le64toh(target_writer_info.descriptor.transition_id) !=
			EBPFOS_STATE_ADAPTER_SPLIT_TRANSITION_ID ||
	    le64toh(target_reader_info.descriptor.runtime_schema_u64) !=
			EBPFOS_STATE_ADAPTER_SPLIT_V2_SCHEMA ||
	    le64toh(target_writer_info.descriptor.runtime_schema_u64) !=
			EBPFOS_STATE_ADAPTER_SPLIT_V2_SCHEMA ||
	    le64toh(target_reader_info.descriptor.capability_mask) !=
			(EBPFOS_CAP_FILE_READ | EBPFOS_CAP_FILE_MIGRATE) ||
	    le64toh(target_writer_info.descriptor.capability_mask) !=
			(EBPFOS_CAP_FILE_APPEND | EBPFOS_CAP_FILE_MIGRATE) ||
	    le32toh(target_reader_info.descriptor.resource.key_size) !=
			(uint32_t)sizeof(uint32_t) ||
	    le32toh(target_writer_info.descriptor.resource.key_size) !=
			(uint32_t)sizeof(uint32_t) ||
	    le32toh(target_reader_info.descriptor.resource.value_size) !=
			EBPFOS_SPLIT_V2_VALUE_SIZE ||
	    le32toh(target_writer_info.descriptor.resource.value_size) !=
			EBPFOS_SPLIT_V2_VALUE_SIZE ||
	    le32toh(target_reader_info.descriptor.resource.max_entries) !=
			EBPFOS_SPLIT_V2_MAP_ENTRIES ||
	    le32toh(target_writer_info.descriptor.resource.max_entries) !=
			EBPFOS_SPLIT_V2_MAP_ENTRIES ||
	    le64toh(target_reader_info.descriptor.predecessor_policy_generation) !=
			2 ||
	    le64toh(target_writer_info.descriptor.predecessor_policy_generation) !=
			2 ||
	    memcmp(target_reader_info.descriptor.predecessor_policy_digest,
		   split_reader_info.descriptor.policy_record_digest, 32) ||
	    memcmp(target_writer_info.descriptor.predecessor_policy_digest,
		   split_writer_info.descriptor.policy_record_digest, 32) ||
	    memcmp(target_reader_info.descriptor.predecessor_content_digest,
		   split_reader_component.content_digest, 32) ||
	    memcmp(target_writer_info.descriptor.predecessor_content_digest,
		   split_writer_component.content_digest, 32) ||
	    target_reader_info.descriptor.provider_type_id !=
			state_adapter_info.record.target_reader.provider_type_id ||
	    target_writer_info.descriptor.provider_type_id !=
			state_adapter_info.record.target_writer.provider_type_id ||
	    target_reader_info.descriptor.transition_id !=
			state_adapter_info.record.target_reader.transition_id ||
	    target_writer_info.descriptor.transition_id !=
			state_adapter_info.record.target_writer.transition_id ||
	    target_reader_info.descriptor.runtime_schema_u64 !=
			state_adapter_info.record.target_reader.runtime_schema_u64 ||
	    target_writer_info.descriptor.runtime_schema_u64 !=
			state_adapter_info.record.target_writer.runtime_schema_u64 ||
	    target_reader_info.descriptor.capability_mask !=
			state_adapter_info.record.target_reader.capability_mask ||
	    target_writer_info.descriptor.capability_mask !=
			state_adapter_info.record.target_writer.capability_mask ||
	    target_reader_component.grant_id == target_writer_component.grant_id ||
	    target_reader_component.prog_id == target_writer_component.prog_id ||
	    target_reader_component.map_id == target_writer_component.map_id ||
	    !memcmp(target_reader_component.content_digest,
		    target_writer_component.content_digest, 32)) {
		fprintf(stderr,
			"signed split-v2 target descriptor oracle mismatch\n");
		goto out;
	}
	if (map_image_sha256(target_reader_component.map_fd,
			     EBPFOS_SPLIT_V2_MAP_ENTRIES,
			     EBPFOS_SPLIT_V2_VALUE_SIZE,
			     target_map_sha256_before[0]) ||
	    map_image_sha256(target_writer_component.map_fd,
			     EBPFOS_SPLIT_V2_MAP_ENTRIES,
			     EBPFOS_SPLIT_V2_VALUE_SIZE,
			     target_map_sha256_before[1])) {
		perror("hash split-v2 target maps before correspondence check");
		goto out;
	}
	target_pair_swapped.adapter_fd = state_adapter.adapter_fd;
	target_pair_swapped.reader_admission_fd =
		target_writer_component.admission_fd;
	target_pair_swapped.writer_admission_fd =
		target_reader_component.admission_fd;
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_STATE_ADAPTER_TARGET_PAIR_EXPERIMENTAL,
		  &target_pair_swapped) != -1 || errno != EPROTOTYPE) {
		fprintf(stderr,
			"swapped split-v2 adapter targets were not rejected errno=%d\n",
			errno);
		goto out;
	}
	target_pair.adapter_fd = state_adapter.adapter_fd;
	target_pair.reader_admission_fd = target_reader_component.admission_fd;
	target_pair.writer_admission_fd = target_writer_component.admission_fd;
	if (ioctl(control, EBPFOS_IOC_STATE_ADAPTER_TARGET_PAIR_EXPERIMENTAL,
		  &target_pair) ||
	    map_image_sha256(target_reader_component.map_fd,
			     EBPFOS_SPLIT_V2_MAP_ENTRIES,
			     EBPFOS_SPLIT_V2_VALUE_SIZE,
			     target_map_sha256_after[0]) ||
	    map_image_sha256(target_writer_component.map_fd,
			     EBPFOS_SPLIT_V2_MAP_ENTRIES,
			     EBPFOS_SPLIT_V2_VALUE_SIZE,
			     target_map_sha256_after[1]) ||
	    v2_map_image_sha256(split_reader_component.map_fd,
				split_map_sha256_after[0]) ||
	    v2_map_image_sha256(split_writer_component.map_fd,
				split_map_sha256_after[1]) ||
	    admitted_component_status(control, &target_reader_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &target_reader_after_info) ||
	    admitted_component_status(control, &target_writer_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &target_writer_after_info) ||
	    memcmp(target_map_sha256_before, target_map_sha256_after,
		   sizeof(target_map_sha256_before)) ||
	    memcmp(split_map_sha256_before, split_map_sha256_after,
		   sizeof(split_map_sha256_before)) ||
	    target_pair.reader_state != EBPFOS_ADMISSION_FRESH ||
	    target_pair.writer_state != EBPFOS_ADMISSION_FRESH ||
	    target_pair.reader_grant_id != target_reader_component.grant_id ||
	    target_pair.writer_grant_id != target_writer_component.grant_id ||
	    target_pair.reader_prog_id != target_reader_component.prog_id ||
	    target_pair.reader_map_id != target_reader_component.map_id ||
	    target_pair.writer_prog_id != target_writer_component.prog_id ||
	    target_pair.writer_map_id != target_writer_component.map_id ||
	    memcmp(target_pair.adapter_content_digest,
		   state_adapter.content_digest, 32) ||
	    memcmp(target_pair.reader_content_digest,
		   target_reader_component.content_digest, 32) ||
	    memcmp(target_pair.writer_content_digest,
		   target_writer_component.content_digest, 32)) {
		fprintf(stderr,
			"split-v2 adapter target correspondence or atomicity oracle mismatch errno=%d\n",
			errno);
		goto out;
	}
	e3_map_fd = e3_component.map_fd;
	e3_prog_fd = e3_component.prog_fd;
	e4_map_fd = e4_component.map_fd;
	e4_prog_fd = e4_component.prog_fd;
	e3_component.map_fd = -1;
	e3_component.prog_fd = -1;
	e4_component.map_fd = -1;
	e4_component.prog_fd = -1;
#else
	if (load_v2_provider(1, RECOVERY_FAULT_ORDINAL, &e3_map_fd,
			     &e3_prog_fd) ||
	    load_v2_provider(0, 0, &e4_map_fd, &e4_prog_fd)) {
		fprintf(stderr, "load E3/E4 providers failed\n");
		goto out;
	}
#endif
	if (read_v2_forensic(e3_map_fd, &forensic) ||
	    forensic.config_magic != V2_FORENSIC_CONFIG_MAGIC ||
	    forensic.config_version != V2_FORENSIC_CONFIG_VERSION ||
	    forensic.fault_ordinal != RECOVERY_FAULT_ORDINAL ||
	    memcmp((const unsigned char *)&forensic + 3U * sizeof(uint64_t),
		   (const unsigned char *)&zero_forensic +
			3U * sizeof(uint64_t),
		   sizeof(forensic) - 3U * sizeof(uint64_t)) ||
	    read_v2_forensic(e4_map_fd, &e4_forensic) ||
	    memcmp(&e4_forensic, &zero_forensic, sizeof(e4_forensic))) {
		fprintf(stderr, "fresh E3/E4 private-map initialization mismatch\n");
		goto out;
	}

	recovery_begin.file_fd = file;
	recovery_begin.e3_prog_fd = e3_prog_fd;
	recovery_begin.e3_map_fd = e3_map_fd;
	recovery_begin.e4_prog_fd = e4_prog_fd;
	recovery_begin.e4_map_fd = e4_map_fd;
	recovery_begin.log_capacity = RECOVERY_LOG_CAPACITY;
	recovery_begin.expected_fault_reason = V2_FAULT_REASON;
	recovery_begin.expected_route_id = enroll.route_id;
	recovery_begin.expected_provider_id = e2_base.provider_id;
	recovery_begin.expected_epoch = e2_base.epoch;
	recovery_begin.expected_schema_hash = EBPFOS_FILE_SCHEMA_V2;
	recovery_begin.e3_schema_hash = EBPFOS_FILE_SCHEMA_V2;
	recovery_begin.e4_schema_hash = EBPFOS_FILE_SCHEMA_V2;
#ifdef EBPFOS_SIGNED_FAULT_TEST
	signed_recovery_begin.file_fd = file;
	signed_recovery_begin.e3_admission_fd = e3_component.admission_fd;
	signed_recovery_begin.e4_admission_fd = e4_component.admission_fd;
	signed_recovery_begin.log_capacity = RECOVERY_LOG_CAPACITY;
	signed_recovery_begin.expected_fault_reason = V2_FAULT_REASON;
	signed_recovery_begin.expected_route_id = enroll.route_id;
	signed_recovery_begin.expected_provider_id = e2_base.provider_id;
	signed_recovery_begin.expected_epoch = e2_base.epoch;
	memcpy(signed_recovery_begin.expected_active_content_digest,
	       e2_component.content_digest, 32);
	signed_recovery_begin.expected_active_content_digest[0] ^= 0xffU;
	errno = 0;
	if (!ioctl(control, EBPFOS_IOC_FILE_RECOVERY_BEGIN_V2,
		   &signed_recovery_begin) || errno != EXDEV ||
	    admitted_component_status(control, &e3_component,
				      EBPFOS_ADMISSION_FRESH, 2, &e3_info) ||
	    admitted_component_status(control, &e4_component,
				      EBPFOS_ADMISSION_FRESH, 2, &e4_info)) {
		fprintf(stderr,
			"wrong active-content recovery CAS oracle mismatch errno=%d\n",
			errno);
		goto out;
	}
	signed_recovery_begin.expected_active_content_digest[0] ^= 0xffU;
	if (ioctl(control, EBPFOS_IOC_FILE_RECOVERY_BEGIN_V2,
		  &signed_recovery_begin)) {
		perror("begin signed E2-to-E3/E4 recovery transaction");
		goto out;
	}
	recovery_begin.txn_id = signed_recovery_begin.txn_id;
	recovery_begin.recovery_id = signed_recovery_begin.recovery_id;
	recovery_begin.e3_provider_id = signed_recovery_begin.e3_provider_id;
	recovery_begin.e3_epoch = signed_recovery_begin.e3_epoch;
	recovery_begin.e4_provider_id = signed_recovery_begin.e4_provider_id;
	recovery_begin.e4_epoch = signed_recovery_begin.e4_epoch;
	recovery_begin.snapshot_sequence = signed_recovery_begin.snapshot_sequence;
	recovery_begin.snapshot_size = signed_recovery_begin.snapshot_size;
	recovery_begin.snapshot_digest = signed_recovery_begin.snapshot_digest;
	recovery_begin.e3_prog_id = e3_component.prog_id;
	recovery_begin.e3_map_id = e3_component.map_id;
	recovery_begin.e4_prog_id = e4_component.prog_id;
	recovery_begin.e4_map_id = e4_component.map_id;
#else
	if (ioctl(control, EBPFOS_IOC_FILE_RECOVERY_BEGIN, &recovery_begin)) {
		perror("begin E2-to-E3/E4 recovery transaction");
		goto out;
	}
#endif
	recovery_transaction_active = 1;
	recovery_end.file_fd = file;
	recovery_end.txn_id = recovery_begin.txn_id;
	recovery_end.recovery_id = recovery_begin.recovery_id;
	recovery_end.expected_route_id = enroll.route_id;
	recovery_end.expected_provider_id = e2_base.provider_id;
	recovery_end.expected_epoch = e2_base.epoch;
	recovery_end.expected_schema_hash = EBPFOS_FILE_SCHEMA_V2;
#ifdef EBPFOS_SIGNED_FAULT_TEST
	signed_recovery_arm.file_fd = file;
	signed_recovery_arm.txn_id = signed_recovery_begin.txn_id;
	signed_recovery_arm.recovery_id = signed_recovery_begin.recovery_id;
	signed_recovery_arm.expected_route_id = enroll.route_id;
	signed_recovery_arm.expected_provider_id = e2_base.provider_id;
	signed_recovery_arm.expected_epoch = e2_base.epoch;
	memcpy(signed_recovery_arm.expected_active_content_digest,
	       e2_component.content_digest, 32);
	memcpy(signed_recovery_arm.expected_e3_content_digest,
	       e3_component.content_digest, 32);
	memcpy(signed_recovery_arm.expected_e4_content_digest,
	       e4_component.content_digest, 32);
	if (ioctl(control, EBPFOS_IOC_FILE_RECOVERY_ARM_V2,
		  &signed_recovery_arm)) {
		perror("arm signed E3 fault recovery");
		goto out;
	}
	recovery_end.base_sequence = signed_recovery_begin.snapshot_sequence;
	recovery_end.base_size = signed_recovery_begin.snapshot_size;
	recovery_end.base_digest = signed_recovery_begin.snapshot_digest;
#else
	if (ioctl(control, EBPFOS_IOC_FILE_RECOVERY_ARM, &recovery_end)) {
		perror("arm E3 fault recovery");
		goto out;
	}
#endif
	recovery_transaction_active = 0;
	if (file_status(control, file, &e3_armed) ||
	    recovery_status(control, file, enroll.route_id, &recovery)) {
		perror("query armed E3 recovery");
		goto out;
	}
#ifdef EBPFOS_SIGNED_FAULT_TEST
	if (file_admission_status(control, file, enroll.route_id,
				  &e3_admission)) {
		perror("query armed signed E3 identity");
		goto out;
	}
	if (!e3_admission.active_present || !e3_admission.candidate_present ||
	    e3_admission.active.policy_generation != 2 ||
	    e3_admission.active.binding_kind != EBPFOS_ADMITTED_BINDING_BPF ||
	    e3_admission.active.admission_state != EBPFOS_ADMISSION_CONSUMED ||
	    e3_admission.active.grant_id != e3_component.grant_id ||
	    memcmp(e3_admission.active.policy_record_digest,
		   policy_g2.policy_record_digest, 32) ||
	    memcmp(e3_admission.active.content_digest,
		   e3_component.content_digest, 32) ||
	    e3_admission.candidate.policy_generation != 2 ||
	    e3_admission.candidate.binding_kind != EBPFOS_ADMITTED_BINDING_BPF ||
	    e3_admission.candidate.admission_state !=
		    EBPFOS_ADMISSION_STAGED_RECOVERY ||
	    e3_admission.candidate.grant_id != e4_component.grant_id ||
	    memcmp(e3_admission.candidate.policy_record_digest,
		   policy_g2.policy_record_digest, 32) ||
	    memcmp(e3_admission.candidate.content_digest,
		   e4_component.content_digest, 32)) {
		fprintf(stderr, "armed signed E3 identity mismatch\n");
		goto out;
	}
#endif
	if (!all_writers_live(writers) || !all_feeders_live(writers) ||
	    recovery_begin.snapshot_sequence != e2_stage_writes ||
	    recovery_begin.snapshot_size != e2_stage_size ||
	    recovery_begin.snapshot_digest !=
		digest_bytes(e2_base_bytes, e2_stage_size) ||
	    recovery_begin.e3_provider_id == e2_base.provider_id ||
	    recovery_begin.e4_provider_id == e2_base.provider_id ||
	    recovery_begin.e4_provider_id == recovery_begin.e3_provider_id ||
	    recovery_begin.e3_prog_id == recovery_begin.e4_prog_id ||
	    recovery_begin.e3_map_id == recovery_begin.e4_map_id ||
	    recovery_begin.e3_prog_id == e2_base.active_prog_id ||
	    recovery_begin.e3_map_id == e2_base.active_map_id ||
	    recovery_begin.e4_prog_id == e2_base.active_prog_id ||
	    recovery_begin.e4_map_id == e2_base.active_map_id ||
	    recovery_begin.e3_epoch != e2_base.epoch + 1U ||
	    recovery_begin.e4_epoch != e2_base.epoch + 2U ||
	    recovery_end.base_sequence != e2_stage_writes ||
	    recovery_end.base_size != e2_stage_size ||
	    recovery_end.base_digest !=
		digest_bytes(e2_base_bytes, e2_stage_size) ||
	    e3_armed.provider_id != recovery_begin.e3_provider_id ||
	    e3_armed.epoch != recovery_begin.e3_epoch ||
	    e3_armed.active_schema_hash != EBPFOS_FILE_SCHEMA_V2 ||
	    e3_armed.active_prog_id != recovery_begin.e3_prog_id ||
	    e3_armed.active_map_id != recovery_begin.e3_map_id ||
	    e3_armed.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    !e3_armed.native_retired ||
	    e3_armed.native_backing_size != retired_backing_size ||
	    e3_armed.native_read_body_calls != retired_native_reads ||
	    e3_armed.native_write_body_calls != retired_native_writes ||
	    !stable_route_identity(&before, &e3_armed) ||
	    recovery.active_provider_id != recovery_begin.e3_provider_id ||
	    recovery.active_epoch != recovery_begin.e3_epoch ||
	    recovery.active_schema_hash != EBPFOS_FILE_SCHEMA_V2 ||
	    recovery.e2_provider_id != e2_base.provider_id ||
	    recovery.e2_epoch != e2_base.epoch ||
	    recovery.e3_provider_id != recovery_begin.e3_provider_id ||
	    recovery.e3_epoch != recovery_begin.e3_epoch ||
	    recovery.e4_provider_id != recovery_begin.e4_provider_id ||
	    recovery.e4_epoch != recovery_begin.e4_epoch ||
	    recovery.base_sequence != e2_stage_writes ||
	    recovery.base_size != e2_stage_size ||
	    recovery.base_digest != recovery_end.base_digest ||
	    recovery.recovery_phase != EBPFOS_FILE_RECOVERY_ARMED_E3 ||
	    recovery.admission_gate != EBPFOS_FILE_ADMISSION_E3_OPEN ||
	    recovery.recovery_trigger !=
		EBPFOS_FILE_RECOVERY_TRIGGER_NONE ||
	    recovery.next_acquire_id == UINT64_MAX ||
#ifdef EBPFOS_SIGNED_FAULT_TEST
	    !recovery.next_acquire_id ||
#endif
	    recovery.admitted_e3 || recovery.admitted_e4 ||
	    recovery.committed_deltas ||
	    recovery.frozen_deltas || recovery.replayed_deltas ||
	    recovery.e3_write_attempts || recovery.faults_observed ||
	    recovery.coalesced_faults || recovery.pending_retries ||
	    recovery.retry_commits || recovery.retry_failures ||
	    recovery.unretried_invocations || recovery.capacity_triggers ||
	    recovery.fatal_error || recovery.e4_ready ||
	    verify_v2_map(e3_map_fd, e2_base_bytes, e2_stage_size,
			  e2_stage_writes) ||
	    verify_v2_map(e4_map_fd, e2_base_bytes, e2_stage_size,
			  e2_stage_writes)) {
		fprintf(stderr, "armed E3/E4 base oracle mismatch\n");
		goto out;
	}
	e3_arm_acquire_id = recovery.next_acquire_id;
	close(v2_prog_fd);
	v2_prog_fd = -1;

	/*
	 * Barrier all four live dd inputs.  Ptrace holds writers one through three
	 * at the entry edge of write(1, record, 96), before kernel admission.  The
	 * complete forensic marker releases exactly one entry with PTRACE_SYSCALL;
	 * the other two remain stopped until E4 is published.  This leaves only one
	 * tracer operation in the bounded marker-to-return window while retaining a
	 * syscall-exit result oracle for the admitted E3 call.
	 * The controller and fault leader have private vCPUs; two contender vCPUs
	 * use the minimum FIFO priority.  Writer zero publishes E3's marker; only
	 * after userspace observes that map word is one syscall entry resumed; the
	 * other two remain stopped until E4 opens.  Therefore the resulting acquire
	 * ID is inside marker->fence, not an
	 * admission from before provider execution, and host scheduling cannot
	 * silently reduce the drain to zero.
	 */
	if (command_feeders(writers, FEEDER_COMMAND_RECOVERY_PREPARE) ||
	    collect_feeder_events(writers, FEEDER_EVENT_RECOVERY_READY) ||
	    !all_writers_live(writers) || !all_feeders_live(writers)) {
		perror("prepare synchronized E3 fault tranche");
		goto out;
	}
	for (index = 1; index < WRITER_COUNT; index++) {
		if (trace_interrupt_writer(&writers[index])) {
			perror("ptrace contender BusyBox dd");
			goto out;
		}
	}
	for (index = 1; index < WRITER_COUNT; index++) {
		if (command_one_feeder(&writers[index],
				       FEEDER_COMMAND_RECOVERY_GO)) {
			perror("prime contender BusyBox pipe");
			goto out;
		}
	}
	for (index = 1; index < WRITER_COUNT; index++) {
		if (trace_to_append_entry(&writers[index])) {
			perror("stage contender at write syscall entry");
			goto out;
		}
	}
	if (recovery_status(control, file, enroll.route_id, &recovery) ||
	    read_v2_forensic(e3_map_fd, &forensic) ||
	    recovery.next_acquire_id != e3_arm_acquire_id ||
	    recovery.committed_deltas || recovery.frozen_deltas ||
	    recovery.replayed_deltas || recovery.e3_write_attempts ||
	    recovery.faults_observed || forensic.foreground_writes ||
	    forensic.runtime_magic) {
		fprintf(stderr,
			"staged contender virgin-state oracle mismatch next=%llu/%llu committed=%llu frozen=%llu replayed=%llu attempts=%llu faults=%llu foreground=%llu marker=%llx\n",
			(unsigned long long)recovery.next_acquire_id,
			(unsigned long long)e3_arm_acquire_id,
			(unsigned long long)recovery.committed_deltas,
			(unsigned long long)recovery.frozen_deltas,
			(unsigned long long)recovery.replayed_deltas,
			(unsigned long long)recovery.e3_write_attempts,
			(unsigned long long)recovery.faults_observed,
			(unsigned long long)forensic.foreground_writes,
			(unsigned long long)forensic.runtime_magic);
		goto out;
	}
	if (sched_getaffinity(0, sizeof(recovery_controller_affinity),
			      &recovery_controller_affinity) ||
	    sched_getparam(0, &recovery_controller_parameters) ||
	    (recovery_controller_policy = sched_getscheduler(0)) < 0) {
		perror("isolate E3 recovery controller by vCPU");
		goto out;
	}
	recovery_controller_pinned = 1;
	if (set_recovery_affinity(0, WRITER_COUNT - 1U)) {
		perror("isolate E3 recovery controller by vCPU");
		goto out;
	}
	{
		struct sched_param realtime = { .sched_priority = 2 };
		struct sched_param observed;

		if (sched_setscheduler(0, SCHED_FIFO, &realtime) ||
		    sched_getscheduler(0) != SCHED_FIFO ||
		    sched_getparam(0, &observed) ||
		    observed.sched_priority != realtime.sched_priority) {
			perror("prioritize E3 recovery controller");
			goto out;
		}
		recovery_controller_realtime = 1;
	}
	for (index = 0; index < WRITER_COUNT; index++) {
		unsigned int writer_cpu = index < WRITER_COUNT - 1U ?
			index : WRITER_COUNT - 2U;

		if (configure_recovery_writer(&writers[index], writer_cpu,
					      index != 0)) {
			perror("isolate E3 recovery writers by vCPU");
			goto out;
		}
	}
	if (command_one_feeder(&writers[0], FEEDER_COMMAND_RECOVERY_GO)) {
		perror("release E3 fault leader");
		goto out;
	}
	for (attempt = 0; attempt < WAIT_ATTEMPTS; attempt++) {
		if (read_v2_forensic(e3_map_fd, &forensic))
			goto out;
		if (forensic.runtime_magic == V2_FORENSIC_RUNTIME_MAGIC) {
			marker_observed = 1;
			break;
		}
		sched_yield();
	}
	if (!marker_observed) {
		fprintf(stderr, "E3 forensic marker was not observable\n");
		goto out;
	}
	if (ptrace(PTRACE_SYSCALL, writers[1].pid, NULL, NULL)) {
		perror("release one post-marker BusyBox syscall entry");
		goto out;
	}
	for (attempt = 0; attempt < WAIT_ATTEMPTS; attempt++) {
		if (recovery_status(control, file, enroll.route_id, &recovery)) {
			perror("wait for one-call E3 recovery");
			goto out;
		}
		if (recovery.recovery_phase ==
			    EBPFOS_FILE_RECOVERY_PUBLISHED_E4 &&
		    recovery.admission_gate == EBPFOS_FILE_ADMISSION_E4_OPEN)
			break;
		sched_yield();
	}
	if (attempt == WAIT_ATTEMPTS) {
		errno = ETIMEDOUT;
		perror("wait for one-call E3 recovery");
		goto out;
	}
	{
		struct user_regs_struct regs;
		int status;

		if (wait_for_trace_stop(writers[1].pid, &status) ||
		    WSTOPSIG(status) != (SIGTRAP | 0x80) ||
		    ptrace(PTRACE_GETREGS, writers[1].pid, NULL, &regs) ||
		    (int64_t)regs.rax != RECORD_SIZE) {
			errno = EPROTO;
			perror("observe one-call E3 recovery syscall exit");
			goto out;
		}
	}
	for (index = 1; index < WRITER_COUNT; index++) {
		if (ptrace(PTRACE_CONT, writers[index].pid, NULL, NULL)) {
			perror("release deferred BusyBox syscall entry");
			goto out;
		}
	}
	if (collect_feeder_events(writers, FEEDER_EVENT_RECOVERY_DONE)) {
		perror("finish synchronized E3 fault tranche");
		goto out;
	}
	if (finish_feeders(writers)) {
		fprintf(stderr, "one or more concurrent feeders failed\n");
		goto out;
	}
	feeders_finished = 1;
	if (finish_writers(writers)) {
		fprintf(stderr, "one or more BusyBox dd writers failed\n");
		goto out;
	}
	workers_finished = 1;
	if (sched_setscheduler(0, recovery_controller_policy,
			       &recovery_controller_parameters)) {
		perror("restore recovery controller scheduler");
		goto out;
	}
	recovery_controller_realtime = 0;
	if (sched_setaffinity(0, sizeof(recovery_controller_affinity),
			      &recovery_controller_affinity)) {
		perror("restore recovery controller affinity");
		goto out;
	}
	recovery_controller_pinned = 0;
	if (wait_for_writes(control, file, TOTAL_RECORDS, &after) ||
	    recovery_status(control, file, enroll.route_id, &recovery) ||
	    read_v2_forensic(e3_map_fd, &forensic)) {
		perror("query completed E3-to-E4 workload");
		goto out;
	}
#ifdef EBPFOS_SIGNED_FAULT_TEST
	if (admitted_component_status(control, &e2_component,
				      EBPFOS_ADMISSION_CONSUMED, 1, &e2_info) ||
	    admitted_component_status(control, &e3_component,
				      EBPFOS_ADMISSION_CONSUMED, 2, &e3_info) ||
	    admitted_component_status(control, &e4_component,
				      EBPFOS_ADMISSION_CONSUMED, 2, &e4_info) ||
	    file_admission_status(control, file, enroll.route_id,
				  &e4_admission)) {
		perror("query consumed signed recovery identities");
		goto out;
	}
	if (!e4_admission.active_present || e4_admission.candidate_present ||
	    e4_admission.provider_id != after.provider_id ||
	    e4_admission.epoch != after.epoch ||
	    e4_admission.active.binding_kind != EBPFOS_ADMITTED_BINDING_BPF ||
	    e4_admission.active.admission_state != EBPFOS_ADMISSION_CONSUMED ||
	    e4_admission.active.policy_generation != 2 ||
	    e4_admission.active.grant_id != e4_component.grant_id ||
	    e4_admission.active.prog_id != e4_component.prog_id ||
	    e4_admission.active.map_id != e4_component.map_id ||
	    memcmp(e4_admission.active.policy_record_digest,
		   policy_g2.policy_record_digest, 32) ||
	    memcmp(e4_admission.active.content_digest,
		   e4_component.content_digest, 32)) {
		fprintf(stderr, "published signed E4 identity mismatch\n");
		goto out;
	}
#endif

	recovery_suffix = recovery.committed_deltas -
		(RECOVERY_FAULT_ORDINAL - 1U);
	if (recovery.base_size > SIZE_MAX - recovery.committed_delta_bytes) {
		fprintf(stderr, "E3 size overflow\n");
		goto out;
	}
	e3_size = (size_t)(recovery.base_size +
			 recovery.committed_delta_bytes);
	if (recovery.retry_sequence <= recovery.base_sequence ||
	    recovery.retry_sequence - recovery.base_sequence - 1U >
		(SIZE_MAX - recovery.base_size) / RECORD_SIZE) {
		fprintf(stderr, "retry offset overflow\n");
		goto out;
	}
	fault_commit_offset = (size_t)recovery.base_size +
		(size_t)(recovery.retry_sequence - recovery.base_sequence - 1U) *
			RECORD_SIZE;
	if (!marker_observed ||
	    recovery.recovery_id != recovery_begin.recovery_id ||
	    recovery.active_provider_id != recovery_begin.e4_provider_id ||
	    recovery.active_epoch != recovery_begin.e4_epoch ||
	    recovery.active_schema_hash != EBPFOS_FILE_SCHEMA_V2 ||
	    recovery.recovery_phase != EBPFOS_FILE_RECOVERY_PUBLISHED_E4 ||
	    recovery.admission_gate != EBPFOS_FILE_ADMISSION_E4_OPEN ||
	    recovery.recovery_trigger !=
		EBPFOS_FILE_RECOVERY_TRIGGER_TYPED_FAULT ||
	    recovery.admitted_e3 || recovery.admitted_e4 ||
	    !recovery.e4_ready ||
	    recovery.log_capacity != RECOVERY_LOG_CAPACITY ||
	    recovery.fault_reason != V2_FAULT_REASON ||
	    recovery.fatal_error || !recovery.fault_invocation_id ||
	    recovery.fault_acquire_id != e3_arm_acquire_id + 1U ||
	    recovery.fence_acquire_id <= recovery.fault_acquire_id ||
	    recovery.fault_epoch != recovery_begin.e3_epoch ||
	    recovery.fault_sequence !=
		recovery.base_sequence + RECOVERY_FAULT_ORDINAL ||
	    recovery.trigger_invocation_id != recovery.fault_invocation_id ||
	    recovery.trigger_acquire_id != recovery.fault_acquire_id ||
	    recovery.trigger_sequence != recovery.fault_sequence ||
	    recovery.trigger_epoch != recovery.fault_epoch ||
	    recovery.committed_deltas < RECOVERY_FAULT_ORDINAL ||
	    recovery.committed_deltas > WRITER_COUNT - 1U ||
	    recovery.committed_deltas > RECOVERY_LOG_CAPACITY ||
	    recovery.fence_acquire_id - recovery.fault_acquire_id !=
		recovery.committed_deltas ||
	    !recovery_suffix ||
	    recovery.committed_delta_bytes !=
		recovery.committed_deltas * RECORD_SIZE ||
	    recovery.frozen_deltas != recovery.committed_deltas ||
	    recovery.replayed_deltas != recovery.committed_deltas ||
	    recovery.backpressure_waits ||
	    recovery.e3_write_attempts !=
		recovery.committed_deltas + recovery.faults_observed ||
	    recovery.faults_observed != 1U || recovery.coalesced_faults ||
	    recovery.pending_retries || recovery.retry_commits != 1U ||
	    recovery.retry_failures || recovery.unretried_invocations ||
	    recovery.capacity_triggers ||
	    recovery.retry_count != 1U ||
	    recovery.retry_invocation_id != recovery.fault_invocation_id ||
	    recovery.retry_acquire_id <= recovery.fence_acquire_id ||
	    recovery.retry_epoch != recovery_begin.e4_epoch ||
	    recovery.retry_sequence <=
		recovery.base_sequence + recovery.committed_deltas ||
	    recovery.retry_sequence > TOTAL_RECORDS ||
	    recovery.retry_result != RECORD_SIZE ||
	    fault_commit_offset + RECORD_SIZE > expected_size ||
	    forensic.config_magic != V2_FORENSIC_CONFIG_MAGIC ||
	    forensic.config_version != V2_FORENSIC_CONFIG_VERSION ||
	    forensic.fault_ordinal != RECOVERY_FAULT_ORDINAL ||
	    forensic.foreground_writes != RECOVERY_FAULT_ORDINAL ||
	    forensic.runtime_generation != 1U ||
	    forensic.runtime_magic != V2_FORENSIC_RUNTIME_MAGIC ||
	    forensic.route_id != enroll.route_id ||
	    forensic.epoch != recovery_begin.e3_epoch ||
	    forensic.sequence != recovery.fault_sequence ||
	    forensic.file_cookie != writers[0].cookie ||
	    forensic.visible_size !=
		recovery.base_size +
			(RECOVERY_FAULT_ORDINAL - 1U) * RECORD_SIZE ||
	    forensic.offset != forensic.visible_size ||
	    forensic.count != RECORD_SIZE ||
	    forensic.payload_size != RECORD_SIZE ||
	    forensic.flags !=
		(EBPFOS_FILE_F_APPEND | EBPFOS_FILE_F_FOREGROUND) ||
	    forensic.payload_digest != digest_bytes(forensic.payload,
						    RECORD_SIZE) ||
	    memcmp(forensic.reserved, zero_forensic.reserved,
		   sizeof(forensic.reserved)) ||
	    after.visible_size != expected_size ||
	    after.native_backing_size != retired_backing_size ||
	    after.write_calls != TOTAL_RECORDS ||
	    after.write_bytes != (uint64_t)TOTAL_RECORDS * RECORD_SIZE ||
	    after.last_sequence != TOTAL_RECORDS ||
	    after.native_read_body_calls != retired_native_reads ||
	    after.native_write_body_calls != retired_native_writes ||
	    after.provider_id != recovery_begin.e4_provider_id ||
	    after.epoch != recovery_begin.e4_epoch ||
	    after.provider_kind != EBPFOS_PROVIDER_BPF ||
	    after.active_schema_hash != EBPFOS_FILE_SCHEMA_V2 ||
	    after.active_prog_id != recovery_begin.e4_prog_id ||
	    after.active_map_id != recovery_begin.e4_map_id ||
	    after.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    !after.native_retired || after.fault_count != 1U ||
	    !stable_route_identity(&before, &after)) {
		fprintf(stderr,
			"E3/E4 recovery mismatch acquire=%llu/%llu/%llu/%llu committed=%llu frozen=%llu replayed=%llu attempts=%llu faults=%llu retry=%llu/%llu result=%d marker=%d forensic=%llx after=%llu/%zu sequence=%llu/%u native=%llu/%llu\n",
			(unsigned long long)e3_arm_acquire_id,
			(unsigned long long)recovery.fault_acquire_id,
			(unsigned long long)recovery.fence_acquire_id,
			(unsigned long long)recovery.retry_acquire_id,
			(unsigned long long)recovery.committed_deltas,
			(unsigned long long)recovery.frozen_deltas,
			(unsigned long long)recovery.replayed_deltas,
			(unsigned long long)recovery.e3_write_attempts,
			(unsigned long long)recovery.faults_observed,
			(unsigned long long)recovery.retry_commits,
			(unsigned long long)recovery.retry_failures,
			recovery.retry_result, marker_observed,
			(unsigned long long)forensic.runtime_magic,
			(unsigned long long)after.visible_size,
			expected_size,
			(unsigned long long)after.last_sequence,
			TOTAL_RECORDS,
			(unsigned long long)after.native_read_body_calls,
			(unsigned long long)after.native_write_body_calls);
		fprintf(stderr, "strong E3-to-E4 recovery oracle mismatch\n");
		goto out;
	}
	for (index = 0; index < WRITER_COUNT; index++) {
		struct ebpfos_ioc_file_status cookie_status;

		if (file_status(control, writers[index].file_fd, &cookie_status) ||
		    cookie_status.file_cookie != writers[index].cookie ||
		    !stable_route_identity(&writers[index].initial_status,
				   &cookie_status)) {
			fprintf(stderr, "stable OFD/authority identity changed\n");
			goto out;
		}
	}
	if (pread(file, observed, expected_size, 0) != (ssize_t)expected_size) {
		fprintf(stderr, "streaming POSIX read failed errno=%d\n", errno);
		goto out;
	}
	if (verify_record_model(observed, prefix, RECORDS_PER_WRITER) ||
	    verify_v2_map(v2_map_fd, e2_base_bytes, e2_stage_size,
			  e2_stage_writes) ||
	    verify_v2_map(e3_map_fd, observed, e3_size,
			  recovery.base_sequence + recovery.committed_deltas) ||
	    memcmp(forensic.payload, observed + fault_commit_offset,
		   RECORD_SIZE) ||
	    verify_v2_map(e4_map_fd, observed, expected_size, TOTAL_RECORDS) ||
	    read_v2_forensic(e4_map_fd, &e4_forensic) ||
	    memcmp(&e4_forensic, &zero_forensic, sizeof(e4_forensic))) {
		fprintf(stderr, "raw E2/E3/E4 map history oracle mismatch\n");
		goto out;
	}
	if (file_status(control, file, &after_read) ||
	    after_read.visible_size != expected_size ||
	    after_read.native_backing_size != retired_backing_size ||
	    after_read.native_read_body_calls != retired_native_reads ||
	    after_read.native_write_body_calls != retired_native_writes ||
	    after_read.read_calls != 1U ||
	    after_read.read_bytes != expected_size ||
	    after_read.last_sequence != TOTAL_RECORDS + 1U ||
	    after_read.fault_count != 1U ||
	    after_read.provider_id != recovery_begin.e4_provider_id ||
	    !after_read.native_retired ||
	    !stable_route_identity(&before, &after_read)) {
		fprintf(stderr, "retired-native E4 read oracle mismatch\n");
		goto out;
	}
	recovery_retire.file_fd = file;
	recovery_retire.recovery_id = recovery.recovery_id;
	recovery_retire.expected_route_id = enroll.route_id;
	recovery_retire.expected_provider_id = after_read.provider_id;
	recovery_retire.expected_epoch = after_read.epoch;
	recovery_retire.expected_schema_hash = EBPFOS_FILE_SCHEMA_V2;
	if (ioctl(control, EBPFOS_IOC_FILE_RECOVERY_RETIRE,
		  &recovery_retire)) {
		perror("retire published recovery evidence");
		goto out;
	}
	errno = 0;
	if (recovery_status(control, file, enroll.route_id,
			    &absent_recovery) != -1 ||
	    errno != ENOENT ||
	    pread(file, post_retire, sizeof(post_retire),
		  fault_commit_offset) !=
		(ssize_t)sizeof(post_retire) ||
	    memcmp(post_retire, observed + fault_commit_offset,
		   sizeof(post_retire)) ||
	    file_status(control, file, &retired_status) ||
	    retired_status.provider_id != after_read.provider_id ||
	    retired_status.epoch != after_read.epoch ||
	    retired_status.active_prog_id != after_read.active_prog_id ||
	    retired_status.active_map_id != after_read.active_map_id ||
	    retired_status.active_schema_hash != EBPFOS_FILE_SCHEMA_V2 ||
	    retired_status.provider_kind != EBPFOS_PROVIDER_BPF ||
	    retired_status.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    !retired_status.native_retired ||
	    retired_status.native_backing_size != retired_backing_size ||
	    retired_status.native_read_body_calls != retired_native_reads ||
	    retired_status.native_write_body_calls != retired_native_writes ||
	    retired_status.read_calls != 2U ||
	    retired_status.read_bytes != expected_size + RECORD_SIZE ||
	    retired_status.last_sequence != TOTAL_RECORDS + 2U ||
	    retired_status.write_calls != TOTAL_RECORDS ||
	    retired_status.write_bytes !=
		(uint64_t)TOTAL_RECORDS * RECORD_SIZE ||
	    !stable_route_identity(&before, &retired_status)) {
		fprintf(stderr, "recovery-retire/E4 continuity oracle mismatch\n");
		goto out;
	}

#ifdef EBPFOS_SIGNED_FAULT_TEST
	split_publish.file_fd = file;
	split_publish.reader_admission_fd =
		split_reader_component.admission_fd;
	split_publish.writer_admission_fd =
		split_writer_component.admission_fd;
	split_publish.expected_route_id = enroll.route_id;
	split_publish.expected_provider_id = retired_status.provider_id;
	split_publish.expected_epoch = retired_status.epoch;
	memcpy(split_publish.expected_active_content_digest,
	       e4_component.content_digest,
	       sizeof(split_publish.expected_active_content_digest));
	{
		struct ebpfos_ioc_file_split_publish_experimental swapped =
			split_publish;

		swapped.reader_admission_fd =
			split_writer_component.admission_fd;
		swapped.writer_admission_fd =
			split_reader_component.admission_fd;
		errno = 0;
		if (ioctl(control,
			  EBPFOS_IOC_FILE_SPLIT_PUBLISH_EXPERIMENTAL,
			  &swapped) != -1 || errno != EPROTOTYPE ||
		    admitted_component_status(control,
				      &split_reader_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &split_reader_consumed_info) ||
		    admitted_component_status(control,
				      &split_writer_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &split_writer_consumed_info)) {
			fprintf(stderr,
				"swapped split roles did not fail atomically\n");
			goto out;
		}
	}
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_PUBLISH_EXPERIMENTAL,
		  &split_publish)) {
		perror("publish signed split authority views");
		goto out;
	}
	if (split_publish.route_id != enroll.route_id ||
	    split_publish.implementation_provider_id !=
		    retired_status.provider_id ||
	    split_publish.graph_epoch != retired_status.epoch ||
	    split_publish.publish_frontier != retired_status.last_sequence ||
	    !split_publish.reader_provider_id ||
	    !split_publish.writer_provider_id ||
	    split_publish.reader_provider_id ==
		    split_publish.writer_provider_id ||
	    split_publish.transition_id != EBPFOS_SPLIT_TRANSITION_ID ||
	    split_publish.reader_grant_id != split_reader_component.grant_id ||
	    split_publish.writer_grant_id != split_writer_component.grant_id ||
	    split_publish.graph_shape != EBPFOS_SPLIT_GRAPH_SHAPE ||
	    split_publish.reader_state != EBPFOS_ADMISSION_CONSUMED ||
	    split_publish.writer_state != EBPFOS_ADMISSION_CONSUMED ||
	    split_publish.reader_prog_id != split_reader_component.prog_id ||
	    split_publish.reader_map_id != split_reader_component.map_id ||
	    split_publish.writer_prog_id != split_writer_component.prog_id ||
	    split_publish.writer_map_id != split_writer_component.map_id ||
	    split_publish.reader_prog_id == split_publish.writer_prog_id ||
	    split_publish.reader_map_id == split_publish.writer_map_id ||
	    memcmp(split_publish.reader_content_digest,
		   split_reader_component.content_digest, 32) ||
	    memcmp(split_publish.writer_content_digest,
		   split_writer_component.content_digest, 32) ||
	    admitted_component_status(control, &split_reader_component,
				      EBPFOS_ADMISSION_CONSUMED, 2,
				      &split_reader_consumed_info) ||
	    admitted_component_status(control, &split_writer_component,
				      EBPFOS_ADMISSION_CONSUMED, 2,
				      &split_writer_consumed_info)) {
		fprintf(stderr, "atomic split publication oracle mismatch\n");
		goto out;
	}
	if (verify_v2_map(split_reader_component.map_fd, observed, expected_size,
			  retired_status.last_sequence) ||
	    verify_v2_map(split_writer_component.map_fd, observed, expected_size,
			  retired_status.last_sequence) ||
	    read_v2_forensic(split_reader_component.map_fd,
			     &split_reader_forensic) ||
	    read_v2_forensic(split_writer_component.map_fd,
			     &split_writer_forensic) ||
	    memcmp(&split_reader_forensic, &zero_forensic,
		   sizeof(split_reader_forensic)) ||
	    memcmp(&split_writer_forensic, &zero_forensic,
		   sizeof(split_writer_forensic))) {
		fprintf(stderr, "split role state import oracle mismatch\n");
		goto out;
	}
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_PUBLISH_EXPERIMENTAL,
		  &split_publish) != -1 || errno != EALREADY) {
		fprintf(stderr, "consumed split pair was reusable errno=%d\n", errno);
		goto out;
	}
	split_size = expected_size + 2U * RECORD_SIZE;
	{
		unsigned char *expanded = realloc(observed, split_size);

		if (!expanded) {
			perror("grow split authority-view oracle");
			goto out;
		}
		observed = expanded;
	}
	if (make_record(split_record, 7U, TOTAL_RECORDS)) {
		fprintf(stderr, "construct split authority-view record failed\n");
		goto out;
	}
	memcpy(observed + expected_size, split_record, RECORD_SIZE);
	if (write(file, split_record, RECORD_SIZE) != RECORD_SIZE ||
	    pread(file, split_tail, RECORD_SIZE, expected_size) != RECORD_SIZE ||
	    memcmp(split_tail, split_record, RECORD_SIZE)) {
		fprintf(stderr, "first independent split round failed\n");
		goto out;
	}
	if (make_record(split_record, 8U, TOTAL_RECORDS + 1U)) {
		fprintf(stderr, "construct second split record failed\n");
		goto out;
	}
	memcpy(observed + expected_size + RECORD_SIZE, split_record, RECORD_SIZE);
	if (write(file, split_record, RECORD_SIZE) != RECORD_SIZE ||
	    pread(file, split_tail, RECORD_SIZE,
		  expected_size + RECORD_SIZE) != RECORD_SIZE ||
	    memcmp(split_tail, split_record, RECORD_SIZE) ||
	    verify_v2_map(split_writer_component.map_fd, observed, split_size,
			  retired_status.last_sequence + 3U) ||
	    verify_v2_map(split_reader_component.map_fd, observed, split_size,
			  retired_status.last_sequence + 3U) ||
	    verify_v2_map(e4_map_fd, observed, expected_size,
			  TOTAL_RECORDS) ||
	    file_status(control, file, &split_status) ||
	    split_status.provider_id != retired_status.provider_id ||
	    split_status.epoch != retired_status.epoch ||
	    split_status.active_prog_id != retired_status.active_prog_id ||
	    split_status.active_map_id != retired_status.active_map_id ||
	    split_status.visible_size != split_size ||
	    split_status.last_sequence != retired_status.last_sequence + 4U ||
	    split_status.write_calls != retired_status.write_calls + 2U ||
	    split_status.write_bytes !=
		    retired_status.write_bytes + 2U * RECORD_SIZE ||
	    split_status.read_calls != retired_status.read_calls + 2U ||
	    split_status.read_bytes !=
		    retired_status.read_bytes + 2U * RECORD_SIZE ||
	    !stable_route_identity(&retired_status, &split_status)) {
		fprintf(stderr,
			"independent split dispatch/replay oracle mismatch\n");
		goto out;
	}

	split_arm.file_fd = file;
	split_arm.operation = EBPFOS_FILE_SPLIT_CONTROL_ARM_REPLAY_FAULT;
	split_arm.expected_route_id = enroll.route_id;
	split_arm.expected_graph_epoch = split_publish.graph_epoch;
	split_arm.expected_reader_frontier =
		retired_status.last_sequence + 3U;
	split_arm.expected_writer_frontier =
		retired_status.last_sequence + 3U;
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_CONTROL_EXPERIMENTAL,
		  &split_arm) ||
	    split_arm.route_id != enroll.route_id ||
	    split_arm.graph_epoch != split_publish.graph_epoch ||
	    split_arm.reader_frontier != retired_status.last_sequence + 3U ||
	    split_arm.writer_frontier != retired_status.last_sequence + 3U ||
	    split_arm.pending_sequence || split_arm.pending_size ||
	    split_arm.visible_size != split_size || split_arm.repaired_bytes ||
	    split_arm.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    split_arm.admission_gate != EBPFOS_FILE_ADMISSION_BPF_OPEN ||
	    split_arm.repair_pending || !split_arm.replay_fault_armed) {
		fprintf(stderr, "arm split replay fault oracle mismatch errno=%d\n",
			errno);
		goto out;
	}
	repair_size = split_size + RECORD_SIZE;
	{
		unsigned char *expanded = realloc(observed, repair_size);

		if (!expanded) {
			perror("grow split repair oracle");
			goto out;
		}
		observed = expanded;
	}
	if (make_record(repair_record, 9U, TOTAL_RECORDS + 2U)) {
		fprintf(stderr, "construct split repair record failed\n");
		goto out;
	}
	memcpy(observed + split_size, repair_record, RECORD_SIZE);
	if (write(file, repair_record, RECORD_SIZE) != RECORD_SIZE) {
		fprintf(stderr,
			"writer commit was not acknowledged exactly once errno=%d\n",
			errno);
		goto out;
	}
	errno = 0;
	if (pread(file, repair_tail, RECORD_SIZE, split_size) != -1 ||
	    errno != EIO) {
		fprintf(stderr, "fenced split reader remained observable errno=%d\n",
			errno);
		goto out;
	}

	memset(&split_writer_ahead, 0, sizeof(split_writer_ahead));
	split_writer_ahead.file_fd = file;
	split_writer_ahead.operation = EBPFOS_FILE_SPLIT_CONTROL_STATUS;
	split_writer_ahead.expected_route_id = enroll.route_id;
	split_writer_ahead.expected_graph_epoch = split_publish.graph_epoch;
	split_writer_ahead.expected_reader_frontier =
		retired_status.last_sequence + 3U;
	split_writer_ahead.expected_writer_frontier =
		retired_status.last_sequence + 5U;
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_CONTROL_EXPERIMENTAL,
		  &split_writer_ahead) ||
	    split_writer_ahead.route_id != enroll.route_id ||
	    split_writer_ahead.graph_epoch != split_publish.graph_epoch ||
	    split_writer_ahead.reader_frontier !=
		    retired_status.last_sequence + 3U ||
	    split_writer_ahead.writer_frontier !=
		    retired_status.last_sequence + 5U ||
	    split_writer_ahead.pending_sequence !=
		    retired_status.last_sequence + 5U ||
	    split_writer_ahead.pending_file_cookie != split_status.file_cookie ||
	    split_writer_ahead.pending_visible_before != split_size ||
	    split_writer_ahead.pending_visible_after != repair_size ||
	    split_writer_ahead.pending_size != RECORD_SIZE ||
	    split_writer_ahead.pending_digest !=
		    digest_bytes(repair_record, RECORD_SIZE) ||
	    split_writer_ahead.visible_size != repair_size ||
	    split_writer_ahead.repaired_bytes ||
	    split_writer_ahead.route_state != EBPFOS_FILE_ROUTE_FENCED ||
	    split_writer_ahead.admission_gate != EBPFOS_FILE_ADMISSION_FAILED ||
	    !split_writer_ahead.repair_pending ||
	    split_writer_ahead.replay_fault_armed ||
	    file_status(control, file, &split_fenced_status) ||
	    split_fenced_status.visible_size != repair_size ||
	    split_fenced_status.last_sequence !=
		    retired_status.last_sequence + 5U ||
	    split_fenced_status.write_calls != split_status.write_calls + 1U ||
	    split_fenced_status.write_bytes !=
		    split_status.write_bytes + RECORD_SIZE ||
	    split_fenced_status.read_calls != split_status.read_calls ||
	    split_fenced_status.read_bytes != split_status.read_bytes ||
	    split_fenced_status.fault_count != split_status.fault_count + 1U ||
	    split_fenced_status.route_state != EBPFOS_FILE_ROUTE_FENCED ||
	    !stable_route_identity(&split_status, &split_fenced_status) ||
	    verify_v2_map(split_writer_component.map_fd, observed, repair_size,
			  retired_status.last_sequence + 5U) ||
	    verify_v2_map(split_reader_component.map_fd, observed, split_size,
			  retired_status.last_sequence + 3U) ||
	    verify_v2_map(e4_map_fd, observed, expected_size, TOTAL_RECORDS)) {
		fprintf(stderr, "writer-ahead split oracle mismatch errno=%d\n",
			errno);
		goto out;
	}

	split_failed_repair = split_writer_ahead;
	split_failed_repair.operation =
		EBPFOS_FILE_SPLIT_CONTROL_REPAIR_READER;
	split_failed_repair.flags =
		EBPFOS_FILE_SPLIT_CONTROL_F_CORRUPT_IMPORT;
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_CONTROL_EXPERIMENTAL,
		  &split_failed_repair) != -1 || errno != EREMOTEIO) {
		fprintf(stderr,
			"corrupt split repair did not fail validation errno=%d\n",
			errno);
		goto out;
	}
	memset(&split_failed_repair, 0, sizeof(split_failed_repair));
	split_failed_repair.file_fd = file;
	split_failed_repair.operation = EBPFOS_FILE_SPLIT_CONTROL_STATUS;
	split_failed_repair.expected_route_id = enroll.route_id;
	split_failed_repair.expected_graph_epoch = split_publish.graph_epoch;
	split_failed_repair.expected_reader_frontier =
		retired_status.last_sequence + 3U;
	split_failed_repair.expected_writer_frontier =
		retired_status.last_sequence + 5U;
	corrupt_reader = malloc(repair_size);
	if (!corrupt_reader) {
		perror("allocate corrupt reader oracle");
		goto out;
	}
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_CONTROL_EXPERIMENTAL,
		  &split_failed_repair) ||
	    split_failed_repair.reader_frontier !=
		    split_writer_ahead.reader_frontier ||
	    split_failed_repair.writer_frontier !=
		    split_writer_ahead.writer_frontier ||
	    split_failed_repair.pending_sequence !=
		    split_writer_ahead.pending_sequence ||
	    split_failed_repair.pending_file_cookie !=
		    split_writer_ahead.pending_file_cookie ||
	    split_failed_repair.pending_visible_before !=
		    split_writer_ahead.pending_visible_before ||
	    split_failed_repair.pending_visible_after !=
		    split_writer_ahead.pending_visible_after ||
	    split_failed_repair.pending_size != split_writer_ahead.pending_size ||
	    split_failed_repair.pending_digest !=
		    split_writer_ahead.pending_digest ||
	    split_failed_repair.route_state != EBPFOS_FILE_ROUTE_FENCED ||
	    split_failed_repair.admission_gate !=
		    EBPFOS_FILE_ADMISSION_FAILED ||
	    !split_failed_repair.repair_pending ||
	    file_status(control, file, &split_failed_status) ||
	    split_failed_status.last_sequence != split_fenced_status.last_sequence ||
	    split_failed_status.visible_size != split_fenced_status.visible_size ||
	    split_failed_status.write_calls != split_fenced_status.write_calls ||
	    split_failed_status.read_calls != split_fenced_status.read_calls ||
	    split_failed_status.fault_count != split_fenced_status.fault_count ||
	    split_failed_status.route_state != EBPFOS_FILE_ROUTE_FENCED ||
	    read_v2_map(split_reader_component.map_fd, corrupt_reader,
			repair_size, retired_status.last_sequence + 5U) ||
	    corrupt_reader[0] != (unsigned char)(observed[0] ^ 1U) ||
	    memcmp(corrupt_reader + 1, observed + 1, repair_size - 1U) ||
	    verify_v2_map(split_writer_component.map_fd, observed, repair_size,
			  retired_status.last_sequence + 5U)) {
		fprintf(stderr,
			"failed split repair did not remain closed errno=%d\n",
			errno);
		goto out;
	}

	split_repaired = split_writer_ahead;
	split_repaired.operation = EBPFOS_FILE_SPLIT_CONTROL_REPAIR_READER;
	split_repaired.flags = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_CONTROL_EXPERIMENTAL,
		  &split_repaired) ||
	    split_repaired.reader_frontier !=
		    retired_status.last_sequence + 5U ||
	    split_repaired.writer_frontier !=
		    retired_status.last_sequence + 5U ||
	    split_repaired.pending_sequence || split_repaired.pending_size ||
	    split_repaired.pending_digest ||
	    split_repaired.visible_size != repair_size ||
	    split_repaired.repaired_bytes != repair_size ||
	    split_repaired.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    split_repaired.admission_gate != EBPFOS_FILE_ADMISSION_BPF_OPEN ||
	    split_repaired.repair_pending || split_repaired.replay_fault_armed ||
	    pread(file, repair_tail, RECORD_SIZE, split_size) != RECORD_SIZE ||
	    memcmp(repair_tail, repair_record, RECORD_SIZE) ||
	    file_status(control, file, &split_repaired_status) ||
	    split_repaired_status.visible_size != repair_size ||
	    split_repaired_status.last_sequence !=
		    retired_status.last_sequence + 6U ||
	    split_repaired_status.write_calls != split_status.write_calls + 1U ||
	    split_repaired_status.write_bytes !=
		    split_status.write_bytes + RECORD_SIZE ||
	    split_repaired_status.read_calls != split_status.read_calls + 1U ||
	    split_repaired_status.read_bytes !=
		    split_status.read_bytes + RECORD_SIZE ||
	    split_repaired_status.fault_count != split_status.fault_count + 1U ||
	    split_repaired_status.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    !stable_route_identity(&split_status, &split_repaired_status) ||
	    verify_v2_map(split_writer_component.map_fd, observed, repair_size,
			  retired_status.last_sequence + 5U) ||
	    verify_v2_map(split_reader_component.map_fd, observed, repair_size,
			  retired_status.last_sequence + 5U) ||
	    verify_v2_map(e4_map_fd, observed, expected_size, TOTAL_RECORDS)) {
		fprintf(stderr, "successful split reader repair oracle mismatch errno=%d\n",
			errno);
		goto out;
	}

	split_stale_retire = split_repaired;
	split_stale_retire.operation =
		EBPFOS_FILE_SPLIT_CONTROL_RETIRE_LINEAGE;
	split_stale_retire.flags = 0;
	split_stale_retire.expected_reader_frontier =
		retired_status.last_sequence + 4U;
	split_stale_retire.expected_writer_frontier =
		retired_status.last_sequence + 5U;
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_CONTROL_EXPERIMENTAL,
		  &split_stale_retire) != -1 || errno != ESTALE) {
		fprintf(stderr, "stale split lineage retirement succeeded errno=%d\n",
			errno);
		goto out;
	}

	memset(&split_pre_retire, 0, sizeof(split_pre_retire));
	split_pre_retire.file_fd = file;
	split_pre_retire.operation = EBPFOS_FILE_SPLIT_CONTROL_STATUS;
	split_pre_retire.expected_route_id = enroll.route_id;
	split_pre_retire.expected_graph_epoch = split_publish.graph_epoch;
	split_pre_retire.expected_reader_frontier =
		retired_status.last_sequence + 5U;
	split_pre_retire.expected_writer_frontier =
		retired_status.last_sequence + 5U;
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_CONTROL_EXPERIMENTAL,
		  &split_pre_retire) ||
	    split_pre_retire.route_id != enroll.route_id ||
	    split_pre_retire.graph_epoch != split_publish.graph_epoch ||
	    split_pre_retire.reader_frontier !=
		    retired_status.last_sequence + 5U ||
	    split_pre_retire.writer_frontier !=
		    retired_status.last_sequence + 5U ||
	    split_pre_retire.pending_sequence ||
	    split_pre_retire.repair_pending ||
	    split_pre_retire.replay_fault_armed ||
	    split_pre_retire.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    split_pre_retire.admission_gate != EBPFOS_FILE_ADMISSION_BPF_OPEN ||
	    split_pre_retire.lineage_provider_id != retired_status.provider_id ||
	    split_pre_retire.lineage_prog_id != e4_component.prog_id ||
	    split_pre_retire.lineage_map_id != e4_component.map_id ||
	    !split_pre_retire.lineage_acquires ||
	    split_pre_retire.lineage_acquires_at_retire ||
	    split_pre_retire.lineage_retired) {
		fprintf(stderr, "pre-retirement split lineage oracle mismatch errno=%d\n",
			errno);
		goto out;
	}

	split_retired = split_pre_retire;
	split_retired.operation = EBPFOS_FILE_SPLIT_CONTROL_RETIRE_LINEAGE;
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_CONTROL_EXPERIMENTAL,
		  &split_retired) ||
	    split_retired.route_id != enroll.route_id ||
	    split_retired.graph_epoch != split_publish.graph_epoch ||
	    split_retired.reader_frontier !=
		    retired_status.last_sequence + 5U ||
	    split_retired.writer_frontier !=
		    retired_status.last_sequence + 5U ||
	    split_retired.pending_sequence || split_retired.repair_pending ||
	    split_retired.replay_fault_armed ||
	    split_retired.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    split_retired.admission_gate != EBPFOS_FILE_ADMISSION_BPF_OPEN ||
	    split_retired.lineage_provider_id != retired_status.provider_id ||
	    split_retired.lineage_prog_id != e4_component.prog_id ||
	    split_retired.lineage_map_id != e4_component.map_id ||
	    split_retired.lineage_acquires !=
		    split_pre_retire.lineage_acquires ||
	    split_retired.lineage_acquires_at_retire !=
		    split_pre_retire.lineage_acquires ||
	    !split_retired.lineage_retired) {
		fprintf(stderr, "split lineage retirement oracle mismatch errno=%d\n",
			errno);
		goto out;
	}
	lineage_acquires_at_retire =
		split_retired.lineage_acquires_at_retire;
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_CONTROL_EXPERIMENTAL,
		  &split_retired) != -1 || errno != EALREADY) {
		fprintf(stderr, "split lineage retirement was reusable errno=%d\n",
			errno);
		goto out;
	}

	memset(&split_pre_retire, 0, sizeof(split_pre_retire));
	split_pre_retire.file_fd = file;
	split_pre_retire.operation = EBPFOS_FILE_SPLIT_CONTROL_STATUS;
	split_pre_retire.expected_route_id = enroll.route_id;
	split_pre_retire.expected_graph_epoch = split_publish.graph_epoch;
	split_pre_retire.expected_reader_frontier =
		retired_status.last_sequence + 5U;
	split_pre_retire.expected_writer_frontier =
		retired_status.last_sequence + 5U;
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_CONTROL_EXPERIMENTAL,
		  &split_pre_retire) ||
	    !split_pre_retire.lineage_retired ||
	    split_pre_retire.lineage_acquires != lineage_acquires_at_retire ||
	    split_pre_retire.lineage_acquires_at_retire !=
		    lineage_acquires_at_retire ||
	    file_status(control, file, &split_retired_status) ||
	    split_retired_status.active_prog_id ||
	    split_retired_status.active_map_id ||
	    split_retired_status.provider_id != retired_status.provider_id ||
	    split_retired_status.epoch != retired_status.epoch ||
	    split_retired_status.visible_size != repair_size ||
	    split_retired_status.last_sequence !=
		    retired_status.last_sequence + 6U ||
	    split_retired_status.write_calls != split_repaired_status.write_calls ||
	    split_retired_status.read_calls != split_repaired_status.read_calls ||
	    split_retired_status.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    !stable_route_identity(&split_repaired_status,
				   &split_retired_status)) {
		fprintf(stderr, "retired split lineage remained live errno=%d\n",
			errno);
		goto out;
	}

	if (close(e4_prog_fd)) {
		perror("close retired E4 program fd");
		goto out;
	}
	e4_prog_fd = -1;
	if (close(e4_map_fd)) {
		perror("close retired E4 map fd");
		goto out;
	}
	e4_map_fd = -1;
	if (close(e4_component.admission_fd)) {
		perror("close retired E4 admission fd");
		goto out;
	}
	e4_component.admission_fd = -1;
	if (wait_bpf_id_retired(BPF_PROG_GET_FD_BY_ID,
				   e4_component.prog_id)) {
		fprintf(stderr, "retired E4 program remained addressable errno=%d\n",
			errno);
		goto out;
	}
	if (wait_bpf_id_retired(BPF_MAP_GET_FD_BY_ID, e4_component.map_id)) {
		fprintf(stderr, "retired E4 map remained addressable errno=%d\n",
			errno);
		goto out;
	}

	post_retire_size = repair_size + RECORD_SIZE;
	{
		unsigned char *expanded = realloc(observed, post_retire_size);

		if (!expanded) {
			perror("grow post-retirement split oracle");
			goto out;
		}
		observed = expanded;
	}
	if (make_record(post_retire_record, 8U, TOTAL_RECORDS + 3U)) {
		fprintf(stderr, "construct post-retirement split record failed\n");
		goto out;
	}
	memcpy(observed + repair_size, post_retire_record, RECORD_SIZE);
	if (write(file, post_retire_record, RECORD_SIZE) != RECORD_SIZE ||
	    pread(file, post_retire_tail, RECORD_SIZE, repair_size) != RECORD_SIZE ||
	    memcmp(post_retire_tail, post_retire_record, RECORD_SIZE) ||
	    verify_v2_map(split_writer_component.map_fd, observed,
			  post_retire_size, retired_status.last_sequence + 7U) ||
	    verify_v2_map(split_reader_component.map_fd, observed,
			  post_retire_size, retired_status.last_sequence + 7U) ||
	    file_status(control, file, &split_post_status) ||
	    split_post_status.active_prog_id || split_post_status.active_map_id ||
	    split_post_status.visible_size != post_retire_size ||
	    split_post_status.last_sequence != retired_status.last_sequence + 8U ||
	    split_post_status.write_calls != split_retired_status.write_calls + 1U ||
	    split_post_status.read_calls != split_retired_status.read_calls + 1U ||
	    !stable_route_identity(&split_retired_status, &split_post_status)) {
		fprintf(stderr, "post-retirement split dispatch oracle mismatch errno=%d\n",
			errno);
		goto out;
	}

	memset(&split_post_arm, 0, sizeof(split_post_arm));
	split_post_arm.file_fd = file;
	split_post_arm.operation = EBPFOS_FILE_SPLIT_CONTROL_ARM_REPLAY_FAULT;
	split_post_arm.expected_route_id = enroll.route_id;
	split_post_arm.expected_graph_epoch = split_publish.graph_epoch;
	split_post_arm.expected_reader_frontier =
		retired_status.last_sequence + 7U;
	split_post_arm.expected_writer_frontier =
		retired_status.last_sequence + 7U;
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_CONTROL_EXPERIMENTAL,
		  &split_post_arm) ||
	    !split_post_arm.lineage_retired ||
	    split_post_arm.lineage_acquires != lineage_acquires_at_retire ||
	    split_post_arm.lineage_acquires_at_retire !=
		    lineage_acquires_at_retire ||
	    !split_post_arm.replay_fault_armed) {
		fprintf(stderr, "post-retirement replay fault arm failed errno=%d\n",
			errno);
		goto out;
	}

	post_retire_repair_size = post_retire_size + RECORD_SIZE;
	{
		unsigned char *expanded =
			realloc(observed, post_retire_repair_size);

		if (!expanded) {
			perror("grow post-retirement repair oracle");
			goto out;
		}
		observed = expanded;
	}
	if (make_record(post_retire_repair_record, 9U,
			TOTAL_RECORDS + 4U)) {
		fprintf(stderr, "construct post-retirement repair record failed\n");
		goto out;
	}
	memcpy(observed + post_retire_size, post_retire_repair_record,
	       RECORD_SIZE);
	if (write(file, post_retire_repair_record, RECORD_SIZE) != RECORD_SIZE) {
		fprintf(stderr, "post-retirement writer was not exact-once errno=%d\n",
			errno);
		goto out;
	}
	errno = 0;
	if (pread(file, post_retire_tail, RECORD_SIZE, post_retire_size) != -1 ||
	    errno != EIO) {
		fprintf(stderr, "post-retirement reader fault did not fence errno=%d\n",
			errno);
		goto out;
	}

	memset(&split_post_ahead, 0, sizeof(split_post_ahead));
	split_post_ahead.file_fd = file;
	split_post_ahead.operation = EBPFOS_FILE_SPLIT_CONTROL_STATUS;
	split_post_ahead.expected_route_id = enroll.route_id;
	split_post_ahead.expected_graph_epoch = split_publish.graph_epoch;
	split_post_ahead.expected_reader_frontier =
		retired_status.last_sequence + 7U;
	split_post_ahead.expected_writer_frontier =
		retired_status.last_sequence + 9U;
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_CONTROL_EXPERIMENTAL,
		  &split_post_ahead) ||
	    !split_post_ahead.lineage_retired ||
	    split_post_ahead.lineage_acquires != lineage_acquires_at_retire ||
	    split_post_ahead.lineage_acquires_at_retire !=
		    lineage_acquires_at_retire ||
	    split_post_ahead.pending_sequence !=
		    retired_status.last_sequence + 9U ||
	    split_post_ahead.pending_visible_before != post_retire_size ||
	    split_post_ahead.pending_visible_after != post_retire_repair_size ||
	    split_post_ahead.pending_size != RECORD_SIZE ||
	    split_post_ahead.pending_digest !=
		    digest_bytes(post_retire_repair_record, RECORD_SIZE) ||
	    split_post_ahead.route_state != EBPFOS_FILE_ROUTE_FENCED ||
	    split_post_ahead.admission_gate != EBPFOS_FILE_ADMISSION_FAILED ||
	    !split_post_ahead.repair_pending ||
	    file_status(control, file, &split_post_fenced_status) ||
	    split_post_fenced_status.active_prog_id ||
	    split_post_fenced_status.active_map_id ||
	    split_post_fenced_status.visible_size != post_retire_repair_size ||
	    split_post_fenced_status.last_sequence !=
		    retired_status.last_sequence + 9U ||
	    split_post_fenced_status.write_calls !=
		    split_post_status.write_calls + 1U ||
	    split_post_fenced_status.read_calls != split_post_status.read_calls ||
	    split_post_fenced_status.route_state != EBPFOS_FILE_ROUTE_FENCED) {
		fprintf(stderr, "post-retirement writer-ahead oracle mismatch errno=%d\n",
			errno);
		goto out;
	}

	split_post_repaired = split_post_ahead;
	split_post_repaired.operation = EBPFOS_FILE_SPLIT_CONTROL_REPAIR_READER;
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_CONTROL_EXPERIMENTAL,
		  &split_post_repaired) ||
	    split_post_repaired.reader_frontier !=
		    retired_status.last_sequence + 9U ||
	    split_post_repaired.writer_frontier !=
		    retired_status.last_sequence + 9U ||
	    split_post_repaired.repaired_bytes != post_retire_repair_size ||
	    split_post_repaired.pending_sequence ||
	    split_post_repaired.repair_pending ||
	    !split_post_repaired.lineage_retired ||
	    split_post_repaired.lineage_acquires != lineage_acquires_at_retire ||
	    split_post_repaired.lineage_acquires_at_retire !=
		    lineage_acquires_at_retire ||
	    pread(file, post_retire_tail, RECORD_SIZE, post_retire_size) !=
		    RECORD_SIZE ||
	    memcmp(post_retire_tail, post_retire_repair_record, RECORD_SIZE) ||
	    verify_v2_map(split_writer_component.map_fd, observed,
			  post_retire_repair_size,
			  retired_status.last_sequence + 9U) ||
	    verify_v2_map(split_reader_component.map_fd, observed,
			  post_retire_repair_size,
			  retired_status.last_sequence + 9U) ||
	    file_status(control, file, &split_post_repaired_status) ||
	    split_post_repaired_status.active_prog_id ||
	    split_post_repaired_status.active_map_id ||
	    split_post_repaired_status.visible_size != post_retire_repair_size ||
	    split_post_repaired_status.last_sequence !=
		    retired_status.last_sequence + 10U ||
	    split_post_repaired_status.write_calls !=
		    split_retired_status.write_calls + 2U ||
	    split_post_repaired_status.read_calls !=
		    split_retired_status.read_calls + 2U ||
	    split_post_repaired_status.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    !stable_route_identity(&split_retired_status,
				   &split_post_repaired_status)) {
		fprintf(stderr, "post-retirement reader repair oracle mismatch errno=%d\n",
			errno);
		goto out;
	}
	{
		int lookup_fd;

		errno = 0;
		lookup_fd = bpf_fd_by_id(BPF_PROG_GET_FD_BY_ID,
					     e4_component.prog_id);
		if (lookup_fd >= 0 || errno != ENOENT) {
			if (lookup_fd >= 0)
				close(lookup_fd);
			fprintf(stderr, "retired E4 program resurrected errno=%d\n",
				errno);
			goto out;
		}
		errno = 0;
		lookup_fd = bpf_fd_by_id(BPF_MAP_GET_FD_BY_ID,
					     e4_component.map_id);
		if (lookup_fd >= 0 || errno != ENOENT) {
			if (lookup_fd >= 0)
				close(lookup_fd);
			fprintf(stderr, "retired E4 map resurrected errno=%d\n",
				errno);
			goto out;
		}
	}

	if (file_status(control, file, &split_convert_before_status) ||
	    v2_map_image_sha256(split_reader_component.map_fd,
				convert_source_sha256_before[0]) ||
	    v2_map_image_sha256(split_writer_component.map_fd,
				convert_source_sha256_before[1])) {
		perror("capture source before private conversion failpoints");
		goto out;
	}
	if (map_image_sha256(target_reader_component.map_fd,
			     EBPFOS_SPLIT_V2_MAP_ENTRIES,
			     EBPFOS_SPLIT_V2_VALUE_SIZE,
			     convert_reader_target_sha256_before[0]) ||
	    map_image_sha256(target_writer_component.map_fd,
			     EBPFOS_SPLIT_V2_MAP_ENTRIES,
			     EBPFOS_SPLIT_V2_VALUE_SIZE,
			     convert_reader_target_sha256_before[1]) ||
	    verify_split_v2_virgin_map(target_reader_component.map_fd) ||
	    verify_split_v2_virgin_map(target_writer_component.map_fd)) {
		fprintf(stderr, "reader-partial targets were not virgin\n");
		goto out;
	}
	private_conversion_request(
		&convert_reader_fail, file, state_adapter.adapter_fd,
		&target_reader_component, &target_writer_component,
		enroll.route_id, split_publish.graph_epoch,
		split_post_repaired.reader_frontier, post_retire_repair_size,
		EBPFOS_FILE_SPLIT_CONVERT_F_FAIL_AFTER_READER_CHUNK);
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_PRIVATE_CONVERT_EXPERIMENTAL,
		  &convert_reader_fail) != -1 || errno != ECANCELED) {
		fprintf(stderr,
			"reader-partial private conversion did not fail errno=%d\n",
			errno);
		goto out;
	}
	/* Inspect concrete target mutation before observing or closing grants. */
	if (map_image_sha256(target_reader_component.map_fd,
			     EBPFOS_SPLIT_V2_MAP_ENTRIES,
			     EBPFOS_SPLIT_V2_VALUE_SIZE,
			     convert_reader_target_sha256_after[0]) ||
	    map_image_sha256(target_writer_component.map_fd,
			     EBPFOS_SPLIT_V2_MAP_ENTRIES,
			     EBPFOS_SPLIT_V2_VALUE_SIZE,
			     convert_reader_target_sha256_after[1]) ||
	    !memcmp(convert_reader_target_sha256_before[0],
		    convert_reader_target_sha256_after[0], EBPFOS_SHA256_SIZE) ||
	    memcmp(convert_reader_target_sha256_before[1],
		   convert_reader_target_sha256_after[1], EBPFOS_SHA256_SIZE) ||
	    verify_split_v2_first_chunk(target_reader_component.map_fd, observed,
					post_retire_repair_size,
					split_post_repaired.reader_frontier) ||
	    verify_split_v2_virgin_map(target_writer_component.map_fd)) {
		fprintf(stderr,
			"reader-partial target engagement oracle mismatch errno=%d\n",
			errno);
		goto out;
	}
	if (admitted_component_status(control, &target_reader_component,
				      EBPFOS_ADMISSION_BURNED, 2,
				      &convert_reader_fail_reader_info) ||
	    admitted_component_status(control, &target_writer_component,
				      EBPFOS_ADMISSION_BURNED, 2,
				      &convert_reader_fail_writer_info) ||
	    v2_map_image_sha256(split_reader_component.map_fd,
				convert_source_sha256_after[0]) ||
	    v2_map_image_sha256(split_writer_component.map_fd,
				convert_source_sha256_after[1]) ||
	    memcmp(convert_source_sha256_before, convert_source_sha256_after,
		   sizeof(convert_source_sha256_before)) ||
	    file_status(control, file, &split_convert_reader_fail_status) ||
	    split_convert_reader_fail_status.route_id !=
		    split_convert_before_status.route_id ||
	    split_convert_reader_fail_status.provider_id !=
		    split_convert_before_status.provider_id ||
	    split_convert_reader_fail_status.epoch !=
		    split_convert_before_status.epoch ||
	    split_convert_reader_fail_status.active_schema_hash !=
		    split_convert_before_status.active_schema_hash ||
	    split_convert_reader_fail_status.visible_size !=
		    split_convert_before_status.visible_size ||
	    split_convert_reader_fail_status.last_sequence !=
		    split_convert_before_status.last_sequence ||
	    split_convert_reader_fail_status.read_calls !=
		    split_convert_before_status.read_calls ||
	    split_convert_reader_fail_status.write_calls !=
		    split_convert_before_status.write_calls ||
	    split_convert_reader_fail_status.route_state !=
		    EBPFOS_FILE_ROUTE_ACTIVE ||
	    !stable_route_identity(&split_convert_before_status,
				   &split_convert_reader_fail_status) ||
	    private_conversion_gate_reopened(
		control, file, enroll.route_id, split_publish.graph_epoch,
		split_post_repaired.reader_frontier, post_retire_repair_size) ||
	    close_component_pair_and_wait_ids(&target_reader_component,
				      &target_writer_component)) {
		fprintf(stderr,
			"reader-partial private conversion did not roll back exactly errno=%d\n",
			errno);
		goto out;
	}

	if (ebpfos_package_seal_component(
		admission_package, control, "split-v2-reader",
		&convert_copyout_reader_component) ||
	    ebpfos_package_seal_component(
		admission_package, control, "split-v2-writer",
		&convert_copyout_writer_component) ||
	    admitted_component_status(control, &convert_copyout_reader_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &convert_copyout_reader_info) ||
	    admitted_component_status(control, &convert_copyout_writer_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &convert_copyout_writer_info) ||
	    map_image_sha256(convert_copyout_reader_component.map_fd,
			     EBPFOS_SPLIT_V2_MAP_ENTRIES,
			     EBPFOS_SPLIT_V2_VALUE_SIZE,
			     convert_copyout_target_sha256_before[0]) ||
	    map_image_sha256(convert_copyout_writer_component.map_fd,
			     EBPFOS_SPLIT_V2_MAP_ENTRIES,
			     EBPFOS_SPLIT_V2_VALUE_SIZE,
			     convert_copyout_target_sha256_before[1]) ||
	    verify_split_v2_virgin_map(convert_copyout_reader_component.map_fd) ||
	    verify_split_v2_virgin_map(convert_copyout_writer_component.map_fd)) {
		perror("prepare private-conversion copyout rollback");
		goto out;
	}
	image_sha256(observed, post_retire_repair_size,
		     expected_alpha_sha256);
	{
		long page_size = sysconf(_SC_PAGESIZE);
		int ioctl_errno;
		int ioctl_result;

		if (page_size <= 0 ||
		    (size_t)page_size < sizeof(*convert_copyout_request)) {
			errno = EOVERFLOW;
			perror("obtain conversion copyout request page");
			goto out;
		}
		convert_copyout_request_size = (size_t)page_size;
		convert_copyout_request = mmap(
			NULL, convert_copyout_request_size, PROT_READ | PROT_WRITE,
			MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
		if (convert_copyout_request == MAP_FAILED) {
			perror("map conversion copyout request");
			goto out;
		}
		private_conversion_request(
			convert_copyout_request, file, state_adapter.adapter_fd,
			&convert_copyout_reader_component,
			&convert_copyout_writer_component, enroll.route_id,
			split_publish.graph_epoch,
			split_post_repaired.reader_frontier,
			post_retire_repair_size, 0);
		if (mprotect(convert_copyout_request,
			     convert_copyout_request_size, PROT_READ)) {
			perror("protect conversion copyout request read-only");
			goto out;
		}
		errno = 0;
		ioctl_result = ioctl(
			control, EBPFOS_IOC_FILE_SPLIT_PRIVATE_CONVERT_EXPERIMENTAL,
			convert_copyout_request);
		ioctl_errno = errno;
		if (munmap(convert_copyout_request,
			   convert_copyout_request_size)) {
			perror("unmap conversion copyout request");
			goto out;
		}
		convert_copyout_request = MAP_FAILED;
		convert_copyout_request_size = 0;
		if (ioctl_result != -1 || ioctl_errno != EFAULT) {
			fprintf(stderr,
				"read-only conversion request did not fail copyout errno=%d\n",
				ioctl_errno);
			goto out;
		}
	}
	/* Copyout failed only after both concrete target conversions completed. */
	if (map_image_sha256(convert_copyout_reader_component.map_fd,
			     EBPFOS_SPLIT_V2_MAP_ENTRIES,
			     EBPFOS_SPLIT_V2_VALUE_SIZE,
			     convert_copyout_target_sha256_after[0]) ||
	    map_image_sha256(convert_copyout_writer_component.map_fd,
			     EBPFOS_SPLIT_V2_MAP_ENTRIES,
			     EBPFOS_SPLIT_V2_VALUE_SIZE,
			     convert_copyout_target_sha256_after[1]) ||
	    !memcmp(convert_copyout_target_sha256_before[0],
		    convert_copyout_target_sha256_after[0], EBPFOS_SHA256_SIZE) ||
	    !memcmp(convert_copyout_target_sha256_before[1],
		    convert_copyout_target_sha256_after[1], EBPFOS_SHA256_SIZE) ||
	    verify_split_v2_map(convert_copyout_reader_component.map_fd, observed,
				post_retire_repair_size,
				split_post_repaired.reader_frontier) ||
	    verify_split_v2_map(convert_copyout_writer_component.map_fd, observed,
				post_retire_repair_size,
				split_post_repaired.reader_frontier)) {
		fprintf(stderr,
			"copyout-failed conversion engagement oracle mismatch errno=%d\n",
			errno);
		goto out;
	}
	if (admitted_component_status(control, &convert_copyout_reader_component,
				      EBPFOS_ADMISSION_BURNED, 2,
				      &convert_copyout_reader_info) ||
	    admitted_component_status(control, &convert_copyout_writer_component,
				      EBPFOS_ADMISSION_BURNED, 2,
				      &convert_copyout_writer_info) ||
	    v2_map_image_sha256(split_reader_component.map_fd,
				convert_source_sha256_after[0]) ||
	    v2_map_image_sha256(split_writer_component.map_fd,
				convert_source_sha256_after[1]) ||
	    memcmp(convert_source_sha256_before, convert_source_sha256_after,
		   sizeof(convert_source_sha256_before)) ||
	    file_status(control, file, &split_convert_copyout_fail_status) ||
	    split_convert_copyout_fail_status.route_id !=
		    split_convert_before_status.route_id ||
	    split_convert_copyout_fail_status.provider_id !=
		    split_convert_before_status.provider_id ||
	    split_convert_copyout_fail_status.epoch !=
		    split_convert_before_status.epoch ||
	    split_convert_copyout_fail_status.active_schema_hash !=
		    split_convert_before_status.active_schema_hash ||
	    split_convert_copyout_fail_status.visible_size !=
		    split_convert_before_status.visible_size ||
	    split_convert_copyout_fail_status.last_sequence !=
		    split_convert_before_status.last_sequence ||
	    split_convert_copyout_fail_status.read_calls !=
		    split_convert_before_status.read_calls ||
	    split_convert_copyout_fail_status.write_calls !=
		    split_convert_before_status.write_calls ||
	    split_convert_copyout_fail_status.route_state !=
		    EBPFOS_FILE_ROUTE_ACTIVE ||
	    !stable_route_identity(&split_convert_before_status,
				   &split_convert_copyout_fail_status) ||
	    private_conversion_gate_reopened(
		control, file, enroll.route_id, split_publish.graph_epoch,
		split_post_repaired.reader_frontier, post_retire_repair_size) ||
	    close_component_pair_and_wait_ids(&convert_copyout_reader_component,
				      &convert_copyout_writer_component)) {
		fprintf(stderr,
			"copyout-failed private conversion did not roll back exactly errno=%d\n",
			errno);
		goto out;
	}

	if (ebpfos_package_seal_component(
		admission_package, control, "split-v2-reader",
		&writer_fail_target_reader_component) ||
	    ebpfos_package_seal_component(
		admission_package, control, "split-v2-writer",
		&writer_fail_target_writer_component) ||
	    admitted_component_status(control,
		&writer_fail_target_reader_component, EBPFOS_ADMISSION_FRESH, 2,
		&convert_writer_fail_reader_info) ||
	    admitted_component_status(control,
		&writer_fail_target_writer_component, EBPFOS_ADMISSION_FRESH, 2,
		&convert_writer_fail_writer_info)) {
		perror("prepare writer-partial private conversion");
		goto out;
	}
	if (map_image_sha256(writer_fail_target_reader_component.map_fd,
			     EBPFOS_SPLIT_V2_MAP_ENTRIES,
			     EBPFOS_SPLIT_V2_VALUE_SIZE,
			     convert_writer_target_sha256_before[0]) ||
	    map_image_sha256(writer_fail_target_writer_component.map_fd,
			     EBPFOS_SPLIT_V2_MAP_ENTRIES,
			     EBPFOS_SPLIT_V2_VALUE_SIZE,
			     convert_writer_target_sha256_before[1]) ||
	    verify_split_v2_virgin_map(
		writer_fail_target_reader_component.map_fd) ||
	    verify_split_v2_virgin_map(
		writer_fail_target_writer_component.map_fd)) {
		fprintf(stderr, "writer-partial targets were not virgin\n");
		goto out;
	}
	private_conversion_request(
		&convert_writer_fail, file, state_adapter.adapter_fd,
		&writer_fail_target_reader_component,
		&writer_fail_target_writer_component, enroll.route_id,
		split_publish.graph_epoch, split_post_repaired.reader_frontier,
		post_retire_repair_size,
		EBPFOS_FILE_SPLIT_CONVERT_F_FAIL_AFTER_WRITER_CHUNK);
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_PRIVATE_CONVERT_EXPERIMENTAL,
		  &convert_writer_fail) != -1 || errno != ECANCELED) {
		fprintf(stderr,
			"writer-partial private conversion did not fail errno=%d\n",
			errno);
		goto out;
	}
	/* Reader conversion completed; writer stopped after its first chunk. */
	if (map_image_sha256(writer_fail_target_reader_component.map_fd,
			     EBPFOS_SPLIT_V2_MAP_ENTRIES,
			     EBPFOS_SPLIT_V2_VALUE_SIZE,
			     convert_writer_target_sha256_after[0]) ||
	    map_image_sha256(writer_fail_target_writer_component.map_fd,
			     EBPFOS_SPLIT_V2_MAP_ENTRIES,
			     EBPFOS_SPLIT_V2_VALUE_SIZE,
			     convert_writer_target_sha256_after[1]) ||
	    !memcmp(convert_writer_target_sha256_before[0],
		    convert_writer_target_sha256_after[0], EBPFOS_SHA256_SIZE) ||
	    !memcmp(convert_writer_target_sha256_before[1],
		    convert_writer_target_sha256_after[1], EBPFOS_SHA256_SIZE) ||
	    verify_split_v2_map(writer_fail_target_reader_component.map_fd,
				observed, post_retire_repair_size,
				split_post_repaired.reader_frontier) ||
	    verify_split_v2_first_chunk(writer_fail_target_writer_component.map_fd,
					observed, post_retire_repair_size,
					split_post_repaired.reader_frontier)) {
		fprintf(stderr,
			"writer-partial target engagement oracle mismatch errno=%d\n",
			errno);
		goto out;
	}
	if (admitted_component_status(control,
		&writer_fail_target_reader_component, EBPFOS_ADMISSION_BURNED, 2,
		&convert_writer_fail_reader_info) ||
	    admitted_component_status(control,
		&writer_fail_target_writer_component, EBPFOS_ADMISSION_BURNED, 2,
		&convert_writer_fail_writer_info) ||
	    v2_map_image_sha256(split_reader_component.map_fd,
				convert_source_sha256_after[0]) ||
	    v2_map_image_sha256(split_writer_component.map_fd,
				convert_source_sha256_after[1]) ||
	    memcmp(convert_source_sha256_before, convert_source_sha256_after,
		   sizeof(convert_source_sha256_before)) ||
	    file_status(control, file, &split_convert_writer_fail_status) ||
	    split_convert_writer_fail_status.route_id !=
		    split_convert_before_status.route_id ||
	    split_convert_writer_fail_status.provider_id !=
		    split_convert_before_status.provider_id ||
	    split_convert_writer_fail_status.epoch !=
		    split_convert_before_status.epoch ||
	    split_convert_writer_fail_status.active_schema_hash !=
		    split_convert_before_status.active_schema_hash ||
	    split_convert_writer_fail_status.visible_size !=
		    split_convert_before_status.visible_size ||
	    split_convert_writer_fail_status.last_sequence !=
		    split_convert_before_status.last_sequence ||
	    split_convert_writer_fail_status.read_calls !=
		    split_convert_before_status.read_calls ||
	    split_convert_writer_fail_status.write_calls !=
		    split_convert_before_status.write_calls ||
	    split_convert_writer_fail_status.route_state !=
		    EBPFOS_FILE_ROUTE_ACTIVE ||
	    !stable_route_identity(&split_convert_before_status,
				   &split_convert_writer_fail_status) ||
	    private_conversion_gate_reopened(
		control, file, enroll.route_id, split_publish.graph_epoch,
		split_post_repaired.reader_frontier, post_retire_repair_size) ||
	    close_component_pair_and_wait_ids(
		&writer_fail_target_reader_component,
		&writer_fail_target_writer_component)) {
		fprintf(stderr,
			"writer-partial private conversion did not roll back exactly errno=%d\n",
			errno);
		goto out;
	}

	if (ebpfos_package_seal_component(
		admission_package, control, "split-v2-reader",
		&converted_target_reader_component) ||
	    ebpfos_package_seal_component(
		admission_package, control, "split-v2-writer",
		&converted_target_writer_component) ||
	    admitted_component_status(control, &converted_target_reader_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &converted_reader_info) ||
	    admitted_component_status(control, &converted_target_writer_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &converted_writer_info)) {
		perror("prepare successful private conversion");
		goto out;
	}
	private_conversion_request(
		&private_conversion, file, state_adapter.adapter_fd,
		&converted_target_reader_component,
		&converted_target_writer_component, enroll.route_id,
		split_publish.graph_epoch, split_post_repaired.reader_frontier,
		post_retire_repair_size, 0);
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_PRIVATE_CONVERT_EXPERIMENTAL,
		  &private_conversion) ||
	    private_conversion.reader_state != EBPFOS_ADMISSION_STAGED ||
	    private_conversion.writer_state != EBPFOS_ADMISSION_STAGED ||
	    private_conversion.adapter_state != EBPFOS_STATE_ADAPTER_SEALED ||
	    private_conversion.graph_shape != EBPFOS_SPLIT_GRAPH_SHAPE ||
	    private_conversion.route_id != enroll.route_id ||
	    private_conversion.graph_epoch != split_publish.graph_epoch ||
	    private_conversion.target_epoch != split_publish.graph_epoch + 1U ||
	    private_conversion.frontier != split_post_repaired.reader_frontier ||
	    private_conversion.visible_size != post_retire_repair_size ||
	    private_conversion.alpha_size != post_retire_repair_size ||
	    private_conversion.alpha_sequence !=
		    split_post_repaired.reader_frontier ||
	    private_conversion.source_schema != EBPFOS_FILE_SCHEMA_V2 ||
	    private_conversion.target_schema !=
		    EBPFOS_STATE_ADAPTER_SPLIT_V2_SCHEMA ||
	    private_conversion.reader_grant_id !=
		    converted_target_reader_component.grant_id ||
	    private_conversion.writer_grant_id !=
		    converted_target_writer_component.grant_id ||
	    private_conversion.source_reader_prog_id !=
		    split_reader_component.prog_id ||
	    private_conversion.source_reader_map_id !=
		    split_reader_component.map_id ||
	    private_conversion.source_writer_prog_id !=
		    split_writer_component.prog_id ||
	    private_conversion.source_writer_map_id !=
		    split_writer_component.map_id ||
	    private_conversion.reader_prog_id !=
		    converted_target_reader_component.prog_id ||
	    private_conversion.reader_map_id !=
		    converted_target_reader_component.map_id ||
	    private_conversion.writer_prog_id !=
		    converted_target_writer_component.prog_id ||
	    private_conversion.writer_map_id !=
		    converted_target_writer_component.map_id ||
	    memcmp(private_conversion.alpha_sha256, expected_alpha_sha256,
		   sizeof(expected_alpha_sha256)) ||
	    memcmp(private_conversion.adapter_content_digest,
		   state_adapter.content_digest, 32) ||
	    verify_split_v2_map(converted_target_reader_component.map_fd,
				observed, post_retire_repair_size,
				split_post_repaired.reader_frontier) ||
	    verify_split_v2_map(converted_target_writer_component.map_fd,
				observed, post_retire_repair_size,
				split_post_repaired.reader_frontier) ||
	    map_image_sha256(converted_target_reader_component.map_fd,
			     EBPFOS_SPLIT_V2_MAP_ENTRIES,
			     EBPFOS_SPLIT_V2_VALUE_SIZE,
			     converted_target_sha256[0]) ||
	    map_image_sha256(converted_target_writer_component.map_fd,
			     EBPFOS_SPLIT_V2_MAP_ENTRIES,
			     EBPFOS_SPLIT_V2_VALUE_SIZE,
			     converted_target_sha256[1]) ||
	    memcmp(converted_target_sha256[0], converted_target_sha256[1],
		   EBPFOS_SHA256_SIZE) ||
	    admitted_component_status(control, &converted_target_reader_component,
				      EBPFOS_ADMISSION_STAGED, 2,
				      &converted_reader_info) ||
	    admitted_component_status(control, &converted_target_writer_component,
				      EBPFOS_ADMISSION_STAGED, 2,
				      &converted_writer_info) ||
	    v2_map_image_sha256(split_reader_component.map_fd,
				convert_source_sha256_after[0]) ||
	    v2_map_image_sha256(split_writer_component.map_fd,
				convert_source_sha256_after[1]) ||
	    memcmp(convert_source_sha256_before, convert_source_sha256_after,
		   sizeof(convert_source_sha256_before)) ||
	    file_status(control, file, &split_converted_status) ||
	    split_converted_status.route_id != split_convert_before_status.route_id ||
	    split_converted_status.provider_id !=
		    split_convert_before_status.provider_id ||
	    split_converted_status.epoch != split_convert_before_status.epoch ||
	    split_converted_status.active_schema_hash !=
		    split_convert_before_status.active_schema_hash ||
	    split_converted_status.visible_size !=
		    split_convert_before_status.visible_size ||
	    split_converted_status.last_sequence !=
		    split_convert_before_status.last_sequence ||
	    split_converted_status.read_calls !=
		    split_convert_before_status.read_calls ||
	    split_converted_status.write_calls !=
		    split_convert_before_status.write_calls ||
	    split_converted_status.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    !stable_route_identity(&split_convert_before_status,
				   &split_converted_status) ||
	    private_conversion_gate_reopened(
		control, file, enroll.route_id, split_publish.graph_epoch,
		split_post_repaired.reader_frontier, post_retire_repair_size)) {
		fprintf(stderr,
			"successful private conversion Alpha or isolation oracle mismatch errno=%d\n",
			errno);
		goto out;
	}
	digest_hex(private_conversion.alpha_sha256,
		   conversion_alpha_sha256);

	split_failed_checkpoint.file_fd = file;
	split_failed_checkpoint.operation = EBPFOS_FILE_CHECKPOINT_SEAL;
	split_failed_checkpoint.expected_route_id = enroll.route_id;
	split_failed_checkpoint.expected_graph_epoch = split_publish.graph_epoch;
	split_failed_checkpoint.expected_frontier =
		split_post_repaired.reader_frontier;
	split_failed_checkpoint.expected_visible_size = post_retire_repair_size;
	split_failed_checkpoint.expected_lineage_acquires_at_retire =
		lineage_acquires_at_retire;
	split_failed_checkpoint.image = 1;
	split_failed_checkpoint.image_capacity = post_retire_repair_size;
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_CHECKPOINT_EXPERIMENTAL,
		  &split_failed_checkpoint) != -1 || errno != EFAULT ||
	    pread(file, post_retire_tail, RECORD_SIZE, post_retire_size) !=
		    RECORD_SIZE ||
	    memcmp(post_retire_tail, post_retire_repair_record, RECORD_SIZE) ||
	    file_status(control, file, &split_checkpoint_rollback_status) ||
	    split_checkpoint_rollback_status.visible_size !=
		    post_retire_repair_size ||
	    split_checkpoint_rollback_status.last_sequence !=
		    split_post_repaired_status.last_sequence + 1U ||
	    split_checkpoint_rollback_status.read_calls !=
		    split_post_repaired_status.read_calls + 1U ||
	    split_checkpoint_rollback_status.write_calls !=
		    split_post_repaired_status.write_calls ||
	    split_checkpoint_rollback_status.route_state !=
		    EBPFOS_FILE_ROUTE_ACTIVE ||
	    !stable_route_identity(&split_post_repaired_status,
				   &split_checkpoint_rollback_status)) {
		fprintf(stderr, "failed checkpoint copyout did not roll back errno=%d\n",
			errno);
		goto out;
	}

	checkpoint_image = malloc(post_retire_repair_size);
	if (!checkpoint_image) {
		perror("allocate split checkpoint image");
		goto out;
	}
	split_checkpoint.file_fd = file;
	split_checkpoint.operation = EBPFOS_FILE_CHECKPOINT_SEAL;
	split_checkpoint.expected_route_id = enroll.route_id;
	split_checkpoint.expected_graph_epoch = split_publish.graph_epoch;
	split_checkpoint.expected_frontier = split_post_repaired.reader_frontier;
	split_checkpoint.expected_visible_size = post_retire_repair_size;
	split_checkpoint.expected_lineage_acquires_at_retire =
		lineage_acquires_at_retire;
	split_checkpoint.image = (uintptr_t)checkpoint_image;
	split_checkpoint.image_capacity = post_retire_repair_size;
	if (ioctl(control, EBPFOS_IOC_FILE_CHECKPOINT_EXPERIMENTAL,
		  &split_checkpoint) ||
	    memcmp(split_checkpoint.manifest.magic,
		   EBPFOS_FILE_CHECKPOINT_MAGIC, 8) ||
	    le16toh(split_checkpoint.manifest.format_version) !=
		    EBPFOS_FILE_CHECKPOINT_FORMAT_V1 ||
	    le16toh(split_checkpoint.manifest.manifest_size) !=
		    sizeof(split_checkpoint.manifest) ||
	    !le64toh(split_checkpoint.manifest.checkpoint_id) ||
	    le64toh(split_checkpoint.manifest.route_id) != enroll.route_id ||
	    le64toh(split_checkpoint.manifest.source_graph_epoch) !=
		    split_publish.graph_epoch ||
	    le64toh(split_checkpoint.manifest.restore_generation) ||
	    le64toh(split_checkpoint.manifest.provider_lineage_id) !=
		    retired_status.provider_id ||
	    le64toh(split_checkpoint.manifest.schema_hash) !=
		    split_post_repaired_status.active_schema_hash ||
	    le64toh(split_checkpoint.manifest.transition_id) !=
		    EBPFOS_SPLIT_TRANSITION_ID ||
	    le64toh(split_checkpoint.manifest.frontier) !=
		    split_post_repaired.reader_frontier ||
	    le64toh(split_checkpoint.manifest.visible_size) !=
		    post_retire_repair_size ||
	    le64toh(split_checkpoint.manifest.last_sequence) !=
		    split_checkpoint_rollback_status.last_sequence ||
	    le64toh(split_checkpoint.manifest.lineage_acquires_at_retire) !=
		    lineage_acquires_at_retire ||
	    le64toh(split_checkpoint.manifest.lineage_policy_generation) !=
		    le64toh(e4_info.descriptor.policy_generation) ||
	    memcmp(split_checkpoint.manifest.lineage_policy_digest,
		   e4_info.descriptor.policy_record_digest, 32) ||
	    memcmp(split_checkpoint.manifest.lineage_content_digest,
		   e4_component.content_digest, 32) ||
	    memcmp(split_checkpoint.manifest.reader_content_digest,
		   split_reader_component.content_digest, 32) ||
	    memcmp(split_checkpoint.manifest.writer_content_digest,
		   split_writer_component.content_digest, 32) ||
	    split_checkpoint.reader_provider_id !=
		    split_publish.reader_provider_id ||
	    split_checkpoint.writer_provider_id !=
		    split_publish.writer_provider_id ||
	    split_checkpoint.reader_prog_id != split_publish.reader_prog_id ||
	    split_checkpoint.reader_map_id != split_publish.reader_map_id ||
	    split_checkpoint.writer_prog_id != split_publish.writer_prog_id ||
	    split_checkpoint.writer_map_id != split_publish.writer_map_id ||
	    split_checkpoint.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    split_checkpoint.admission_gate !=
		    EBPFOS_FILE_ADMISSION_DRAINING ||
	    !split_checkpoint.checkpointed ||
	    split_checkpoint.graph_epoch != split_publish.graph_epoch ||
	    split_checkpoint.restore_generation ||
	    memcmp(checkpoint_image, observed, post_retire_repair_size) ||
	    !checkpoint_record_valid(&split_checkpoint.manifest,
				     checkpoint_image,
				     post_retire_repair_size)) {
		fprintf(stderr, "split checkpoint seal oracle mismatch errno=%d\n",
			errno);
		goto out;
	}
	checkpoint_reader_prog_id = split_checkpoint.reader_prog_id;
	checkpoint_reader_map_id = split_checkpoint.reader_map_id;
	checkpoint_writer_prog_id = split_checkpoint.writer_prog_id;
	checkpoint_writer_map_id = split_checkpoint.writer_map_id;

	errno = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_CHECKPOINT_EXPERIMENTAL,
		  &split_checkpoint) != -1 || errno != EALREADY) {
		fprintf(stderr, "split checkpoint seal was reusable errno=%d\n",
			errno);
		goto out;
	}
	if (file_status(control, file, &split_checkpoint_status) ||
	    split_checkpoint_status.visible_size != post_retire_repair_size ||
	    split_checkpoint_status.last_sequence !=
		    split_checkpoint_rollback_status.last_sequence ||
	    split_checkpoint_status.read_calls !=
		    split_checkpoint_rollback_status.read_calls ||
	    split_checkpoint_status.write_calls !=
		    split_checkpoint_rollback_status.write_calls ||
	    split_checkpoint_status.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    split_checkpoint_status.active_prog_id ||
	    split_checkpoint_status.active_map_id ||
	    !stable_route_identity(&split_checkpoint_rollback_status,
				   &split_checkpoint_status)) {
		fprintf(stderr, "dormant split route state changed errno=%d\n",
			errno);
		goto out;
	}

	errno = 0;
	if (pread(file, post_retire_tail, RECORD_SIZE, 0) != -1 ||
	    errno != ESHUTDOWN) {
		fprintf(stderr, "checkpointed split reader did not close errno=%d\n",
			errno);
		goto out;
	}
	for (index = 0; index < WRITER_COUNT; index++) {
		errno = 0;
		if (write(writers[index].file_fd, post_retire_record,
			  RECORD_SIZE) != -1 || errno != ESHUTDOWN) {
			fprintf(stderr,
				"checkpointed split writer %u did not close errno=%d\n",
				index, errno);
			goto out;
		}
	}
	if (file_status(control, file, &split_checkpoint_failed_io_status) ||
	    split_checkpoint_failed_io_status.visible_size !=
		    split_checkpoint_status.visible_size ||
	    split_checkpoint_failed_io_status.last_sequence !=
		    split_checkpoint_status.last_sequence ||
	    split_checkpoint_failed_io_status.read_calls !=
		    split_checkpoint_status.read_calls ||
	    split_checkpoint_failed_io_status.write_calls !=
		    split_checkpoint_status.write_calls ||
	    !stable_route_identity(&split_checkpoint_status,
				   &split_checkpoint_failed_io_status)) {
		fprintf(stderr, "failed-closed calls changed abstract state errno=%d\n",
			errno);
		goto out;
	}

	if (close_component_fds_keep_identity(&split_reader_component) ||
	    close_component_fds_keep_identity(&split_writer_component)) {
		perror("close checkpointed split component descriptors");
		goto out;
	}
	if (wait_bpf_id_retired(BPF_PROG_GET_FD_BY_ID,
				 checkpoint_reader_prog_id) ||
	    wait_bpf_id_retired(BPF_MAP_GET_FD_BY_ID,
				 checkpoint_reader_map_id) ||
	    wait_bpf_id_retired(BPF_PROG_GET_FD_BY_ID,
				 checkpoint_writer_prog_id) ||
	    wait_bpf_id_retired(BPF_MAP_GET_FD_BY_ID,
				 checkpoint_writer_map_id) ||
	    wait_bpf_id_retired(BPF_PROG_GET_FD_BY_ID,
				 e4_component.prog_id) ||
	    wait_bpf_id_retired(BPF_MAP_GET_FD_BY_ID,
				 e4_component.map_id)) {
		fprintf(stderr,
			"checkpointed split role remained addressable errno=%d\n",
			errno);
		goto out;
	}
	errno = 0;
	if (pread(file, post_retire_tail, RECORD_SIZE, 0) != -1 ||
	    errno != ESHUTDOWN) {
		fprintf(stderr,
			"destroyed split route fell back after checkpoint errno=%d\n",
			errno);
		goto out;
	}

	if (ebpfos_package_seal_component(admission_package, control,
					  "split-reader",
					  &import_fail_reader_component) ||
	    ebpfos_package_seal_component(admission_package, control,
					  "split-writer",
					  &import_fail_writer_component) ||
	    admitted_component_status(control, &import_fail_reader_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &restore_reader_info) ||
	    admitted_component_status(control, &import_fail_writer_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &restore_writer_info) ||
	    import_fail_reader_component.grant_id ==
		    split_reader_component.grant_id ||
	    import_fail_writer_component.grant_id ==
		    split_writer_component.grant_id ||
	    import_fail_reader_component.prog_id == checkpoint_reader_prog_id ||
	    import_fail_reader_component.map_id == checkpoint_reader_map_id ||
	    import_fail_writer_component.prog_id == checkpoint_writer_prog_id ||
	    import_fail_writer_component.map_id == checkpoint_writer_map_id ||
	    memcmp(import_fail_reader_component.content_digest,
		   split_checkpoint.manifest.reader_content_digest, 32) ||
	    memcmp(import_fail_writer_component.content_digest,
		   split_checkpoint.manifest.writer_content_digest, 32)) {
		fprintf(stderr, "fresh restore role identity mismatch errno=%d\n",
			errno);
		goto out;
	}

	checkpoint_restore_request(&split_restore, &split_checkpoint,
				   &import_fail_reader_component,
				   &import_fail_writer_component, 0);

	split_bad_restore = split_restore;
	split_bad_restore.image_capacity = post_retire_repair_size - 1U;
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_CHECKPOINT_EXPERIMENTAL,
		  &split_bad_restore) != -1 || errno != ENOSPC) {
		fprintf(stderr, "truncated restore was not rejected errno=%d\n",
			errno);
		goto out;
	}

	checkpoint_image[0] ^= 1U;
	split_bad_restore = split_restore;
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_CHECKPOINT_EXPERIMENTAL,
		  &split_bad_restore) != -1 || errno != EBADMSG) {
		checkpoint_image[0] ^= 1U;
		fprintf(stderr, "corrupt restore was not rejected errno=%d\n",
			errno);
		goto out;
	}
	checkpoint_image[0] ^= 1U;

	split_bad_restore = split_restore;
	checkpoint_image[0] ^= 1U;
	checkpoint_record_rehash(&split_bad_restore.manifest, checkpoint_image,
				 post_retire_repair_size);
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_CHECKPOINT_EXPERIMENTAL,
		  &split_bad_restore) != -1 || errno != ESTALE) {
		checkpoint_image[0] ^= 1U;
		fprintf(stderr,
			"self-consistent mixed restore was not rejected errno=%d\n",
			errno);
		goto out;
	}
	checkpoint_image[0] ^= 1U;

	split_bad_restore = split_restore;
	split_bad_restore.manifest.checkpoint_id = htole64(
		le64toh(split_bad_restore.manifest.checkpoint_id) + 1U);
	checkpoint_record_rehash(&split_bad_restore.manifest, checkpoint_image,
				 post_retire_repair_size);
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_CHECKPOINT_EXPERIMENTAL,
		  &split_bad_restore) != -1 || errno != ESTALE) {
		fprintf(stderr, "stale restore ID was not rejected errno=%d\n",
			errno);
		goto out;
	}

	split_bad_restore = split_restore;
	split_bad_restore.reader_admission_fd =
		import_fail_writer_component.admission_fd;
	split_bad_restore.writer_admission_fd =
		import_fail_reader_component.admission_fd;
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_CHECKPOINT_EXPERIMENTAL,
		  &split_bad_restore) != -1 || errno != EPROTOTYPE) {
		fprintf(stderr, "swapped restore roles were not rejected errno=%d\n",
			errno);
		goto out;
	}

	errno = 0;
	if (pread(file, post_retire_tail, RECORD_SIZE, 0) != -1 ||
	    errno != ESHUTDOWN ||
	    file_status(control, file, &split_restore_rejected_status) ||
	    split_restore_rejected_status.visible_size !=
		    split_checkpoint_status.visible_size ||
	    split_restore_rejected_status.last_sequence !=
		    split_checkpoint_status.last_sequence ||
	    split_restore_rejected_status.read_calls !=
		    split_checkpoint_status.read_calls ||
	    split_restore_rejected_status.write_calls !=
		    split_checkpoint_status.write_calls ||
	    split_restore_rejected_status.route_state !=
		    EBPFOS_FILE_ROUTE_ACTIVE ||
	    split_restore_rejected_status.active_prog_id ||
	    split_restore_rejected_status.active_map_id ||
	    !stable_route_identity(&split_checkpoint_status,
				   &split_restore_rejected_status) ||
	    admitted_component_status(control, &import_fail_reader_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &restore_reader_info) ||
	    admitted_component_status(control, &import_fail_writer_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &restore_writer_info)) {
		fprintf(stderr,
			"rejected restores changed dormant state or grants errno=%d\n",
			errno);
		goto out;
	}

	{
		union v2_value_oracle reader_before;
		union v2_value_oracle reader_after;
		union v2_value_oracle writer_before;
		union v2_value_oracle writer_after;
		uint32_t meta_key = 0;

		if (ebpfos_map_lookup(import_fail_reader_component.map_fd,
				      &meta_key, &reader_before) ||
		    ebpfos_map_lookup(import_fail_writer_component.map_fd,
				      &meta_key, &writer_before)) {
			perror("snapshot pre-import restore maps");
			goto out;
		}
		checkpoint_restore_request(
			&split_restore, &split_checkpoint,
			&import_fail_reader_component,
			&import_fail_writer_component,
			EBPFOS_FILE_CHECKPOINT_F_FAIL_AFTER_READER_IMPORT);
		errno = 0;
		if (ioctl(control, EBPFOS_IOC_FILE_CHECKPOINT_EXPERIMENTAL,
			  &split_restore) != -1 || errno != ECANCELED ||
		    admitted_component_status(control,
					&import_fail_reader_component,
					EBPFOS_ADMISSION_BURNED, 2,
					&restore_reader_info) ||
		    admitted_component_status(control,
					&import_fail_writer_component,
					EBPFOS_ADMISSION_BURNED, 2,
					&restore_writer_info) ||
		    ebpfos_map_lookup(import_fail_reader_component.map_fd,
				      &meta_key, &reader_after) ||
		    ebpfos_map_lookup(import_fail_writer_component.map_fd,
				      &meta_key, &writer_after) ||
		    !memcmp(&reader_before, &reader_after,
			    sizeof(reader_before)) ||
		    memcmp(&writer_before, &writer_after,
			   sizeof(writer_before)) ||
		    verify_v2_map(import_fail_reader_component.map_fd,
				  checkpoint_image, post_retire_repair_size,
				  le64toh(split_checkpoint.manifest.frontier)) ||
		    checkpoint_dormant_fds(
			    "post-reader-import rollback", control, file, writers,
			    &split_restore_rejected_status, post_retire_record,
			    &split_import_fail_status)) {
			fprintf(stderr,
				"reader-import restore rollback oracle failed errno=%d\n",
				errno);
			goto out;
		}
	}
	if (close_component_fds_keep_identity(&import_fail_reader_component) ||
	    close_component_fds_keep_identity(&import_fail_writer_component) ||
	    wait_bpf_id_retired(BPF_PROG_GET_FD_BY_ID,
				 import_fail_reader_component.prog_id) ||
	    wait_bpf_id_retired(BPF_MAP_GET_FD_BY_ID,
				 import_fail_reader_component.map_id) ||
	    wait_bpf_id_retired(BPF_PROG_GET_FD_BY_ID,
				 import_fail_writer_component.prog_id) ||
	    wait_bpf_id_retired(BPF_MAP_GET_FD_BY_ID,
				 import_fail_writer_component.map_id) ||
	    checkpoint_dormant_fds(
		    "post-reader-import object cleanup", control, file, writers,
		    &split_import_fail_status, post_retire_record,
		    &split_import_cleanup_status)) {
		fprintf(stderr,
			"reader-import restore objects survived cleanup errno=%d\n",
			errno);
		goto out;
	}

	if (ebpfos_package_seal_component(admission_package, control,
					  "split-reader",
					  &copyout_fail_reader_component) ||
	    ebpfos_package_seal_component(admission_package, control,
					  "split-writer",
					  &copyout_fail_writer_component) ||
	    admitted_component_status(control, &copyout_fail_reader_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &restore_reader_info) ||
	    admitted_component_status(control, &copyout_fail_writer_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &restore_writer_info) ||
	    copyout_fail_reader_component.grant_id ==
		    import_fail_reader_component.grant_id ||
	    copyout_fail_writer_component.grant_id ==
		    import_fail_writer_component.grant_id ||
	    copyout_fail_reader_component.prog_id ==
		    import_fail_reader_component.prog_id ||
	    copyout_fail_reader_component.map_id ==
		    import_fail_reader_component.map_id ||
	    copyout_fail_writer_component.prog_id ==
		    import_fail_writer_component.prog_id ||
	    copyout_fail_writer_component.map_id ==
		    import_fail_writer_component.map_id ||
	    memcmp(copyout_fail_reader_component.content_digest,
		   split_checkpoint.manifest.reader_content_digest, 32) ||
	    memcmp(copyout_fail_writer_component.content_digest,
		   split_checkpoint.manifest.writer_content_digest, 32)) {
		fprintf(stderr, "copyout-fail restore role identity mismatch errno=%d\n",
			errno);
		goto out;
	}
	checkpoint_restore_request(
		&split_restore, &split_checkpoint, &copyout_fail_reader_component,
		&copyout_fail_writer_component,
		EBPFOS_FILE_CHECKPOINT_F_FAIL_AFTER_REPLY_COPYOUT);
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_CHECKPOINT_EXPERIMENTAL,
		  &split_restore) != -1 || errno != ECANCELED ||
	    !split_restore.reader_provider_id ||
	    !split_restore.writer_provider_id ||
	    split_restore.reader_provider_id == split_restore.writer_provider_id ||
	    split_restore.reader_prog_id != copyout_fail_reader_component.prog_id ||
	    split_restore.reader_map_id != copyout_fail_reader_component.map_id ||
	    split_restore.writer_prog_id != copyout_fail_writer_component.prog_id ||
	    split_restore.writer_map_id != copyout_fail_writer_component.map_id ||
	    split_restore.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    split_restore.admission_gate != EBPFOS_FILE_ADMISSION_BPF_OPEN ||
	    split_restore.checkpointed ||
	    split_restore.graph_epoch != split_checkpoint.graph_epoch + 1U ||
	    split_restore.restore_generation != 1U ||
	    admitted_component_status(control, &copyout_fail_reader_component,
				      EBPFOS_ADMISSION_BURNED, 2,
				      &restore_reader_info) ||
	    admitted_component_status(control, &copyout_fail_writer_component,
				      EBPFOS_ADMISSION_BURNED, 2,
				      &restore_writer_info) ||
	    verify_v2_map(copyout_fail_reader_component.map_fd, checkpoint_image,
			  post_retire_repair_size,
			  le64toh(split_checkpoint.manifest.frontier)) ||
	    verify_v2_map(copyout_fail_writer_component.map_fd, checkpoint_image,
			  post_retire_repair_size,
			  le64toh(split_checkpoint.manifest.frontier)) ||
	    checkpoint_dormant_fds(
		    "post-reply-copyout rollback", control, file, writers,
		    &split_import_cleanup_status, post_retire_record,
		    &split_copyout_fail_status)) {
		fprintf(stderr,
			"reply-copyout restore rollback oracle failed errno=%d\n",
			errno);
		goto out;
	}
	if (close_component_fds_keep_identity(&copyout_fail_reader_component) ||
	    close_component_fds_keep_identity(&copyout_fail_writer_component) ||
	    wait_bpf_id_retired(BPF_PROG_GET_FD_BY_ID,
				 copyout_fail_reader_component.prog_id) ||
	    wait_bpf_id_retired(BPF_MAP_GET_FD_BY_ID,
				 copyout_fail_reader_component.map_id) ||
	    wait_bpf_id_retired(BPF_PROG_GET_FD_BY_ID,
				 copyout_fail_writer_component.prog_id) ||
	    wait_bpf_id_retired(BPF_MAP_GET_FD_BY_ID,
				 copyout_fail_writer_component.map_id) ||
	    checkpoint_dormant_fds(
		    "post-reply-copyout object cleanup", control, file, writers,
		    &split_copyout_fail_status, post_retire_record,
		    &split_copyout_cleanup_status)) {
		fprintf(stderr,
			"reply-copyout restore objects survived cleanup errno=%d\n",
			errno);
		goto out;
	}

	if (ebpfos_package_seal_component(admission_package, control,
					  "split-reader",
					  &restore_reader_component) ||
	    ebpfos_package_seal_component(admission_package, control,
					  "split-writer",
					  &restore_writer_component) ||
	    admitted_component_status(control, &restore_reader_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &restore_reader_info) ||
	    admitted_component_status(control, &restore_writer_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &restore_writer_info) ||
	    restore_reader_component.grant_id ==
		    copyout_fail_reader_component.grant_id ||
	    restore_writer_component.grant_id ==
		    copyout_fail_writer_component.grant_id ||
	    restore_reader_component.prog_id ==
		    copyout_fail_reader_component.prog_id ||
	    restore_reader_component.map_id ==
		    copyout_fail_reader_component.map_id ||
	    restore_writer_component.prog_id ==
		    copyout_fail_writer_component.prog_id ||
	    restore_writer_component.map_id ==
		    copyout_fail_writer_component.map_id ||
	    memcmp(restore_reader_component.content_digest,
		   split_checkpoint.manifest.reader_content_digest, 32) ||
	    memcmp(restore_writer_component.content_digest,
		   split_checkpoint.manifest.writer_content_digest, 32)) {
		fprintf(stderr, "final restore role identity mismatch errno=%d\n",
			errno);
		goto out;
	}
	checkpoint_restore_request(&split_restore, &split_checkpoint,
				   &restore_reader_component,
				   &restore_writer_component, 0);

	if (ioctl(control, EBPFOS_IOC_FILE_CHECKPOINT_EXPERIMENTAL,
		  &split_restore) ||
	    split_restore.reader_provider_id ==
		    split_checkpoint.reader_provider_id ||
	    split_restore.writer_provider_id ==
		    split_checkpoint.writer_provider_id ||
	    split_restore.reader_provider_id == split_restore.writer_provider_id ||
	    split_restore.reader_prog_id != restore_reader_component.prog_id ||
	    split_restore.reader_map_id != restore_reader_component.map_id ||
	    split_restore.writer_prog_id != restore_writer_component.prog_id ||
	    split_restore.writer_map_id != restore_writer_component.map_id ||
	    split_restore.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    split_restore.admission_gate != EBPFOS_FILE_ADMISSION_BPF_OPEN ||
	    split_restore.checkpointed ||
	    split_restore.graph_epoch != split_publish.graph_epoch + 1U ||
	    split_restore.restore_generation != 1U ||
	    admitted_component_status(control, &restore_reader_component,
				      EBPFOS_ADMISSION_CONSUMED, 2,
				      &restore_reader_info) ||
	    admitted_component_status(control, &restore_writer_component,
				      EBPFOS_ADMISSION_CONSUMED, 2,
				      &restore_writer_info) ||
	    verify_v2_map(restore_reader_component.map_fd, checkpoint_image,
			  post_retire_repair_size,
			  le64toh(split_restore.manifest.frontier)) ||
	    verify_v2_map(restore_writer_component.map_fd, checkpoint_image,
			  post_retire_repair_size,
			  le64toh(split_restore.manifest.frontier)) ||
	    file_status(control, file, &split_restored_status) ||
	    split_restored_status.provider_id != retired_status.provider_id ||
	    split_restored_status.epoch != split_restore.graph_epoch ||
	    split_restored_status.visible_size != post_retire_repair_size ||
	    split_restored_status.last_sequence !=
		    le64toh(split_restore.manifest.last_sequence) ||
	    split_restored_status.read_calls !=
		    split_checkpoint_status.read_calls ||
	    split_restored_status.write_calls !=
		    split_checkpoint_status.write_calls ||
	    split_restored_status.active_prog_id ||
	    split_restored_status.active_map_id ||
	    split_restored_status.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    !stable_route_identity(&split_checkpoint_status,
				   &split_restored_status)) {
		fprintf(stderr, "split checkpoint restore oracle mismatch errno=%d\n",
			errno);
		goto out;
	}
	restore_reader_prog_id = split_restore.reader_prog_id;
	restore_reader_map_id = split_restore.reader_map_id;
	restore_writer_prog_id = split_restore.writer_prog_id;
	restore_writer_map_id = split_restore.writer_map_id;

	split_bad_restore = split_restore;
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_CHECKPOINT_EXPERIMENTAL,
		  &split_bad_restore) != -1 || errno != ESTALE) {
		fprintf(stderr, "consumed checkpoint was reusable errno=%d\n",
			errno);
		goto out;
	}

	memset(&split_post_arm, 0, sizeof(split_post_arm));
	split_post_arm.file_fd = file;
	split_post_arm.operation = EBPFOS_FILE_SPLIT_CONTROL_STATUS;
	split_post_arm.expected_route_id = enroll.route_id;
	split_post_arm.expected_graph_epoch = split_restore.graph_epoch;
	split_post_arm.expected_reader_frontier =
		le64toh(split_restore.manifest.frontier);
	split_post_arm.expected_writer_frontier =
		le64toh(split_restore.manifest.frontier);
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_CONTROL_EXPERIMENTAL,
		  &split_post_arm) ||
	    !split_post_arm.lineage_retired ||
	    split_post_arm.lineage_acquires != lineage_acquires_at_retire ||
	    split_post_arm.lineage_acquires_at_retire !=
		    lineage_acquires_at_retire ||
	    split_post_arm.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    split_post_arm.admission_gate != EBPFOS_FILE_ADMISSION_BPF_OPEN ||
	    split_post_arm.repair_pending || split_post_arm.replay_fault_armed) {
		fprintf(stderr, "restored split graph status mismatch errno=%d\n",
			errno);
		goto out;
	}

	if (pread(file, observed, post_retire_repair_size, 0) !=
		    (ssize_t)post_retire_repair_size ||
	    memcmp(observed, checkpoint_image, post_retire_repair_size)) {
		fprintf(stderr, "restored full-file read mismatch errno=%d\n", errno);
		goto out;
	}
	restore_size = post_retire_repair_size + RECORD_SIZE;
	{
		unsigned char *expanded = realloc(observed, restore_size);

		if (!expanded) {
			perror("grow restored split oracle");
			goto out;
		}
		observed = expanded;
	}
	if (make_record(restore_record, 0U, TOTAL_RECORDS + 5U)) {
		fprintf(stderr, "construct restored split record failed\n");
		goto out;
	}
	memcpy(observed + post_retire_repair_size, restore_record, RECORD_SIZE);
	if (write(file, restore_record, RECORD_SIZE) != RECORD_SIZE ||
	    verify_v2_map(restore_writer_component.map_fd, observed, restore_size,
			  split_restored_status.last_sequence + 2U) ||
	    verify_v2_map(restore_reader_component.map_fd, observed, restore_size,
			  split_restored_status.last_sequence + 2U) ||
	    file_status(control, file, &split_restore_post_status) ||
	    split_restore_post_status.visible_size != restore_size ||
	    split_restore_post_status.last_sequence !=
		    split_restored_status.last_sequence + 2U ||
	    split_restore_post_status.read_calls !=
		    split_restored_status.read_calls + 1U ||
	    split_restore_post_status.write_calls !=
		    split_restored_status.write_calls + 1U ||
	    split_restore_post_status.native_read_body_calls !=
		    split_restored_status.native_read_body_calls ||
	    split_restore_post_status.native_write_body_calls !=
		    split_restored_status.native_write_body_calls ||
	    !stable_route_identity(&split_restored_status,
				   &split_restore_post_status)) {
		fprintf(stderr, "post-restore dispatch mismatch errno=%d\n", errno);
		goto out;
	}

	memset(&split_post_arm, 0, sizeof(split_post_arm));
	split_post_arm.file_fd = file;
	split_post_arm.operation = EBPFOS_FILE_SPLIT_CONTROL_ARM_REPLAY_FAULT;
	split_post_arm.expected_route_id = enroll.route_id;
	split_post_arm.expected_graph_epoch = split_restore.graph_epoch;
	split_post_arm.expected_reader_frontier =
		split_restored_status.last_sequence + 2U;
	split_post_arm.expected_writer_frontier =
		split_restored_status.last_sequence + 2U;
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_CONTROL_EXPERIMENTAL,
		  &split_post_arm) || !split_post_arm.replay_fault_armed ||
	    !split_post_arm.lineage_retired ||
	    split_post_arm.lineage_acquires != lineage_acquires_at_retire) {
		fprintf(stderr, "post-restore replay fault arm failed errno=%d\n",
			errno);
		goto out;
	}

	restore_repair_size = restore_size + RECORD_SIZE;
	{
		unsigned char *expanded = realloc(observed, restore_repair_size);

		if (!expanded) {
			perror("grow restored repair oracle");
			goto out;
		}
		observed = expanded;
	}
	if (make_record(restore_repair_record, 1U, TOTAL_RECORDS + 6U)) {
		fprintf(stderr, "construct restored repair record failed\n");
		goto out;
	}
	memcpy(observed + restore_size, restore_repair_record, RECORD_SIZE);
	if (write(file, restore_repair_record, RECORD_SIZE) != RECORD_SIZE) {
		fprintf(stderr, "restored writer was not exact-once errno=%d\n",
			errno);
		goto out;
	}
	errno = 0;
	if (pread(file, restore_tail, RECORD_SIZE, restore_size) != -1 ||
	    errno != EIO) {
		fprintf(stderr, "restored reader fault did not fence errno=%d\n",
			errno);
		goto out;
	}

	memset(&split_post_ahead, 0, sizeof(split_post_ahead));
	split_post_ahead.file_fd = file;
	split_post_ahead.operation = EBPFOS_FILE_SPLIT_CONTROL_STATUS;
	split_post_ahead.expected_route_id = enroll.route_id;
	split_post_ahead.expected_graph_epoch = split_restore.graph_epoch;
	split_post_ahead.expected_reader_frontier =
		split_restored_status.last_sequence + 2U;
	split_post_ahead.expected_writer_frontier =
		split_restored_status.last_sequence + 3U;
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_CONTROL_EXPERIMENTAL,
		  &split_post_ahead) ||
	    split_post_ahead.pending_sequence !=
		    split_restored_status.last_sequence + 3U ||
	    split_post_ahead.pending_visible_before != restore_size ||
	    split_post_ahead.pending_visible_after != restore_repair_size ||
	    split_post_ahead.pending_size != RECORD_SIZE ||
	    split_post_ahead.pending_digest !=
		    digest_bytes(restore_repair_record, RECORD_SIZE) ||
	    split_post_ahead.route_state != EBPFOS_FILE_ROUTE_FENCED ||
	    split_post_ahead.admission_gate != EBPFOS_FILE_ADMISSION_FAILED ||
	    !split_post_ahead.repair_pending ||
	    !split_post_ahead.lineage_retired ||
	    split_post_ahead.lineage_acquires != lineage_acquires_at_retire ||
	    file_status(control, file, &split_restore_fenced_status) ||
	    split_restore_fenced_status.visible_size != restore_repair_size ||
	    split_restore_fenced_status.last_sequence !=
		    split_restored_status.last_sequence + 3U ||
	    split_restore_fenced_status.write_calls !=
		    split_restored_status.write_calls + 2U ||
	    split_restore_fenced_status.read_calls !=
		    split_restored_status.read_calls + 1U) {
		fprintf(stderr, "restored writer-ahead oracle mismatch errno=%d\n",
			errno);
		goto out;
	}

	split_post_repaired = split_post_ahead;
	split_post_repaired.operation = EBPFOS_FILE_SPLIT_CONTROL_REPAIR_READER;
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_CONTROL_EXPERIMENTAL,
		  &split_post_repaired) ||
	    split_post_repaired.reader_frontier !=
		    split_restored_status.last_sequence + 3U ||
	    split_post_repaired.writer_frontier !=
		    split_restored_status.last_sequence + 3U ||
	    split_post_repaired.repaired_bytes != restore_repair_size ||
	    split_post_repaired.pending_sequence ||
	    split_post_repaired.repair_pending ||
	    !split_post_repaired.lineage_retired ||
	    split_post_repaired.lineage_acquires != lineage_acquires_at_retire ||
	    pread(file, restore_tail, RECORD_SIZE, restore_size) != RECORD_SIZE ||
	    memcmp(restore_tail, restore_repair_record, RECORD_SIZE) ||
	    verify_v2_map(restore_writer_component.map_fd, observed,
			  restore_repair_size,
			  split_restored_status.last_sequence + 3U) ||
	    verify_v2_map(restore_reader_component.map_fd, observed,
			  restore_repair_size,
			  split_restored_status.last_sequence + 3U) ||
	    file_status(control, file, &split_restore_repaired_status) ||
	    split_restore_repaired_status.visible_size != restore_repair_size ||
	    split_restore_repaired_status.last_sequence !=
		    split_restored_status.last_sequence + 4U ||
	    split_restore_repaired_status.write_calls !=
		    split_restored_status.write_calls + 2U ||
	    split_restore_repaired_status.read_calls !=
		    split_restored_status.read_calls + 2U ||
	    split_restore_repaired_status.native_read_body_calls !=
		    split_restored_status.native_read_body_calls ||
	    split_restore_repaired_status.native_write_body_calls !=
		    split_restored_status.native_write_body_calls ||
	    !stable_route_identity(&split_restored_status,
				   &split_restore_repaired_status) ||
	    wait_bpf_id_retired(BPF_PROG_GET_FD_BY_ID,
				 checkpoint_reader_prog_id) ||
	    wait_bpf_id_retired(BPF_MAP_GET_FD_BY_ID,
				 checkpoint_reader_map_id) ||
	    wait_bpf_id_retired(BPF_PROG_GET_FD_BY_ID,
				 checkpoint_writer_prog_id) ||
	    wait_bpf_id_retired(BPF_MAP_GET_FD_BY_ID,
				 checkpoint_writer_map_id) ||
	    wait_bpf_id_retired(BPF_PROG_GET_FD_BY_ID, e4_component.prog_id) ||
	    wait_bpf_id_retired(BPF_MAP_GET_FD_BY_ID, e4_component.map_id)) {
		fprintf(stderr, "post-restore repair oracle mismatch errno=%d\n",
			errno);
		goto out;
	}

	/* A fully verified failure cell burns authority without publishing. */
	if (ebpfos_package_seal_component(admission_package, control,
					  "split-v2-reader",
					  &hot_fail_reader_component) ||
	    ebpfos_package_seal_component(admission_package, control,
					  "split-v2-writer",
					  &hot_fail_writer_component) ||
	    admitted_component_status(control, &hot_fail_reader_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &hot_fail_reader_info) ||
	    admitted_component_status(control, &hot_fail_writer_component,
				      EBPFOS_ADMISSION_FRESH, 2,
				      &hot_fail_writer_info) ||
	    file_status(control, file, &hot_fail_before_status) ||
	    split_control_status(control, file, enroll.route_id,
				 split_restore.graph_epoch,
				 split_post_repaired.reader_frontier,
				 &hot_fail_split_before) ||
	    v2_map_image_sha256(restore_reader_component.map_fd,
				hot_fail_source_sha256_before[0]) ||
	    v2_map_image_sha256(restore_writer_component.map_fd,
				hot_fail_source_sha256_before[1])) {
		perror("prepare split hot-publication failure cell");
		goto out;
	}
	image_sha256(observed, restore_repair_size, expected_alpha_sha256);
	private_conversion_request(
		&hot_fail_conversion, file, state_adapter.adapter_fd,
		&hot_fail_reader_component, &hot_fail_writer_component,
		enroll.route_id, split_restore.graph_epoch,
		split_post_repaired.reader_frontier, restore_repair_size, 0);
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_PRIVATE_CONVERT_EXPERIMENTAL,
		  &hot_fail_conversion) ||
	    hot_fail_conversion.reader_state != EBPFOS_ADMISSION_STAGED ||
	    hot_fail_conversion.writer_state != EBPFOS_ADMISSION_STAGED ||
	    hot_fail_conversion.graph_epoch != split_restore.graph_epoch ||
	    hot_fail_conversion.target_epoch != split_restore.graph_epoch + 1U ||
	    hot_fail_conversion.frontier != split_post_repaired.reader_frontier ||
	    hot_fail_conversion.visible_size != restore_repair_size ||
	    hot_fail_conversion.source_reader_prog_id !=
		    restore_reader_component.prog_id ||
	    hot_fail_conversion.source_reader_map_id !=
		    restore_reader_component.map_id ||
	    hot_fail_conversion.source_writer_prog_id !=
		    restore_writer_component.prog_id ||
	    hot_fail_conversion.source_writer_map_id !=
		    restore_writer_component.map_id ||
	    hot_fail_conversion.reader_prog_id != hot_fail_reader_component.prog_id ||
	    hot_fail_conversion.reader_map_id != hot_fail_reader_component.map_id ||
	    hot_fail_conversion.writer_prog_id != hot_fail_writer_component.prog_id ||
	    hot_fail_conversion.writer_map_id != hot_fail_writer_component.map_id ||
	    memcmp(hot_fail_conversion.alpha_sha256, expected_alpha_sha256,
		   sizeof(expected_alpha_sha256))) {
		fprintf(stderr, "stage hot-publication failure pair mismatch errno=%d\n",
			errno);
		goto out;
	}
	split_hot_publish_request(
		&hot_fail_publish, file, state_adapter.adapter_fd,
		&restore_reader_component, &restore_writer_component,
		&hot_fail_reader_component, &hot_fail_writer_component,
		&state_adapter, enroll.route_id, split_restore.graph_epoch,
		split_post_repaired.reader_frontier, restore_repair_size,
		EBPFOS_FILE_SPLIT_HOT_PUBLISH_F_FAIL_BEFORE_COMMIT);
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_SPLIT_HOT_PUBLISH_EXPERIMENTAL,
		  &hot_fail_publish) != -1 || errno != ECANCELED ||
	    admitted_component_status(control, &hot_fail_reader_component,
				      EBPFOS_ADMISSION_BURNED, 2,
				      &hot_fail_reader_info) ||
	    admitted_component_status(control, &hot_fail_writer_component,
				      EBPFOS_ADMISSION_BURNED, 2,
				      &hot_fail_writer_info) ||
	    verify_split_v2_map(hot_fail_reader_component.map_fd, observed,
				restore_repair_size,
				split_post_repaired.reader_frontier) ||
	    verify_split_v2_map(hot_fail_writer_component.map_fd, observed,
				restore_repair_size,
				split_post_repaired.reader_frontier) ||
	    v2_map_image_sha256(restore_reader_component.map_fd,
				hot_fail_source_sha256_after[0]) ||
	    v2_map_image_sha256(restore_writer_component.map_fd,
				hot_fail_source_sha256_after[1]) ||
	    memcmp(hot_fail_source_sha256_before,
		   hot_fail_source_sha256_after,
		   sizeof(hot_fail_source_sha256_before)) ||
	    file_status(control, file, &hot_fail_after_status) ||
	    split_control_status(control, file, enroll.route_id,
				 split_restore.graph_epoch,
				 split_post_repaired.reader_frontier,
				 &hot_fail_split_after) ||
	    hot_fail_after_status.epoch != hot_fail_before_status.epoch ||
	    hot_fail_after_status.visible_size !=
		    hot_fail_before_status.visible_size ||
	    hot_fail_after_status.last_sequence !=
		    hot_fail_before_status.last_sequence ||
	    hot_fail_after_status.read_calls != hot_fail_before_status.read_calls ||
	    hot_fail_after_status.write_calls != hot_fail_before_status.write_calls ||
	    hot_fail_after_status.read_bytes != hot_fail_before_status.read_bytes ||
	    hot_fail_after_status.write_bytes != hot_fail_before_status.write_bytes ||
	    hot_fail_after_status.native_read_body_calls !=
		    hot_fail_before_status.native_read_body_calls ||
	    hot_fail_after_status.native_write_body_calls !=
		    hot_fail_before_status.native_write_body_calls ||
	    !stable_route_identity(&hot_fail_before_status,
				   &hot_fail_after_status) ||
	    hot_fail_split_after.graph_epoch != hot_fail_split_before.graph_epoch ||
	    hot_fail_split_after.reader_frontier !=
		    hot_fail_split_before.reader_frontier ||
	    hot_fail_split_after.writer_frontier !=
		    hot_fail_split_before.writer_frontier ||
	    hot_fail_split_after.reader_provider_id !=
		    hot_fail_split_before.reader_provider_id ||
	    hot_fail_split_after.writer_provider_id !=
		    hot_fail_split_before.writer_provider_id ||
	    hot_fail_split_after.reader_prog_id !=
		    hot_fail_split_before.reader_prog_id ||
	    hot_fail_split_after.reader_map_id !=
		    hot_fail_split_before.reader_map_id ||
	    hot_fail_split_after.writer_prog_id !=
		    hot_fail_split_before.writer_prog_id ||
	    hot_fail_split_after.writer_map_id !=
		    hot_fail_split_before.writer_map_id ||
	    hot_fail_split_after.read_calls != hot_fail_split_before.read_calls ||
	    hot_fail_split_after.write_calls != hot_fail_split_before.write_calls ||
	    hot_fail_split_after.read_bytes != hot_fail_split_before.read_bytes ||
	    hot_fail_split_after.write_bytes != hot_fail_split_before.write_bytes ||
	    hot_fail_split_after.reader_dispatches !=
		    hot_fail_split_before.reader_dispatches ||
	    hot_fail_split_after.writer_dispatches !=
		    hot_fail_split_before.writer_dispatches ||
	    hot_fail_split_after.retired_reader_dispatches !=
		    hot_fail_split_before.retired_reader_dispatches ||
	    hot_fail_split_after.retired_writer_dispatches !=
		    hot_fail_split_before.retired_writer_dispatches ||
	    hot_fail_split_after.hot_publications !=
		    hot_fail_split_before.hot_publications ||
	    hot_fail_split_after.publish_frontier !=
		    hot_fail_split_before.publish_frontier ||
	    hot_fail_split_after.last_publish_drained_calls !=
		    hot_fail_split_before.last_publish_drained_calls ||
	    hot_fail_split_after.admission_gate != EBPFOS_FILE_ADMISSION_BPF_OPEN ||
	    hot_fail_split_after.acquired_calls ||
	    close_component_pair_and_wait_ids(&hot_fail_reader_component,
					  &hot_fail_writer_component)) {
		fprintf(stderr,
			"hot-publication failure rollback oracle mismatch errno=%d\n",
			errno);
		goto out;
	}

	/* Plain syscall workers continue running while the staged pair commits. */
	if (file_status(control, file, &hot_before_status) ||
	    split_control_status(control, file, enroll.route_id,
				 split_restore.graph_epoch,
				 split_post_repaired.reader_frontier,
				 &hot_split_before) ||
	    pipe(hot_start_pipe) || pipe(hot_progress_pipe) ||
	    pipe(hot_report_pipe)) {
		perror("prepare concurrent hot-publication workers");
		goto out;
	}
	hot_old_reader_prog_id = restore_reader_component.prog_id;
	hot_old_reader_map_id = restore_reader_component.map_id;
	hot_old_writer_prog_id = restore_writer_component.prog_id;
	hot_old_writer_map_id = restore_writer_component.map_id;
	hot_append_pid = fork();
	if (hot_append_pid < 0) {
		perror("fork hot append worker");
		goto out;
	}
	if (!hot_append_pid) {
		close(hot_start_pipe[1]);
		close(hot_progress_pipe[0]);
		close(hot_report_pipe[0]);
		run_hot_worker(HOT_WORKER_APPEND, file, hot_start_pipe[0],
			       hot_progress_pipe[1], hot_report_pipe[1], observed,
			       TOTAL_RECORDS + 1000U);
		_exit(0);
	}
	hot_read_pid = fork();
	if (hot_read_pid < 0) {
		perror("fork hot read worker");
		goto out;
	}
	if (!hot_read_pid) {
		close(hot_start_pipe[1]);
		close(hot_progress_pipe[0]);
		close(hot_report_pipe[0]);
		run_hot_worker(HOT_WORKER_READ, file, hot_start_pipe[0],
			       hot_progress_pipe[1], hot_report_pipe[1], observed, 0);
		_exit(0);
	}
	close(hot_start_pipe[0]);
	hot_start_pipe[0] = -1;
	close(hot_progress_pipe[1]);
	hot_progress_pipe[1] = -1;
	close(hot_report_pipe[1]);
	hot_report_pipe[1] = -1;
	{
		const unsigned char starts[2] = { 1, 1 };

		if (write_all(hot_start_pipe[1], starts, sizeof(starts)) ||
		    close(hot_start_pipe[1])) {
			perror("release hot-publication workers");
			goto out;
		}
		hot_start_pipe[1] = -1;
	}
	if (read_all(hot_progress_pipe[0], &hot_progress[0],
		     sizeof(hot_progress[0])) ||
	    read_all(hot_progress_pipe[0], &hot_progress[1],
		     sizeof(hot_progress[1])) ||
	    hot_progress[0].error || hot_progress[1].error ||
	    hot_progress[0].kind == hot_progress[1].kind) {
		fprintf(stderr, "hot workers did not engage independently errno=%d\n",
			errno);
		goto out;
	}
	split_hot_publish_request(
		&hot_publish, file, state_adapter.adapter_fd,
		&restore_reader_component, &restore_writer_component,
		&converted_target_reader_component,
		&converted_target_writer_component, &state_adapter,
		enroll.route_id, split_restore.graph_epoch,
		split_post_repaired.reader_frontier, restore_repair_size, 0);
	hot_publish_start_ns = monotonic_ns();
	if (!hot_publish_start_ns ||
	    ioctl(control, EBPFOS_IOC_FILE_SPLIT_HOT_PUBLISH_EXPERIMENTAL,
		  &hot_publish)) {
		perror("commit concurrent split hot publication");
		goto out;
	}
	hot_publish_end_ns = monotonic_ns();
	if (!hot_publish_end_ns || hot_publish_end_ns < hot_publish_start_ns) {
		errno = EIO;
		goto out;
	}
	{
		int append_status;
		int read_status;

		if (waitpid(hot_append_pid, &append_status, 0) != hot_append_pid ||
		    waitpid(hot_read_pid, &read_status, 0) != hot_read_pid ||
		    !WIFEXITED(append_status) || WEXITSTATUS(append_status) ||
		    !WIFEXITED(read_status) || WEXITSTATUS(read_status) ||
		    read_all(hot_report_pipe[0], &hot_reports[0],
			     sizeof(hot_reports[0])) ||
		    read_all(hot_report_pipe[0], &hot_reports[1],
			     sizeof(hot_reports[1]))) {
			fprintf(stderr, "hot worker completion failed errno=%d\n", errno);
			goto out;
		}
		hot_append_pid = -1;
		hot_read_pid = -1;
		hot_workers_finished = 1;
	}
	if (hot_reports[0].kind == HOT_WORKER_READ) {
		struct hot_worker_report swap = hot_reports[0];

		hot_reports[0] = hot_reports[1];
		hot_reports[1] = swap;
	}
	if (hot_reports[0].kind != HOT_WORKER_APPEND ||
	    hot_reports[1].kind != HOT_WORKER_READ ||
	    hot_reports[0].error || hot_reports[1].error ||
	    hot_reports[0].completed != HOT_IO_OPS ||
	    hot_reports[1].completed != HOT_IO_OPS ||
	    hot_reports[0].bytes != (uint64_t)HOT_IO_OPS * RECORD_SIZE ||
	    hot_reports[1].bytes != (uint64_t)HOT_IO_OPS * RECORD_SIZE ||
	    hot_reports[0].first_start_ns >= hot_publish_start_ns ||
	    hot_reports[1].first_start_ns >= hot_publish_start_ns ||
	    hot_reports[0].last_end_ns <= hot_publish_end_ns ||
	    hot_reports[1].last_end_ns <= hot_publish_end_ns) {
		fprintf(stderr, "hot worker continuity interval mismatch\n");
		goto out;
	}

	hot_worker_size = restore_repair_size + (size_t)HOT_IO_OPS * RECORD_SIZE;
	{
		unsigned char *expanded = realloc(observed, hot_worker_size);

		if (!expanded) {
			perror("grow hot worker byte oracle");
			goto out;
		}
		observed = expanded;
	}
	for (index = 0; index < HOT_IO_OPS; index++) {
		unsigned char record[RECORD_SIZE];

		if (make_record(record, 7U, TOTAL_RECORDS + 1000U + index)) {
			errno = EUCLEAN;
			goto out;
		}
		memcpy(observed + restore_repair_size +
		       (size_t)index * RECORD_SIZE, record, RECORD_SIZE);
	}
	hot_settle_size = hot_worker_size + RECORD_SIZE;
	{
		unsigned char *expanded = realloc(observed, hot_settle_size);

		if (!expanded) {
			errno = ENOMEM;
			goto out;
		}
		observed = expanded;
		if (make_record(hot_settle_record, 7U,
				TOTAL_RECORDS + 1000U + HOT_IO_OPS)) {
			errno = EUCLEAN;
			goto out;
		}
	}
	memcpy(observed + hot_worker_size, hot_settle_record, RECORD_SIZE);
	if (write(file, hot_settle_record, RECORD_SIZE) != RECORD_SIZE ||
	    file_status(control, file, &hot_after_status) ||
	    split_control_status(control, file, enroll.route_id,
				 split_restore.graph_epoch + 1U,
				 hot_after_status.last_sequence,
				 &hot_split_after)) {
		fprintf(stderr, "query committed hot graph failed errno=%d\n", errno);
		goto out;
	}
	if (hot_split_after.retired_writer_dispatches <
		    hot_split_before.writer_dispatches) {
		errno = EUCLEAN;
		goto out;
	}
	hot_old_write_delta = hot_split_after.retired_writer_dispatches -
		hot_split_before.writer_dispatches;
	if (hot_after_status.epoch != split_restore.graph_epoch + 1U ||
	    hot_after_status.active_schema_hash !=
		    EBPFOS_STATE_ADAPTER_SPLIT_V2_SCHEMA ||
	    hot_after_status.visible_size != hot_settle_size ||
	    hot_after_status.last_sequence !=
		    hot_before_status.last_sequence + 2U * HOT_IO_OPS + 1U ||
	    hot_after_status.read_calls !=
		    hot_before_status.read_calls + HOT_IO_OPS ||
	    hot_after_status.write_calls !=
		    hot_before_status.write_calls + HOT_IO_OPS + 1U ||
	    hot_after_status.read_bytes !=
		    hot_before_status.read_bytes +
		    (uint64_t)HOT_IO_OPS * RECORD_SIZE ||
	    hot_after_status.write_bytes !=
		    hot_before_status.write_bytes +
		    (uint64_t)(HOT_IO_OPS + 1U) * RECORD_SIZE ||
	    hot_after_status.native_read_body_calls !=
		    hot_before_status.native_read_body_calls ||
	    hot_after_status.native_write_body_calls !=
		    hot_before_status.native_write_body_calls ||
	    !stable_route_identity(&hot_before_status, &hot_after_status) ||
	    hot_split_after.graph_epoch != split_restore.graph_epoch + 1U ||
	    hot_split_after.reader_frontier != hot_after_status.last_sequence ||
	    hot_split_after.writer_frontier != hot_after_status.last_sequence ||
	    hot_split_after.visible_size != hot_settle_size ||
	    hot_split_after.reader_provider_id ==
		    hot_split_before.reader_provider_id ||
	    hot_split_after.writer_provider_id ==
		    hot_split_before.writer_provider_id ||
	    hot_split_after.reader_provider_id ==
		    hot_split_after.writer_provider_id ||
	    hot_split_after.reader_prog_id != converted_target_reader_component.prog_id ||
	    hot_split_after.reader_map_id != converted_target_reader_component.map_id ||
	    hot_split_after.writer_prog_id != converted_target_writer_component.prog_id ||
	    hot_split_after.writer_map_id != converted_target_writer_component.map_id ||
	    hot_split_after.hot_publications !=
		    hot_split_before.hot_publications + 1U ||
	    hot_split_after.publish_frontier <= hot_split_before.writer_frontier ||
	    hot_split_after.publish_frontier > hot_split_after.writer_frontier ||
	    hot_old_write_delta < HOT_IO_PRE_OPS ||
	    hot_old_write_delta > HOT_IO_OPS ||
	    hot_split_after.retired_reader_dispatches <
		    hot_split_before.reader_dispatches + 2U * HOT_IO_PRE_OPS ||
	    !hot_split_after.reader_dispatches ||
	    !hot_split_after.writer_dispatches || hot_split_after.acquired_calls ||
	    hot_split_after.admission_gate != EBPFOS_FILE_ADMISSION_BPF_OPEN ||
	    admitted_component_status(control, &converted_target_reader_component,
				      EBPFOS_ADMISSION_CONSUMED, 2,
				      &converted_reader_info) ||
	    admitted_component_status(control, &converted_target_writer_component,
				      EBPFOS_ADMISSION_CONSUMED, 2,
				      &converted_writer_info) ||
	    verify_v2_map(restore_reader_component.map_fd, observed,
			  restore_repair_size +
				(size_t)hot_old_write_delta * RECORD_SIZE,
			  hot_split_after.publish_frontier) ||
	    verify_v2_map(restore_writer_component.map_fd, observed,
			  restore_repair_size +
				(size_t)hot_old_write_delta * RECORD_SIZE,
			  hot_split_after.publish_frontier) ||
	    verify_split_v2_map(converted_target_reader_component.map_fd,
				observed, hot_settle_size,
				hot_split_after.reader_frontier) ||
	    verify_split_v2_map(converted_target_writer_component.map_fd,
				observed, hot_settle_size,
				hot_split_after.writer_frontier)) {
		fprintf(stderr, "atomic hot-publication oracle mismatch errno=%d\n",
			errno);
		goto out;
	}

	/* User close is the point at which the quiescent old role IDs retire. */
	if (close_component_pair_and_wait_ids(&restore_reader_component,
				      &restore_writer_component)) {
		fprintf(stderr, "retired split-v1 role IDs remained live errno=%d\n",
			errno);
		goto out;
	}
	hot_later_size = hot_settle_size + RECORD_SIZE;
	{
		unsigned char *expanded = realloc(observed, hot_later_size);

		if (!expanded) {
			errno = ENOMEM;
			goto out;
		}
		observed = expanded;
		if (make_record(hot_later_record, 7U,
				TOTAL_RECORDS + 1001U + HOT_IO_OPS)) {
			errno = EUCLEAN;
			goto out;
		}
	}
	memcpy(observed + hot_settle_size, hot_later_record, RECORD_SIZE);
	if (pread(file, hot_read_scratch, RECORD_SIZE, 0) != RECORD_SIZE ||
	    memcmp(hot_read_scratch, observed, RECORD_SIZE) ||
	    write(file, hot_later_record, RECORD_SIZE) != RECORD_SIZE ||
	    file_status(control, file, &hot_later_status) ||
	    split_control_status(control, file, enroll.route_id,
				 split_restore.graph_epoch + 1U,
				 hot_later_status.last_sequence,
				 &hot_split_later) ||
	    hot_later_status.visible_size != hot_later_size ||
	    hot_later_status.last_sequence != hot_after_status.last_sequence + 2U ||
	    hot_later_status.read_calls != hot_after_status.read_calls + 1U ||
	    hot_later_status.write_calls != hot_after_status.write_calls + 1U ||
	    hot_later_status.read_bytes != hot_after_status.read_bytes + RECORD_SIZE ||
	    hot_later_status.write_bytes !=
		    hot_after_status.write_bytes + RECORD_SIZE ||
	    hot_later_status.native_read_body_calls !=
		    hot_after_status.native_read_body_calls ||
	    hot_later_status.native_write_body_calls !=
		    hot_after_status.native_write_body_calls ||
	    hot_split_later.retired_reader_dispatches !=
		    hot_split_after.retired_reader_dispatches ||
	    hot_split_later.retired_writer_dispatches !=
		    hot_split_after.retired_writer_dispatches ||
	    hot_split_later.reader_dispatches !=
		    hot_split_after.reader_dispatches + 2U ||
	    hot_split_later.writer_dispatches !=
		    hot_split_after.writer_dispatches + 1U ||
	    hot_split_later.reader_prog_id !=
		    converted_target_reader_component.prog_id ||
	    hot_split_later.reader_map_id !=
		    converted_target_reader_component.map_id ||
	    hot_split_later.writer_prog_id !=
		    converted_target_writer_component.prog_id ||
	    hot_split_later.writer_map_id !=
		    converted_target_writer_component.map_id ||
	    hot_split_later.acquired_calls ||
	    verify_split_v2_map(converted_target_reader_component.map_fd,
				observed, hot_later_size,
				hot_split_later.reader_frontier) ||
	    verify_split_v2_map(converted_target_writer_component.map_fd,
				observed, hot_later_size,
				hot_split_later.writer_frontier) ||
	    wait_bpf_id_retired(BPF_PROG_GET_FD_BY_ID,
				hot_old_reader_prog_id) ||
	    wait_bpf_id_retired(BPF_MAP_GET_FD_BY_ID, hot_old_reader_map_id) ||
	    wait_bpf_id_retired(BPF_PROG_GET_FD_BY_ID,
				hot_old_writer_prog_id) ||
	    wait_bpf_id_retired(BPF_MAP_GET_FD_BY_ID, hot_old_writer_map_id)) {
		fprintf(stderr, "post-publication retired-role oracle mismatch errno=%d\n",
			errno);
		goto out;
	}
	digest_hex(split_checkpoint.manifest.image_sha256,
		   checkpoint_image_sha256);
#endif

	printf("EBPFOS_BUSYBOX_4OFD_PASS sha256=%s pids=%d,%d,%d,%d cookies=%llu,%llu,%llu,%llu begin_phases=%u,%u,%u,%u records=%u per_writer=%u bytes=%u enospc=0\n",
	       EBPFOS_BUSYBOX_SHA256,
	       (int)writers[0].pid, (int)writers[1].pid,
	       (int)writers[2].pid, (int)writers[3].pid,
	       (unsigned long long)writers[0].cookie,
	       (unsigned long long)writers[1].cookie,
	       (unsigned long long)writers[2].cookie,
	       (unsigned long long)writers[3].cookie,
	       writers[0].feeder_witness_phase,
	       writers[1].feeder_witness_phase,
	       writers[2].feeder_witness_phase,
	       writers[3].feeder_witness_phase, TOTAL_RECORDS,
	       RECORDS_PER_WRITER, TOTAL_RECORDS * RECORD_SIZE);
	printf("EBPFOS_STREAMING_CATCHUP_PASS captured=%llu phase_capture=%llu,%llu,%llu replayed=%llu verified=%llu batches=%llu wraps=%llu high_water=%llu backpressure=%llu waiters=%llu calls=%u empty_eagain=%u\n",
	       (unsigned long long)cutover_replace.captured_deltas,
	       (unsigned long long)
		cutover_replace.snapshotting_captured_deltas,
	       (unsigned long long)cutover_replace.importing_captured_deltas,
	       (unsigned long long)cutover_replace.catching_up_captured_deltas,
	       (unsigned long long)cutover_replace.replayed_deltas,
	       (unsigned long long)cutover_replace.verified_deltas,
	       (unsigned long long)cutover_replace.replay_batches,
	       (unsigned long long)cutover_replace.ring_wraps,
	       (unsigned long long)cutover_replace.ring_high_water,
	       (unsigned long long)cutover_replace.backpressure_waits,
	       (unsigned long long)cutover_replace.quiesce_waiters,
	       catchup_calls, EMPTY_CATCHUP_WITNESS);
	printf("EBPFOS_STREAMING_BOUNDED_FREEZE_PASS tail=%llu limit=%u quiesce=%llu pending=%llu waiters=%llu active_at_commit=%llu\n",
	       (unsigned long long)cutover_replace.freeze_tail_deltas,
	       EBPFOS_FILE_COMMIT_TAIL,
	       (unsigned long long)cutover_replace.quiesce_captured_deltas,
	       (unsigned long long)cutover_replace.quiesce_pending_deltas,
	       (unsigned long long)cutover_replace.quiesce_waiters,
	       (unsigned long long)(TOTAL_RECORDS - cutover_captured));
#ifdef EBPFOS_SIGNED_FAULT_TEST
	if (emit_atomic_marker(
		"EBPFOS_REAL_FILE_STREAMING_REPLACE_PASS provider=%llu epoch=%llu size=%zu digest=%016llx native_backing=%llu\n",
		(unsigned long long)after.provider_id,
		(unsigned long long)after.epoch, expected_size,
		(unsigned long long)digest_bytes(observed, expected_size),
		(unsigned long long)after.native_backing_size)) {
		perror("emit atomic streaming replacement marker");
		goto out;
	}
	if (emit_atomic_marker(
		"EBPFOS_STATE_ADAPTER_SEAL_PASS content=%s source_schema=%016llx target_schema=%016llx program=%s wrong_digest=EBADMSG wrong_schema=EPROTO authority=EACCES maps_mutated=0 source_states=%u,%u adapter_state=%u\n",
		state_adapter_content_sha256,
		(unsigned long long)
		 le64toh(state_adapter_info.record.source_runtime_schema_u64),
		(unsigned long long)
		 le64toh(state_adapter_info.record.target_runtime_schema_u64),
		state_adapter_program_sha256,
		split_reader_info.admission_state,
		split_writer_info.admission_state,
		state_adapter_info.adapter_state)) {
		perror("emit atomic state-adapter seal marker");
		goto out;
	}
	if (emit_atomic_marker(
		"EBPFOS_STATE_ADAPTER_TARGET_PASS target_schema=%016llx transition=%llu reader_grant=%llu writer_grant=%llu reader_prog=%u reader_map=%u writer_prog=%u writer_map=%u layout=%ux%u swapped=EPROTOTYPE maps_mutated=0 states=%u,%u authority=%llu,%llu\n",
	       (unsigned long long)EBPFOS_STATE_ADAPTER_SPLIT_V2_SCHEMA,
	       (unsigned long long)EBPFOS_STATE_ADAPTER_SPLIT_TRANSITION_ID,
	       (unsigned long long)target_pair.reader_grant_id,
	       (unsigned long long)target_pair.writer_grant_id,
	       target_pair.reader_prog_id, target_pair.reader_map_id,
	       target_pair.writer_prog_id, target_pair.writer_map_id,
	       EBPFOS_SPLIT_V2_VALUE_SIZE, EBPFOS_SPLIT_V2_MAP_ENTRIES,
	       target_pair.reader_state, target_pair.writer_state,
	       (unsigned long long)
		le64toh(target_reader_info.descriptor.capability_mask),
	       (unsigned long long)
		le64toh(target_writer_info.descriptor.capability_mask))) {
		perror("emit atomic state-adapter target marker");
		goto out;
	}
	if (emit_atomic_marker(
		"EBPFOS_SPLIT_PRIVATE_READER_PARTIAL_PASS reader_phase=IMPORTING reader_imported=1024 reader_extent_changed=1 writer_virgin=1 grants=BURNED,BURNED source_maps_mutated=0 graph_epoch=%llu graph_mutated=0 gate=BPF_OPEN reader_prog=%u reader_map=%u writer_prog=%u writer_map=%u user_closed_fds=1 ids_destroyed=4\n",
		(unsigned long long)private_conversion.graph_epoch,
		target_reader_component.prog_id, target_reader_component.map_id,
		target_writer_component.prog_id, target_writer_component.map_id) ||
	    emit_atomic_marker(
		"EBPFOS_SPLIT_PRIVATE_WRITER_PARTIAL_PASS reader_alpha_exact=1 writer_phase=IMPORTING writer_imported=1024 writer_extent_changed=1 grants=BURNED,BURNED source_maps_mutated=0 graph_epoch=%llu graph_mutated=0 gate=BPF_OPEN reader_prog=%u reader_map=%u writer_prog=%u writer_map=%u user_closed_fds=1 ids_destroyed=4\n",
		(unsigned long long)private_conversion.graph_epoch,
		writer_fail_target_reader_component.prog_id,
		writer_fail_target_reader_component.map_id,
		writer_fail_target_writer_component.prog_id,
		writer_fail_target_writer_component.map_id) ||
	    emit_atomic_marker(
		"EBPFOS_SPLIT_PRIVATE_COPYOUT_ROLLBACK_PASS request=PROT_READ result=EFAULT targets_alpha_exact=1 grants=BURNED,BURNED source_maps_mutated=0 graph_epoch=%llu graph_mutated=0 gate=BPF_OPEN reader_prog=%u reader_map=%u writer_prog=%u writer_map=%u user_closed_fds=1 ids_destroyed=4\n",
		(unsigned long long)private_conversion.graph_epoch,
		convert_copyout_reader_component.prog_id,
		convert_copyout_reader_component.map_id,
		convert_copyout_writer_component.prog_id,
		convert_copyout_writer_component.map_id)) {
		perror("emit atomic private-conversion rollback markers");
		goto out;
	}
	if (emit_atomic_marker(
		"EBPFOS_SPLIT_PRIVATE_CONVERT_PASS source_schema=%016llx target_schema=%016llx extents=1024->2048 bytes=%llu frontier=%llu alpha_sha256=%s partial_witnesses=2 copyout=EFAULT burned_pairs=3 failed_ids_destroyed=12 staged_states=%u,%u staged_ids_retained=4 source_maps_mutated=0 graph_epoch=%llu target_epoch=%llu graph_mutated=0 published=0 adapter_state=%u\n",
		(unsigned long long)private_conversion.source_schema,
		(unsigned long long)private_conversion.target_schema,
		(unsigned long long)private_conversion.alpha_size,
		(unsigned long long)private_conversion.alpha_sequence,
		conversion_alpha_sha256, private_conversion.reader_state,
		private_conversion.writer_state,
		(unsigned long long)private_conversion.graph_epoch,
		(unsigned long long)private_conversion.target_epoch,
		private_conversion.adapter_state)) {
		perror("emit atomic split private-conversion marker");
		goto out;
	}
	if (emit_atomic_marker(
		"EBPFOS_SPLIT_HOT_PRECOMMIT_ROLLBACK_PASS result=ECANCELED grants=BURNED,BURNED alpha_exact=1 source_maps_mutated=0 graph_epoch=%llu graph_mutated=0 counters_mutated=0 gate=BPF_OPEN reader_prog=%u reader_map=%u writer_prog=%u writer_map=%u user_closed_fds=1 ids_destroyed=4\n",
		(unsigned long long)hot_fail_split_after.graph_epoch,
		hot_fail_reader_component.prog_id,
		hot_fail_reader_component.map_id,
		hot_fail_writer_component.prog_id,
		hot_fail_writer_component.map_id) ||
	    emit_atomic_marker(
		"EBPFOS_SPLIT_HOT_PUBLISH_PASS source_epoch=%llu target_epoch=%llu publish_frontier=%llu final_frontier=%llu bytes=%zu grants=CONSUMED,CONSUMED reader_prog=%u reader_map=%u writer_prog=%u writer_map=%u drained=%u pair_swap=atomic mixed_roles=0\n",
		(unsigned long long)split_restore.graph_epoch,
		(unsigned long long)hot_split_later.graph_epoch,
		(unsigned long long)hot_split_later.publish_frontier,
		(unsigned long long)hot_split_later.writer_frontier,
		hot_later_size, hot_split_later.reader_prog_id,
		hot_split_later.reader_map_id, hot_split_later.writer_prog_id,
		hot_split_later.writer_map_id,
		hot_split_later.last_publish_drained_calls) ||
	    emit_atomic_marker(
		"EBPFOS_SPLIT_HOT_CONTINUITY_PASS append_ops=%u read_ops=%u exact_bytes=1 exact_accounting=1 append_span=1 read_span=1 publish_ns=%llu append_max_ns=%llu read_max_ns=%llu old_dispatch=%llu,%llu new_dispatch=%llu,%llu old_ids=ENOENT zero_later_old_calls=1 native_delta=0\n",
		HOT_IO_OPS, HOT_IO_OPS,
		(unsigned long long)(hot_publish_end_ns - hot_publish_start_ns),
		(unsigned long long)hot_reports[0].max_latency_ns,
		(unsigned long long)hot_reports[1].max_latency_ns,
		(unsigned long long)hot_split_later.retired_reader_dispatches,
		(unsigned long long)hot_split_later.retired_writer_dispatches,
		(unsigned long long)hot_split_later.reader_dispatches,
		(unsigned long long)hot_split_later.writer_dispatches)) {
		perror("emit atomic split hot-publication markers");
		goto out;
	}
#else
	printf("EBPFOS_REAL_FILE_STREAMING_REPLACE_PASS provider=%llu epoch=%llu size=%zu digest=%016llx native_backing=%llu\n",
	       (unsigned long long)after.provider_id,
	       (unsigned long long)after.epoch, expected_size,
	       (unsigned long long)digest_bytes(observed, expected_size),
	       (unsigned long long)after.native_backing_size);
#endif
#ifdef EBPFOS_SIGNED_FAULT_TEST
	if (emit_atomic_marker(
		"EBPFOS_SPLIT_PAIR_SEAL_PASS reader_grant=%llu writer_grant=%llu transition=%llu capabilities=%llu,%llu predecessor=e4 states=%u,%u\n",
		(unsigned long long)split_reader_component.grant_id,
		(unsigned long long)split_writer_component.grant_id,
		(unsigned long long)EBPFOS_SPLIT_TRANSITION_ID,
		(unsigned long long)
		 le64toh(split_reader_info.descriptor.capability_mask),
		(unsigned long long)
		 le64toh(split_writer_info.descriptor.capability_mask),
		split_reader_info.admission_state,
		split_writer_info.admission_state)) {
		perror("emit atomic split-pair seal marker");
		goto out;
	}
	printf("EBPFOS_SPLIT_PAIR_PUBLISH_PASS implementation=%llu reader=%llu writer=%llu grants=%llu,%llu epoch=%llu frontier=%llu lineage_prog=%u lineage_map=%u bytes=%zu swapped=EPROTOTYPE reuse=EALREADY\n",
	       (unsigned long long)split_publish.implementation_provider_id,
	       (unsigned long long)split_publish.reader_provider_id,
	       (unsigned long long)split_publish.writer_provider_id,
	       (unsigned long long)split_publish.reader_grant_id,
	       (unsigned long long)split_publish.writer_grant_id,
	       (unsigned long long)split_publish.graph_epoch,
	       (unsigned long long)split_publish.publish_frontier,
	       split_status.active_prog_id, split_status.active_map_id,
	       split_size);
	printf("EBPFOS_SPLIT_STATE_IMPORT_PASS frontier=%llu bytes=%zu reader_prog=%u reader_map=%u writer_prog=%u writer_map=%u exact=1\n",
	       (unsigned long long)split_publish.publish_frontier,
	       expected_size, split_publish.reader_prog_id,
	       split_publish.reader_map_id, split_publish.writer_prog_id,
	       split_publish.writer_map_id);
	printf("EBPFOS_SPLIT_DISPATCH_PASS publish_frontier=%llu synchronized_frontier=%llu bytes=%zu lineage_prog=%u lineage_map=%u reader_prog=%u reader_map=%u writer_prog=%u writer_map=%u e4_unchanged=1\n",
	       (unsigned long long)split_publish.publish_frontier,
	       (unsigned long long)(retired_status.last_sequence + 3U),
	       split_size, split_status.active_prog_id,
	       split_status.active_map_id, split_publish.reader_prog_id,
	       split_publish.reader_map_id, split_publish.writer_prog_id,
	       split_publish.writer_map_id);
	if (emit_atomic_marker("EBPFOS_SPLIT_REPAIR_PASS pre_fault_frontier=%llu writer_ahead_frontier=%llu repaired_frontier=%llu bytes=%zu pending_sequence=%llu pending_size=%u pending_digest=%016llx lineage_prog=%u lineage_map=%u reader_prog=%u reader_map=%u writer_prog=%u writer_map=%u validation=EREMOTEIO exactly_once=1 e4_unchanged=1\n",
			       (unsigned long long)
				       (retired_status.last_sequence + 3U),
			       (unsigned long long)
				       (retired_status.last_sequence + 5U),
			       (unsigned long long)split_repaired.reader_frontier,
			       repair_size,
			       (unsigned long long)
				       split_writer_ahead.pending_sequence,
			       RECORD_SIZE,
			       (unsigned long long)
				       split_writer_ahead.pending_digest,
			       split_repaired_status.active_prog_id,
			       split_repaired_status.active_map_id,
			       split_publish.reader_prog_id,
			       split_publish.reader_map_id,
			       split_publish.writer_prog_id,
			       split_publish.writer_map_id)) {
		perror("emit atomic split repair marker");
		goto out;
	}
	printf("EBPFOS_SPLIT_LINEAGE_RETIRE_PASS retire_frontier=%llu lineage_acquires=%llu frozen=%llu lineage_prog=%u lineage_map=%u destroyed=ENOENT post_retire_frontier=%llu repaired_frontier=%llu bytes=%zu exactly_once=1 post_retire_lineage_delta=0\n",
	       (unsigned long long)(retired_status.last_sequence + 5U),
	       (unsigned long long)split_retired.lineage_acquires,
	       (unsigned long long)lineage_acquires_at_retire,
	       split_retired.lineage_prog_id, split_retired.lineage_map_id,
	       (unsigned long long)(retired_status.last_sequence + 7U),
	       (unsigned long long)split_post_repaired.reader_frontier,
	       post_retire_repair_size);
	printf("EBPFOS_SPLIT_CHECKPOINT_SEAL_PASS checkpoint=%llu source_epoch=%llu restore_generation=%llu frontier=%llu last_sequence=%llu bytes=%zu image_sha256=%s reader_prog=%u reader_map=%u writer_prog=%u writer_map=%u roles_destroyed=ENOENT e4_remains=ENOENT open_fds_closed=5 copyout_rollback=1 abstract_state_exact=1 authority_preserved=1\n",
	       (unsigned long long)
		le64toh(split_checkpoint.manifest.checkpoint_id),
	       (unsigned long long)
		le64toh(split_checkpoint.manifest.source_graph_epoch),
	       (unsigned long long)
		le64toh(split_checkpoint.manifest.restore_generation),
	       (unsigned long long)le64toh(split_checkpoint.manifest.frontier),
	       (unsigned long long)
		le64toh(split_checkpoint.manifest.last_sequence),
	       post_retire_repair_size, checkpoint_image_sha256,
	       checkpoint_reader_prog_id, checkpoint_reader_map_id,
	       checkpoint_writer_prog_id, checkpoint_writer_map_id);
	printf("EBPFOS_SPLIT_RESTORE_ROLLBACK_PASS checkpoint=%llu after_reader_import=ECANCELED after_reply_copyout=ECANCELED burned_pairs=2 reader_imported=1 writer_untouched=1 reply_prepared=1 open_fds_closed=5 failed_ids_destroyed=8 checkpoint_reused=1 abstract_state_exact=1 native_delta=0 authority_preserved=1\n",
	       (unsigned long long)
		le64toh(split_restore.manifest.checkpoint_id));
	printf("EBPFOS_SPLIT_CHECKPOINT_RESTORE_PASS checkpoint=%llu source_epoch=%llu restored_epoch=%llu restore_generation=%llu frontier=%llu bytes=%zu image_sha256=%s old_roles_destroyed=ENOENT reader_prog=%u reader_map=%u writer_prog=%u writer_map=%u invalid_attempts=5 post_claim_failpoints=2 full_read_exact=1 exact_once_repair=1 post_restore_lineage_delta=0 native_delta=0 e4_remains=ENOENT authority_preserved=1\n",
	       (unsigned long long)
		le64toh(split_restore.manifest.checkpoint_id),
	       (unsigned long long)
		le64toh(split_restore.manifest.source_graph_epoch),
	       (unsigned long long)split_restore.graph_epoch,
	       (unsigned long long)split_restore.restore_generation,
	       (unsigned long long)split_post_repaired.reader_frontier,
	       restore_repair_size, checkpoint_image_sha256,
	       restore_reader_prog_id, restore_reader_map_id,
	       restore_writer_prog_id, restore_writer_map_id);
	printf("EBPFOS_SIGNED_ADMISSION_PASS policies=%llu,%llu native_generation=%llu e2_grant=%llu e3_grant=%llu e4_grant=%llu states=%u,%u,%u wrong_active_digest=EXDEV signed_v1=0\n",
	       (unsigned long long)policy_g1.generation,
	       (unsigned long long)policy_g2.generation,
	       (unsigned long long)native_admission.active.policy_generation,
	       (unsigned long long)e2_component.grant_id,
	       (unsigned long long)e3_component.grant_id,
	       (unsigned long long)e4_component.grant_id,
	       e2_info.admission_state, e3_info.admission_state,
	       e4_info.admission_state);
#else
	printf("EBPFOS_REAL_FILE_V1_TO_V2_PASS e2_provider=%llu epoch=%llu base_sequence=%llu base_size=%zu digest=%016llx pids_stable=4 ofds_stable=4\n",
	       (unsigned long long)e2_base.provider_id,
	       (unsigned long long)e2_base.epoch,
	       (unsigned long long)e2_stage_writes, e2_stage_size,
	       (unsigned long long)digest_bytes(e2_base_bytes, e2_stage_size));
#endif
	printf("EBPFOS_RECOVERY_ADMISSION_PASS recovery=%llu e2=%llu e3=%llu e4=%llu epochs=%llu,%llu,%llu trigger=%u fault_invocation=%llu retry_invocation=%llu fault_acquire=%llu fence_acquire=%llu retry_acquire=%llu committed=%llu suffix=%llu frozen=%llu replayed=%llu e3_attempts=%llu faults=%llu coalesced=%llu retries=%llu/%llu pending=%llu capacity=%llu marker_observed=1 ptrace_entries=3 controller_cpu=3 controller_policy=SCHED_FIFO:2 writer_cpus=0,1,2,2 contender_policy=SCHED_FIFO:1 log_capacity=%u\n",
	       (unsigned long long)recovery.recovery_id,
	       (unsigned long long)recovery.e2_provider_id,
	       (unsigned long long)recovery.e3_provider_id,
	       (unsigned long long)recovery.e4_provider_id,
	       (unsigned long long)recovery.e2_epoch,
	       (unsigned long long)recovery.e3_epoch,
	       (unsigned long long)recovery.e4_epoch,
	       recovery.recovery_trigger,
	       (unsigned long long)recovery.fault_invocation_id,
	       (unsigned long long)recovery.retry_invocation_id,
	       (unsigned long long)recovery.fault_acquire_id,
	       (unsigned long long)recovery.fence_acquire_id,
	       (unsigned long long)recovery.retry_acquire_id,
	       (unsigned long long)recovery.committed_deltas,
	       (unsigned long long)recovery_suffix,
	       (unsigned long long)recovery.frozen_deltas,
	       (unsigned long long)recovery.replayed_deltas,
	       (unsigned long long)recovery.e3_write_attempts,
	       (unsigned long long)recovery.faults_observed,
	       (unsigned long long)recovery.coalesced_faults,
	       (unsigned long long)recovery.retry_commits,
	       (unsigned long long)recovery.retry_failures,
	       (unsigned long long)recovery.pending_retries,
	       (unsigned long long)recovery.capacity_triggers,
	       recovery.log_capacity);
	printf("EBPFOS_RECOVERY_FORENSIC_PASS marker=%016llx fault_reason=%08x ordinal=%llu sequence=%llu cookie=%llu offset=%llu payload_digest=%016llx fault_attempt_commits=0\n",
	       (unsigned long long)forensic.runtime_magic, V2_FAULT_REASON,
	       (unsigned long long)forensic.fault_ordinal,
	       (unsigned long long)forensic.sequence,
	       (unsigned long long)forensic.file_cookie,
	       (unsigned long long)forensic.offset,
	       (unsigned long long)forensic.payload_digest);
	printf("EBPFOS_RECOVERY_E4_PASS provider=%llu epoch=%llu retry_count=%u retry_sequence=%llu retry_offset=%zu retry_result=%d e3_bytes=%zu final_bytes=%zu final_digest=%016llx native_retired=1 native_body_delta=0\n",
	       (unsigned long long)after.provider_id,
	       (unsigned long long)after.epoch, recovery.retry_count,
	       (unsigned long long)recovery.retry_sequence,
	       fault_commit_offset, recovery.retry_result, e3_size, expected_size,
	       (unsigned long long)digest_bytes(observed, expected_size));
	failed = 0;
out:
	if (recovery_controller_realtime)
		(void)sched_setscheduler(0, recovery_controller_policy,
					 &recovery_controller_parameters);
	if (recovery_controller_pinned)
		(void)sched_setaffinity(0, sizeof(recovery_controller_affinity),
					&recovery_controller_affinity);
#ifdef EBPFOS_SIGNED_FAULT_TEST
	if (!hot_workers_finished) {
		if (hot_append_pid > 0)
			kill(hot_append_pid, SIGKILL);
		if (hot_read_pid > 0)
			kill(hot_read_pid, SIGKILL);
		if (hot_append_pid > 0)
			(void)waitpid(hot_append_pid, NULL, 0);
		if (hot_read_pid > 0)
			(void)waitpid(hot_read_pid, NULL, 0);
	}
	if (hot_start_pipe[0] >= 0)
		close(hot_start_pipe[0]);
	if (hot_start_pipe[1] >= 0)
		close(hot_start_pipe[1]);
	if (hot_progress_pipe[0] >= 0)
		close(hot_progress_pipe[0]);
	if (hot_progress_pipe[1] >= 0)
		close(hot_progress_pipe[1]);
	if (hot_report_pipe[0] >= 0)
		close(hot_report_pipe[0]);
	if (hot_report_pipe[1] >= 0)
		close(hot_report_pipe[1]);
#endif
	if (!feeders_finished)
		kill_feeders(writers);
	if (!workers_finished)
		kill_writers(writers);
	if (recovery_transaction_active) {
		if (ioctl(control, EBPFOS_IOC_FILE_RECOVERY_ABORT,
			  &recovery_end) && errno != ENOENT)
			perror("abort recovery transaction during cleanup");
	}
#ifndef EBPFOS_SIGNED_FAULT_TEST
	if (v2_transaction_active) {
		if (ioctl(control, EBPFOS_IOC_FILE_REPLACE_ABORT, &v2_end) &&
		    errno != ENOENT)
			perror("abort V1-to-V2 transaction during cleanup");
	}
#endif
	if (transaction_active) {
		if (ioctl(control, EBPFOS_IOC_FILE_REPLACE_ABORT, &end) &&
		    errno != ENOENT)
			perror("abort streaming replacement during cleanup");
	}
	for (index = 0; index < WRITER_COUNT; index++) {
		if (writers[index].file_fd >= 0)
			close(writers[index].file_fd);
	}
	if (prog_fd >= 0)
		close(prog_fd);
	if (map_fd >= 0)
		close(map_fd);
	if (v2_prog_fd >= 0)
		close(v2_prog_fd);
	if (v2_map_fd >= 0)
		close(v2_map_fd);
	if (e3_prog_fd >= 0)
		close(e3_prog_fd);
	if (e3_map_fd >= 0)
		close(e3_map_fd);
	if (e4_prog_fd >= 0)
		close(e4_prog_fd);
	if (e4_map_fd >= 0)
		close(e4_map_fd);
#ifdef EBPFOS_SIGNED_FAULT_TEST
	if (convert_copyout_request != MAP_FAILED)
		munmap(convert_copyout_request, convert_copyout_request_size);
	ebpfos_prepared_state_adapter_close(prepared_state_adapter);
	ebpfos_admitted_state_adapter_close(&state_adapter);
	ebpfos_admitted_component_close(&copyout_fail_writer_component);
	ebpfos_admitted_component_close(&copyout_fail_reader_component);
	ebpfos_admitted_component_close(&import_fail_writer_component);
	ebpfos_admitted_component_close(&import_fail_reader_component);
	ebpfos_admitted_component_close(&restore_writer_component);
	ebpfos_admitted_component_close(&restore_reader_component);
	ebpfos_admitted_component_close(&hot_fail_writer_component);
	ebpfos_admitted_component_close(&hot_fail_reader_component);
	ebpfos_admitted_component_close(&converted_target_writer_component);
	ebpfos_admitted_component_close(&converted_target_reader_component);
	ebpfos_admitted_component_close(&convert_copyout_writer_component);
	ebpfos_admitted_component_close(&convert_copyout_reader_component);
	ebpfos_admitted_component_close(&writer_fail_target_writer_component);
	ebpfos_admitted_component_close(&writer_fail_target_reader_component);
	ebpfos_admitted_component_close(&target_writer_component);
	ebpfos_admitted_component_close(&target_reader_component);
	ebpfos_admitted_component_close(&split_writer_component);
	ebpfos_admitted_component_close(&split_reader_component);
	ebpfos_admitted_component_close(&e4_component);
	ebpfos_admitted_component_close(&e3_component);
	ebpfos_admitted_component_close(&e2_component);
	ebpfos_package_close(admission_package);
	free(corrupt_reader);
	free(checkpoint_image);
#endif
	if (control >= 0)
		close(control);
	if (file >= 0)
		close(file);
	unlink(test_path);
	free(observed);
	free(e2_base_bytes);
	free(prefix);
	if (!failed)
		printf("EBPFOS_RECOVERY_RETIRE_PASS recovery=%llu provider=%llu epoch=%llu evidence=ENOENT post_retire_read=%u native_body_delta=0\n",
		       (unsigned long long)recovery_retire.recovery_id,
		       (unsigned long long)retired_status.provider_id,
		       (unsigned long long)retired_status.epoch, RECORD_SIZE);
	return failed;
}
