// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <linux/capability.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include "observe.h"

static char log_buffer[1 << 20];
static int expect_protocol;
static int no_admin;

static long long now(void)
{
	struct timespec t;
	clock_gettime(CLOCK_MONOTONIC, &t);
	return (long long)t.tv_sec * 1000000000 + t.tv_nsec;
}
static void cpu_pid(pid_t pid, unsigned id)
{
	cpu_set_t set;
	CPU_ZERO(&set);
	CPU_SET(id, &set);
	if (sched_setaffinity(pid, sizeof(set), &set)) {
		perror("affinity");
		exit(2);
	}
}
static void cpu(unsigned id) { cpu_pid(0, id); }
static struct bpf_object *load(const char *name, int expected)
{
	char path[256];
	struct bpf_object *object;
	struct bpf_program *program;
	int error, saved;

	snprintf(path, sizeof(path), "/objects/%s.o", name);
	memset(log_buffer, 0, sizeof(log_buffer));
	object = bpf_object__open_file(path, NULL);
	if (libbpf_get_error(object)) {
		fprintf(stderr, "open failed %s\n", path);
		exit(2);
	}
	program = bpf_object__next_program(object, NULL);
	bpf_program__set_log_buf(program, log_buffer, sizeof(log_buffer));
	bpf_program__set_log_level(program, 2);
	error = bpf_object__load(object);
	saved = error ? errno : 0;
	printf("BEGIN_LOG %s\n%s\nEND_LOG %s\n", name, log_buffer, name);
	printf("LOAD case=%s admitted=%d expected=%d errno=%d protocol_used=%d no_admin=%d\n",
		name, !error, expected, saved,
		strstr(log_buffer, "kernel protocol loop state covered") != NULL, no_admin);
	fflush(stdout);
	/* No unexpected admission is executed, including the unsafe controls. */
	if ((!error) != expected) {
		fprintf(stderr, "unexpected verdict %s\n", name);
		exit(3);
	}
	if (error) {
		bpf_object__close(object);
		return NULL;
	}
	return object;
}

static void execution(struct bpf_object *object, unsigned value, int protocol)
{
	unsigned key = 0;
	struct cell input = { .flag = protocol, .value = value };
	struct bpf_program *program = bpf_object__next_program(object, NULL);
	int map = bpf_object__find_map_fd_by_name(object, "state");
	unsigned char packet[64] = {0};
	LIBBPF_OPTS(bpf_test_run_opts, opts,
		.data_in = packet, .data_size_in = sizeof(packet), .repeat = 1);
	pid_t child = -1;
	int status;
	long long start, elapsed;

	if (bpf_map_update_elem(map, &key, &input, BPF_ANY))
		exit(4);
	if (protocol) {
		child = fork();
		if (child < 0)
			exit(4);
		if (!child) {
			cpu(1);
			usleep(20000);
			input.flag = 0;
			_exit(bpf_map_update_elem(map, &key, &input, BPF_ANY) ? 4 : 0);
		}
		/* Move the runnable child before entering non-preemptible BPF.
		 * Inheriting CPU0 affinity could otherwise starve its first run.
		 */
		cpu_pid(child, 1);
	}
	start = now();
	if (bpf_prog_test_run_opts(bpf_program__fd(program), &opts)) {
		perror("test run");
		exit(4);
	}
	elapsed = now() - start;
	if (child > 0 && (waitpid(child, &status, 0) != child || status))
		exit(4);
	if (opts.retval != value)
		exit(4);
	printf("EXEC kind=bpf value=%u returned=%u elapsed_ns=%lld protocol=%d\n",
		value, opts.retval, elapsed, protocol);
	fflush(stdout);
}

static void native_execution(unsigned value)
{
	volatile struct cell *p = mmap(NULL, 4096, PROT_READ | PROT_WRITE,
		MAP_SHARED | MAP_ANONYMOUS, -1, 0);
	pid_t child;
	int status;
	unsigned result;
	long long start, elapsed;

	if (p == MAP_FAILED)
		exit(4);
	p->flag = 1;
	p->value = value;
	child = fork();
	if (child < 0)
		exit(4);
	if (!child) {
		cpu(1);
		usleep(20000);
		p->flag = 0;
		_exit(0);
	}
	cpu_pid(child, 1);
	start = now();
	result = observe(p);
	elapsed = now() - start;
	if (waitpid(child, &status, 0) != child || status || result != value)
		exit(4);
	printf("EXEC kind=native value=%u returned=%u elapsed_ns=%lld protocol=1\n",
		value, result, elapsed);
	fflush(stdout);
	munmap((void *)p, 4096);
}

static void without_admin(void)
{
	struct __user_cap_header_struct header = { .version = _LINUX_CAPABILITY_VERSION_3 };
	struct __user_cap_data_struct data[2];
	pid_t child = fork();
	int status;
	if (child < 0)
		exit(5);
	if (!child) {
		no_admin = 1;
		if (syscall(SYS_capget, &header, data))
			_exit(5);
		data[CAP_SYS_ADMIN / 32].effective &= ~(1U << (CAP_SYS_ADMIN % 32));
		data[CAP_SYS_ADMIN / 32].permitted &= ~(1U << (CAP_SYS_ADMIN % 32));
		if (syscall(SYS_capset, &header, data))
			_exit(5);
		struct bpf_object *object = load("annotated_finite", !expect_protocol);
		if (object)
			bpf_object__close(object);
		printf("CAPABILITY_CONTROL_PASS\n");
		fflush(stdout);
		_exit(0);
	}
	if (waitpid(child, &status, 0) != child || status)
		exit(5);
}

int main(int argc, char **argv)
{
	struct bpf_object *finite, *protocol, *tagged;
	if (argc != 2 && (argc != 3 || strcmp(argv[2], "--load-only")))
		return 2;
	expect_protocol = atoi(argv[1]);
	setvbuf(stdout, NULL, _IONBF, 0);
	cpu(0);
	load("plain", 0);
	protocol = load("protocol", expect_protocol);
	load("bad_memory", 0);
	load("late_bad_memory", 0);
	load("reference_leak", 0);
	struct bpf_object *balanced = load("reference_balanced", expect_protocol);
	if (balanced)
		bpf_object__close(balanced);
	finite = load("finite", 1);
	tagged = load("annotated_finite", 1);
	load("unknown_contract", !expect_protocol);
	load("duplicate_contract", !expect_protocol);
	without_admin();
	for (unsigned value = 1; argc == 2 && value <= 3; value++) {
		execution(finite, value, 0);
		if (protocol) {
			execution(protocol, value, 1);
			native_execution(value);
		}
	}
	if (protocol)
		bpf_object__close(protocol);
	bpf_object__close(finite);
	bpf_object__close(tagged);
	printf("PROTOCOL_LOOP_CONTROL_PASS arm=%d\n", expect_protocol);
	return 0;
}
