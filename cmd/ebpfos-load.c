// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include "ebpfos_uapi.h"

#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <unistd.h>

static uint64_t parse_u64(const char *text)
{
	char *end = NULL;
	unsigned long long value;

	errno = 0;
	value = strtoull(text, &end, 0);
	if (errno || !end || *end) {
		fprintf(stderr, "invalid integer: %s\n", text);
		exit(2);
	}
	return (uint64_t)value;
}

int main(int argc, char **argv)
{
	struct ebpfos_ioc_set_hook hook = { .prog_fd = -1 };
	struct ebpfos_ioc_commit commit = { 0 };
	const char *device = getenv("EBPFOS_DEVICE");
	int control = -1;
	int program = -1;
	int result = 1;

	if (argc != 5) {
		fprintf(stderr, "usage: %s OBJECT SECTION HOOK_ID ABI_HASH\n",
			argv[0]);
		return 2;
	}
	if (!device)
		device = "/dev/ebpfos";
	hook.hook_id = (uint32_t)parse_u64(argv[3]);
	hook.abi_hash = parse_u64(argv[4]);
	if (hook.hook_id >= EBPFOS_HOOK_MAX)
		return 2;
	program = ebpfos_load_raw_program(argv[1], argv[2]);
	if (program < 0)
		goto out;
	control = open(device, O_RDWR | O_CLOEXEC);
	if (control < 0) {
		perror(device);
		goto out;
	}
	hook.prog_fd = program;
	if (ioctl(control, EBPFOS_IOC_BEGIN) ||
	    ioctl(control, EBPFOS_IOC_SET_HOOK, &hook) ||
	    ioctl(control, EBPFOS_IOC_COMMIT, &commit)) {
		perror("eBPFOS install transaction");
		(void)ioctl(control, EBPFOS_IOC_ABORT);
		goto out;
	}
	printf("installed object=%s section=%s hook=%u generation=%llu\n",
	       argv[1], argv[2], hook.hook_id,
	       (unsigned long long)commit.new_generation);
	result = 0;
out:
	if (control >= 0)
		close(control);
	if (program >= 0)
		close(program);
	return result;
}
