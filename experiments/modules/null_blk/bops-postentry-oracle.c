// SPDX-License-Identifier: MIT
/* A diagnostic provider fault must not replay a bio to its native driver. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_bops_route.h>
#include <linux/ebpfos_root.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include "ebpfos-elf.h"

static char verifier_log[256 * 1024];

static int publish(int control, uint64_t handle, uint64_t role)
{
	struct ebpfos_ioc_admission_seal seal = {
		.map_fd = -1, .admission_fd = -1,
	};
	struct ebpfos_verifier_diagnostic diagnostic = {
		.log = verifier_log, .log_capacity = sizeof(verifier_log),
	};
	struct ebpfos_program_load_opts options = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
		.map_fd = -1, .diagnostic = &diagnostic,
	};
	struct ebpfos_ioc_root_publish root = {
		.version = 1, .object_id = handle, .target_epoch = 1,
		.role_count = 1, .roles = {{.role_type = role}},
	};
	int descriptor;

	seal.prog_fd = ebpfos_load_program("/opt/m3/provider.bpf.o",
		"syscall/ebpfos_component_call", &options);
	if (seal.prog_fd < 0) {
		printf("M3_BOPS_VERIFIER_FAIL errno=%d\n%s\n", errno, verifier_log);
		return -1;
	}
	puts("M3_BOPS_VERIFIER_PASS");
	descriptor = open("/opt/m3/provider.descriptor.bin", O_RDONLY);
	if (descriptor < 0 ||
	    read(descriptor, &seal.descriptor, sizeof(seal.descriptor)) !=
		(int)sizeof(seal.descriptor) ||
	    ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &seal)) {
		perror("admission");
		return -1;
	}
	close(descriptor);
	root.roles[0].admission_fd = seal.admission_fd;
	if (ioctl(control, EBPFOS_IOC_ROOT_PUBLISH, &root)) {
		perror("publish");
		return -1;
	}
	return 0;
}

static int switch_route(int route, struct ebpfos_bops_route_request *request,
			unsigned int flags)
{
	if (ioctl(route, EBPFOS_BOPS_ROUTE_IOC_QUIESCE, request))
		return -1;
	request->flags = flags;
	if (ioctl(route, EBPFOS_BOPS_ROUTE_IOC_SWITCH, request))
		return -1;
	return ioctl(route, EBPFOS_BOPS_ROUTE_IOC_RESUME, request);
}

int main(void)
{
	struct ebpfos_bops_route_request request = {
		.handle = UINT64_C(0xe4000301), .role = UINT64_C(0xe4000302),
	};
	int fd = open("/dev/ram0", O_RDWR | O_DIRECT);
	int route = open("/dev/ebpfos-block-route", O_RDWR);
	int control = open("/dev/ebpfos", O_RDWR);
	uint64_t native_before, faults_before;
	unsigned char *page;
	ssize_t result;
	int saved_errno;

	if (fd < 0 || route < 0 || control < 0 ||
	    posix_memalign((void **)&page, 4096, 4096))
		return 1;
	request.fd = fd;
	memset(page, 0x5a, 4096);
	if (ioctl(route, EBPFOS_BOPS_ROUTE_IOC_ATTACH, &request) ||
	    pwrite(fd, page, 4096, 0) != 4096 ||
	    switch_route(route, &request, EBPFOS_BOPS_ROUTE_F_COMPONENT) ||
	    pwrite(fd, page, 4096, 0) != 4096 ||
	    ioctl(route, EBPFOS_BOPS_ROUTE_IOC_STATS, &request) ||
	    request.faults != 1)
		return 1;
	printf("M3_BOPS_ABSENT_FALLBACK faults=%llu\n",
	       (unsigned long long)request.faults);
	if (publish(control, request.handle, request.role) ||
	    switch_route(route, &request, EBPFOS_BOPS_ROUTE_F_COMPONENT) ||
	    ioctl(route, EBPFOS_BOPS_ROUTE_IOC_STATS, &request))
		return 1;
	native_before = request.linux_entries;
	faults_before = request.faults;
	memset(page, 0x39, 4096);
	errno = 0;
	result = pwrite(fd, page, 4096, 0);
	saved_errno = errno;
	if (ioctl(route, EBPFOS_BOPS_ROUTE_IOC_STATS, &request))
		return 1;
	printf("M3_BOPS_POSTENTRY_FAULT result=%zd errno=%d faults_added=%llu native_added=%llu component_entries=%llu\n",
	       result, saved_errno,
	       (unsigned long long)(request.faults - faults_before),
	       (unsigned long long)(request.linux_entries - native_before),
	       (unsigned long long)request.component_entries);
	if (result != -1 || saved_errno != EIO ||
	    request.faults != faults_before + 1 ||
	    request.linux_entries != native_before || request.component_entries)
		return 1;
	if (pread(fd, page, 4096, 0) != 4096)
		return 1;
	for (int i = 0; i < 4096; i++)
		if (page[i] != 0x5a)
			return 1;
	if (switch_route(route, &request, 0) ||
	    ioctl(route, EBPFOS_BOPS_ROUTE_IOC_DETACH, &request))
		return 1;
	puts("M3_BOPS_POSTENTRY_PASS");
	return 0;
}
