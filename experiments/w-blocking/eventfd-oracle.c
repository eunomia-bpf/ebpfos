// SPDX-License-Identifier: MIT
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/eventfd.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>

#include "../../kernel/include/uapi/linux/ebpfos_fops_route.h"

struct reader {
	int fd;
	atomic_int entered;
	atomic_int done;
	ssize_t result;
	int error;
	uint64_t value;
};

static void signal_handler(int signal_number)
{
	(void)signal_number;
}

static void *read_one(void *argument)
{
	struct reader *reader = argument;

	atomic_store(&reader->entered, 1);
	reader->result = read(reader->fd, &reader->value, sizeof(reader->value));
	reader->error = errno;
	atomic_store(&reader->done, 1);
	return NULL;
}

static long long nanoseconds(struct timespec time)
{
	return (long long)time.tv_sec * 1000000000LL + time.tv_nsec;
}

static int wait_quiet_reader(pthread_t thread, struct reader *reader,
			     const char *phase)
{
	struct timespec start, end;
	clockid_t cpu_clock;
	long long cpu_ms;

	while (!atomic_load(&reader->entered))
		usleep(1000);
	usleep(100000);
	if (atomic_load(&reader->done) ||
	    pthread_getcpuclockid(thread, &cpu_clock) ||
	    clock_gettime(cpu_clock, &start))
		return -1;
	usleep(250000);
	if (clock_gettime(cpu_clock, &end) || atomic_load(&reader->done))
		return -1;
	cpu_ms = (nanoseconds(end) - nanoseconds(start)) / 1000000;
	printf("W_READER_WAIT phase=%s elapsed_ms=250 cpu_ms=%lld\n", phase,
	       cpu_ms);
	fflush(stdout);
	return cpu_ms < 60 ? 0 : -1;
}

static int join_reader(pthread_t thread)
{
	struct timespec deadline;

	if (clock_gettime(CLOCK_REALTIME, &deadline))
		return -1;
	deadline.tv_sec += 2;
	return pthread_timedjoin_np(thread, NULL, &deadline);
}

static int run_read(int fd, int interrupt)
{
	struct reader reader = { .fd = fd };
	pthread_t thread;
	uint64_t value = 7;
	int result;

	if (pthread_create(&thread, NULL, read_one, &reader))
		return -1;
	result = wait_quiet_reader(thread, &reader,
				   interrupt ? "signal" : "wake");
	if (result)
		goto release;
	if (interrupt) {
		result = pthread_kill(thread, SIGUSR1);
		if (result)
			goto release;
	} else if (write(fd, &value, sizeof(value)) != sizeof(value)) {
		result = -1;
		goto release;
	}
	result = join_reader(thread);
	if (!result) {
		printf("W_READ phase=%s result=%zd errno=%d value=%llu\n",
		       interrupt ? "signal" : "wake", reader.result,
		       reader.error, (unsigned long long)reader.value);
		if (interrupt)
			return reader.result == -1 && reader.error == EINTR ? 0 : -1;
		return reader.result == sizeof(reader.value) &&
		       reader.value == value ? 0 : -1;
	}
release:
	/* Unblock a failed reader so the guest can report the failure. */
	if (write(fd, &value, sizeof(value)) != sizeof(value))
		return -1;
	if (join_reader(thread))
		return -1;
	return -1;
}

int main(int argc, char **argv)
{
	struct ebpfos_fops_route_request route = {
		.flags = EBPFOS_FOPS_ROUTE_F_EXTENDED,
		.handle = UINT64_C(0xefd01),
		.role = 1,
	};
	struct sigaction action = { .sa_handler = signal_handler };
	uint64_t native_before, native_after;
	int component, control, fd;

	if (argc != 2 ||
	    (strcmp(argv[1], "linux") && strcmp(argv[1], "component"))) {
		fprintf(stderr, "usage: %s linux|component\n", argv[0]);
		return 2;
	}
	component = !strcmp(argv[1], "component");
	alarm(10);
	if (sigaction(SIGUSR1, &action, NULL))
		goto fail;
	control = open("/dev/ebpfos-route", O_RDWR);
	fd = eventfd(0, 0);
	if (control < 0 || fd < 0)
		goto fail;
	route.fd = fd;
	if (ioctl(control, EBPFOS_FOPS_ROUTE_IOC_ATTACH, &route))
		goto fail;
	route.flags = 0;
	if (component) {
		if (ioctl(control, EBPFOS_FOPS_ROUTE_IOC_QUIESCE, &route))
			goto fail;
		route.flags = EBPFOS_FOPS_ROUTE_F_COMPONENT;
		if (ioctl(control, EBPFOS_FOPS_ROUTE_IOC_SWITCH, &route))
			goto fail;
		route.flags = 0;
		if (ioctl(control, EBPFOS_FOPS_ROUTE_IOC_RESUME, &route))
			goto fail;
	}
	if (ioctl(control, EBPFOS_FOPS_ROUTE_IOC_STATS, &route))
		goto fail;
	native_before = route.linux_entries;
	printf("W_ROUTE mode=%s handle=%llu native_before=%llu\n", argv[1],
	       (unsigned long long)route.handle,
	       (unsigned long long)native_before);
	fflush(stdout);
	if (run_read(fd, 0) || run_read(fd, 1) ||
	    ioctl(control, EBPFOS_FOPS_ROUTE_IOC_STATS, &route))
		goto fail;
	native_after = route.linux_entries;
	printf("W_ROUTE_STATS mode=%s native_after=%llu\n", argv[1],
	       (unsigned long long)native_after);
	if (component && native_after != native_before) {
		puts("W_EVENTFD_FALLBACK_DETECTED");
		goto fail;
	}
	if (!component && native_after < native_before + 3)
		goto fail;
	puts(component ? "W_EVENTFD_COMPONENT_PASS" : "W_EVENTFD_LINUX_PASS");
	return 0;
fail:
	printf("W_EVENTFD_FAIL mode=%s errno=%d\n",
	       argc > 1 ? argv[1] : "unknown", errno);
	return 1;
}
