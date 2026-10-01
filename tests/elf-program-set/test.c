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

	return 0;
}
