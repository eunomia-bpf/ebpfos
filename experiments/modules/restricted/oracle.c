// SPDX-License-Identifier: MIT
/* Held null_blk FD across native, fault, BPF and return-to-native phases. */
#define _GNU_SOURCE
#include <bpf/libbpf.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos_restricted_block.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

static int quiet(enum libbpf_print_level level, const char *format, va_list args)
{
	return 0;
}

static int workload(int fd, const char *phase)
{
	void *page;
	ssize_t written, read_bytes;
	int result;

	if (posix_memalign(&page, 4096, 4096))
		return -1;
	memset(page, 0x5a, 4096);
	written = pwrite(fd, page, 4096, 0);
	read_bytes = pread(fd, page, 4096, 0);
	free(page);
	result = system("/bin/busybox dd if=/dev/zero of=/dev/nullb0 bs=4096 count=64 conv=fsync >/dev/null 2>&1");
	printf("M3_RESTRICTED_WORKLOAD phase=%s write=%zd read=%zd dd=%d\n",
	       phase, written, read_bytes, result);
	return written == 4096 && read_bytes == 4096 && !result ? 0 : -1;
}

static int command(int route, unsigned long code,
		   struct ebpfos_restricted_block_request *request)
{
	int result = ioctl(route, code, request);
	if (result)
		printf("M3_RESTRICTED_IOCTL code=%lu errno=%d\n", code, errno);
	return result;
}

int main(int argc, char **argv)
{
	struct ebpfos_restricted_block_request request = {
		.softirq_prog_fd = -1, .timer_prog_fd = -1,
	};
	struct bpf_object *object, *fault_object;
	struct bpf_program *softirq, *timer;
	uint64_t native_before;
	int mode, route, fd;

	setvbuf(stdout, NULL, _IONBF, 0);
	if (argc != 3)
		return 1;
	mode = atoi(argv[1]);
	request.status_offset = atoi(argv[2]);
	fd = open("/dev/nullb0", O_RDWR | O_DIRECT | O_CLOEXEC);
	route = open("/dev/ebpfos-restricted-block", O_RDWR | O_CLOEXEC);
	if (fd < 0 || route < 0) {
		perror("M3_RESTRICTED_OPEN");
		return 1;
	}
	request.fd = fd;
	if (workload(fd, "native") ||
	    command(route, EBPFOS_RESTRICTED_BLOCK_ATTACH, &request))
		return 1;
	request.active = 1;
	if (command(route, EBPFOS_RESTRICTED_BLOCK_SWITCH, &request) ||
	    workload(fd, "fault") ||
	    command(route, EBPFOS_RESTRICTED_BLOCK_STATS, &request))
		return 1;
	printf("M3_RESTRICTED_FAULT mode=%d faults=%llu active=%u native=%llu\n",
	       mode, request.faults, request.active, request.native_entries);
	if (!request.faults || request.active || !request.native_entries ||
	    command(route, EBPFOS_RESTRICTED_BLOCK_DETACH, &request))
		return 1;

	libbpf_set_print(quiet);
	fault_object = bpf_object__open_file("/fault.bpf.o", NULL);
	if (libbpf_get_error(fault_object) || bpf_object__load(fault_object)) {
		printf("M3_RESTRICTED_FAULT_VERIFIER_FAIL errno=%d\n", errno);
		return 1;
	}
	softirq = bpf_object__find_program_by_name(fault_object, "fault_softirq");
	timer = bpf_object__find_program_by_name(fault_object, "fault_timer");
	if (!softirq || !timer)
		return 1;
	request.softirq_prog_fd = bpf_program__fd(softirq);
	request.timer_prog_fd = bpf_program__fd(timer);
	if (command(route, EBPFOS_RESTRICTED_BLOCK_ATTACH, &request))
		return 1;
	request.active = 1;
	if (command(route, EBPFOS_RESTRICTED_BLOCK_SWITCH, &request) ||
	    workload(fd, "provider_fault") ||
	    command(route, EBPFOS_RESTRICTED_BLOCK_STATS, &request))
		return 1;
	printf("M3_RESTRICTED_PROVIDER_FAULT mode=%d faults=%llu active=%u native=%llu softirq=%llu timer=%llu\n",
	       mode, request.faults, request.active, request.native_entries,
	       request.softirq_entries, request.timer_entries);
	if (request.faults != 1 || request.active || !request.native_entries ||
	    request.softirq_entries || request.timer_entries ||
	    command(route, EBPFOS_RESTRICTED_BLOCK_DETACH, &request))
		return 1;
	bpf_object__close(fault_object);

	object = bpf_object__open_file("/restricted.bpf.o", NULL);
	if (libbpf_get_error(object) || bpf_object__load(object)) {
		printf("M3_RESTRICTED_VERIFIER_FAIL errno=%d\n", errno);
		return 1;
	}
	softirq = bpf_object__find_program_by_name(object, "ebpfos_softirq_provider");
	timer = bpf_object__find_program_by_name(object, "ebpfos_timer_provider");
	if (!softirq || !timer)
		return 1;
	request.softirq_prog_fd = bpf_program__fd(softirq);
	request.timer_prog_fd = bpf_program__fd(timer);
	printf("M3_RESTRICTED_STOCK_VERIFIER_PASS softirq=%d timer=%d\n",
	       request.softirq_prog_fd, request.timer_prog_fd);
	if (command(route, EBPFOS_RESTRICTED_BLOCK_ATTACH, &request) ||
	    workload(fd, "attached_native") ||
	    command(route, EBPFOS_RESTRICTED_BLOCK_STATS, &request))
		return 1;
	native_before = request.native_entries;
	request.active = 1;
	if (command(route, EBPFOS_RESTRICTED_BLOCK_SWITCH, &request) ||
	    workload(fd, "component") ||
	    command(route, EBPFOS_RESTRICTED_BLOCK_STATS, &request))
		return 1;
	printf("M3_RESTRICTED_TAKEOVER mode=%d native=%llu softirq=%llu timer=%llu softirq_context=%llu hardirq_context=%llu faults=%llu\n",
	       mode, request.native_entries, request.softirq_entries,
	       request.timer_entries, request.softirq_context_entries,
	       request.hardirq_context_entries, request.faults);
	if (request.native_entries != native_before || request.faults ||
	    (mode == 1 && (!request.softirq_entries ||
			   !request.softirq_context_entries)) ||
	    (mode == 2 && (!request.timer_entries ||
			   !request.hardirq_context_entries)))
		return 1;
	request.active = 0;
	if (command(route, EBPFOS_RESTRICTED_BLOCK_SWITCH, &request) ||
	    workload(fd, "return_native") ||
	    command(route, EBPFOS_RESTRICTED_BLOCK_STATS, &request))
		return 1;
	printf("M3_RESTRICTED_RETURN mode=%d native=%llu\n", mode,
	       request.native_entries);
	if (request.native_entries <= native_before ||
	    command(route, EBPFOS_RESTRICTED_BLOCK_DETACH, &request))
		return 1;
	bpf_object__close(object);
	close(route);
	close(fd);
	printf("M3_RESTRICTED_PASS mode=%d\n", mode);
	return 0;
}
