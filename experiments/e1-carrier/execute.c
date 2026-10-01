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

static void descriptor_init(struct ebpfos_component_desc_v1 *d,
			    const struct ebpfos_ioc_policy_status *policy,
			    const struct ebpfos_policy_record_v1 *record,
			    uint32_t insns)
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
	memcpy(d->realm_id, policy->realm_id, sizeof(d->realm_id));
	d->policy_generation = policy->generation;
	memcpy(d->policy_record_digest, policy->policy_record_digest, 32);
	memcpy(d->host_policy_sha256, record->host_policy_sha256, 32);
	d->component_id[0] = 0xe1;
	d->component_version = 1;
	d->provider_type_id = E1_ROLE;
	d->transition_id = 1;
	d->predecessor_policy_generation = 1;
	d->predecessor_policy_digest[0] = 1;
	d->predecessor_content_digest[0] = 1;
	d->contract_sha256[0] = 1;
	d->interface_sha256[0] = 1;
	d->authority_sha256[0] = 1;
	d->abstract_schema_sha256[0] = 1;
	d->concrete_schema_sha256[0] = 1;
	d->abi_id = 0x454243414c4c0001ULL;
	d->abi_version = 1;
	d->context_size = 304;
	d->runtime_schema_u64 = E1_ROLE;
	d->prog_type = BPF_PROG_TYPE_SYSCALL;
	d->semantic_prog_flags = BPF_F_SLEEPABLE | (1U << 10);
	d->exact_insn_count = insns;
	d->max_verified_insns = 1000000;
	d->max_stack_depth = 512;
	d->max_ctx_offset = 304;
	d->resource_count = 1;
	d->max_call_bytes = 304;
	d->resource.kind = EBPFOS_RESOURCE_MAP;
	d->resource.map_type = E1_ARENA_TYPE;
	d->resource.max_entries = 64;
	d->resource.map_flags = BPF_F_MMAPABLE;
	d->resource.map_extra = E1_BASE;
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
	struct ebpfos_ioc_policy_status policy = {};
	struct ebpfos_policy_record_v1 record;
	struct bpf_object *object;
	struct bpf_program *program;
	struct bpf_map *map;
	int control, route_fd, policy_fd, arena_fd;

	control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	if (control < 0 || ioctl(control, EBPFOS_IOC_POLICY_STATUS, &policy))
		return fail("policy status");
	policy_fd = open("/policy.bin", O_RDONLY | O_CLOEXEC);
	if (policy_fd < 0 || read(policy_fd, &record, sizeof(record)) != sizeof(record))
		return fail("policy record");
	close(policy_fd);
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
	descriptor_init(&admission.descriptor, &policy, &record,
			(uint32_t)bpf_program__insn_cnt(program));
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
