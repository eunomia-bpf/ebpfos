// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include <linux/bpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <unistd.h>

struct request {
	uint32_t size, n, base, op;
};
struct state_value {
	uint32_t in, out, mask, esize;
	uint8_t data[16], source[16], dest[16];
};

static int load(int map, int replacement)
{
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
		.map_symbol = "state",
		.map_fd = map,
	};

	const char *path = "/opt/kfifo/lifecycle.bpf.o";
#ifdef VERSION_TWO_REPLACEMENT
	if (replacement)
		path = "/opt/kfifo/lifecycle_v2.bpf.o";
#else
	(void)replacement;
#endif
	return ebpfos_load_program(path,
				   "syscall/kfifo_lifecycle", &opts);
}

static int run(int program, uint32_t op, uint32_t n, uint32_t base,
	       uint32_t expected)
{
	struct request request = { 16, n, base, op };
	union bpf_attr attr = {};

	attr.test.prog_fd = program;
	attr.test.ctx_in = (uintptr_t)&request;
	attr.test.ctx_size_in = sizeof(request);
	if (syscall(__NR_bpf, BPF_PROG_TEST_RUN, &attr, sizeof(attr))) {
		printf("KFIFO_RELOAD_RUN_FAIL op=%u errno=%d\n", op, errno);
		return 1;
	}
	if (attr.test.retval != expected) {
		printf("KFIFO_RELOAD_MISMATCH op=%u expected=%u actual=%u\n",
		       op, expected, attr.test.retval);
		return 1;
	}
	return 0;
}

static int check_state(int map, uint32_t in, uint32_t out,
		       uint32_t index, uint8_t byte)
{
	uint32_t key = 0;
	struct state_value value = {};
	union bpf_attr attr = {};

	attr.map_fd = map;
	attr.key = (uintptr_t)&key;
	attr.value = (uintptr_t)&value;
	if (syscall(__NR_bpf, BPF_MAP_LOOKUP_ELEM, &attr, sizeof(attr))) {
		printf("KFIFO_RELOAD_LOOKUP_FAIL errno=%d\n", errno);
		return 1;
	}
	if (value.in != in || value.out != out || value.mask != 15 ||
	    value.esize != 1 || value.data[index] != byte) {
		printf("KFIFO_RELOAD_STATE_MISMATCH expected_in=%u actual_in=%u expected_out=%u actual_out=%u\n",
		       in, value.in, out, value.out);
		return 1;
	}
	return 0;
}

#ifdef MIGRATE_MAP
static int copy_state(int source_map, int dest_map)
{
	uint32_t key = 0;
	struct state_value value = {};
	union bpf_attr attr = {};

	attr.map_fd = source_map;
	attr.key = (uintptr_t)&key;
	attr.value = (uintptr_t)&value;
	if (syscall(__NR_bpf, BPF_MAP_LOOKUP_ELEM, &attr, sizeof(attr))) {
		printf("KFIFO_RELOAD_MIGRATE_FAIL step=lookup errno=%d\n", errno);
		return 1;
	}
	attr.map_fd = dest_map;
	attr.flags = BPF_ANY;
	if (syscall(__NR_bpf, BPF_MAP_UPDATE_ELEM, &attr, sizeof(attr))) {
		printf("KFIFO_RELOAD_MIGRATE_FAIL step=update errno=%d\n", errno);
		return 1;
	}
	return 0;
}
#endif

int main(void)
{
	int map = ebpfos_create_array_map(4, sizeof(struct state_value), 1, 0);
	int program;

	if (map < 0) {
		printf("KFIFO_RELOAD_MAP_FAIL errno=%d\n", errno);
		return 1;
	}
	program = load(map, 0);
	if (program < 0) {
		printf("KFIFO_RELOAD_FIRST_LOAD_REJECT errno=%d\n", errno);
		close(map);
		return 0;
	}
	if (run(program, 0, 0, 0, 15) ||
	    run(program, 1, 1, 7, 1) ||
	    check_state(map, 1, 0, 0, 7)) {
		close(program);
		close(map);
		return 1;
	}
#ifdef MIGRATE_MAP
	int new_map = ebpfos_create_array_map(4, sizeof(struct state_value), 1, 0);
	if (new_map < 0 || copy_state(map, new_map)) {
		if (new_map >= 0)
			close(new_map);
		close(program);
		close(map);
		return 1;
	}
	close(program);
	close(map);
	map = new_map;
#else
	close(program);
#endif
	program = load(map, 1);
	if (program < 0) {
		printf("KFIFO_RELOAD_SECOND_LOAD_REJECT errno=%d\n", errno);
		close(map);
		return 0;
	}
	if (run(program, 2, 1, 7, 1) ||
	    check_state(map, 1, 1, 0, 7) ||
	    run(program, 3, 0, 0, 0) ||
	    run(program, 1, 1, 23, 1) ||
	    run(program, 2, 1, 23, 1) ||
#ifdef VERSION_TWO_REPLACEMENT
	    check_state(map, 0, 0, 15, 24)) {
#else
	    check_state(map, 0, 0, 15, 23)) {
#endif
		close(program);
		close(map);
		return 1;
	}
#ifdef VERSION_TWO_REPLACEMENT
	printf("KFIFO_RELOAD_V2_EXEC_PASS loads=2 calls=6 map_checks=3\n");
#elif defined(MIGRATE_MAP)
	printf("KFIFO_RELOAD_MIGRATE_EXEC_PASS loads=2 calls=6 map_checks=3\n");
#else
	printf("KFIFO_RELOAD_EXEC_PASS loads=2 calls=6 map_checks=3\n");
#endif
	close(program);
	close(map);
	return 0;
}
