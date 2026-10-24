// SPDX-License-Identifier: GPL-2.0-only
// Read-only differential: emitted CPU/task helpers versus getcpu/getpid.
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

int main(int argc, char **argv)
{
	int pid = argc == 4 && !strcmp(argv[1], "--pid");
	int native = argc == 3 && !strcmp(argv[1], "--native-pid");
	if (argc != 3 && !pid)
		return 2;
	size_t capacity = 8 * 1024 * 1024;
	char *log = calloc(1, capacity);
	if (!log)
		return 2;
	LIBBPF_OPTS(bpf_object_open_opts, opts,
		.kernel_log_buf = log, .kernel_log_size = capacity, .kernel_log_level = 2);
	struct bpf_object *object = native ? NULL : bpf_object__open_file(argv[pid ? 2 : 1], &opts);
	if (!native && libbpf_get_error(object))
		return 3;
	struct bpf_program *program = native ? NULL : bpf_object__find_program_by_name(object, "read_value");
	if (!native && (!program || bpf_program__set_flags(program, BPF_F_SLEEPABLE)))
		return 4;
	int rc = native ? 0 : bpf_object__load(object);
	FILE *output = native ? NULL : fopen(argv[pid ? 3 : 2], "w");
	if (!native) {
		if (!output)
			return 5;
		fputs(log, output);
		fclose(output);
	}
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
			if (pid || native) before = getpid();
			else if (syscall(SYS_getcpu, &before, NULL, NULL))
				return 8;
			LIBBPF_OPTS(bpf_test_run_opts, run);
			if (native) run.retval = before;
			else rc = bpf_prog_test_run_opts(bpf_program__fd(program), &run);
			if (pid || native) after = getpid();
			else if (syscall(SYS_getcpu, &after, NULL, NULL))
				return 8;
			int pass = !rc && before == after && run.retval == before &&
				((pid || native) || before == cpu);
			failures += !pass;
			printf("%u,%u,%u,%u,%u,%d\n", cpu, iteration, before, run.retval, after, pass);
		}
	}
	bpf_object__close(object);
	free(log);
	return failures ? 1 : 0;
}
