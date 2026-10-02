// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include <linux/bpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>
#ifdef AUTO_LAYOUT_MIGRATION
#include "migration_plan.h"
#endif

struct request {
	uint32_t size, n, base, op;
};
struct state_value {
	uint32_t in, out, mask, esize;
	uint8_t data[16], source[16], dest[16];
};
#ifdef LAYOUT_REPLACEMENT
struct state_value_v2 {
	uint32_t generation, in, out, mask, esize;
	uint8_t data[16], source[16], dest[16];
};
#ifdef RENAME_REPLACEMENT
struct state_value_v3 {
	uint32_t generation, consumed, produced, mask, esize;
	uint8_t data[16], source[16], dest[16];
};
#endif
#ifdef AUTO_LAYOUT_MIGRATION
_Static_assert(OLD_VALUE_SIZE == sizeof(struct state_value), "old layout mismatch");
#ifdef RENAME_REPLACEMENT
_Static_assert(NEW_VALUE_SIZE == sizeof(struct state_value_v3), "new layout mismatch");
#else
_Static_assert(NEW_VALUE_SIZE == sizeof(struct state_value_v2), "new layout mismatch");
#endif
#endif
#endif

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
		       uint32_t index, uint8_t byte, int replacement)
{
	uint32_t key = 0;
	struct state_value value = {};
	union bpf_attr attr = {};
#ifdef LAYOUT_REPLACEMENT
	struct state_value_v2 changed = {};
#ifdef RENAME_REPLACEMENT
	struct state_value_v3 renamed = {};
#endif
#else
	(void)replacement;
#endif

	attr.map_fd = map;
	attr.key = (uintptr_t)&key;
	attr.value = (uintptr_t)&value;
#ifdef LAYOUT_REPLACEMENT
	if (replacement)
		attr.value = (uintptr_t)&changed;
#ifdef RENAME_REPLACEMENT
	if (replacement)
		attr.value = (uintptr_t)&renamed;
#endif
#endif
	if (syscall(__NR_bpf, BPF_MAP_LOOKUP_ELEM, &attr, sizeof(attr))) {
		printf("KFIFO_RELOAD_LOOKUP_FAIL errno=%d\n", errno);
		return 1;
	}
#ifdef LAYOUT_REPLACEMENT
	if (replacement) {
#ifdef RENAME_REPLACEMENT
		if (renamed.generation != 2 || renamed.produced != in ||
		    renamed.consumed != out || renamed.mask != 15 ||
		    renamed.esize != 1 || renamed.data[index] != byte) {
			printf("KFIFO_RELOAD_RENAME_STATE_MISMATCH expected_in=%u actual_in=%u expected_out=%u actual_out=%u\n",
			       in, renamed.produced, out, renamed.consumed);
			return 1;
		}
#else
		if (changed.generation != 2 || changed.in != in ||
		    changed.out != out || changed.mask != 15 ||
		    changed.esize != 1 || changed.data[index] != byte) {
			printf("KFIFO_RELOAD_LAYOUT_STATE_MISMATCH expected_in=%u actual_in=%u expected_out=%u actual_out=%u\n",
			       in, changed.in, out, changed.out);
			return 1;
		}
#endif
		return 0;
	}
#endif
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
#ifdef AUTO_LAYOUT_MIGRATION
	uint8_t old_bytes[OLD_VALUE_SIZE] = {};
	uint8_t new_bytes[NEW_VALUE_SIZE] = {};
#else
	struct state_value value = {};
#endif
	union bpf_attr attr = {};

	attr.map_fd = source_map;
	attr.key = (uintptr_t)&key;
#ifdef AUTO_LAYOUT_MIGRATION
	attr.value = (uintptr_t)old_bytes;
#else
	attr.value = (uintptr_t)&value;
#endif
	if (syscall(__NR_bpf, BPF_MAP_LOOKUP_ELEM, &attr, sizeof(attr))) {
		printf("KFIFO_RELOAD_MIGRATE_FAIL step=lookup errno=%d\n", errno);
		return 1;
	}
#ifdef AUTO_LAYOUT_MIGRATION
	for (size_t i = 0; i < sizeof(migration_copies) / sizeof(migration_copies[0]); i++)
		memcpy(new_bytes + migration_copies[i].new_offset,
		       old_bytes + migration_copies[i].old_offset,
		       migration_copies[i].size);
	for (size_t i = 0; i < sizeof(migration_inits) / sizeof(migration_inits[0]); i++)
		memcpy(new_bytes + migration_inits[i].new_offset,
		       &migration_inits[i].value, sizeof(uint32_t));
	attr.value = (uintptr_t)new_bytes;
#elif defined(LAYOUT_REPLACEMENT)
	struct state_value_v2 changed = {
		.generation = 2,
		.in = value.in, .out = value.out,
		.mask = value.mask, .esize = value.esize,
	};
	memcpy(changed.data, value.data, sizeof(value.data));
	memcpy(changed.source, value.source, sizeof(value.source));
	memcpy(changed.dest, value.dest, sizeof(value.dest));
	attr.value = (uintptr_t)&changed;
#endif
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
	    check_state(map, 1, 0, 0, 7, 0)) {
		close(program);
		close(map);
		return 1;
	}
#ifdef MIGRATE_MAP
#ifdef AUTO_LAYOUT_MIGRATION
	int new_map = ebpfos_create_array_map(4, NEW_VALUE_SIZE, 1, 0);
#elif defined(LAYOUT_REPLACEMENT)
	int new_map = ebpfos_create_array_map(4, sizeof(struct state_value_v2), 1, 0);
#else
	int new_map = ebpfos_create_array_map(4, sizeof(struct state_value), 1, 0);
#endif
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
#ifdef EXPECT_SEMANTIC_MISMATCH
	if (run(program, 2, 1, 7, (uint32_t)-3) ||
	    check_state(map, 1, 0, 0, 7, 1)) {
		close(program);
		close(map);
		return 1;
	}
	printf("KFIFO_RELOAD_SEMANTIC_COLLISION_DETECTED loads=2 calls=3 map_checks=2\n");
	close(program);
	close(map);
	return 0;
#endif
	if (run(program, 2, 1, 7, 1) ||
	    check_state(map, 1, 1, 0, 7, 1) ||
	    run(program, 3, 0, 0, 0) ||
	    run(program, 1, 1, 23, 1) ||
	    run(program, 2, 1, 23, 1) ||
#ifdef VERSION_TWO_REPLACEMENT
	    check_state(map, 0, 0, 15, 24, 1)) {
#else
	    check_state(map, 0, 0, 15, 23, 1)) {
#endif
		close(program);
		close(map);
		return 1;
	}
#ifdef RENAME_REPLACEMENT
	printf("KFIFO_RELOAD_RENAME_EXEC_PASS loads=2 calls=6 map_checks=3\n");
#elif defined(AUTO_LAYOUT_MIGRATION)
	printf("KFIFO_RELOAD_AUTO_EXEC_PASS loads=2 calls=6 map_checks=3\n");
#elif defined(LAYOUT_REPLACEMENT)
	printf("KFIFO_RELOAD_LAYOUT_EXEC_PASS loads=2 calls=6 map_checks=3\n");
#elif defined(VERSION_TWO_REPLACEMENT)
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
