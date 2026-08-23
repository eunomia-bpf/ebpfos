// SPDX-License-Identifier: MIT
#include "ebpfos_uapi.h"

#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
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
	int fd;
	int result;

	if (argc != 2 || strcmp(argv[1], "status"))
		return 2;
	fd = open(device, O_RDWR | O_CLOEXEC);
	if (fd < 0) {
		perror(device);
		return 1;
	}
	result = status(fd);
	close(fd);
	return result;
}
