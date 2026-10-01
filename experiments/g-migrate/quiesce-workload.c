// SPDX-License-Identifier: GPL-2.0
/* Native route drain and persistent wait-object oracle, before provider load. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos_fops_route.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/eventfd.h>
#include <sys/ioctl.h>
#include <unistd.h>

#define G_EVENTFD _IO('g', 1)
#define G_PIPE _IO('g', 2)
#define G_EVENTFD_FAULT _IO('g', 3)
#define G_PIPE_FAULT _IO('g', 4)

struct blocked_call {
	int fd;
	char byte;
	uint64_t count;
	ssize_t result;
	volatile int entered, done;
};

static void *read_eventfd(void *opaque)
{
	struct blocked_call *call = opaque;
	call->entered = 1;
	call->result = read(call->fd, &call->count, sizeof(call->count));
	call->done = 1;
	return NULL;
}

static void *write_pipe(void *opaque)
{
	struct blocked_call *call = opaque;
	call->entered = 1;
	call->result = write(call->fd, &call->byte, 1);
	call->done = 1;
	return NULL;
}

static int route_ioctl(int control, unsigned int cmd, int fd, uint64_t handle)
{
	struct ebpfos_fops_route_request request = {
		.fd = fd, .handle = handle, .role = 1,
	};
	if (cmd == EBPFOS_FOPS_ROUTE_IOC_ATTACH)
		request.flags = EBPFOS_FOPS_ROUTE_F_EXTENDED |
			EBPFOS_FOPS_ROUTE_F_WAIT_BRIDGE;
	return ioctl(control, cmd, &request);
}

static int migration(int control, unsigned int method, int fd)
{
	if (ioctl(control, method, fd)) return -1;
	return 0;
}

static int fault(int control, unsigned int method, int fd)
{
	errno = 0;
	return ioctl(control, method, fd) == -1 && errno == EIO ? 0 : -1;
}

static int eventfd_case(int route, int migrate)
{
	struct blocked_call call = {};
	pthread_t thread;
	uint64_t one = 1;
	int fd = eventfd(0, 0), rc = -1;
	if (fd < 0 || route_ioctl(route, EBPFOS_FOPS_ROUTE_IOC_ATTACH,
				   fd, 1001)) goto out;
	call.fd = fd;
	if (pthread_create(&thread, NULL, read_eventfd, &call)) goto out;
	while (!call.entered) usleep(1000);
	usleep(100000);
	if (call.done) goto wake;
	if (route_ioctl(route, EBPFOS_FOPS_ROUTE_IOC_QUIESCE, fd, 1001))
		goto resume;
	printf("G_QUIESCE eventfd blocked_reader=1 drained=1\n");
	fflush(stdout);
	if (migration(migrate, G_EVENTFD, fd) ||
	    fault(migrate, G_EVENTFD_FAULT, fd)) goto resume;
	printf("G_ROLLBACK eventfd import_fault=EIO native_retained=1\n");
	rc = 0;
resume:
	if (route_ioctl(route, EBPFOS_FOPS_ROUTE_IOC_RESUME, fd, 1001)) rc = -1;
wake:
	if (write(fd, &one, sizeof(one)) != sizeof(one)) rc = -1;
	pthread_join(thread, NULL);
	if (call.result != sizeof(one) || call.count != one) rc = -1;
	if (!rc) printf("G_WAKE eventfd count=1 lost=0\n");
	route_ioctl(route, EBPFOS_FOPS_ROUTE_IOC_DETACH, fd, 1001);
out:
	if (fd >= 0) close(fd);
	return rc;
}

static int pipe_case(int route, int migrate)
{
	struct blocked_call call = {.byte = 'Z'};
	pthread_t thread;
	char block[4096], *received = NULL;
	size_t filled = 0, got = 0;
	int fds[2] = {-1, -1}, capacity, flags, rc = -1;
	if (pipe(fds)) goto out;
	capacity = fcntl(fds[1], F_GETPIPE_SZ);
	if (capacity <= 0 || capacity > 1 << 20) goto out;
	received = malloc((size_t)capacity + 1);
	if (!received) goto out;
	memset(block, 'A', sizeof(block));
	flags = fcntl(fds[1], F_GETFL);
	if (fcntl(fds[1], F_SETFL, flags | O_NONBLOCK)) goto out;
	while (filled < (size_t)capacity) {
		ssize_t n = write(fds[1], block,
				    sizeof(block) < (size_t)capacity - filled ?
				    sizeof(block) : (size_t)capacity - filled);
		if (n <= 0) goto out;
		filled += n;
	}
	if (fcntl(fds[1], F_SETFL, flags)) goto out;
	if (route_ioctl(route, EBPFOS_FOPS_ROUTE_IOC_ATTACH, fds[0], 1002) ||
	    route_ioctl(route, EBPFOS_FOPS_ROUTE_IOC_ATTACH, fds[1], 1002))
		goto out;
	call.fd = fds[1];
	if (pthread_create(&thread, NULL, write_pipe, &call)) goto out;
	while (!call.entered) usleep(1000);
	usleep(100000);
	if (call.done) goto wake;
	if (route_ioctl(route, EBPFOS_FOPS_ROUTE_IOC_QUIESCE,
			fds[1], 1002) ||
	    route_ioctl(route, EBPFOS_FOPS_ROUTE_IOC_QUIESCE,
			fds[0], 1002)) goto resume;
	printf("G_QUIESCE pipe blocked_writer=1 drained=1 buffered=%zu\n",
	       filled);
	fflush(stdout);
	if (migration(migrate, G_PIPE, fds[0]) ||
	    fault(migrate, G_PIPE_FAULT, fds[0])) goto resume;
	printf("G_ROLLBACK pipe import_fault=EIO native_retained=1\n");
	rc = 0;
resume:
	if (route_ioctl(route, EBPFOS_FOPS_ROUTE_IOC_RESUME, fds[0], 1002) ||
	    route_ioctl(route, EBPFOS_FOPS_ROUTE_IOC_RESUME, fds[1], 1002))
		rc = -1;
wake:
	while (got < filled + 1) {
		ssize_t n = read(fds[0], received + got, filled + 1 - got);
		if (n <= 0) { rc = -1; break; }
		got += n;
	}
	pthread_join(thread, NULL);
	if (call.result != 1 || got != filled + 1 ||
	    received[filled] != 'Z') rc = -1;
	for (size_t i = 0; i < filled; i++)
		if (received[i] != 'A') rc = -1;
	if (!rc) printf("G_WAKE pipe buffered=%zu writer_bytes=1 lost=0\n",
			filled);
	route_ioctl(route, EBPFOS_FOPS_ROUTE_IOC_DETACH, fds[1], 1002);
	route_ioctl(route, EBPFOS_FOPS_ROUTE_IOC_DETACH, fds[0], 1002);
out:
	if (fds[0] >= 0) close(fds[0]);
	if (fds[1] >= 0) close(fds[1]);
	free(received);
	return rc;
}

int main(void)
{
	int route = open("/dev/ebpfos-route", O_RDONLY);
	int migrate = open("/dev/g-migrate", O_RDONLY);
	int rc;
	if (route < 0 || migrate < 0) { perror("control"); return 1; }
	rc = eventfd_case(route, migrate) || pipe_case(route, migrate);
	if (!rc) puts("G_QUIESCE_ORACLE_OK");
	return rc;
}
