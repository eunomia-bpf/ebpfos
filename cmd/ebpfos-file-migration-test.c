// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include "ebpfos_uapi.h"

#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <sched.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>

#ifndef BPF_F_SLEEPABLE
#define BPF_F_SLEEPABLE (1U << 4)
#endif

#define PREFIX_SIZE 4096U
#define RECORD_SIZE 64U
#define RECORD_COUNT 32U
#define V1_META_MAGIC 0x31564f5346504245ULL
#define V1_PHASE_ACTIVE 2ULL
#define V1_BLOCK_SIZE 256U
#define POLL_ATTEMPTS 10000U

static const char test_path[] = "/tmp/ebpfos-v1-migration";
static const char provider_path[] = "/opt/components/file_v1.bpf.o";
static const char provider_section[] = "syscall/ebpfos_file_v1";
static const char provider_map_symbol[] = "ebpfos_file_v1_state";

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

_Static_assert(sizeof(union v1_value_oracle) == EBPFOS_FILE_V1_VALUE_SIZE,
	       "V1 oracle value layout drift");

static uint64_t digest_bytes(const unsigned char *bytes, size_t size)
{
	uint64_t digest = 0xcbf29ce484222325ULL;
	size_t index;

	for (index = 0; index < size; index++)
		digest = (digest ^ bytes[index]) * 0x100000001b3ULL;
	return digest;
}

