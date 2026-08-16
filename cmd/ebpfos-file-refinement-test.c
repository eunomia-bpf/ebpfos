// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include "ebpfos_uapi.h"

#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <unistd.h>

#ifndef BPF_F_SLEEPABLE
#define BPF_F_SLEEPABLE (1U << 4)
#endif

#define ORIGINAL_SIZE 1536U
#define CAPTURED_APPEND_SIZE 73U
#define POST_FAILURE_APPEND_SIZE 41U
#define V1_META_MAGIC 0x31564f5346504245ULL
#define V1_PHASE_ACTIVE 2ULL
#define V1_BLOCK_SIZE 256U

static const char test_path[] = "/tmp/ebpfos-refinement-gate";
static const char provider_path[] = "/opt/components/file_lossy.bpf.o";
static const char provider_section[] = "syscall/ebpfos_file_lossy";
static const char provider_map_symbol[] = "ebpfos_file_lossy_state";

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

_Static_assert(sizeof(union v1_value_oracle) ==
	       EBPFOS_FILE_V1_VALUE_SIZE, "V1 oracle value layout drift");

static uint64_t digest_bytes(const unsigned char *bytes, size_t size)
{
	uint64_t digest = 0xcbf29ce484222325ULL;
	size_t i;

	for (i = 0; i < size; i++)
		digest = (digest ^ bytes[i]) * 0x100000001b3ULL;
	return digest;
}

static void fill_pattern(unsigned char *bytes, size_t size, unsigned int seed)
{
	size_t i;

	for (i = 0; i < size; i++)
		bytes[i] = (unsigned char)((seed + i * 47U + (i >> 2) * 13U) &
					   0xffU);
}

static int file_status(int control, int file,
		       struct ebpfos_ioc_file_status *status)
{
	memset(status, 0, sizeof(*status));
	status->file_fd = file;
	return ioctl(control, EBPFOS_IOC_FILE_STATUS, status);
}

static int replacement_status(
	int control, int file, uint64_t route_id,
	struct ebpfos_ioc_file_replace_status *status)
{
	memset(status, 0, sizeof(*status));
	status->file_fd = file;
	status->expected_route_id = route_id;
	return ioctl(control, EBPFOS_IOC_FILE_REPLACE_STATUS, status);
}

static int verify_candidate_map(int map_fd, const unsigned char *expected,
				size_t expected_size,
				uint64_t expected_last_sequence)
{
	union v1_value_oracle value;
	unsigned char *observed;
	size_t offset;
	uint32_t key;
	int failed = -1;

	key = 0;
	if (ebpfos_map_lookup(map_fd, &key, &value)) {
		perror("lookup lossy candidate metadata");
		return -1;
	}
	if (value.meta.magic != V1_META_MAGIC ||
	    value.meta.schema_hash != EBPFOS_FILE_SCHEMA_V1 ||
	    !value.meta.generation || value.meta.phase != V1_PHASE_ACTIVE ||
	    value.meta.logical_size != expected_size ||
	    value.meta.import_target != expected_size ||
	    value.meta.imported != expected_size ||
	    value.meta.last_sequence != expected_last_sequence) {
		fprintf(stderr, "lossy candidate metadata/replay oracle mismatch\n");
		return -1;
	}

	observed = malloc(expected_size ? expected_size : 1);
	if (!observed)
		return -1;
	for (offset = 0; offset < expected_size; offset += V1_BLOCK_SIZE) {
		size_t count = expected_size - offset;

		if (count > V1_BLOCK_SIZE)
			count = V1_BLOCK_SIZE;
		key = 1U + (uint32_t)(offset / V1_BLOCK_SIZE);
		if (ebpfos_map_lookup(map_fd, &key, &value)) {
			perror("lookup lossy candidate block");
			goto out;
		}
		memcpy(observed + offset, value.bytes, count);
	}
	if (memcmp(observed, expected, expected_size)) {
		fprintf(stderr, "lossy candidate changed imported/replayed bytes\n");
		goto out;
	}
	failed = 0;
out:
	free(observed);
	return failed;
}

