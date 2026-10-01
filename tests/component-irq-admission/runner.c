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
#include <unistd.h>

#define OBJECT UINT64_C(0x49525141444d4954)
#define ROLE UINT64_C(0x49525150524f5601)
#define IRQ_ABI_ID UINT64_C(0x454243414c4c0002)

static int fail(const char *step)
{
	fprintf(stderr, "COMPONENT_IRQ_ADMISSION_FAIL %s errno=%d\n", step, errno);
	return 1;
}

int main(int argc, char **argv)
{
	int replace = argc == 2 && !strcmp(argv[1], "replace");
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_RAW_TRACEPOINT,
		.prog_flags = EBPFOS_BPF_F_COMPONENT,
	};
	struct ebpfos_ioc_admission_seal seal = { .map_fd = -1, .admission_fd = -1 };
	struct ebpfos_ioc_root_publish publish = {
		.version = 1, .object_id = OBJECT,
		.expected_epoch = replace ? 1 : 0,
		.target_epoch = replace ? 2 : 1,
		.role_count = 1, .roles = {{ .role_type = ROLE }},
	};
	int control, prog;

	if (argc > 2 || (argc == 2 && !replace))
		return fail("arguments");
	control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	if (control < 0)
		return fail("control");
	if (!replace) {
		prog = ebpfos_load_program("/opt/irq/provider.bpf.o",
			"raw_tracepoint/irq_bad", &opts);
		if (prog >= 0)
			return fail("context write accepted");
	}
	prog = ebpfos_load_program("/opt/irq/provider.bpf.o",
		replace ? "raw_tracepoint/irq_provider_v2" :
			"raw_tracepoint/irq_provider", &opts);
	if (prog < 0)
		return fail("provider load");
	memcpy(seal.descriptor.magic, EBPFOS_COMPONENT_DESC_V1_MAGIC, 8);
	seal.descriptor.format_version = EBPFOS_ADMISSION_FORMAT_VERSION;
	seal.descriptor.header_size = sizeof(seal.descriptor);
	seal.descriptor.total_size = sizeof(seal.descriptor);
	seal.descriptor.domain = EBPFOS_COMPONENT_DOMAIN_COMPONENT;
	seal.descriptor.use = 12;
	seal.descriptor.abi_id = IRQ_ABI_ID;
	seal.descriptor.abi_version = 1;
	seal.descriptor.context_size = 12 * sizeof(uint64_t);
	seal.descriptor.prog_type = BPF_PROG_TYPE_RAW_TRACEPOINT;
	seal.prog_fd = prog;
	if (!replace) {
		seal.descriptor.abi_id--;
		if (!ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &seal))
			return fail("wrong ABI accepted");
		seal.descriptor.abi_id = IRQ_ABI_ID;
	}
	if (ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &seal))
		return fail("seal");
	publish.roles[0].admission_fd = seal.admission_fd;
	if (ioctl(control, EBPFOS_IOC_ROOT_PUBLISH, &publish))
		return fail("publish");
	if (replace)
		printf("COMPONENT_IRQ_REPLACE_PASS epoch=2\n");
	else
		printf("COMPONENT_IRQ_ADMISSION_PASS load=1 seal=1 publish=1 context_write_rejected=1 wrong_abi_rejected=1\n");
	close(seal.admission_fd);
	close(prog);
	close(control);
	return 0;
}
