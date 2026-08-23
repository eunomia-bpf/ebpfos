// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include "ebpfos-marker.h"
#include "ebpfos_uapi.h"

#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

struct workload_command {
	uint32_t operations;
	uint32_t reserved;
	uint64_t delta;
};

struct workload_ack {
	uint64_t operations_done;
	uint64_t expected_value;
	int32_t error;
	uint32_t reserved;
};

struct workload {
	pid_t pid;
	int command_fd;
	int ack_fd;
	uint64_t operations;
	uint64_t expected_value;
};

enum provider_stage {
	PROVIDER_NATIVE,
	PROVIDER_V1,
	PROVIDER_V2,
	PROVIDER_FAULT,
	PROVIDER_COUNT,
};

#define AUDIT_BINDING_COUNT 4

struct audit_epoch_binding {
	uint64_t last_sequence;
	uint64_t epoch;
	uint64_t provider_id;
};

static int read_full(int fd, void *buffer, size_t length)
{
	char *cursor = buffer;

	while (length) {
		ssize_t count = read(fd, cursor, length);

		if (count == 0)
			return -1;
		if (count < 0) {
			if (errno == EINTR)
				continue;
			return -1;
		}
		cursor += count;
		length -= (size_t)count;
	}
	return 0;
}

static int write_full(int fd, const void *buffer, size_t length)
{
	const char *cursor = buffer;

	while (length) {
		ssize_t count = write(fd, cursor, length);

		if (count < 0) {
			if (errno == EINTR)
				continue;
			return -1;
		}
		cursor += count;
		length -= (size_t)count;
	}
	return 0;
}

static int object_status(int fd, struct ebpfos_ioc_object_status *status)
{
	memset(status, 0, sizeof(*status));
	if (ioctl(fd, EBPFOS_IOC_OBJECT_STATUS, status)) {
		perror("EBPFOS_IOC_OBJECT_STATUS");
		return -1;
	}
	return 0;
}

static int provider_stats(int fd, uint64_t provider_id,
			  struct ebpfos_ioc_provider_stats *stats)
{
	memset(stats, 0, sizeof(*stats));
	stats->provider_id = provider_id;
	if (ioctl(fd, EBPFOS_IOC_PROVIDER_STATS, stats)) {
		perror("EBPFOS_IOC_PROVIDER_STATS");
		return -1;
	}
	return 0;
}

static int retired_provider_frozen(
	const char *name, const struct ebpfos_ioc_provider_stats *before,
	const struct ebpfos_ioc_provider_stats *after)
{
	if (before->provider_id != after->provider_id ||
	    before->schema_hash != after->schema_hash ||
	    before->attempts != after->attempts ||
	    before->foreground_commits != after->foreground_commits ||
	    before->shadow_replays != after->shadow_replays ||
	    before->faults != after->faults ||
	    before->activated_epoch != after->activated_epoch ||
	    before->deactivated_epoch != after->deactivated_epoch ||
	    before->kind != after->kind || before->active || after->active) {
		fprintf(stderr,
			"retired %s provider changed: attempts=%llu/%llu "
			"commits=%llu/%llu shadow=%llu/%llu faults=%llu/%llu\n",
			name, (unsigned long long)before->attempts,
			(unsigned long long)after->attempts,
			(unsigned long long)before->foreground_commits,
			(unsigned long long)after->foreground_commits,
			(unsigned long long)before->shadow_replays,
			(unsigned long long)after->shadow_replays,
			(unsigned long long)before->faults,
			(unsigned long long)after->faults);
		return -1;
	}
	return 0;
}

