// SPDX-License-Identifier: GPL-2.0-only
/* Compare component and ordinary syscall admission on the same kfunc. */
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <stdio.h>
#include <string.h>

static char verifier_log[1 << 20];

static int load(const char *path, __u32 flags)
{
	struct bpf_object *object = bpf_object__open_file(path, NULL);
	struct bpf_program *program;
	int error;
	if (libbpf_get_error(object)) {
		printf("KFUNC_OPEN result=%ld\n", libbpf_get_error(object));
		return -1;
	}
	program = bpf_object__next_program(object, NULL);
	if (!program || bpf_object__next_program(object, program)) {
		bpf_object__close(object);
		return -2;
	}
	bpf_program__set_log_level(program, 2);
	bpf_program__set_log_buf(program, verifier_log, sizeof(verifier_log));
	if (bpf_program__set_flags(program, flags)) {
		bpf_object__close(object);
		return -3;
	}
	error = bpf_object__load(object);
	printf("KFUNC_LOAD flags=%u result=%d\n", flags, error);
	if (error) printf("VERIFIER_LOG %s\n", verifier_log);
	bpf_object__close(object);
	return error;
}

int main(int argc, char **argv)
{
	int tracing = argc == 3 && !strcmp(argv[1], "--tracing");
	__u32 flags = tracing ? 0 : BPF_F_SLEEPABLE;
	const char *path = tracing ? argv[2] : argv[1];
	int denied, admitted;
	if (argc != (tracing ? 3 : 2)) return 2;
	denied = load(path, flags);
	admitted = load(path, flags | BPF_F_EBPFOS_COMPONENT);
	return denied < 0 && admitted == 0 ? 0 : 1;
}
