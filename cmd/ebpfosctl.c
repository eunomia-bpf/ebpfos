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

static int function_route(int fd, int argc, char **argv)
{
	struct ebpfos_ioc_function_route request = {};
	char *end;

	if (strlen(argv[2]) >= sizeof(request.symbol))
		return 2;
	strcpy(request.symbol, argv[2]);
	if (!strcmp(argv[1], "route-on")) {
		if (argc != 5)
			return 2;
		errno = 0;
		request.object_id = strtoull(argv[3], &end, 0);
		if (errno || !request.object_id || *end)
			return 2;
		errno = 0;
		request.role_type = strtoull(argv[4], &end, 0);
		if (errno || !request.role_type || *end)
			return 2;
		request.enable = 1;
	} else if (argc != 3) {
		return 2;
	}
	if (ioctl(fd, EBPFOS_IOC_FUNCTION_ROUTE, &request)) {
		perror("function route");
		return 1;
	}
	printf("symbol=%s compiled=%llu fallback=%llu epoch=%llu provider=%u\n",
	       request.symbol,
	       (unsigned long long)request.component_calls,
	       (unsigned long long)request.native_fallbacks,
	       (unsigned long long)request.last_epoch, request.last_provider_id);
	return 0;
}

static int publish(int fd, int argc, char **argv,
		   unsigned long long handle, unsigned long long epoch,
		   unsigned long long target, int first_role)
{
	struct ebpfos_ioc_root_publish request = {
		.version = 1,
		.object_id = handle,
		.expected_epoch = epoch,
		.target_epoch = target,
		.role_count = argc - first_role,
	};
	char *end;
	int index;

	for (index = 0; index < argc - first_role; index++) {
		const char *spec = argv[index + first_role];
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
	       handle, target, request.role_count);
	return 0;
}

int main(int argc, char **argv)
{
	const char *device = "/dev/ebpfos";
	char *end;
	unsigned long long handle, epoch, target;
	pid_t child;
	int child_status;
	int fd;
	int result;
	int publishing = argc >= 5 && !strcmp(argv[1], "publish");
	int publishing_at = argc >= 6 && !strcmp(argv[1], "publish-at");
	int routing_on = argc == 5 && !strcmp(argv[1], "route-on");
	int routing_off = argc == 3 && !strcmp(argv[1], "route-off");
	int first_role = publishing_at ? 5 : 4;

	if (argc != 2 && !publishing && !publishing_at &&
	    !routing_on && !routing_off &&
	    (argc < 5 || strcmp(argv[1], "gate-run")))
		return 2;
	if (argc == 2 && strcmp(argv[1], "status"))
		return 2;
	if ((publishing || publishing_at) &&
	    (unsigned int)(argc - first_role) > EBPFOS_ROOT_MAX_ROLES)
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
	if (routing_on || routing_off) {
		result = function_route(fd, argc, argv);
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
	if (publishing || publishing_at) {
		if (publishing_at) {
			errno = 0;
			target = strtoull(argv[4], &end, 0);
			if (errno || *end || target <= epoch) {
				result = 2;
				goto out;
			}
		} else {
			if (epoch == ULLONG_MAX) {
				result = 2;
				goto out;
			}
			target = epoch + 1;
		}
		result = publish(fd, argc, argv, handle, epoch, target,
				 first_role);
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
