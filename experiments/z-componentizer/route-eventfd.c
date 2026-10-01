// SPDX-License-Identifier: MIT
/* Linux fallback through the generic BTF-selected eventfd route. */
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/eventfd.h>
#include <sys/ioctl.h>
#include <unistd.h>

#include "../../kernel/include/uapi/linux/ebpfos_fops_route.h"

static int attach(int control, int fd, uint64_t handle)
{
	struct ebpfos_fops_route_request request = {
		.fd = fd,
		.flags = EBPFOS_FOPS_ROUTE_F_EXTENDED,
		.handle = handle,
		.role = 1,
	};

	return ioctl(control, EBPFOS_FOPS_ROUTE_IOC_ATTACH, &request);
}

int main(void)
{
	struct ebpfos_fops_route_request request = {};
	struct pollfd pollfd = { .events = POLLIN | POLLOUT };
	uint64_t input = 5, output = 0;
	int control = open("/dev/ebpfos-route", O_RDWR | O_CLOEXEC);
	int fd = eventfd(0, EFD_NONBLOCK | EFD_CLOEXEC);

	if (control < 0 || fd < 0 || attach(control, fd, 0xefd01))
		goto fail;
	pollfd.fd = fd;
	if (write(fd, &input, sizeof(input)) != sizeof(input) ||
	    poll(&pollfd, 1, 0) != 1 || !(pollfd.revents & POLLIN) ||
	    read(fd, &output, sizeof(output)) != sizeof(output) ||
	    output != input)
		goto fail;
	request.fd = fd;
	if (ioctl(control, EBPFOS_FOPS_ROUTE_IOC_STATS, &request) ||
	    request.linux_entries != 3)
		goto fail;
	if (ioctl(control, EBPFOS_FOPS_ROUTE_IOC_DETACH, &request))
		goto fail;
	close(fd);
	fd = eventfd(0, EFD_NONBLOCK | EFD_CLOEXEC);
	if (fd < 0 || attach(control, fd, 0xefd02))
		goto fail;
	close(fd); /* Exercises the native release through the route. */
	close(control);
	puts("Z_EVENTFD_ROUTE_LINUX_PASS");
	return 0;
fail:
	printf("Z_EVENTFD_ROUTE_LINUX_FAIL errno=%d\n", errno);
	return 1;
}
