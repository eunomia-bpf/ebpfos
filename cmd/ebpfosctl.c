// SPDX-License-Identifier: MIT
#include <linux/ebpfos.h>
#include <linux/ebpfos_root.h>
#include "ebpfos_runtime.h"

#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdint.h>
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
	printf("uapi_version=%u feature_flags=0x%x\n",
	       version.uapi_version, version.feature_flags);
	return 0;
}

static int publish(int fd, int argc, char **argv,
		   unsigned long long handle, unsigned long long epoch)
{
	struct ebpfos_ioc_root_publish request = {
		.version = 1,
		.object_id = handle,
		.expected_epoch = epoch,
		.target_epoch = epoch + 1,
		.role_count = argc - 4,
	};
	char *end;
	int index;

	for (index = 0; index < argc - 4; index++) {
		const char *spec = argv[index + 4];
		char *colon;
		unsigned long long role;
		long admission_fd;

		errno = 0;
		role = strtoull(spec, &colon, 0);
		if (errno || colon == spec || *colon != ':')
			return 2;
		errno = 0;
		admission_fd = strtol(colon + 1, &end, 0);
		if (errno || end == colon + 1 || *end ||
		    admission_fd < 0 || admission_fd > INT_MAX)
			return 2;
		request.roles[index].role_type = role;
		request.roles[index].admission_fd = admission_fd;
	}
	if (ioctl(fd, EBPFOS_IOC_ROOT_PUBLISH, &request)) {
		perror("root publish");
		return 1;
	}
	printf("published handle=%llu epoch=%llu roles=%u\n",
	       handle, epoch + 1, request.role_count);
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
	int publishing = argc >= 5 && !strcmp(argv[1], "publish");

	if (argc != 2 && !publishing &&
	    (argc < 5 || strcmp(argv[1], "gate-run")))
		return 2;
	if (argc == 2 && strcmp(argv[1], "status"))
		return 2;
	if (publishing && (unsigned int)(argc - 4) > EBPFOS_ROOT_MAX_ROLES)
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
	if (publishing) {
		result = publish(fd, argc, argv, handle, epoch);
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
