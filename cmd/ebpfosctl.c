// SPDX-License-Identifier: MIT
#include <linux/ebpfos.h>
#include "ebpfos_runtime.h"

#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/wait.h>
#include <unistd.h>

static int status(int fd)
{
	struct ebpfos_ioc_version version = { 0 };

	if (ioctl(fd, EBPFOS_IOC_VERSION, &version) < 0) {
		perror("EBPFOS_IOC_VERSION");
		return 1;
	}
	if (version.uapi_version != EBPFOS_UAPI_VERSION || version.feature_flags) {
		fprintf(stderr, "unsupported eBPFOS UAPI version or feature flags\n");
		return 1;
	}
	printf("uapi_version=%u feature_flags=0x%x legacy_raw_hook_graph=absent\n",
	       version.uapi_version, version.feature_flags);
	return 0;
}

int main(int argc, char **argv)
{
	const char *device = "/dev/ebpfos";
	char *end;
	unsigned long long handle, epoch;
	pid_t child;
	int child_status;
	int fd;
	int result;

	if (argc != 2 && (argc < 5 || strcmp(argv[1], "gate-run")))
		return 2;
	if (argc == 2 && strcmp(argv[1], "status"))
		return 2;
	fd = open(device, O_RDWR | O_CLOEXEC);
	if (fd < 0) {
		perror(device);
		return 1;
	}
	if (argc == 2) {
		result = status(fd);
		goto out;
	}
	errno = 0;
	handle = strtoull(argv[2], &end, 0);
	if (errno || !handle || *end) {
		result = 2;
		goto out;
	}
	errno = 0;
	epoch = strtoull(argv[3], &end, 0);
	if (errno || *end) {
		result = 2;
		goto out;
	}
	if (ebpfos_runtime_kernel_quiesce(fd, handle, epoch)) {
		perror("root quiesce");
		result = 1;
		goto out;
	}
	child = fork();
	if (!child) {
		execvp(argv[4], &argv[4]);
		perror(argv[4]);
		_exit(127);
	}
	if (child < 0) {
		perror("fork");
		result = 1;
	} else {
		pid_t waited;
		do {
			waited = waitpid(child, &child_status, 0);
		} while (waited < 0 && errno == EINTR);
		result = waited > 0 && WIFEXITED(child_status) ?
			WEXITSTATUS(child_status) : 1;
	}
	if (ebpfos_runtime_kernel_resume(fd)) {
		perror("root resume");
		result = 1;
	}
out:
	close(fd);
	return result;
}
