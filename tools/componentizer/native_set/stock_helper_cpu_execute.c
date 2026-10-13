// SPDX-License-Identifier: GPL-2.0-only
// Read-only differential: compiler-emitted helper versus native Linux getcpu.
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/syscall.h>
#include <unistd.h>

int main(int argc, char **argv)
{
	if (argc != 3)
		return 2;
	size_t capacity = 8 * 1024 * 1024;
	char *log = calloc(1, capacity);
	if (!log)
		return 2;
	LIBBPF_OPTS(bpf_object_open_opts, opts,
		.kernel_log_buf = log, .kernel_log_size = capacity, .kernel_log_level = 2);
	struct bpf_object *object = bpf_object__open_file(argv[1], &opts);
	if (libbpf_get_error(object))
		return 3;
	struct bpf_program *program = bpf_object__find_program_by_name(object, "read_value");
	if (!program || bpf_program__set_flags(program, BPF_F_SLEEPABLE))
		return 4;
	int rc = bpf_object__load(object);
	FILE *output = fopen(argv[2], "w");
	if (!output)
		return 5;
	fputs(log, output);
	fclose(output);
	if (rc)
		return 6;
	printf("cpu,iteration,native_before,compiled,native_after,pass\n");
	unsigned failures = 0;
	for (unsigned cpu = 0; cpu < 4; cpu++) {
		cpu_set_t mask;
		CPU_ZERO(&mask);
		CPU_SET(cpu, &mask);
		if (sched_setaffinity(0, sizeof(mask), &mask))
			return 7;
		for (unsigned iteration = 0; iteration < 64; iteration++) {
			unsigned before, after;
			if (syscall(SYS_getcpu, &before, NULL, NULL))
				return 8;
			LIBBPF_OPTS(bpf_test_run_opts, run);
			rc = bpf_prog_test_run_opts(bpf_program__fd(program), &run);
			if (syscall(SYS_getcpu, &after, NULL, NULL))
				return 8;
			int pass = !rc && before == cpu && after == cpu && run.retval == cpu;
			failures += !pass;
			printf("%u,%u,%u,%u,%u,%d\n", cpu, iteration, before, run.retval, after, pass);
		}
	}
	bpf_object__close(object);
	free(log);
	return failures ? 1 : 0;
}
