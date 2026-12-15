// SPDX-License-Identifier: GPL-2.0-only
#include <err.h>
#include <errno.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

int main(void)
{
	unsigned int id = 0, found = 0;

	for (;;) {
		union bpf_attr attr = { .start_id = id };
		if (syscall(SYS_bpf, BPF_PROG_GET_NEXT_ID, &attr, sizeof(attr))) {
			if (errno == ENOENT)
				break;
			err(1, "next program");
		}
		id = attr.next_id;
		attr = (union bpf_attr){ .prog_id = id };
		int fd = syscall(SYS_bpf, BPF_PROG_GET_FD_BY_ID, &attr, sizeof(attr));
		if (fd < 0)
			err(1, "program fd");

		unsigned char code[4096];
		unsigned long long address = 0;
		struct bpf_prog_info info = {
			.jited_prog_insns = (uintptr_t)code, .jited_prog_len = sizeof(code),
			.nr_jited_ksyms = 1, .jited_ksyms = (uintptr_t)&address,
		};
		attr = (union bpf_attr){ .info = { .bpf_fd = fd, .info_len = sizeof(info),
						  .info = (uintptr_t)&info } };
		if (syscall(SYS_bpf, BPF_OBJ_GET_INFO_BY_FD, &attr, sizeof(attr)))
			err(1, "program info");
		close(fd);
		fprintf(stderr, "%u %s %llx %u %u\n", id, info.name, address,
			info.jited_prog_len, info.verified_insns);
		if (strcmp(info.name, "ext4_es_is_dela"))
			continue;
		if (found++ || !info.verified_insns || info.jited_prog_len > sizeof(code) ||
		    !address || !info.jited_prog_len)
			return 1;
		/* Check the status load and shift before sampling the load at +51. */
		static const unsigned char load[] = { 0x48, 0x8b, 0x47, 0x20, 0x48, 0xc1, 0xe8, 0x3d };
		if (info.jited_prog_len < 51 + sizeof(load) || memcmp(code + 51, load, sizeof(load)))
			errx(1, "unexpected delayed reader body");
		if (fwrite(code, 1, info.jited_prog_len, stdout) != info.jited_prog_len)
			return 1;
	}
	return found != 1;
}
