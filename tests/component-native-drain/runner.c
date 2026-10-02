// SPDX-License-Identifier: MIT
#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos_fops_route.h>
#include <linux/ebpfos_root.h>
#include <pthread.h>
#include <sched.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <unistd.h>

struct read_call {
	int fd;
	char byte;
	ssize_t result;
	atomic_int started, done;
};

struct gate_call {
	int route;
	struct ebpfos_fops_route_request request;
	int result;
	atomic_int started, done;
};

static void fail(const char *step)
{
	fprintf(stderr, "NATIVE_DRAIN_FAIL step=%s errno=%d\n", step, errno);
	exit(1);
}

static void *read_one(void *arg)
{
	struct read_call *call = arg;

	atomic_store(&call->started, 1);
	call->result = read(call->fd, &call->byte, 1);
	atomic_store(&call->done, 1);
	return NULL;
}

static void *quiesce(void *arg)
{
	struct gate_call *call = arg;

	atomic_store(&call->started, 1);
	call->result = ioctl(call->route, EBPFOS_FOPS_ROUTE_IOC_QUIESCE,
			     &call->request);
	atomic_store(&call->done, 1);
	return NULL;
}

static uint64_t native_entries(int route,
			       struct ebpfos_fops_route_request *request)
{
	if (ioctl(route, EBPFOS_FOPS_ROUTE_IOC_STATS, request))
		fail("stats");
	return request->linux_entries;
}

int main(void)
{
	struct ebpfos_fops_route_request request = {
		.handle = UINT64_C(0x4e41544956454452), .role = 0,
	};
	struct ebpfos_fops_route_request write_request;
	struct ebpfos_ioc_root_quiesce root_gate = {
		.object_id = UINT64_C(0x4e41544956454452),
	};
	struct ebpfos_ioc_root_publish fault = {
		.version = 1, .object_id = UINT64_C(0x4e41544956454452),
		.target_epoch = 1, .role_count = 1,
		.roles = {{.admission_fd = -1, .role_type = 0}},
	};
	struct read_call first = {}, second = {};
	struct gate_call gate = {};
	pthread_t first_thread, second_thread, gate_thread;
	int pipefd[2], route, root, buffered;
	unsigned int tries;

	alarm(10);
	route = open("/dev/ebpfos-route", O_RDWR | O_CLOEXEC);
	root = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	if (route < 0 || root < 0 || pipe(pipefd))
		fail("open");
	request.fd = pipefd[0];
	if (ioctl(route, EBPFOS_FOPS_ROUTE_IOC_ATTACH, &request))
		fail("attach");
	write_request = request;
	write_request.fd = pipefd[1];
	if (ioctl(route, EBPFOS_FOPS_ROUTE_IOC_ATTACH, &write_request))
		fail("attach writer");
	first.fd = pipefd[0];
	if (pthread_create(&first_thread, NULL, read_one, &first))
		fail("first thread");
	for (tries = 0; tries < 5000 && !native_entries(route, &request); tries++)
		usleep(1000);
	if (native_entries(route, &request) != 1 || atomic_load(&first.done))
		fail("first entry");

	gate.route = route;
	gate.request = request;
	if (pthread_create(&gate_thread, NULL, quiesce, &gate))
		fail("gate thread");
	while (!atomic_load(&gate.started))
		sched_yield();
	usleep(50000);
	if (atomic_load(&gate.done) || atomic_load(&first.done))
		fail("premature drain");
	if (write(pipefd[1], "A", 1) != 1)
		fail("wake first");
	pthread_join(first_thread, NULL);
	pthread_join(gate_thread, NULL);
	if (first.result != 1 || first.byte != 'A' || gate.result ||
	    native_entries(route, &request) != 1)
		fail("drain result");

	if (write(pipefd[1], "B", 1) != 1)
		fail("queue second");
	if (ioctl(route, EBPFOS_FOPS_ROUTE_IOC_QUIESCE, &write_request) ||
	    ioctl(root, EBPFOS_IOC_ROOT_QUIESCE, &root_gate))
		fail("close state gates");
	if (ioctl(pipefd[0], FIONREAD, &buffered) || buffered != 1)
		fail("snapshot buffered state");
	if (ioctl(root, EBPFOS_IOC_ROOT_PUBLISH, &fault) != -1 ||
	    ioctl(pipefd[0], FIONREAD, &buffered) || buffered != 1)
		fail("failed publish retained state");
	second.fd = pipefd[0];
	if (pthread_create(&second_thread, NULL, read_one, &second))
		fail("second thread");
	while (!atomic_load(&second.started))
		sched_yield();
	usleep(50000);
	if (atomic_load(&second.done) || native_entries(route, &request) != 1)
		fail("closed gate");
	if (ioctl(root, EBPFOS_IOC_ROOT_RESUME) ||
	    ioctl(route, EBPFOS_FOPS_ROUTE_IOC_RESUME, &write_request) ||
	    ioctl(route, EBPFOS_FOPS_ROUTE_IOC_RESUME, &request))
		fail("resume");
	pthread_join(second_thread, NULL);
	if (second.result != 1 || second.byte != 'B' ||
	    native_entries(route, &request) != 2)
		fail("second entry");
	if (ioctl(root, EBPFOS_IOC_ROOT_QUIESCE, &root_gate) ||
	    ioctl(root, EBPFOS_IOC_ROOT_RESUME))
		fail("root remained empty");
	if (ioctl(route, EBPFOS_FOPS_ROUTE_IOC_DETACH, &request) ||
	    ioctl(route, EBPFOS_FOPS_ROUTE_IOC_DETACH, &write_request))
		fail("detach");
	printf("NATIVE_DRAIN_PASS first=A second=B entries=2 waited=1\n");
	printf("NATIVE_STATE_ROLLBACK_PASS buffered=1 restored=B gates=3\n");
	close(pipefd[0]);
	close(pipefd[1]);
	close(route);
	close(root);
	return 0;
}
