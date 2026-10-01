// SPDX-License-Identifier: MIT
/* Minimal guest control for the generated net_device_ops route. */
#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos_netdev_route.h>
#include <net/if.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

int main(int argc, char **argv)
{
	struct ebpfos_netdev_route_request request = {
		.handle = 0xe3000001ULL, .role = 0xe3000002ULL,
	};
	unsigned long operation;
	int fd;

	if (argc < 3 || argc > 4) {
		fprintf(stderr, "usage: %s DEVICE attach|quiesce|switch|resume|stats|detach [component]\n", argv[0]);
		return 2;
	}
	request.ifindex = if_nametoindex(argv[1]);
	if (!request.ifindex) {
		perror("if_nametoindex");
		return 1;
	}
	if (!strcmp(argv[2], "attach")) operation = EBPFOS_NETDEV_ROUTE_IOC_ATTACH;
	else if (!strcmp(argv[2], "quiesce")) operation = EBPFOS_NETDEV_ROUTE_IOC_QUIESCE;
	else if (!strcmp(argv[2], "switch")) operation = EBPFOS_NETDEV_ROUTE_IOC_SWITCH;
	else if (!strcmp(argv[2], "resume")) operation = EBPFOS_NETDEV_ROUTE_IOC_RESUME;
	else if (!strcmp(argv[2], "stats")) operation = EBPFOS_NETDEV_ROUTE_IOC_STATS;
	else if (!strcmp(argv[2], "detach")) operation = EBPFOS_NETDEV_ROUTE_IOC_DETACH;
	else {
		fprintf(stderr, "unknown operation: %s\n", argv[2]);
		return 2;
	}
	if (argc == 4 && !strcmp(argv[3], "component"))
		request.flags = EBPFOS_NETDEV_ROUTE_F_COMPONENT;
	fd = open("/dev/ebpfos-netdev-route", O_RDWR | O_CLOEXEC);
	if (fd < 0 || ioctl(fd, operation, &request)) {
		fprintf(stderr, "route %s %s failed: %s\n", argv[1], argv[2],
			strerror(errno));
		if (fd >= 0) close(fd);
		return 1;
	}
	printf("route %s %s linux=%llu component=%llu faults=%llu\n",
	       argv[1], argv[2],
	       (unsigned long long)request.linux_entries,
	       (unsigned long long)request.component_entries,
	       (unsigned long long)request.faults);
	close(fd);
	return 0;
}
