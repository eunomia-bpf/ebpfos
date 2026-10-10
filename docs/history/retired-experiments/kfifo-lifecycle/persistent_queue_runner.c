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
		.map_symbol = "state", .map_fd = map,
	};
	const char *path = replacement ? "/opt/kfifo/lifecycle_v2.bpf.o" :
		"/opt/kfifo/lifecycle.bpf.o";

	return ebpfos_load_program(path, "syscall/kfifo_lifecycle", &opts);
}

static int run(int program, uint32_t op, uint32_t base, uint32_t expected)
{
	struct request request = { 16, op == 0 ? 0 : 1, base, op };
	union bpf_attr attr = {};

	attr.test.prog_fd = program;
	attr.test.ctx_in = (uintptr_t)&request;
	attr.test.ctx_size_in = sizeof(request);
	if (syscall(__NR_bpf, BPF_PROG_TEST_RUN, &attr, sizeof(attr))) {
		printf("KFIFO_QUEUE_RUN_FAIL op=%u errno=%d\n", op, errno);
		return 1;
	}
	if (attr.test.retval != expected) {
		printf("KFIFO_QUEUE_MISMATCH op=%u expected=%u actual=%u\n",
		       op, expected, attr.test.retval);
		return 1;
	}
	return 0;
}

static int lookup(int map, struct state_value *value)
{
	uint32_t key = 0;
	union bpf_attr attr = {};

	attr.map_fd = map;
	attr.key = (uintptr_t)&key;
	attr.value = (uintptr_t)value;
	if (syscall(__NR_bpf, BPF_MAP_LOOKUP_ELEM, &attr, sizeof(attr))) {
		printf("KFIFO_QUEUE_LOOKUP_FAIL errno=%d\n", errno);
		return 1;
	}
	return 0;
}

static int copy_state(int source_map, int dest_map)
{
	uint32_t key = 0;
	struct state_value value = {};
	union bpf_attr attr = {};

	if (lookup(source_map, &value))
		return 1;
	attr.map_fd = dest_map;
	attr.key = (uintptr_t)&key;
	attr.value = (uintptr_t)&value;
	attr.flags = BPF_ANY;
	if (syscall(__NR_bpf, BPF_MAP_UPDATE_ELEM, &attr, sizeof(attr))) {
		printf("KFIFO_QUEUE_COPY_FAIL errno=%d\n", errno);
		return 1;
	}
	return 0;
}

int main(void)
{
	struct state_value value = {};
	int map = ebpfos_create_array_map(4, sizeof(value), 1, 0);
	int new_map, program;

	if (map < 0) {
		printf("KFIFO_QUEUE_MAP_FAIL errno=%d\n", errno);
		return 1;
	}
	program = load(map, 0);
	if (program < 0) {
		printf("KFIFO_QUEUE_FIRST_LOAD_REJECT errno=%d\n", errno);
		close(map);
		return 0;
	}
	if (run(program, 0, 0, 15))
		goto fail_old;
	for (uint32_t i = 0; i < 16; i++)
		if (run(program, 1, i + 1, 1))
			goto fail_old;
	if (run(program, 1, 100, 0) || lookup(map, &value))
		goto fail_old;
	if (value.in != 16 || value.out != 0 || value.mask != 15 ||
	    value.esize != 1) {
		printf("KFIFO_QUEUE_FULL_STATE_MISMATCH in=%u out=%u\n",
		       value.in, value.out);
		goto fail_old;
	}
	for (uint32_t i = 0; i < 16; i++)
		if (value.data[i] != i + 1) {
			printf("KFIFO_QUEUE_FULL_BYTE_MISMATCH index=%u byte=%u\n",
			       i, value.data[i]);
			goto fail_old;
		}
	new_map = ebpfos_create_array_map(4, sizeof(value), 1, 0);
	if (new_map < 0 || copy_state(map, new_map)) {
		if (new_map >= 0)
			close(new_map);
		goto fail_old;
	}
	close(program);
	close(map);
	map = new_map;
	program = load(map, 1);
	if (program < 0) {
		printf("KFIFO_QUEUE_SECOND_LOAD_REJECT errno=%d\n", errno);
		close(map);
		return 0;
	}
	for (uint32_t i = 0; i < 16; i++) {
		if (run(program, 2, 0, 1) || lookup(map, &value))
			goto fail_new;
		if (value.dest[0] != i + 1 || value.in != 16 ||
		    value.out != i + 1) {
			printf("KFIFO_QUEUE_DRAIN_MISMATCH index=%u byte=%u in=%u out=%u\n",
			       i, value.dest[0], value.in, value.out);
			goto fail_new;
		}
	}
	if (run(program, 2, 0, 0) ||
	    run(program, 1, 50, 1) ||
	    run(program, 2, 0, 1) ||
	    lookup(map, &value))
		goto fail_new;
	if (value.dest[0] != 51 || value.in != 17 || value.out != 17 ||
	    value.data[0] != 51) {
		printf("KFIFO_QUEUE_V2_STATE_MISMATCH byte=%u in=%u out=%u\n",
		       value.dest[0], value.in, value.out);
		goto fail_new;
	}
	printf("KFIFO_QUEUE_MIGRATE_EXEC_PASS loads=2 calls=37 map_checks=18\n");
	close(program);
	close(map);
	return 0;
fail_old:
	close(program);
	close(map);
	return 1;
fail_new:
	close(program);
	close(map);
	return 1;
}