static int spawn_workload(int object_fd, struct workload *workload)
{
	int commands[2] = { -1, -1 };
	int acknowledgements[2] = { -1, -1 };
	int object_exec = -1, command_exec = -1, ack_exec = -1;
	pid_t child;

	if (pipe2(commands, O_CLOEXEC) || pipe2(acknowledgements, O_CLOEXEC)) {
		perror("pipe2");
		goto fail;
	}
	object_exec = fcntl(object_fd, F_DUPFD_CLOEXEC, 64);
	command_exec = fcntl(commands[0], F_DUPFD_CLOEXEC, 64);
	ack_exec = fcntl(acknowledgements[1], F_DUPFD_CLOEXEC, 64);
	if (object_exec < 0 || command_exec < 0 || ack_exec < 0) {
		perror("F_DUPFD_CLOEXEC");
		goto fail;
	}
	child = fork();
	if (child < 0) {
		perror("fork");
		goto fail;
	}
	if (child == 0) {
		if (dup2(object_exec, 3) != 3 || dup2(command_exec, 4) != 4 ||
		    dup2(ack_exec, 5) != 5) {
			perror("dup2");
			_exit(127);
		}
		execl("/bin/posix-cell-workload", "posix-cell-workload", NULL);
		perror("/bin/posix-cell-workload");
		_exit(127);
	}

	close(commands[0]);
	close(acknowledgements[1]);
	close(object_exec);
	close(command_exec);
	close(ack_exec);
	workload->pid = child;
	workload->command_fd = commands[1];
	workload->ack_fd = acknowledgements[0];
	return 0;
fail:
	if (commands[0] >= 0)
		close(commands[0]);
	if (commands[1] >= 0)
		close(commands[1]);
	if (acknowledgements[0] >= 0)
		close(acknowledgements[0]);
	if (acknowledgements[1] >= 0)
		close(acknowledgements[1]);
	if (object_exec >= 0)
		close(object_exec);
	if (command_exec >= 0)
		close(command_exec);
	if (ack_exec >= 0)
		close(ack_exec);
	return -1;
}

static int workload_batch(struct workload *workload, uint32_t operations,
			  uint64_t delta)
{
	struct workload_command command = {
		.operations = operations,
		.delta = delta,
	};
	struct workload_ack ack;

	if (write_full(workload->command_fd, &command, sizeof(command)) ||
	    read_full(workload->ack_fd, &ack, sizeof(ack))) {
		perror("workload batch");
		return -1;
	}
	if (ack.error || ack.operations_done != workload->operations + operations ||
	    ack.expected_value != workload->expected_value + operations * delta) {
		fprintf(stderr,
			"workload oracle failed error=%d operations=%llu value=%llu\n",
			ack.error, (unsigned long long)ack.operations_done,
			(unsigned long long)ack.expected_value);
		return -1;
	}
	workload->operations = ack.operations_done;
	workload->expected_value = ack.expected_value;
	return 0;
}

static int stop_workload(struct workload *workload)
{
	struct workload_command command = { 0 };
	struct workload_ack ack;
	int status;

	if (write_full(workload->command_fd, &command, sizeof(command)) ||
	    read_full(workload->ack_fd, &ack, sizeof(ack)))
		return -1;
	close(workload->command_fd);
	close(workload->ack_fd);
	workload->command_fd = workload->ack_fd = -1;
	if (waitpid(workload->pid, &status, 0) < 0 || !WIFEXITED(status) ||
	    WEXITSTATUS(status) || ack.error ||
	    ack.operations_done != workload->operations ||
	    ack.expected_value != workload->expected_value)
		return -1;
	workload->pid = -1;
	return 0;
}

static int begin_replace(int fd, int program, uint64_t expected_epoch,
			 uint64_t expected_schema, uint64_t target_schema,
			 struct ebpfos_ioc_replace_begin *begin)
{
	memset(begin, 0, sizeof(*begin));
	begin->expected_epoch = expected_epoch;
	begin->expected_schema_hash = expected_schema;
	begin->target_schema_hash = target_schema;
	begin->contract_abi_hash = EBPFOS_ABI_CELL_V1;
	begin->required_rights = EBPFOS_RIGHT_READ | EBPFOS_RIGHT_WRITE;
	begin->prog_fd = program;
	if (ioctl(fd, EBPFOS_IOC_REPLACE_BEGIN, begin)) {
		perror("EBPFOS_IOC_REPLACE_BEGIN");
		return -1;
	}
	return 0;
}

