// SPDX-License-Identifier: GPL-2.0
/* Guest loader for admission and optional BPF_PROG_TEST_RUN. */
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

static char verifier_log[4 * 1024 * 1024];

static int print_libbpf(enum libbpf_print_level level, const char *format,
			va_list args)
{
	if (level == LIBBPF_DEBUG)
		return 0;
	return vfprintf(stderr, format, args);
}

int main(int argc, char **argv)
{
	struct bpf_object *object;
	struct bpf_program *program;
	struct bpf_map *arena;
	struct bpf_test_run_opts test = { .sz = sizeof(test) };
	int error;

	if (argc < 2 || argc > 3 || (argc == 3 && strcmp(argv[2], "--run")))
		return 2;
	libbpf_set_print(print_libbpf);
	object = bpf_object__open_file(argv[1], NULL);
	error = libbpf_get_error(object);
	if (error) {
		printf("OPEN_FAIL %d\n", error);
		return 1;
	}
	arena = bpf_object__find_map_by_name(object, "arena");
	if (arena)
		bpf_map__set_map_extra(arena, 1ULL << 44);
	bpf_object__for_each_program(program, object) {
		bpf_program__set_log_level(program, 1);
		bpf_program__set_log_buf(program, verifier_log, sizeof(verifier_log));
	}
	error = bpf_object__load(object);
	printf("VERIFIER_LOG_BEGIN\n%s\nVERIFIER_LOG_END\n", verifier_log);
	printf("LOAD_RESULT %d\n", error);
	if (!error && argc == 3) {
		program = bpf_object__next_program(object, NULL);
		if (!program)
			error = -2;
		else
			error = bpf_prog_test_run_opts(bpf_program__fd(program), &test);
		printf("TEST_RESULT %d RETVAL %u\n", error, test.retval);
		if (!error && test.retval)
			error = -1;
	}
	bpf_object__close(object);
	return error ? 1 : 0;
}
