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
	const struct ebpfos_program_load_opts opts = { 0 };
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
	assert(fd_is_closed(returned_fds[0]));
	assert(fd_is_closed(returned_fds[1]));
	assert(!fd_is_closed(returned_fds[2]));
	close(returned_fds[2]);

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
	ebpfos_discard_prepared_program_set(&prepared);
	assert(!prepared.fds && !prepared.count);
	for (index = 0; index < 3; index++)
		assert(fd_is_closed(returned_fds[index]));
	return 0;
}