static int commit_replace(int fd, uint64_t txn_id)
{
	struct ebpfos_ioc_replace_end end = { .txn_id = txn_id };

	if (ioctl(fd, EBPFOS_IOC_REPLACE_COMMIT, &end)) {
		perror("EBPFOS_IOC_REPLACE_COMMIT");
		return -1;
	}
	return 0;
}

static int permission_negative_tests(int admin_fd, int app_fd, int program,
				     const struct ebpfos_ioc_object_status *before)
{
	struct ebpfos_ioc_replace_begin begin = {
		.expected_epoch = before->epoch,
		.expected_schema_hash = before->active_schema_hash,
		.target_schema_hash = EBPFOS_SCHEMA_CELL_V1,
		.contract_abi_hash = EBPFOS_ABI_CELL_V1,
		.required_rights = EBPFOS_RIGHT_READ | EBPFOS_RIGHT_WRITE,
		.prog_fd = program,
	};
	struct ebpfos_ioc_cap_derive derive = {
		.rights = EBPFOS_RIGHT_READ | EBPFOS_RIGHT_WRITE |
			  EBPFOS_RIGHT_INSPECT,
	};
	struct ebpfos_ioc_object_status after;

	errno = 0;
	if (!ioctl(app_fd, EBPFOS_IOC_REPLACE_BEGIN, &begin) ||
	    (errno != EACCES && errno != EPERM)) {
		fprintf(stderr, "RW capability replaced provider or wrong errno=%d\n",
			errno);
		return -1;
	}
	errno = 0;
	if (!ioctl(app_fd, EBPFOS_IOC_CAP_DERIVE, &derive) ||
	    (errno != EACCES && errno != EPERM)) {
		fprintf(stderr, "capability amplification accepted or errno=%d\n",
			errno);
		return -1;
	}
	begin.required_rights = 1ULL << 63;
	errno = 0;
	if (!ioctl(admin_fd, EBPFOS_IOC_REPLACE_BEGIN, &begin) ||
	    (errno != EACCES && errno != EPERM && errno != EINVAL)) {
		fprintf(stderr, "provider authority amplification accepted or errno=%d\n",
			errno);
		return -1;
	}
	if (object_status(admin_fd, &after) || after.epoch != before->epoch ||
	    after.last_sequence != before->last_sequence ||
	    after.abstract_value != before->abstract_value ||
	    after.migration_phase != EBPFOS_MIGRATION_IDLE) {
		fprintf(stderr, "denied authority operation changed object state\n");
		return -1;
	}
	return 0;
}

