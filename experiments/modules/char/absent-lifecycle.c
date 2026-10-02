// SPDX-License-Identifier: MIT
/* Exercise file poll and release after switching to a missing binding. */
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/eventfd.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <linux/ebpfos_fops_route.h>

static int switch_to_missing(int control, int fd, uint64_t handle)
{
	struct ebpfos_fops_route_request request = {
		.fd = fd, .flags = EBPFOS_FOPS_ROUTE_F_EXTENDED,
		.handle = handle, .role = 1,
	};

	if (ioctl(control, EBPFOS_FOPS_ROUTE_IOC_ATTACH, &request)) {
		perror("attach");
		return -1;
	}
	request.flags = 0;
	if (ioctl(control, EBPFOS_FOPS_ROUTE_IOC_QUIESCE, &request)) {
		perror("quiesce");
		return -1;
	}
	request.flags = EBPFOS_FOPS_ROUTE_F_COMPONENT;
	if (ioctl(control, EBPFOS_FOPS_ROUTE_IOC_SWITCH, &request)) {
		perror("switch");
		return -1;
	}
	if (ioctl(control, EBPFOS_FOPS_ROUTE_IOC_RESUME, &request)) {
		perror("resume");
		return -1;
	}
	return 0;
}

int main(int argc, char **argv)
{
	int control = open("/dev/ebpfos-route", O_RDWR | O_CLOEXEC);
	int fd = eventfd(0, EFD_NONBLOCK | EFD_CLOEXEC);
	struct ebpfos_fops_route_request request = {.fd = fd};
	struct pollfd pfd = {.fd = fd, .events = POLLIN | POLLOUT};
	short expected;
	uint64_t value = 7;
	int ready, match;

	if (argc != 2 || control < 0 || fd < 0) {
		perror("open");
		return 1;
	}
	if (!strcmp(argv[1], "release")) {
		if (switch_to_missing(control, fd, UINT64_C(0xe4000402)))
			return 1;
		close(fd);
		close(control);
		puts("M3_FOPS_RELEASE_CLOSED");
		return 0;
	}
	if (strcmp(argv[1], "poll"))
		return 1;
	ready = poll(&pfd, 1, 0);
	if (ready != 1) {
		printf("M3_FOPS_NATIVE_POLL ready=%d revents=%d errno=%d\n",
		       ready, pfd.revents, errno);
		return 1;
	}
	expected = pfd.revents;
	if (switch_to_missing(control, fd, UINT64_C(0xe4000401)))
		return 1;
	pfd.revents = 0;
	ready = poll(&pfd, 1, 0);
	if (ioctl(control, EBPFOS_FOPS_ROUTE_IOC_STATS, &request))
		return 1;
	match = ready == 1 && pfd.revents == expected &&
		request.linux_entries == 1;
	printf("M3_FOPS_POLL expected=%d actual=%d native_entries=%llu match=%d\n",
	       expected, pfd.revents,
	       (unsigned long long)request.linux_entries, match);
	if (ioctl(control, EBPFOS_FOPS_ROUTE_IOC_DETACH, &request) ||
	    write(fd, &value, sizeof(value)) != sizeof(value))
		return 1;
	close(fd);
	close(control);
	return match ? 0 : 1;
}
