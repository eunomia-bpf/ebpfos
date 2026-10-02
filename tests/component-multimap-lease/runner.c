// SPDX-License-Identifier: MIT
#define _GNU_SOURCE
#include "ebpfos-elf.h"
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_root.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>

#define OBJECT UINT64_C(0x4d554c54494d4150)
#define ROLE UINT64_C(0x4d4150524f4c4501)
#define COMPONENT_CALL_ABI_ID UINT64_C(0x454243414c4c0001)

struct frame {
	uint32_t version, flags;
	uint64_t method_id, object_id, epoch;
	uint32_t input_size, output_capacity;
	unsigned char input[128];
	int32_t status; uint32_t output_size;
	unsigned char output[128];
};

static int fail(const char *name)
{
	fprintf(stderr, "MULTIMAP_LEASE_FAIL %s errno=%d\n", name, errno);
	return 1;
}

int main(void)
{
	int control = -1, map_a = -1, map_b = -1, prog = -1, fds[2];
	uint32_t key = 0;
	uint64_t a = 3, b = 5, sum = 0;
	struct ebpfos_map_relocation relocations[2];
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
	};
	struct ebpfos_ioc_admission_seal seal = { .map_fd = -1, .admission_fd = -1 };
	struct ebpfos_ioc_root_publish publish = {
		.version = 1, .object_id = OBJECT, .target_epoch = 7,
		.flags = UINT32_MAX,
		.role_count = 1, .roles = {{ .role_type = ROLE }},
	};
	struct frame frame = { .version = 1, .object_id = OBJECT,
		.output_capacity = 8 };
	union bpf_attr test = {};
	pid_t child;
	int child_status;
	int result = 1;

	control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	map_a = ebpfos_create_array_map(4, 8, 1, 0);
	map_b = ebpfos_create_array_map(4, 8, 1, 0);
	if (control < 0 || map_a < 0 || map_b < 0 ||
	    ebpfos_map_update(map_a, &key, &a, BPF_ANY) ||
	    ebpfos_map_update(map_b, &key, &b, BPF_ANY))
		return fail("map setup");
	fds[0] = map_a;
	fds[1] = map_b;
	relocations[0] = (struct ebpfos_map_relocation){ "state_a", map_a };
	relocations[1] = (struct ebpfos_map_relocation){ "state_b", map_b };
	opts.maps = relocations;
	opts.map_count = 2;
	prog = ebpfos_load_program("/opt/multimap/provider.bpf.o",
		"syscall/multimap", &opts);
	if (prog < 0)
		return fail("provider load");
	/* The ioctl size fixes the descriptor layout; envelope slots are unused. */
	/* Legacy domain and use metadata are not admission requirements. */
	/* These declarations are metadata, not a second admission policy. */
	seal.descriptor.reserved_flags = UINT32_MAX;
	memset(seal.descriptor.reserved_header, 1,
	       sizeof(seal.descriptor.reserved_header));
	seal.descriptor.reserved_payload[0] = 1;
	seal.descriptor.abi_id = COMPONENT_CALL_ABI_ID;
	seal.descriptor.abi_version = 1;
	seal.descriptor.context_size = sizeof(frame);
	seal.descriptor.prog_type = BPF_PROG_TYPE_SYSCALL;
	seal.prog_fd = prog;
	seal.map_count = 1;
	seal.map_fds = (uintptr_t)fds;
	if (!ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &seal))
		return fail("missing map accepted");
	seal.map_count = 2;
	fds[1] = map_a;
	if (!ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &seal))
		return fail("duplicate map accepted");
	fds[1] = map_b;
	/* Counted-map mode ignores the legacy FD and reserved request flags. */
	seal.map_fd = map_a;
	seal.flags = UINT32_MAX;
	if (ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &seal))
		return fail("two-map seal");
	if (seal.grant_id)
		return fail("obsolete grant ID");
	publish.roles[0].admission_fd = seal.admission_fd;
	child = fork();
	if (child < 0)
		return fail("fork");
	if (!child) {
		struct ebpfos_ioc_admission_info info = {
			.admission_fd = seal.admission_fd,
		};
		struct ebpfos_ioc_admission_runtime_info runtime = {
			.admission_fd = seal.admission_fd,
		};
		struct ebpfos_ioc_root_quiesce quiesce = {
			.object_id = OBJECT,
		};

		if (setuid(65534) || geteuid() != 65534 ||
		    ioctl(control, EBPFOS_IOC_ADMISSION_INFO, &info) ||
		    ioctl(control, EBPFOS_IOC_ADMISSION_RUNTIME_INFO, &runtime) ||
		    info.prog_id != seal.prog_id ||
		    runtime.prog_id != seal.prog_id ||
		    runtime.version != EBPFOS_ADMISSION_RUNTIME_INFO_VERSION ||
		    ioctl(control, EBPFOS_IOC_ROOT_QUIESCE, &quiesce) != -1 ||
		    errno != EPERM ||
		    ioctl(control, EBPFOS_IOC_ROOT_RESUME) != -1 ||
		    errno != EPERM ||
		    ioctl(control, EBPFOS_IOC_ROOT_PUBLISH, &publish) != -1 ||
		    errno != EPERM)
			_exit(1);
		_exit(0);
	}
	if (waitpid(child, &child_status, 0) != child ||
	    !WIFEXITED(child_status) || WEXITSTATUS(child_status))
		return fail("unprivileged control permissions");
	if (ioctl(control, EBPFOS_IOC_ROOT_PUBLISH, &publish))
		return fail("publish");
	if (!ebpfos_map_update(map_a, &key, &a, BPF_ANY) ||
	    !ebpfos_map_update(map_b, &key, &b, BPF_ANY))
		return fail("external write accepted");
	test.test.prog_fd = prog;
	test.test.ctx_in = (uintptr_t)&frame;
	test.test.ctx_size_in = sizeof(frame);
	if (syscall(__NR_bpf, BPF_PROG_TEST_RUN, &test, sizeof(test)))
		return fail("test run");
	memcpy(&sum, frame.output, sizeof(sum));
	if (test.test.retval || frame.output_size != 8 || sum != 8 ||
	    ebpfos_map_lookup(map_a, &key, &a) ||
	    ebpfos_map_lookup(map_b, &key, &b) || a != 4 || b != 6)
		return fail("state and output");
	printf("COMPONENT_MULTIMAP_LEASE_PASS maps=2 sum=%llu state=%llu,%llu epoch=7 missing_rejected=1 duplicate_rejected=1 metadata_ignored=1\n",
	       (unsigned long long)sum, (unsigned long long)a,
	       (unsigned long long)b);
	result = 0;
	close(seal.admission_fd);
	close(prog);
	close(map_a);
	close(map_b);
	close(control);
	return result;
}