static int verify_audit(int fd,
			const struct ebpfos_ioc_object_status *status,
			uint64_t expected_value,
			const struct audit_epoch_binding *bindings,
			size_t binding_count,
			const struct ebpfos_ioc_provider_stats *providers,
			size_t provider_count)
{
	uint64_t provider_commits[PROVIDER_COUNT] = { 0 };
	uint64_t model = 0;
	uint64_t previous_epoch = 0;
	uint64_t digest = EBPFOS_DIGEST_INITIAL;
	uint64_t writes = 0;
	uint64_t rollback_records = 0;
	size_t binding_index = 0;
	size_t i;

	if (binding_count != AUDIT_BINDING_COUNT ||
	    provider_count != PROVIDER_COUNT ||
	    status->audit_first_sequence != 1 ||
	    status->last_sequence > status->audit_capacity ||
	    bindings[binding_count - 1].last_sequence != status->last_sequence) {
		fprintf(stderr, "audit coverage metadata mismatch\n");
		return -1;
	}
	for (i = 0; i < binding_count; i++) {
		if (!bindings[i].last_sequence ||
		    (i && bindings[i].last_sequence <=
			  bindings[i - 1].last_sequence)) {
			fprintf(stderr, "invalid audit epoch boundary at index=%zu\n", i);
			return -1;
		}
	}
	for (i = 0; i < provider_count; i++) {
		size_t j;

		if (!providers[i].provider_id) {
			fprintf(stderr, "missing final provider stats at index=%zu\n", i);
			return -1;
		}
		for (j = i + 1; j < provider_count; j++) {
			if (providers[i].provider_id == providers[j].provider_id) {
				fprintf(stderr, "duplicate provider id=%llu\n",
					(unsigned long long)providers[i].provider_id);
				return -1;
			}
		}
	}

	for (uint64_t sequence = 1; sequence <= status->last_sequence;
	     sequence++) {
		struct ebpfos_ioc_audit_get get = { .sequence = sequence };
		struct ebpfos_audit_record *record = &get.record;
		size_t provider_index;

		while (binding_index < binding_count &&
		       sequence > bindings[binding_index].last_sequence)
			binding_index++;
		if (binding_index == binding_count) {
			fprintf(stderr, "audit sequence has no epoch binding=%llu\n",
				(unsigned long long)sequence);
			return -1;
		}

		if (ioctl(fd, EBPFOS_IOC_AUDIT_GET, &get)) {
			perror("EBPFOS_IOC_AUDIT_GET");
			return -1;
		}
		if (record->sequence != sequence || record->status ||
		    record->epoch < previous_epoch ||
		    record->epoch != bindings[binding_index].epoch ||
		    record->provider_id != bindings[binding_index].provider_id) {
			fprintf(stderr,
				"invalid audit binding at sequence=%llu epoch=%llu/%llu "
				"provider=%llu/%llu\n",
				(unsigned long long)sequence,
				(unsigned long long)record->epoch,
				(unsigned long long)bindings[binding_index].epoch,
				(unsigned long long)record->provider_id,
				(unsigned long long)bindings[binding_index].provider_id);
			return -1;
		}
		for (provider_index = 0; provider_index < provider_count;
		     provider_index++) {
			if (providers[provider_index].provider_id ==
			    record->provider_id)
				break;
		}
		if (provider_index == provider_count) {
			fprintf(stderr, "audit references unknown provider=%llu\n",
				(unsigned long long)record->provider_id);
			return -1;
		}
		provider_commits[provider_index]++;
		if (record->method_id == EBPFOS_CELL_ADD) {
			model += record->argument;
			writes++;
			if (!(record->flags & EBPFOS_AUDIT_F_MUTATING) ||
			    record->result != model) {
				fprintf(stderr, "ADD trace mismatch at sequence=%llu\n",
					(unsigned long long)sequence);
				return -1;
			}
		} else if (record->method_id == EBPFOS_CELL_GET) {
			if ((record->flags & EBPFOS_AUDIT_F_MUTATING) ||
			    record->result != model) {
				fprintf(stderr, "GET trace mismatch at sequence=%llu\n",
					(unsigned long long)sequence);
				return -1;
			}
		} else {
			fprintf(stderr, "unknown audited method=%llu\n",
				(unsigned long long)record->method_id);
			return -1;
		}
		if (record->flags & EBPFOS_AUDIT_F_ROLLBACK) {
			rollback_records++;
			if (binding_index != binding_count - 1 ||
			    sequence != bindings[binding_index - 1].last_sequence + 1 ||
			    record->method_id != EBPFOS_CELL_ADD) {
				fprintf(stderr,
					"rollback audit record is not the first post-fault ADD\n");
				return -1;
			}
		}
		digest = EBPFOS_DIGEST_MIX(digest, record->sequence);
		digest = EBPFOS_DIGEST_MIX(digest, record->epoch);
		digest = EBPFOS_DIGEST_MIX(digest, record->method_id);
		digest = EBPFOS_DIGEST_MIX(digest, record->argument);
		digest = EBPFOS_DIGEST_MIX(digest, record->result);
		if (record->abstract_digest != digest) {
			fprintf(stderr, "digest mismatch at sequence=%llu\n",
				(unsigned long long)sequence);
			return -1;
		}
		previous_epoch = record->epoch;
	}
	for (i = 0; i < provider_count; i++) {
		if (provider_commits[i] != providers[i].foreground_commits) {
			fprintf(stderr,
				"provider audit count mismatch id=%llu audit=%llu stats=%llu\n",
				(unsigned long long)providers[i].provider_id,
				(unsigned long long)provider_commits[i],
				(unsigned long long)providers[i].foreground_commits);
			return -1;
		}
	}
	if (model != expected_value || model != status->abstract_value ||
	    writes != status->committed_writes ||
	    status->committed_calls != status->last_sequence ||
	    digest != status->abstract_digest ||
	    rollback_records != status->rollback_count) {
		fprintf(stderr,
			"final trace mismatch model=%llu expected=%llu writes=%llu "
			"calls=%llu rollbacks=%llu/%llu\n",
			(unsigned long long)model,
			(unsigned long long)expected_value,
			(unsigned long long)writes,
			(unsigned long long)status->committed_calls,
			(unsigned long long)rollback_records,
			(unsigned long long)status->rollback_count);
		return -1;
	}
	return 0;
}

