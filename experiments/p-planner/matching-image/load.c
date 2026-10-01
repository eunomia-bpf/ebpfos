// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <sys/utsname.h>
#include <unistd.h>

static char verifier_log[1 << 20];

int main(int argc, char **argv)
{
	static const uint8_t pause_bytes[] = { 0xf3, 0x90, 0x31, 0xc0 };
	struct bpf_object_open_opts opts = { .sz = sizeof(opts) };
	struct bpf_prog_info info = {};
	struct bpf_object *object;
	struct bpf_program *program;
	struct utsname uts;
	union bpf_attr attr = {};
	uint32_t info_len = sizeof(info);
	uint32_t jit_len;
	uint8_t *jited;
	int hits = 0, fd;

	if (argc != 2)
		return 2;
	uname(&uts);
	printf("SOURCE_GUEST %s %s\n", uts.release, uts.version);
	object = bpf_object__open_file(argv[1], &opts);
	if (libbpf_get_error(object)) {
		puts("SOURCE_FAIL open");
		return 1;
	}
	program = bpf_object__find_program_by_name(object, "f_probe_entry");
	if (!program || bpf_program__set_flags(program, BPF_F_SLEEPABLE | (1U << 10))) {
		puts("SOURCE_FAIL program_flags");
		return 1;
	}
	bpf_program__set_log_level(program, 2);
	bpf_program__set_log_buf(program, verifier_log, sizeof(verifier_log));
	if (bpf_object__load(object)) {
		printf("SOURCE_VERIFIER_FAIL\n%s\n", verifier_log);
		return 1;
	}
	fd = bpf_program__fd(program);
	if (bpf_obj_get_info_by_fd(fd, &info, &info_len) || !info.jited_prog_len) {
		puts("SOURCE_FAIL jit_info");
		return 1;
	}
	jit_len = info.jited_prog_len;
	jited = calloc(jit_len, 1);
	if (!jited)
		return 1;
	memset(&info, 0, sizeof(info));
	info.jited_prog_len = jit_len;
	info.jited_prog_insns = (uintptr_t)jited;
	if (bpf_obj_get_info_by_fd(fd, &info, &info_len)) {
		puts("SOURCE_FAIL jit_bytes");
		return 1;
	}
	for (uint32_t i = 0; i + sizeof(pause_bytes) <= jit_len; i++)
		if (!memcmp(jited + i, pause_bytes, sizeof(pause_bytes)))
			hits++;
	free(jited);
	attr.test.prog_fd = fd;
	if (syscall(__NR_bpf, BPF_PROG_TEST_RUN, &attr, sizeof(attr))) {
		puts("SOURCE_FAIL test_run");
		return 1;
	}
	printf("SOURCE_RUN verifier=pass native_pause=%d retval=%u\n",
	       hits, attr.test.retval);
	bpf_object__close(object);
	return hits != 1 || attr.test.retval != 0;
}
