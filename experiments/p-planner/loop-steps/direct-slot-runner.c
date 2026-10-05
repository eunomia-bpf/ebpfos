// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_root.h>
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include "direct-slot.h"

struct provider { struct bpf_object *object; int grant, prog; };
static char log_buffer[4 * 1024 * 1024];
static int ctl;
static void require(int ok, const char *what)
{
	if (!ok) { fprintf(stderr, "P_DIRECT_STEP_FAIL %s errno=%d\n", what, errno); exit(1); }
}
static void reject_original(void)
{
	struct bpf_object *object = bpf_object__open_file("/original.o", NULL);
	require(!libbpf_get_error(object), "open original");
	struct bpf_program *program = bpf_object__next_program(object, NULL);
	require(program != NULL, "original program");
	bpf_program__set_log_buf(program, log_buffer, sizeof(log_buffer));
	bpf_program__set_log_level(program, 1);
	bpf_program__set_flags(program, 1U << 10);
	log_buffer[0] = 0;
	int error = bpf_object__load(object);
	size_t length = strlen(log_buffer);
	/* Long loop traces repeat hundreds of thousands of states. Keep the raw
	 * final rejection and summary without spending minutes on serial output.
	 */
	printf("P_DIRECT_STEP_CONTROL_BEGIN trace_bytes=%zu showing_final_bytes=8192\n%s\nP_DIRECT_STEP_CONTROL_END\n",
		length, log_buffer + (length > 8192 ? length - 8192 : 0));
	require(error && (strstr(log_buffer, "infinite loop") ||
		strstr(log_buffer, "BPF program is too large") ||
		strstr(log_buffer, "jumps is too complex")), "original loop rejection");
	bpf_object__close(object);
}
static struct provider load(const char *path)
{
	struct provider p = {};
	p.object = bpf_object__open_file(path, NULL);
	require(!libbpf_get_error(p.object), "open");
	struct bpf_program *program = bpf_object__next_program(p.object, NULL);
	require(program != NULL, "program");
	bpf_program__set_log_buf(program, log_buffer, sizeof(log_buffer));
	bpf_program__set_log_level(program, 1);
	bpf_program__set_flags(program, 1U << 10);
	log_buffer[0] = 0;
	int error = bpf_object__load(p.object);
	size_t length = strlen(log_buffer);
	const char *trace = log_buffer + (error && length > 8192 ? length - 8192 : 0);
	printf("P_DIRECT_STEP_VERIFIER_BEGIN path=%s trace_bytes=%zu\n%s\nP_DIRECT_STEP_VERIFIER_END\n",
		path, length, trace);
	require(!error, "stock admission");
	p.prog = bpf_program__fd(program);
	struct bpf_prog_info info = {};
	uint32_t size = sizeof(info);
	require(!bpf_obj_get_info_by_fd(p.prog, &info, &size) && info.jited_prog_len, "stock JIT");
	struct ebpfos_ioc_admission_seal seal = {.map_fd = -1, .admission_fd = -1, .prog_fd = p.prog};
	memcpy(seal.descriptor.magic, EBPFOS_COMPONENT_DESC_V1_MAGIC, 8);
	seal.descriptor.format_version = 1;
	seal.descriptor.header_size = sizeof(seal.descriptor);
	seal.descriptor.total_size = sizeof(seal.descriptor);
	seal.descriptor.domain = EBPFOS_COMPONENT_DOMAIN_COMPONENT;
	seal.descriptor.use = 12;
	seal.descriptor.abi_id = UINT64_C(0x454243414c4c0002);
	seal.descriptor.abi_version = 1;
	seal.descriptor.context_size = 96;
	seal.descriptor.prog_type = BPF_PROG_TYPE_RAW_TRACEPOINT;
	int map_fds[16];
	struct bpf_map *map;
	bpf_object__for_each_map(map, p.object) {
		require(seal.map_count < 16, "map count");
		map_fds[seal.map_count++] = bpf_map__fd(map);
	}
	seal.map_fds = (uintptr_t)map_fds;
	require(!ioctl(ctl, EBPFOS_IOC_ADMISSION_SEAL, &seal), "seal");
	p.grant = seal.admission_fd;
	return p;
}
static void publish(struct provider *p, uint64_t object)
{
	struct ebpfos_ioc_root_publish request = {.version = 1, .object_id = object,
		.target_epoch = 1, .role_count = 1,
		.roles = {{.admission_fd = p->grant, .role_type = P_STEP_ROLE}}};
	require(!ioctl(ctl, EBPFOS_IOC_ROOT_PUBLISH, &request), "publish");
}
static void counts(struct provider *p, struct p_step_counts state[4])
{
	unsigned key = 0;
	struct bpf_map *map = bpf_object__find_map_by_name(p->object, "counts");
	require(map && bpf_map__value_size(map) == sizeof(*state), "map shape");
	require(!bpf_map_lookup_elem(bpf_map__fd(map), &key, state), "per-CPU counts");
}
static void binding_counts(struct provider *p, uint64_t expected)
{
	struct ebpfos_ioc_admission_runtime_info info = {.admission_fd = p->grant};
	require(!ioctl(ctl, EBPFOS_IOC_ADMISSION_RUNTIME_INFO, &info), "binding info");
	require(info.invocation_entries == expected && !info.active_invocations, "one lease per logical call");
}
int main(void)
{
	setbuf(stdout, NULL);
	require(sysconf(_SC_NPROCESSORS_CONF) == 4, "four CPUs");
	ctl = open("/dev/ebpfos", O_RDWR);
	int device = open("/dev/p-direct-step", O_RDWR);
	require(ctl >= 0 && device >= 0, "devices");
	reject_original();
	struct provider child = load("/child.o"), parent = load("/parent.o");
#ifdef P_POINTER_STEP
	uint8_t expected_bytes[4][1026] = {};
	for (unsigned cpu = 0; cpu < 4; ++cpu) {
		expected_bytes[cpu][0] = 17;
		expected_bytes[cpu][1025] = 42;
	}
#endif
	publish(&child, P_STEP_CHILD); publish(&parent, P_STEP_OBJECT);
	int stats = bpf_enable_stats(BPF_STATS_RUN_TIME);
	require(stats >= 0, "stock statistics");
#ifdef P_BOUNDED_ITERATOR
#ifdef P_EARLY_ITERATOR
	const uint64_t edges[] = {1, 63, 64, 65, 128, 129, 257, P_ITERATIONS, P_ITERATIONS + 1};
	const unsigned cases = sizeof(edges) / sizeof(*edges);
#else
	const uint64_t edges[] = {P_ITERATIONS};
	const unsigned cases = 1;
#endif
#else
#ifdef P_POINTER_STEP
	const uint64_t edges[] = {1, 63, 64, 65, 128, 129, 257, 1024};
	const unsigned cases = sizeof(edges) / sizeof(*edges);
#else
	const uint64_t edges[] = {1, 63, 64, 65, 128, 129, 257};
	const unsigned cases = 70;
#endif
#endif
	uint64_t entries = 0, calls = 0, seed = 7;
	for (unsigned cpu = 0; cpu < 4; ++cpu) {
		cpu_set_t mask;
		CPU_ZERO(&mask); CPU_SET(cpu, &mask);
		require(!sched_setaffinity(0, sizeof(mask), &mask), "affinity");
		uint64_t cpu_entries = 0;
		for (unsigned i = 0; i < cases; ++i) {
			seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17;
			struct p_step_call call = {.iterations = edges[i % (sizeof(edges) / sizeof(*edges))], .seed = seed};
			require(!ioctl(device, P_STEP_CALL, &call), "direct call");
			uint64_t n = call.iterations;
#ifdef P_EARLY_ITERATOR
			if (n > P_ITERATIONS) n = P_ITERATIONS;
#endif
			uint64_t wanted = seed + n * (n + 1) / 2;
#ifdef P_LOOP_SNAPSHOT
			wanted += n * (cpu_entries + 1);
#endif
#ifdef P_MULTIPLE_ITERATORS
			wanted += n * (n + 1) / 2;
#endif
			require(!call.error && call.result == (uint32_t)wanted, "exact final return");
			struct p_step_counts a[4], b[4];
			counts(&parent, a); counts(&child, b);
#ifdef P_POINTER_STEP
			for (unsigned j = 1; j <= n; ++j)
				expected_bytes[cpu][j] = seed + (uint64_t)j * (j + 1) / 2;
			require(!memcmp(a[cpu].bytes, expected_bytes[cpu], sizeof(expected_bytes[cpu])),
				"pointer writes and guards across re-entry");
#endif
#ifdef P_BOUNDED_ITERATOR
			++cpu_entries;
			const unsigned child_steps = 1;
#else
			cpu_entries += (n + 63) / 64;
			const unsigned child_steps = 2;
#endif
			require(a[cpu].entries == cpu_entries && a[cpu].starts == i + 1 &&
				a[cpu].completed == i + 1 && a[cpu].value == wanted &&
				!a[cpu].cpu_errors && !a[cpu].child_errors, "parent state/postlude/CPU");
			require(b[cpu].entries == child_steps * cpu_entries && b[cpu].starts == cpu_entries &&
				b[cpu].completed == cpu_entries && !b[cpu].cpu_errors, "nested checkpoint isolation");
			++calls;
		}
		entries += cpu_entries;
	}
	binding_counts(&parent, calls); binding_counts(&child, entries);
	struct bpf_prog_info info = {};
	uint32_t size = sizeof(info);
	require(!bpf_obj_get_info_by_fd(parent.prog, &info, &size) && info.run_cnt == calls,
		"stock statistics count logical invocation");
	close(stats);
#ifdef P_BOUNDED_ITERATOR
	printf("P_LOOP_ITERATORS_PASS iterations=%llu parent_calls=%llu parent_entries=%llu child_calls=%llu child_entries=%llu cpus=4\n",
		(unsigned long long)P_ITERATIONS, (unsigned long long)calls,
		(unsigned long long)entries, (unsigned long long)entries, (unsigned long long)entries);
#else
	printf("P_DIRECT_STEP_PASS calls=%llu parent_entries=%llu child_calls=%llu child_entries=%llu cpus=4 starts=once completions=once leases=once stats=once\n",
		(unsigned long long)calls, (unsigned long long)entries,
		(unsigned long long)entries, (unsigned long long)(2 * entries));
#endif
	return 0;
}