int main(void)
{
	const char *device = "/dev/ebpfos";
	struct ebpfos_ioc_version version;
	struct ebpfos_ioc_object_create create = {
		.contract_id = EBPFOS_CONTRACT_CELL_V1,
		.rights_ceiling = EBPFOS_RIGHT_ALL,
	};
	struct ebpfos_ioc_cap_derive derive = {
		.rights = EBPFOS_RIGHT_READ | EBPFOS_RIGHT_WRITE,
	};
	struct ebpfos_ioc_cap_info cap_before, cap_after;
	struct ebpfos_ioc_object_status native, v1, v2, fault, final;
	struct ebpfos_ioc_replace_begin begin_v1, begin_v2, begin_fault;
	struct ebpfos_ioc_provider_stats native_cutover, native_after;
	struct ebpfos_ioc_provider_stats v1_cutover, v1_after, fault_stats;
	struct ebpfos_ioc_provider_stats final_stats[PROVIDER_COUNT];
	struct audit_epoch_binding audit_bindings[AUDIT_BINDING_COUNT];
	struct workload workload = { .pid = -1, .command_fd = -1, .ack_fd = -1 };
	struct stat stat_before, stat_after;
	int manager = -1, admin = -1, app = -1;
	int prog_v1 = -1, prog_v2 = -1, prog_fault = -1;
	int result = 1;

	manager = open(device, O_RDWR | O_CLOEXEC);
	if (manager < 0) {
		perror(device);
		goto out;
	}
	if (ioctl(manager, EBPFOS_IOC_VERSION, &version) ||
	    version.uapi_version != EBPFOS_UAPI_VERSION) {
		fprintf(stderr, "eBPFOS object UAPI mismatch\n");
		goto out;
	}
	if (ioctl(manager, EBPFOS_IOC_OBJECT_CREATE, &create)) {
		perror("EBPFOS_IOC_OBJECT_CREATE");
		goto out;
	}
	admin = create.object_fd;
	if (ioctl(admin, EBPFOS_IOC_CAP_DERIVE, &derive)) {
		perror("EBPFOS_IOC_CAP_DERIVE");
		goto out;
	}
	app = derive.new_fd;
	if (ioctl(app, EBPFOS_IOC_CAP_INFO, &cap_before) || fstat(app, &stat_before)) {
		perror("initial capability identity");
		goto out;
	}
	if (cap_before.object_id != create.object_id ||
	    cap_before.rights != (EBPFOS_RIGHT_READ | EBPFOS_RIGHT_WRITE)) {
		fprintf(stderr, "created capability has wrong identity or rights\n");
		goto out;
	}

	prog_v1 = ebpfos_load_component_program("/opt/components/cell_v1.bpf.o",
						"component/ebpfos_cell_v1");
	prog_v2 = ebpfos_load_component_program("/opt/components/cell_v2.bpf.o",
						"component/ebpfos_cell_v2");
	prog_fault = ebpfos_load_component_program(
		"/opt/components/cell_fault.bpf.o",
		"component/ebpfos_cell_fault");
	if (prog_v1 < 0 || prog_v2 < 0 || prog_fault < 0)
		goto out;
	{
		char marker[512];
		int marker_fd, marker_size;

		marker_size = snprintf(
			marker, sizeof(marker),
			"EBPFOS_OBJECT_COMPONENT_LOAD_PASS "
			"carrier=BPF_PROG_TYPE_RAW_TRACEPOINT attach=NONE "
			"sections=component/ebpfos_cell_v1,component/ebpfos_cell_v2,"
			"component/ebpfos_cell_fault fds=%d,%d,%d\n",
			prog_v1, prog_v2, prog_fault);
		if (marker_size < 0 || (size_t)marker_size >= sizeof(marker)) {
			errno = EOVERFLOW;
			perror("format component load marker");
			goto out;
		}
		marker_fd = open("/dev/kmsg", O_WRONLY | O_CLOEXEC);
		if (marker_fd < 0 ||
		    ebpfos_write_atomic_record(marker_fd, marker,
					       (size_t)marker_size)) {
			perror("emit component load marker");
			if (marker_fd >= 0)
				close(marker_fd);
			goto out;
		}
		if (close(marker_fd)) {
			perror("close component load marker");
			goto out;
		}
	}
	if (object_status(admin, &native) ||
	    permission_negative_tests(admin, app, prog_v1, &native))
		goto out;
	if (spawn_workload(app, &workload) || workload_batch(&workload, 128, 1))
		goto out;

	if (begin_replace(admin, prog_v1, native.epoch,
			  EBPFOS_SCHEMA_CELL_NATIVE, EBPFOS_SCHEMA_CELL_V1,
			  &begin_v1) ||
	    workload_batch(&workload, 64, 1) || object_status(admin, &v1) ||
	    v1.migration_phase != EBPFOS_MIGRATION_CAPTURING ||
	    v1.captured_deltas < 32 ||
	    commit_replace(admin, begin_v1.txn_id) || object_status(admin, &v1) ||
	    v1.epoch != native.epoch + 1 ||
	    v1.last_sequence != workload.operations * 2 ||
	    v1.active_provider_id != begin_v1.target_provider_id ||
	    v1.active_schema_hash != EBPFOS_SCHEMA_CELL_V1 ||
	    !v1.rollback_valid ||
	    provider_stats(admin, native.active_provider_id, &native_cutover) ||
	    workload_batch(&workload, 96, 1) ||
	    provider_stats(admin, native.active_provider_id, &native_after) ||
	    retired_provider_frozen("native", &native_cutover, &native_after))
		goto out;

	if (begin_replace(admin, prog_v2, v1.epoch, EBPFOS_SCHEMA_CELL_V1,
			  EBPFOS_SCHEMA_CELL_V2, &begin_v2) ||
	    workload_batch(&workload, 64, 1) || object_status(admin, &v2) ||
	    v2.captured_deltas < 32 || commit_replace(admin, begin_v2.txn_id) ||
	    object_status(admin, &v2) || v2.epoch != v1.epoch + 1 ||
	    v2.last_sequence != workload.operations * 2 ||
	    v2.active_provider_id != begin_v2.target_provider_id ||
	    v2.active_schema_hash != EBPFOS_SCHEMA_CELL_V2 ||
	    !v2.rollback_valid ||
	    provider_stats(admin, v1.active_provider_id, &v1_cutover) ||
	    workload_batch(&workload, 96, 1) ||
	    provider_stats(admin, v1.active_provider_id, &v1_after) ||
	    retired_provider_frozen("v1", &v1_cutover, &v1_after))
		goto out;

	if (begin_replace(admin, prog_fault, v2.epoch, EBPFOS_SCHEMA_CELL_V2,
			  EBPFOS_SCHEMA_CELL_V2, &begin_fault) ||
	    workload_batch(&workload, 32, 1) || object_status(admin, &fault) ||
	    fault.captured_deltas < 16 ||
	    commit_replace(admin, begin_fault.txn_id) || object_status(admin, &fault) ||
	    fault.epoch != v2.epoch + 1 ||
	    fault.last_sequence != workload.operations * 2 ||
	    fault.active_provider_id != begin_fault.target_provider_id ||
	    !fault.rollback_valid ||
	    workload_batch(&workload, 1, 1) || object_status(admin, &final) ||
	    final.epoch != fault.epoch + 1 ||
	    final.last_sequence != workload.operations * 2 ||
	    final.active_provider_id != v2.active_provider_id ||
	    final.active_schema_hash != EBPFOS_SCHEMA_CELL_V2 ||
	    final.rollback_valid ||
	    final.rollback_count != 1 || final.fault_count != 1 ||
	    provider_stats(admin, fault.active_provider_id, &fault_stats) ||
	    fault_stats.foreground_commits != 0 || fault_stats.faults != 1 ||
	    workload_batch(&workload, 32, 1) || stop_workload(&workload) ||
	    object_status(admin, &final))
		goto out;
	if (provider_stats(admin, native.active_provider_id,
			   &final_stats[PROVIDER_NATIVE]) ||
	    provider_stats(admin, v1.active_provider_id,
			   &final_stats[PROVIDER_V1]) ||
	    provider_stats(admin, v2.active_provider_id,
			   &final_stats[PROVIDER_V2]) ||
	    provider_stats(admin, fault.active_provider_id,
			   &final_stats[PROVIDER_FAULT]) ||
	    retired_provider_frozen("native", &native_after,
				    &final_stats[PROVIDER_NATIVE]) ||
	    retired_provider_frozen("v1", &v1_after,
				    &final_stats[PROVIDER_V1]) ||
	    retired_provider_frozen("fault", &fault_stats,
				    &final_stats[PROVIDER_FAULT]))
		goto out;
	if (final_stats[PROVIDER_NATIVE].schema_hash !=
		EBPFOS_SCHEMA_CELL_NATIVE ||
	    final_stats[PROVIDER_NATIVE].kind != EBPFOS_PROVIDER_NATIVE ||
	    final_stats[PROVIDER_NATIVE].activated_epoch != native.epoch ||
	    final_stats[PROVIDER_NATIVE].deactivated_epoch != v1.epoch ||
	    final_stats[PROVIDER_V1].schema_hash != EBPFOS_SCHEMA_CELL_V1 ||
	    final_stats[PROVIDER_V1].kind != EBPFOS_PROVIDER_BPF ||
	    final_stats[PROVIDER_V1].activated_epoch != v1.epoch ||
	    final_stats[PROVIDER_V1].deactivated_epoch != v2.epoch ||
	    final_stats[PROVIDER_V2].schema_hash != EBPFOS_SCHEMA_CELL_V2 ||
	    final_stats[PROVIDER_V2].kind != EBPFOS_PROVIDER_BPF ||
	    !final_stats[PROVIDER_V2].active ||
	    final_stats[PROVIDER_V2].activated_epoch != final.epoch ||
	    final_stats[PROVIDER_V2].deactivated_epoch ||
	    final_stats[PROVIDER_FAULT].schema_hash != EBPFOS_SCHEMA_CELL_V2 ||
	    final_stats[PROVIDER_FAULT].kind != EBPFOS_PROVIDER_BPF ||
	    final_stats[PROVIDER_FAULT].activated_epoch != fault.epoch ||
	    final_stats[PROVIDER_FAULT].deactivated_epoch != final.epoch) {
		fprintf(stderr, "final provider lifecycle metadata mismatch\n");
		goto out;
	}

	audit_bindings[0] = (struct audit_epoch_binding) {
		.last_sequence = v1.last_sequence,
		.epoch = native.epoch,
		.provider_id = native.active_provider_id,
	};
	audit_bindings[1] = (struct audit_epoch_binding) {
		.last_sequence = v2.last_sequence,
		.epoch = v1.epoch,
		.provider_id = v1.active_provider_id,
	};
	audit_bindings[2] = (struct audit_epoch_binding) {
		.last_sequence = fault.last_sequence,
		.epoch = v2.epoch,
		.provider_id = v2.active_provider_id,
	};
	audit_bindings[3] = (struct audit_epoch_binding) {
		.last_sequence = final.last_sequence,
		.epoch = final.epoch,
		.provider_id = final.active_provider_id,
	};

	if (ioctl(app, EBPFOS_IOC_CAP_INFO, &cap_after) || fstat(app, &stat_after)) {
		perror("final capability identity");
		goto out;
	}
	if (memcmp(&cap_before, &cap_after, sizeof(cap_before)) ||
	    stat_before.st_dev != stat_after.st_dev ||
	    stat_before.st_ino != stat_after.st_ino ||
	    final.object_id != create.object_id ||
	    final.abstract_value != workload.expected_value ||
	    final.committed_calls != workload.operations * 2 ||
	    final.committed_writes != workload.operations ||
	    final.rollback_valid ||
	    final.audit_capacity != EBPFOS_OBJECT_AUDIT_CAPACITY ||
	    final.delta_capacity != EBPFOS_OBJECT_DELTA_CAPACITY ||
	    final.provider_history_capacity !=
		EBPFOS_PROVIDER_HISTORY_CAPACITY ||
	    final.retired_call_violations ||
	    verify_audit(admin, &final, workload.expected_value,
			 audit_bindings, AUDIT_BINDING_COUNT,
			 final_stats, PROVIDER_COUNT))
		goto out;

	printf("EBPFOS_OBJECT_ID_STABLE_PASS object=%llu\n",
	       (unsigned long long)create.object_id);
	printf("EBPFOS_CAPABILITY_STABLE_PASS capability=%llu rights=0x%llx\n",
	       (unsigned long long)cap_after.capability_id,
	       (unsigned long long)cap_after.rights);
	printf("EBPFOS_DELTA_CAPTURE_PASS v1=%llu v2=%llu fault=%llu\n",
	       (unsigned long long)v1.captured_deltas,
	       (unsigned long long)v2.captured_deltas,
	       (unsigned long long)fault.captured_deltas);
	printf("EBPFOS_EPOCH_CUTOVER_PASS native=%llu v1=%llu v2=%llu "
	       "fault=%llu rollback=%llu\n",
	       (unsigned long long)native.epoch, (unsigned long long)v1.epoch,
	       (unsigned long long)v2.epoch, (unsigned long long)fault.epoch,
	       (unsigned long long)final.epoch);
	puts("EBPFOS_SCHEMA_V2_PASS");
	printf("EBPFOS_EXACTLY_ONCE_PASS calls=%llu writes=%llu value=%llu\n",
	       (unsigned long long)final.committed_calls,
	       (unsigned long long)final.committed_writes,
	       (unsigned long long)final.abstract_value);
	puts("EBPFOS_RETIRED_PROVIDER_ZERO_PASS");
	puts("EBPFOS_ROLLBACK_PASS");
	puts("EBPFOS_APP_CONTINUITY_PASS");
	puts("EBPFOS_STATEFUL_SLICE_PASS");
	result = 0;
out:
	if (workload.pid > 0) {
		kill(workload.pid, SIGKILL);
		(void)waitpid(workload.pid, NULL, 0);
	}
	if (workload.command_fd >= 0)
		close(workload.command_fd);
	if (workload.ack_fd >= 0)
		close(workload.ack_fd);
	if (prog_fault >= 0)
		close(prog_fault);
	if (prog_v2 >= 0)
		close(prog_v2);
	if (prog_v1 >= 0)
		close(prog_v1);
	if (app >= 0)
		close(app);
	if (admin >= 0)
		close(admin);
	if (manager >= 0)
		close(manager);
	if (result)
		puts("EBPFOS_STATEFUL_SLICE_FAIL");
	return result;
}
