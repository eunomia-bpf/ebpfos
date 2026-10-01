// SPDX-License-Identifier: GPL-2.0
/* Seal, publish and route one persistent arena pipe in the KVM guest. */
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_fops_route.h>
#include <linux/ebpfos_root.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include "execute.h"

#define E1_ARENA_TYPE 33
#define E1_BASE (1ULL << 44)
#define E1_HANDLE 0xe1000001ULL
#define E1_ROLE 0xe1000002ULL

static int fail(const char *step)
{
	fprintf(stderr, "E1_EXECUTE_FAIL %s errno=%d\n", step, errno);
	return 1;
}

static int route(int control, int fd, unsigned long command, uint32_t flags)
{
	struct ebpfos_fops_route_request request = {
		.fd = fd, .flags = flags, .handle = E1_HANDLE, .role = E1_ROLE,
	};
	return ioctl(control, command, &request);
}

static void descriptor_init(struct ebpfos_component_desc_v1 *d)
{
	memset(d, 0, sizeof(*d));
	memcpy(d->magic, EBPFOS_COMPONENT_DESC_V1_MAGIC, 8);
	d->format_version = EBPFOS_ADMISSION_FORMAT_VERSION;
	d->header_size = sizeof(*d);
	d->total_size = sizeof(*d);
	d->flags = EBPFOS_COMPONENT_F_TEST_ONLY;
	d->domain = EBPFOS_COMPONENT_DOMAIN_COMPONENT;
	d->use = 12; /* EBPFOS_COMPONENT_USE_CALL_PROVIDER */
	d->code_format = EBPFOS_COMPONENT_CODE_BPF_ELF;
	d->verifier_profile = EBPFOS_VERIFIER_PROFILE_COMPONENT_CALL;
	d->abi_id = 0x454243414c4c0001ULL;
	d->abi_version = 1;
	d->context_size = 304;
	d->prog_type = BPF_PROG_TYPE_SYSCALL;
}

int e1_start(int ends[2])
{
	struct bpf_map_create_opts create = {
		.sz = sizeof(create), .map_flags = BPF_F_MMAPABLE,
		.map_extra = E1_BASE,
	};
	struct ebpfos_ioc_admission_seal admission = {
		.map_fd = -1, .admission_fd = -1,
	};
	struct ebpfos_ioc_root_publish publish = {
		.version = 1, .object_id = E1_HANDLE,
		.target_epoch = 1, .role_count = 1,
	};
	struct bpf_object *object;
	struct bpf_program *program;
	struct bpf_map *map;
	int control, route_fd, arena_fd;

	control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	if (control < 0)
		return fail("control open");
	object = bpf_object__open_file("/component.o", NULL);
	if (libbpf_get_error(object))
		return fail("object open");
	map = bpf_object__find_map_by_name(object, "arena");
	program = bpf_object__find_program_by_name(object, "e1_pipe_component");
	if (!map || !program || bpf_map__set_map_extra(map, E1_BASE) ||
	    bpf_program__set_flags(program, BPF_F_SLEEPABLE | (1U << 10)))
		return fail("object setup");
	arena_fd = bpf_map_create(E1_ARENA_TYPE, "e1_arena", 0, 0, 64, &create);
	if (arena_fd < 0 || bpf_map__reuse_fd(map, arena_fd))
		return fail("arena reuse");
	close(arena_fd);
	if (bpf_object__load(object))
		return fail("provider load");
	fprintf(stderr, "E1_PROVIDER_LOAD_PASS insns=%zu\n",
		bpf_program__insn_cnt(program));
	if (bpf_program__insn_cnt(program) > 1000000)
		return fail("instruction count");
	admission.prog_fd = bpf_program__fd(program);
	admission.map_fd = bpf_map__fd(map);
	descriptor_init(&admission.descriptor);
	if (ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &admission))
		return fail("seal");
	fprintf(stderr, "E1_SEAL_PASS admission=%d\n", admission.admission_fd);
	publish.roles[0].admission_fd = admission.admission_fd;
	publish.roles[0].role_type = E1_ROLE;
	if (ioctl(control, EBPFOS_IOC_ROOT_PUBLISH, &publish))
		return fail("publish");
	fputs("E1_PUBLISH_PASS\n", stderr);
	if (pipe2(ends, O_NONBLOCK))
		return fail("pipe2");
	route_fd = open("/dev/ebpfos-route", O_RDWR | O_CLOEXEC);
	if (route_fd < 0)
		return fail("route open");
	for (int i = 0; i < 2; i++) {
		if (route(route_fd, ends[i], EBPFOS_FOPS_ROUTE_IOC_ATTACH,
			  EBPFOS_FOPS_ROUTE_F_EXTENDED) ||
		    route(route_fd, ends[i], EBPFOS_FOPS_ROUTE_IOC_QUIESCE, 0) ||
		    route(route_fd, ends[i], EBPFOS_FOPS_ROUTE_IOC_SWITCH,
			  EBPFOS_FOPS_ROUTE_F_COMPONENT) ||
		    route(route_fd, ends[i], EBPFOS_FOPS_ROUTE_IOC_RESUME, 0))
			return fail(i ? "write route" : "read route");
	}
	return 0;
}

#ifndef E1_ADAPTER_ONLY
int main(void)
{
	int ends[2];
	char data[6] = {};
	ssize_t written, received;

	if (e1_start(ends))
		return 1;
	written = write(ends[1], "hello", 5);
	printf("E1_WRITE ret=%zd errno=%d\n", written, written < 0 ? errno : 0);
	received = read(ends[0], data, 5);
	printf("E1_READ ret=%zd errno=%d data=%.*s\n", received,
	       received < 0 ? errno : 0, received > 0 ? (int)received : 0, data);
	if (written != 5 || received != 5 || memcmp(data, "hello", 5))
		return fail("pipe bytes");
	puts("E1_EXECUTE_PASS");
	return 0;
}
#endif