int main(void)
{
	struct ebpfos_program_load_opts load_opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_PROVIDER,
		.map_symbol = provider_map_symbol,
		.map_fd = -1,
	};
	struct ebpfos_ioc_file_replace_begin begin = {
		.file_fd = -1,
		.prog_fd = -1,
		.map_fd = -1,
	};
	struct ebpfos_ioc_file_replace_end end = { .file_fd = -1 };
	struct ebpfos_ioc_file_replace_status replace_status;
	struct ebpfos_ioc_file_enroll enroll = { .file_fd = -1 };
	struct ebpfos_ioc_file_status before;
	struct ebpfos_ioc_file_status capturing;
	struct ebpfos_ioc_file_status preserved;
	struct ebpfos_ioc_file_status after;
	unsigned char expected[ORIGINAL_SIZE + CAPTURED_APPEND_SIZE +
			       POST_FAILURE_APPEND_SIZE];
	unsigned char observed[sizeof(expected)];
	unsigned char captured[CAPTURED_APPEND_SIZE];
	unsigned char post_failure[POST_FAILURE_APPEND_SIZE];
	struct stat identity_before;
	struct stat identity_after;
	size_t canonical_size = ORIGINAL_SIZE;
	size_t rejected_size = 0;
	int transaction_active = 0;
	int control = -1;
	int file = -1;
	int map_fd = -1;
	int prog_fd = -1;
	int failed = 1;

	fill_pattern(expected, ORIGINAL_SIZE, 0x5aU);
	fill_pattern(captured, sizeof(captured), 0xa7U);
	fill_pattern(post_failure, sizeof(post_failure), 0x31U);
	file = open(test_path,
		    O_CREAT | O_EXCL | O_RDWR | O_APPEND | O_CLOEXEC, 0600);
	if (file < 0 ||
	    write(file, expected, ORIGINAL_SIZE) != (ssize_t)ORIGINAL_SIZE ||
	    fstat(file, &identity_before)) {
		perror("initialize refinement-gate file");
		goto out;
	}
	control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	if (control < 0) {
		perror("open /dev/ebpfos for refinement test");
		goto out;
	}

	enroll.file_fd = file;
	if (ioctl(control, EBPFOS_IOC_FILE_ENROLL, &enroll) ||
	    file_status(control, file, &before)) {
		perror("enroll refinement-gate file");
		goto out;
	}
	if (!enroll.route_id || !enroll.provider_id || !enroll.file_cookie ||
	    enroll.epoch || enroll.snapshot_size != ORIGINAL_SIZE ||
	    enroll.snapshot_digest != digest_bytes(expected, ORIGINAL_SIZE) ||
	    before.route_id != enroll.route_id ||
	    before.provider_id != enroll.provider_id || before.epoch ||
	    before.file_cookie != enroll.file_cookie ||
	    before.visible_size != ORIGINAL_SIZE ||
	    before.native_backing_size != ORIGINAL_SIZE ||
	    before.snapshot_size != ORIGINAL_SIZE ||
	    before.snapshot_digest != enroll.snapshot_digest ||
	    before.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    before.provider_kind != EBPFOS_PROVIDER_NATIVE ||
	    before.active_schema_hash != EBPFOS_FILE_SCHEMA_NATIVE ||
	    before.active_prog_id || before.active_map_id ||
	    before.migration_phase || before.native_retired) {
		fprintf(stderr, "refinement native baseline mismatch\n");
		goto out;
	}

	map_fd = ebpfos_create_array_map(EBPFOS_FILE_V1_KEY_SIZE,
					 EBPFOS_FILE_V1_VALUE_SIZE,
					 EBPFOS_FILE_V1_MAX_ENTRIES, 0);
	if (map_fd < 0 || ebpfos_map_freeze(map_fd)) {
		perror("create/freeze lossy provider map");
		goto out;
	}
	load_opts.map_fd = map_fd;
	prog_fd = ebpfos_load_program(provider_path, provider_section,
				      &load_opts);
	if (prog_fd < 0)
		goto out;

	begin.file_fd = file;
	begin.prog_fd = prog_fd;
	begin.map_fd = map_fd;
	begin.expected_route_id = enroll.route_id;
	begin.expected_epoch = enroll.epoch;
	begin.expected_schema_hash = EBPFOS_FILE_SCHEMA_NATIVE;
	begin.target_schema_hash = EBPFOS_FILE_SCHEMA_V1;
	if (ioctl(control, EBPFOS_IOC_FILE_REPLACE_BEGIN, &begin)) {
		perror("begin lossy candidate replacement");
		goto out;
	}
	transaction_active = 1;
	end.file_fd = file;
	end.txn_id = begin.txn_id;
	end.expected_route_id = enroll.route_id;
	end.expected_epoch = enroll.epoch;
	end.expected_schema_hash = EBPFOS_FILE_SCHEMA_NATIVE;
	if (!begin.txn_id || !begin.candidate_provider_id ||
	    !begin.candidate_prog_id || !begin.candidate_map_id ||
	    begin.snapshot_sequence != before.last_sequence ||
	    begin.snapshot_size != ORIGINAL_SIZE ||
	    begin.snapshot_digest != enroll.snapshot_digest) {
		fprintf(stderr, "lossy candidate begin oracle mismatch\n");
		goto out;
	}

	if (write(file, captured, sizeof(captured)) !=
	    (ssize_t)sizeof(captured)) {
		perror("captured native append for lossy candidate");
		goto out;
	}
	memcpy(expected + canonical_size, captured, sizeof(captured));
	canonical_size += sizeof(captured);
	rejected_size = canonical_size;
	if (file_status(control, file, &capturing) ||
	    replacement_status(control, file, enroll.route_id,
			       &replace_status)) {
		perror("query lossy capturing transaction");
		goto out;
	}
	if (capturing.provider_kind != EBPFOS_PROVIDER_NATIVE ||
	    capturing.provider_id != enroll.provider_id || capturing.epoch ||
	    capturing.active_schema_hash != EBPFOS_FILE_SCHEMA_NATIVE ||
	    capturing.native_retired ||
	    capturing.migration_phase != EBPFOS_FILE_MIGRATION_CAPTURING ||
	    capturing.migration_txn_id != begin.txn_id ||
	    capturing.candidate_provider_id != begin.candidate_provider_id ||
	    capturing.captured_deltas != 1 ||
	    capturing.captured_delta_bytes != sizeof(captured) ||
	    !capturing.candidate_ready || capturing.candidate_bytes_validated ||
	    capturing.candidate_validated_bytes ||
	    capturing.visible_size != canonical_size ||
	    capturing.native_backing_size != canonical_size ||
	    replace_status.txn_id != begin.txn_id ||
	    replace_status.candidate_provider_id !=
		begin.candidate_provider_id ||
	    replace_status.captured_deltas != 1 ||
	    replace_status.captured_delta_bytes != sizeof(captured) ||
	    !replace_status.candidate_ready ||
	    !replace_status.caller_owns_transaction ||
	    replace_status.candidate_bytes_validated) {
		fprintf(stderr, "lossy capture/replay frontier mismatch\n");
		goto out;
	}

	errno = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_REPLACE_COMMIT, &end) != -1 ||
	    errno != EREMOTEIO) {
		fprintf(stderr, "lossy commit was not rejected with EREMOTEIO: %s\n",
			strerror(errno));
		goto out;
	}
	transaction_active = 0;

	/* Import and WRITE/replay were faithful; only EXPORT lied to the gate. */
	if (verify_candidate_map(map_fd, expected, rejected_size,
				 before.last_sequence + 1))
		goto out;
	if (file_status(control, file, &preserved) ||
	    replacement_status(control, file, enroll.route_id,
			       &replace_status)) {
		perror("query route after lossy rejection");
		goto out;
	}
	if (preserved.route_id != before.route_id ||
	    preserved.provider_id != before.provider_id ||
	    preserved.epoch != before.epoch ||
	    preserved.file_cookie != before.file_cookie ||
	    preserved.inode_number != before.inode_number ||
	    preserved.device != before.device ||
	    preserved.visible_size != rejected_size ||
	    preserved.native_backing_size != rejected_size ||
	    preserved.snapshot_size != before.snapshot_size ||
	    preserved.snapshot_digest != before.snapshot_digest ||
	    preserved.last_sequence != before.last_sequence + 1 ||
	    preserved.write_calls != before.write_calls + 1 ||
	    preserved.write_bytes != before.write_bytes + sizeof(captured) ||
	    preserved.read_calls != before.read_calls ||
	    preserved.native_write_body_calls !=
		before.native_write_body_calls + 1 ||
	    preserved.native_read_body_calls !=
		before.native_read_body_calls ||
	    preserved.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    preserved.provider_kind != EBPFOS_PROVIDER_NATIVE ||
	    preserved.active_schema_hash != EBPFOS_FILE_SCHEMA_NATIVE ||
	    preserved.active_prog_id || preserved.active_map_id ||
	    preserved.native_retired || preserved.migration_phase ||
	    preserved.migration_txn_id || preserved.candidate_provider_id ||
	    preserved.candidate_ready || preserved.candidate_bytes_validated ||
	    preserved.candidate_validated_bytes ||
	    preserved.fault_count != before.fault_count ||
	    preserved.rejected_calls != before.rejected_calls ||
	    replace_status.active_provider_id != before.provider_id ||
	    replace_status.active_epoch != before.epoch ||
	    replace_status.active_schema_hash != EBPFOS_FILE_SCHEMA_NATIVE ||
	    replace_status.active_prog_id || replace_status.active_map_id ||
	    replace_status.txn_id || replace_status.candidate_provider_id ||
	    replace_status.candidate_prog_id || replace_status.candidate_map_id ||
	    replace_status.migration_phase || replace_status.candidate_ready ||
	    replace_status.caller_owns_transaction ||
	    replace_status.native_retired ||
	    replace_status.candidate_bytes_validated ||
	    replace_status.candidate_validated_bytes) {
		fprintf(stderr, "failed candidate changed the native route\n");
		goto out;
	}

	errno = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_REPLACE_ABORT, &end) != -1 ||
	    errno != ENOENT) {
		fprintf(stderr, "failed commit did not clear manager transaction: %s\n",
			strerror(errno));
		goto out;
	}
	if (pread(file, observed, rejected_size, 0) !=
		(ssize_t)rejected_size ||
	    memcmp(observed, expected, rejected_size)) {
		fprintf(stderr, "native bytes changed after rejected candidate\n");
		goto out;
	}

	if (write(file, post_failure, sizeof(post_failure)) !=
	    (ssize_t)sizeof(post_failure)) {
		perror("native append after lossy rejection");
		goto out;
	}
	memcpy(expected + canonical_size, post_failure, sizeof(post_failure));
	canonical_size += sizeof(post_failure);
	if (pread(file, observed, canonical_size, 0) !=
		(ssize_t)canonical_size ||
	    memcmp(observed, expected, canonical_size) ||
	    fstat(file, &identity_after) ||
	    file_status(control, file, &after)) {
		fprintf(stderr, "native I/O failed after refinement rejection: %s\n",
			strerror(errno));
		goto out;
	}
	if (identity_after.st_dev != identity_before.st_dev ||
	    identity_after.st_ino != identity_before.st_ino ||
	    identity_after.st_size != (off_t)canonical_size ||
	    after.route_id != before.route_id ||
	    after.provider_id != before.provider_id ||
	    after.epoch != before.epoch ||
	    after.file_cookie != before.file_cookie ||
	    after.inode_number != before.inode_number ||
	    after.device != before.device ||
	    after.visible_size != canonical_size ||
	    after.native_backing_size != canonical_size ||
	    after.last_sequence != before.last_sequence + 4 ||
	    after.write_calls != before.write_calls + 2 ||
	    after.write_bytes != before.write_bytes + sizeof(captured) +
					       sizeof(post_failure) ||
	    after.read_calls != before.read_calls + 2 ||
	    after.read_bytes != before.read_bytes + rejected_size +
				canonical_size ||
	    after.native_write_body_calls !=
		before.native_write_body_calls + 2 ||
	    after.native_read_body_calls != before.native_read_body_calls + 2 ||
	    after.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    after.provider_kind != EBPFOS_PROVIDER_NATIVE ||
	    after.active_schema_hash != EBPFOS_FILE_SCHEMA_NATIVE ||
	    after.active_prog_id || after.active_map_id || after.native_retired ||
	    after.migration_phase || after.migration_txn_id ||
	    after.candidate_provider_id || after.candidate_ready ||
	    after.candidate_bytes_validated ||
	    after.candidate_validated_bytes ||
	    after.fault_count != before.fault_count ||
	    after.rejected_calls != before.rejected_calls) {
		fprintf(stderr, "native route did not survive refinement rejection\n");
		goto out;
	}
	/* The rejected candidate is detached: later native appends do not reach it. */
	if (verify_candidate_map(map_fd, expected, rejected_size,
				 before.last_sequence + 1))
		goto out;

	printf("EBPFOS_FILE_REFINEMENT_GATE_PASS route=%llu rejected_prog=%u "
	       "rejected_map=%u preserved=%zu epoch=%llu\n",
	       (unsigned long long)after.route_id, begin.candidate_prog_id,
	       begin.candidate_map_id, canonical_size,
	       (unsigned long long)after.epoch);
	failed = 0;
out:
	if (transaction_active && control >= 0 &&
	    ioctl(control, EBPFOS_IOC_FILE_REPLACE_ABORT, &end) &&
	    errno != ENOENT)
		perror("abort refinement transaction during cleanup");
	if (prog_fd >= 0)
		close(prog_fd);
	if (map_fd >= 0)
		close(map_fd);
	if (control >= 0)
		close(control);
	if (file >= 0)
		close(file);
	unlink(test_path);
	return failed;
}