static void make_record(unsigned char record[RECORD_SIZE], uint32_t ordinal)
{
	size_t index;

	memset(record, 0, RECORD_SIZE);
	memcpy(record, &ordinal, sizeof(ordinal));
	for (index = sizeof(ordinal); index < RECORD_SIZE; index++)
		record[index] = (unsigned char)((ordinal * 37U + index * 19U) &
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

static int concurrent_writer(int file)
{
	struct ebpfos_ioc_file_status status;
	unsigned char record[RECORD_SIZE];
	unsigned int attempt;
	unsigned int ordinal;
	int control;

	control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	if (control < 0) {
		perror("writer open /dev/ebpfos");
		return 1;
	}
	for (attempt = 0; attempt < POLL_ATTEMPTS; attempt++) {
		if (!file_status(control, file, &status) &&
		    status.migration_phase == EBPFOS_FILE_MIGRATION_CAPTURING &&
		    status.migration_txn_id)
			break;
		usleep(1000);
	}
	if (attempt == POLL_ATTEMPTS) {
		fprintf(stderr, "writer never observed a capturing transaction\n");
		close(control);
		return 1;
	}

	for (ordinal = 0; ordinal < RECORD_COUNT; ordinal++) {
		make_record(record, ordinal);
		if (write(file, record, sizeof(record)) != (ssize_t)sizeof(record)) {
			perror("captured append");
			close(control);
			return 1;
		}
		sched_yield();
	}
	close(control);
	return 0;
}

static int wait_for_writer(pid_t writer)
{
	int status;

	if (waitpid(writer, &status, 0) != writer) {
		perror("waitpid migration writer");
		return -1;
	}
	if (!WIFEXITED(status) || WEXITSTATUS(status)) {
		fprintf(stderr, "migration writer failed status=%d\n", status);
		return -1;
	}
	return 0;
}

static int verify_v1_map(int map_fd, const unsigned char *expected,
			 size_t expected_size, uint64_t expected_last_write)
{
	union v1_value_oracle value;
	unsigned char *observed;
	size_t offset;
	uint32_t key;
	int failed = -1;

	key = 0;
	if (ebpfos_map_lookup(map_fd, &key, &value)) {
		perror("lookup V1 metadata");
		return -1;
	}
	if (value.meta.magic != V1_META_MAGIC ||
	    value.meta.schema_hash != EBPFOS_FILE_SCHEMA_V1 ||
	    !value.meta.generation || value.meta.phase != V1_PHASE_ACTIVE ||
	    value.meta.logical_size != expected_size ||
	    value.meta.import_target != expected_size ||
	    value.meta.imported != expected_size ||
	    value.meta.last_sequence != expected_last_write) {
		fprintf(stderr, "V1 metadata oracle mismatch\n");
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
			perror("lookup V1 data block");
			goto out;
		}
		memcpy(observed + offset, value.bytes, count);
	}
	if (memcmp(observed, expected, expected_size)) {
		fprintf(stderr, "V1 map byte-string differs from the app model\n");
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
	struct ebpfos_ioc_file_replace_status replace_status;
	struct ebpfos_ioc_file_replace_begin begin = {
		.file_fd = -1,
		.prog_fd = -1,
		.map_fd = -1,
	};
	struct ebpfos_ioc_file_replace_end end = { .file_fd = -1 };
	struct ebpfos_ioc_file_enroll enroll = { .file_fd = -1 };
	struct ebpfos_ioc_file_status before;
	struct ebpfos_ioc_file_status cutover;
	struct ebpfos_ioc_file_status after;
	unsigned char expected[PREFIX_SIZE + (RECORD_COUNT + 1U) * RECORD_SIZE];
	unsigned char observed[sizeof(expected)];
	unsigned char record[RECORD_SIZE];
	struct stat identity_before;
	struct stat identity_after;
	uint64_t retired_native_reads;
	uint64_t retired_native_writes;
	uint64_t retired_backing_size;
	size_t expected_size = PREFIX_SIZE;
	pid_t writer = -1;
	unsigned int ordinal;
	int control = -1;
	int file = -1;
	int map_fd = -1;
	int prog_fd = -1;
	int transaction_active = 0;
	int failed = 1;

	for (ordinal = 0; ordinal < PREFIX_SIZE; ordinal++)
		expected[ordinal] = (unsigned char)((ordinal * 29U + 7U) & 0xffU);
	file = open(test_path,
		    O_CREAT | O_EXCL | O_RDWR | O_APPEND | O_CLOEXEC, 0600);
	if (file < 0 || write(file, expected, PREFIX_SIZE) != PREFIX_SIZE ||
	    fstat(file, &identity_before)) {
		perror("initialize V1 migration file");
		goto out;
	}
	control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	if (control < 0) {
		perror("open /dev/ebpfos");
		goto out;
	}
	enroll.file_fd = file;
	if (ioctl(control, EBPFOS_IOC_FILE_ENROLL, &enroll)) {
		perror("enroll V1 migration file");
		goto out;
	}
	if (!enroll.route_id || !enroll.provider_id || !enroll.file_cookie ||
	    enroll.epoch || enroll.inode_number != (uint64_t)identity_before.st_ino ||
	    enroll.snapshot_size != PREFIX_SIZE ||
	    enroll.snapshot_digest != digest_bytes(expected, PREFIX_SIZE) ||
	    file_status(control, file, &before)) {
		fprintf(stderr, "native enrollment oracle failed errno=%d\n", errno);
		goto out;
	}
	if (before.visible_size != PREFIX_SIZE ||
	    before.native_backing_size != PREFIX_SIZE || before.last_sequence ||
	    before.provider_kind != EBPFOS_PROVIDER_NATIVE ||
	    before.active_schema_hash != EBPFOS_FILE_SCHEMA_NATIVE ||
	    before.native_retired) {
		fprintf(stderr, "native route baseline mismatch\n");
		goto out;
	}

	map_fd = ebpfos_create_array_map(EBPFOS_FILE_V1_KEY_SIZE,
					 EBPFOS_FILE_V1_VALUE_SIZE,
					 EBPFOS_FILE_V1_MAX_ENTRIES, 0);
	if (map_fd < 0 || ebpfos_map_freeze(map_fd)) {
		perror("create/freeze V1 provider map");
		goto out;
	}
	load_opts.map_fd = map_fd;
	prog_fd = ebpfos_load_program(provider_path, provider_section,
				      &load_opts);
	if (prog_fd < 0)
		goto out;

	writer = fork();
	if (writer < 0) {
		perror("fork migration writer");
		goto out;
	}
	if (!writer)
		_exit(concurrent_writer(file));

	begin.file_fd = file;
	begin.prog_fd = prog_fd;
	begin.map_fd = map_fd;
	begin.expected_route_id = enroll.route_id;
	begin.expected_epoch = enroll.epoch;
	begin.expected_schema_hash = EBPFOS_FILE_SCHEMA_NATIVE;
	begin.target_schema_hash = EBPFOS_FILE_SCHEMA_V1;
	if (ioctl(control, EBPFOS_IOC_FILE_REPLACE_BEGIN, &begin)) {
		perror("begin native-to-V1 replacement");
		goto out;
	}
	transaction_active = 1;
	end.file_fd = file;
	end.txn_id = begin.txn_id;
	end.expected_route_id = enroll.route_id;
	end.expected_epoch = enroll.epoch;
	end.expected_schema_hash = EBPFOS_FILE_SCHEMA_NATIVE;
	if (wait_for_writer(writer))
		goto out;
	writer = -1;
	for (ordinal = 0; ordinal < RECORD_COUNT; ordinal++) {
		make_record(record, ordinal);
		memcpy(expected + expected_size, record, sizeof(record));
		expected_size += sizeof(record);
	}

	if (replacement_status(control, file, enroll.route_id,
			       &replace_status)) {
		perror("query capturing replacement");
		goto out;
	}
	if (replace_status.txn_id != begin.txn_id ||
	    replace_status.candidate_provider_id != begin.candidate_provider_id ||
	    replace_status.snapshot_sequence != before.last_sequence ||
	    replace_status.snapshot_size != PREFIX_SIZE ||
	    replace_status.captured_deltas != RECORD_COUNT ||
	    replace_status.captured_delta_bytes != RECORD_COUNT * RECORD_SIZE ||
	    replace_status.migration_phase != EBPFOS_FILE_MIGRATION_CAPTURING ||
	    !replace_status.candidate_ready ||
	    !replace_status.caller_owns_transaction ||
	    replace_status.candidate_bytes_validated ||
	    replace_status.candidate_validated_bytes ||
	    replace_status.candidate_prog_id != begin.candidate_prog_id ||
	    replace_status.candidate_map_id != begin.candidate_map_id) {
		fprintf(stderr, "snapshot/delta frontier oracle mismatch\n");
		goto out;
	}

	if (ioctl(control, EBPFOS_IOC_FILE_REPLACE_COMMIT, &end)) {
		perror("commit native-to-V1 replacement");
		goto out;
	}
	transaction_active = 0;
	if (file_status(control, file, &cutover) ||
	    replacement_status(control, file, enroll.route_id,
			       &replace_status)) {
		perror("query V1 cutover");
		goto out;
	}
	if (cutover.route_id != enroll.route_id ||
	    cutover.file_cookie != enroll.file_cookie ||
	    cutover.inode_number != enroll.inode_number ||
	    cutover.provider_id != begin.candidate_provider_id ||
	    cutover.epoch != enroll.epoch + 1 ||
	    cutover.active_schema_hash != EBPFOS_FILE_SCHEMA_V1 ||
	    cutover.provider_kind != EBPFOS_PROVIDER_BPF ||
	    cutover.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    !cutover.native_retired || cutover.visible_size != expected_size ||
	    cutover.native_backing_size != expected_size ||
	    cutover.last_sequence != RECORD_COUNT ||
	    cutover.native_read_body_calls != before.native_read_body_calls ||
	    cutover.native_write_body_calls !=
		before.native_write_body_calls + RECORD_COUNT ||
	    cutover.active_prog_id != begin.candidate_prog_id ||
	    cutover.active_map_id != begin.candidate_map_id ||
	    cutover.migration_txn_id != begin.txn_id ||
	    cutover.captured_deltas != RECORD_COUNT ||
	    cutover.captured_delta_bytes != RECORD_COUNT * RECORD_SIZE ||
	    !cutover.candidate_bytes_validated ||
	    cutover.candidate_validated_bytes != expected_size ||
	    replace_status.migration_phase != EBPFOS_FILE_MIGRATION_IDLE ||
	    replace_status.txn_id != begin.txn_id ||
	    !replace_status.candidate_bytes_validated ||
	    replace_status.candidate_validated_bytes != expected_size ||
	    replace_status.active_provider_id != begin.candidate_provider_id) {
		fprintf(stderr, "atomic V1 cutover oracle mismatch\n");
		goto out;
	}

	retired_native_reads = cutover.native_read_body_calls;
	retired_native_writes = cutover.native_write_body_calls;
	retired_backing_size = cutover.native_backing_size;
	make_record(record, RECORD_COUNT);
	if (write(file, record, sizeof(record)) != (ssize_t)sizeof(record)) {
		perror("post-cutover provider append");
		goto out;
	}
	memcpy(expected + expected_size, record, sizeof(record));
	expected_size += sizeof(record);
	if (pread(file, observed, expected_size, 0) != (ssize_t)expected_size ||
	    memcmp(observed, expected, expected_size)) {
		fprintf(stderr, "post-cutover POSIX read/model mismatch errno=%d\n",
			errno);
		goto out;
	}
	if (fstat(file, &identity_after) ||
	    identity_after.st_dev != identity_before.st_dev ||
	    identity_after.st_ino != identity_before.st_ino ||
	    identity_after.st_size != (off_t)expected_size ||
	    file_status(control, file, &after)) {
		fprintf(stderr, "post-cutover identity/status oracle failed errno=%d\n",
			errno);
		goto out;
	}
	if (after.route_id != enroll.route_id ||
	    after.file_cookie != enroll.file_cookie ||
	    after.provider_id != begin.candidate_provider_id ||
	    after.epoch != enroll.epoch + 1 ||
	    after.visible_size != expected_size ||
	    after.native_backing_size != retired_backing_size ||
	    after.native_read_body_calls != retired_native_reads ||
	    after.native_write_body_calls != retired_native_writes ||
	    after.write_calls != RECORD_COUNT + 1 || after.read_calls != 1 ||
	    after.write_bytes != (RECORD_COUNT + 1) * RECORD_SIZE ||
	    after.read_bytes != expected_size ||
	    after.last_sequence != RECORD_COUNT + 2 || after.fault_count ||
	    after.route_state != EBPFOS_FILE_ROUTE_ACTIVE) {
		fprintf(stderr, "retired-provider/operation oracle mismatch\n");
		goto out;
	}
	if (verify_v1_map(map_fd, expected, expected_size,
			  RECORD_COUNT + 1))
		goto out;

	printf("EBPFOS_V1_DELTA_CAPTURE_PASS deltas=%llu bytes=%llu frontier=%llu\n",
	       (unsigned long long)cutover.captured_deltas,
	       (unsigned long long)cutover.captured_delta_bytes,
	       (unsigned long long)cutover.migration_snapshot_sequence);
	printf("EBPFOS_V1_CANDIDATE_BYTES_PASS validated=%llu visible=%llu\n",
	       (unsigned long long)cutover.candidate_validated_bytes,
	       (unsigned long long)cutover.visible_size);
	printf("EBPFOS_V1_IDENTITY_PASS route=%llu cookie=%llu inode=%llu epoch=%llu\n",
	       (unsigned long long)after.route_id,
	       (unsigned long long)after.file_cookie,
	       (unsigned long long)after.inode_number,
	       (unsigned long long)after.epoch);
	printf("EBPFOS_V1_RETIRED_NATIVE_PASS backing=%llu visible=%llu native_reads=%llu native_writes=%llu\n",
	       (unsigned long long)after.native_backing_size,
	       (unsigned long long)after.visible_size,
	       (unsigned long long)after.native_read_body_calls,
	       (unsigned long long)after.native_write_body_calls);
	printf("EBPFOS_REAL_FILE_V1_REPLACE_PASS provider=%llu prog=%u map=%u size=%zu digest=%016llx\n",
	       (unsigned long long)after.provider_id, after.active_prog_id,
	       after.active_map_id, expected_size,
	       (unsigned long long)digest_bytes(expected, expected_size));
	failed = 0;
out:
	if (writer > 0) {
		kill(writer, SIGKILL);
		waitpid(writer, NULL, 0);
	}
	if (transaction_active) {
		if (ioctl(control, EBPFOS_IOC_FILE_REPLACE_ABORT, &end) &&
		    errno != ENOENT)
			perror("abort V1 replacement during cleanup");
	}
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
