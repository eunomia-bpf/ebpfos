// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_root.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/wait.h>
#include <unistd.h>

#define OBJECT UINT64_C(0x46554e43524f5554)
#define ROLE UINT64_C(0x46554e4350524f56)
#define IRQ_ABI_ID UINT64_C(0x454243414c4c0002)
#define COMPONENT_FLAG (1U << 10)

static char verifier_log[4 * 1024 * 1024];

static int fail(const char *where)
{
	fprintf(stderr, "FUNCTION_ROUTE_FAIL %s errno=%d\n", where, errno);
	return 1;
}

static int activity(void)
{
	int i, status;
	pid_t child;

	for (i = 0; i < 4; i++) {
		child = fork();
		if (child < 0)
			return -1;
		if (!child) {
			volatile unsigned long x = 1;
			unsigned long j;

			for (j = 0; j < 10000000; j++)
				x = x * 1664525 + j;
			_exit(x == 0);
		}
	}
	for (i = 0; i < 4; i++) {
		if (wait(&status) < 0 || !WIFEXITED(status) || WEXITSTATUS(status))
			return -1;
	}
	return 0;
}

int main(int argc, char **argv)
{
	struct ebpfos_ioc_admission_seal seal = {
		.prog_fd = -1, .map_fd = -1, .admission_fd = -1,
	};
	struct ebpfos_ioc_root_publish publish = {
		.version = 1, .object_id = OBJECT,
		.expected_epoch = 0, .target_epoch = 1,
		.role_count = 1, .roles = {{ .role_type = ROLE }},
	};
	struct ebpfos_ioc_function_route route = {
		.symbol = "__accumulate_pelt_segments",
		.object_id = OBJECT, .role_type = ROLE, .enable = 1,
	};
	struct bpf_object *obj;
	struct bpf_program *prog;
	struct bpf_map *map;
	int ctl, err;
	uint64_t fallback_before;

	obj = bpf_object__open_file("/opt/function.o", NULL);
	if (libbpf_get_error(obj))
		return fail("open object");
	bpf_object__for_each_map(map, obj) {
		if (bpf_map__type(map) == (enum bpf_map_type)33 &&
		    !bpf_map__map_extra(map) &&
		    bpf_map__set_map_extra(map, 1ULL << 44))
			return fail("arena map extra");
	}
	prog = bpf_object__next_program(obj, NULL);
	if (!prog || bpf_object__next_program(obj, prog))
		return fail("one program");
	bpf_program__set_log_level(prog, 2);
	bpf_program__set_log_buf(prog, verifier_log, sizeof(verifier_log));
	if (bpf_program__set_flags(prog, COMPONENT_FLAG))
		return fail("component flags");
	err = bpf_object__load(obj);
	if (err) {
		fprintf(stderr, "VERIFIER_LOG_BEGIN\n%s\nVERIFIER_LOG_END\n", verifier_log);
		return fail("stock verifier");
	}
	printf("FUNCTION_ROUTE_ADMITTED program=%s\n", bpf_program__name(prog));
	if (argc == 2 && !strcmp(argv[1], "admit-only")) {
		bpf_object__close(obj);
		return 0;
	}
	ctl = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	if (ctl < 0)
		return fail("control");
	if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &route))
		return fail("enable route");
	if (activity() || ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &route))
		return fail("native fallback");
	fallback_before = route.native_fallbacks;
	if (!fallback_before)
		return fail("no native fallback before publication");
	seal.descriptor.abi_id = IRQ_ABI_ID;
	memcpy(seal.descriptor.magic, EBPFOS_COMPONENT_DESC_V1_MAGIC, 8);
	seal.descriptor.format_version = EBPFOS_ADMISSION_FORMAT_VERSION;
	seal.descriptor.header_size = sizeof(seal.descriptor);
	seal.descriptor.total_size = sizeof(seal.descriptor);
	seal.descriptor.domain = EBPFOS_COMPONENT_DOMAIN_COMPONENT;
	/* This older matching image still checks the call-provider use slot. */
	seal.descriptor.use = 12;
	seal.descriptor.abi_version = 1;
	seal.descriptor.context_size = 12 * sizeof(uint64_t);
	seal.descriptor.prog_type = BPF_PROG_TYPE_RAW_TRACEPOINT;
	seal.prog_fd = bpf_program__fd(prog);
	if (ioctl(ctl, EBPFOS_IOC_ADMISSION_SEAL, &seal))
		return fail("seal");
	publish.roles[0].admission_fd = seal.admission_fd;
	if (ioctl(ctl, EBPFOS_IOC_ROOT_PUBLISH, &publish))
		return fail("publish");
	if (system("/bin/busybox sh -c 'echo EBPFOS | /bin/busybox cat; /bin/busybox cat /hello'"))
		return fail("BusyBox workload");
	if (activity() || ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &route))
		return fail("component calls");
	printf("FUNCTION_ROUTE_STATS compiled=%llu fallback=%llu epoch=%llu provider=%u\n",
		(unsigned long long)route.component_calls,
		(unsigned long long)route.native_fallbacks,
		(unsigned long long)route.last_epoch, route.last_provider_id);
	if (!route.component_calls || route.last_epoch != 1 ||
	    !route.last_provider_id)
		return fail("no compiled execution");
	route.enable = 0;
	if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &route))
		return fail("disable route and drain");
	printf("FUNCTION_ROUTE_PASS compiled=%llu native_fallback=%llu\n",
		(unsigned long long)route.component_calls,
		(unsigned long long)fallback_before);
	close(seal.admission_fd);
	close(ctl);
	bpf_object__close(obj);
	return 0;
}
