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
	const struct ebpfos_program_member members[] = {
		{ "entry/one", &opts },
		{ "entry/two", &opts },
		{ "entry/three", &opts },
	};
	struct ebpfos_prepared_program_set prepared = { 0 };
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
