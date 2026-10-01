// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include <linux/bpf.h>
#include <errno.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <unistd.h>

#define ARENA_BASE (UINT64_C(1) << 44)

static int bpf_call(int command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
}

static int run_method(int fd, uint32_t method, uint32_t delta)
{
	union bpf_attr attr = {};
	struct {
		uint32_t method;
		uint32_t delta;
	} request = { method, delta };

	attr.test.prog_fd = fd;
	attr.test.ctx_in = (uintptr_t)&request;
	attr.test.ctx_size_in = sizeof(request);
	if (bpf_call(BPF_PROG_TEST_RUN, &attr)) {
		printf("ATOMIC_RUN_FAIL method=%u errno=%d\n", method, errno);
		return -1;
	}
	return attr.test.retval;
}

#ifdef CONCURRENT_STRESS
#define WORKERS 4
#define CALLS 100
struct worker {
	int fd;
	int *start;
	int result[CALLS];
};

static void *worker_main(void *opaque)
{
	struct worker *worker = opaque;
	int i;

	while (__atomic_load_n(worker->start, __ATOMIC_ACQUIRE) == 0)
		;
	if (__atomic_load_n(worker->start, __ATOMIC_ACQUIRE) != 1)
		return NULL;
	for (i = 0; i < CALLS; i++) {
		worker->result[i] = run_method(worker->fd, 5, 1);
		if (worker->result[i] < 0)
			break;
	}
	return NULL;
}

static int run_concurrency(int fd)
{
	pthread_t threads[WORKERS];
	struct worker workers[WORKERS] = {};
	unsigned char seen[WORKERS * CALLS] = {};
	int start = 0, created = 0, duplicate = 0, missing = 0;
	int w, i, old, final;

	for (w = 0; w < WORKERS; w++) {
		workers[w].fd = fd;
		workers[w].start = &start;
		if (pthread_create(&threads[w], NULL, worker_main, &workers[w])) {
			printf("ATOMIC_THREAD_CREATE_FAIL worker=%d\n", w);
			__atomic_store_n(&start, 2, __ATOMIC_RELEASE);
			for (i = 0; i < created; i++)
				pthread_join(threads[i], NULL);
			return 1;
		}
		created++;
	}
	__atomic_store_n(&start, 1, __ATOMIC_RELEASE);
	for (w = 0; w < WORKERS; w++)
		pthread_join(threads[w], NULL);
	for (w = 0; w < WORKERS; w++) {
		for (i = 0; i < CALLS; i++) {
			old = workers[w].result[i];
			if (old < 12 || old >= 12 + WORKERS * CALLS ||
			    seen[old - 12]) {
				duplicate++;
				continue;
			}
			seen[old - 12] = 1;
		}
	}
	for (i = 0; i < WORKERS * CALLS; i++)
		missing += !seen[i];
	final = run_method(fd, 3, 0);
	printf("ATOMIC_CONCURRENCY_RESULT workers=%d calls_each=%d final=%d duplicate_or_out_of_range=%d missing=%d\n",
		WORKERS, CALLS, final, duplicate, missing);
	if (final != 12 + WORKERS * CALLS || duplicate || missing)
		return 1;
	puts("ATOMIC_CONCURRENCY_PASS");
	return 0;
}
#endif

int main(void)
{
	struct ebpfos_kfunc_relocation alloc = {
		"bpf_arena_alloc_pages", ARENA_ALLOC_BTF_ID,
		EBPFOS_BPF_RELOC_KFUNC,
	};
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
		.map_symbol = "arena",
		.kfuncs = &alloc,
		.kfunc_count = 1,
	};
	union bpf_attr attr = {};
	int map, program, init, first, second, after_add, old_sub, final;
	int zero_add_before, zero_add_after;

	attr.map_type = BPF_MAP_TYPE_ARENA;
	attr.max_entries = 1;
	attr.map_flags = BPF_F_MMAPABLE;
	attr.map_extra = ARENA_BASE;
	map = bpf_call(BPF_MAP_CREATE, &attr);
	if (map < 0) {
		printf("ATOMIC_MAP_FAIL errno=%d\n", errno);
		return 1;
	}
	opts.map_fd = map;
	program = ebpfos_load_program("/opt/atomic/provider.bpf.o",
		"syscall/atomic_rmw", &opts);
	if (program < 0) {
		printf("ATOMIC_LOAD_FAIL errno=%d\n", errno);
		close(map);
		return 1;
	}
	init = run_method(program, 1, 0);
	first = run_method(program, 2, 0);
	second = run_method(program, 2, 0);
	after_add = run_method(program, 3, 0);
	zero_add_before = run_method(program, 5, 0);
	old_sub = run_method(program, 4, 0);
	final = run_method(program, 3, 0);
	zero_add_after = run_method(program, 5, 0);
	printf("ATOMIC_RESULT init=%d first=%d second=%d after_add=%d zero_before=%d old_sub=%d final=%d zero_after=%d\n",
		init, first, second, after_add, zero_add_before, old_sub,
		final, zero_add_after);
	if (init || first != 11 || second != 12 || after_add != 13 ||
	    zero_add_before != 13 || old_sub != 13 || final != 12 ||
	    zero_add_after != 12) {
		close(program);
		close(map);
		return 1;
	}
#ifdef CONCURRENT_STRESS
	if (run_concurrency(program)) {
		close(program);
		close(map);
		return 1;
	}
#endif
	close(program);
	close(map);
	puts("ATOMIC_RMW_PASS");
	return 0;
}
