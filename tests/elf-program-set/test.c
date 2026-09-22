// SPDX-License-Identifier: MIT
#define _GNU_SOURCE
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stddef.h>
#include <unistd.h>

/* Include the implementation so this unit can exercise the private injected
 * loader seam without adding a test hook to the installed API. */
#include "../../cmd/ebpfos-elf.c"

static int returned_fds[3];
static size_t calls;
static size_t fail_at = (size_t)-1;

struct admission_test_context {
	size_t calls;
	size_t fail_at;
	size_t publish_calls;
	uint64_t visible_epoch;
};

static int fake_loader(const void *data, size_t size, const char *source,
		       const char *section,
		       const struct ebpfos_program_load_opts *opts)
{
	(void)data;
	(void)size;
	(void)source;
	(void)section;
	(void)opts;
	if (calls == fail_at) {
		calls++;
		errno = EKEYREJECTED;
		return -1;
	}
	return returned_fds[calls++];
}

static bool fd_is_closed(int fd)
{
	errno = 0;
	return fcntl(fd, F_GETFD) == -1 && errno == EBADF;
}

static int admission_check(const struct ebpfos_prepared_program_set *prepared,
			   void *opaque)
{
	struct admission_test_context *context = opaque;

	assert(prepared->count == 3);
	assert(!context->publish_calls);
	if (context->calls++ == context->fail_at) {
		errno = EKEYREJECTED;
		return -1;
	}
	return 0;
}

static int publish_epoch(const struct ebpfos_prepared_program_set *prepared,
			 uint64_t expected_epoch, uint64_t target_epoch,
			 void *opaque)
{
	struct admission_test_context *context = opaque;

	assert(prepared->count == 3);
	assert(context->calls == 4);
	assert(context->visible_epoch == expected_epoch);
	context->publish_calls++;
	if (context->fail_at == 4) {
		errno = ESTALE;
		return -1;
	}
	context->visible_epoch = target_epoch;
	return 0;
}

static void open_prepared_set(struct ebpfos_prepared_program_set *prepared)
{
	size_t index;

	prepared->fds = malloc(3 * sizeof(*prepared->fds));
	assert(prepared->fds);
	prepared->count = 3;
	prepared->failed_member = SIZE_MAX;
	prepared->prepare_errno = 0;
	for (index = 0; index < prepared->count; index++) {
		prepared->fds[index] = open("/dev/null", O_RDONLY | O_CLOEXEC);
		assert(prepared->fds[index] >= 0);
		returned_fds[index] = prepared->fds[index];
	}
}

