// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <sys/utsname.h>
#include <unistd.h>

static char verifier_log[1 << 20];

int main(int argc, char **argv)
{
	struct bpf_object *object;
	struct bpf_program *program;
	struct bpf_prog_info info = {};
	union bpf_attr run = {};
	struct utsname uts;
	__u32 info_len = sizeof(info);
	int err;

	if (argc != 2)
		return 2;
	uname(&uts);
	printf("FRAME_GUEST kernel=%s\n", uts.release);
	object = bpf_object__open_file(argv[1], NULL);
	if (libbpf_get_error(object)) {
		puts("FRAME_FAIL open");
		return 1;
	}
	program = bpf_object__find_program_by_name(object, "entry");
	if (!program) {
		puts("FRAME_FAIL find_program");
		return 1;
	}
	if (bpf_program__set_flags(program, BPF_F_SLEEPABLE)) {
		puts("FRAME_FAIL program_flags");
		return 1;
	}
	bpf_program__set_log_level(program, 2);
	bpf_program__set_log_buf(program, verifier_log, sizeof(verifier_log));
	err = bpf_object__load(object);
	if (err) {
		printf("FRAME_VERIFIER_FAIL err=%d\n%s\n", err, verifier_log);
		return 1;
	}
	err = bpf_obj_get_info_by_fd(bpf_program__fd(program), &info, &info_len);
	if (err) {
		puts("FRAME_FAIL info");
		return 1;
	}
	run.test.prog_fd = bpf_program__fd(program);
	err = syscall(__NR_bpf, BPF_PROG_TEST_RUN, &run, sizeof(run));
	printf("FRAME_RUN err=%d retval=%u jited_len=%u verified_insns=%u\n",
	       err, run.test.retval, info.jited_prog_len, info.verified_insns);
	bpf_object__close(object);
	return err || run.test.retval != 68 || !info.jited_prog_len;
}