int main(void)
{
	static const unsigned char snapshot = 0;
	static const struct bpf_insn packed[] = {
		{ .code = BPF_ALU64 | BPF_MOV | BPF_K, .dst_reg = BPF_REG_0,
		  .imm = 0 },
		{ .code = BPF_JMP | BPF_EXIT },
	};
	static const char verifier_log[] =
		"12: (85) call pc+1\nfunc#1 @0\ninvalid access\n";
	char diagnostic_log[24];
	struct ebpfos_verifier_diagnostic diagnostic = {
		.log = diagnostic_log,
		.log_capacity = sizeof(diagnostic_log),
	};
	const struct ebpfos_program_load_opts opts = {
		.diagnostic = &diagnostic,
	};
	uint8_t expected_packed_digest[32];
	uint8_t observed_packed_digest[32] = { 0 };
	uint32_t observed_packed_count = 0;
	const struct ebpfos_program_load_opts packed_opts = {
		.prog_type = BPF_PROG_TYPE_SOCKET_FILTER,
		.load_image_sha256 = observed_packed_digest,
		.exact_insn_count = &observed_packed_count,
		.diagnostic = &diagnostic,
	};
	const struct ebpfos_program_member members[] = {
		{ "entry/one", &opts },
		{ "entry/two", &opts },
		{ "entry/three", &opts },
	};
	struct ebpfos_prepared_program_set prepared = { 0 };
	struct admission_test_context admission = { 0 };
	const struct ebpfos_package_admission_ops admission_ops = {
		.check_contract = admission_check,
		.check_capabilities = admission_check,
		.check_state_schema = admission_check,
		.check_migration = admission_check,
		.publish_epoch = publish_epoch,
		.context = &admission,
	};
	int packed_fd;
	size_t index;

	for (index = 0; index < 3; index++) {
		returned_fds[index] = open("/dev/null", O_RDONLY | O_CLOEXEC);
		assert(returned_fds[index] >= 0);
	}
	fail_at = 2;
	assert(prepare_program_set_with_loader(&snapshot, sizeof(snapshot), "unit",
					       members, 3, &prepared,
					       fake_loader) == -1);
	assert(errno == EKEYREJECTED);
	assert(!prepared.fds && !prepared.count);
	assert(prepared.failed_member == 2);
	assert(prepared.prepare_errno == EKEYREJECTED);
	assert(fd_is_closed(returned_fds[0]));
	assert(fd_is_closed(returned_fds[1]));
	assert(!fd_is_closed(returned_fds[2]));
	close(returned_fds[2]);
	ebpfos_discard_prepared_program_set(&prepared);
	assert(prepared.failed_member == SIZE_MAX);
	assert(!prepared.prepare_errno);
	assert(ebpfos_load_program_snapshot(&snapshot, sizeof(snapshot), "unit",
					    "entry/one", &opts) == -1);
	assert(errno == ENOEXEC);
	assert(diagnostic.load_errno == ENOEXEC);
	assert(!diagnostic.log_size);
	assert(!ebpfos_measure_load_image(packed,
					  sizeof(packed) / sizeof(packed[0]),
					  expected_packed_digest));
	assert(ebpfos_load_packed_program_snapshot(
		       packed, sizeof(packed) - 1, "packed", "entry/raw",
		       &packed_opts) == -1);
	assert(errno == EINVAL && diagnostic.load_errno == EINVAL);
	packed_fd = ebpfos_load_packed_program_snapshot(
		packed, sizeof(packed), "packed", "entry/raw", &packed_opts);
	assert(observed_packed_count == sizeof(packed) / sizeof(packed[0]));
	assert(!memcmp(observed_packed_digest, expected_packed_digest,
		       sizeof(expected_packed_digest)));
	if (packed_fd >= 0)
		close(packed_fd);
	else
		assert(diagnostic.load_errno != 0);
	{
		struct ebpfos_program_artifact unknown = {
			.data = packed,
			.size = sizeof(packed),
			.source = "packed",
			.section = "entry/raw",
			.opts = &packed_opts,
			.format = (enum ebpfos_program_artifact_format)99,
			.expected_insn_count = 2,
		};

		memcpy(unknown.expected_load_image_sha256,
		       expected_packed_digest, sizeof(expected_packed_digest));
		assert(ebpfos_prepare_program_artifacts(&unknown, 1, &prepared) == -1);
		assert(errno == EINVAL && prepared.failed_member == 0 &&
		       prepared.prepare_errno == EINVAL);
		ebpfos_discard_prepared_program_set(&prepared);
	}

	record_verifier_diagnostic(&diagnostic, verifier_log,
		strlen(verifier_log) + 1, (uint32_t)strlen(verifier_log) + 1,
		EACCES, false);
	assert(diagnostic.load_errno == EACCES);
	assert(diagnostic.kernel_log_true_size == strlen(verifier_log) + 1);
	assert(!diagnostic.kernel_log_truncated);
	assert(diagnostic.capture_truncated);
	assert(diagnostic.log_size == strlen(verifier_log));
	assert(!strncmp(diagnostic.log, "12: (85) call pc+1\nfunc", 23));

	calls = 0;
	fail_at = (size_t)-1;
	for (index = 0; index < 3; index++) {
		returned_fds[index] = open("/dev/null", O_RDONLY | O_CLOEXEC);
		assert(returned_fds[index] >= 0);
	}
	assert(!prepare_program_set_with_loader(&snapshot, sizeof(snapshot), "unit",
						members, 3, &prepared,
						fake_loader));
	assert(prepared.count == 3);
	assert(prepared.failed_member == SIZE_MAX);
	assert(!prepared.prepare_errno);
	ebpfos_discard_prepared_program_set(&prepared);
	assert(!prepared.fds && !prepared.count);
	for (index = 0; index < 3; index++)
		assert(fd_is_closed(returned_fds[index]));

	for (admission.fail_at = 0; admission.fail_at < 5;
	     admission.fail_at++) {
		admission.calls = 0;
		admission.publish_calls = 0;
		admission.visible_epoch = 7;
		open_prepared_set(&prepared);
		assert(ebpfos_admit_and_publish_program_set(&prepared, 7, 8,
							    &admission_ops) == -1);
		assert(errno == (admission.fail_at < 4 ? EKEYREJECTED : ESTALE));
		assert(admission.calls ==
		       (admission.fail_at < 4 ? admission.fail_at + 1 : 4));
		assert(admission.publish_calls == (admission.fail_at == 4));
		assert(admission.visible_epoch == 7);
		assert(!prepared.fds && !prepared.count);
		assert(prepared.admission_stage ==
		       (enum ebpfos_package_admission_stage)
		       (EBPFOS_PACKAGE_ADMISSION_CONTRACT + admission.fail_at));
		assert(prepared.admission_errno == errno);
		for (index = 0; index < 3; index++)
			assert(fd_is_closed(returned_fds[index]));
	}

	admission.calls = 0;
	admission.publish_calls = 0;
	admission.fail_at = SIZE_MAX;
	open_prepared_set(&prepared);
	assert(!ebpfos_admit_and_publish_program_set(&prepared, 7, 8,
						     &admission_ops));
	assert(admission.calls == 4);
	assert(admission.publish_calls == 1);
	assert(admission.visible_epoch == 8);
	assert(prepared.admission_stage == EBPFOS_PACKAGE_ADMISSION_COMPLETE);
	assert(!prepared.admission_errno);
	ebpfos_discard_prepared_program_set(&prepared);
	return 0;
}
