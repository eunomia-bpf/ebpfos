// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include "migration_plan.h"
#include <linux/bpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

struct request {
	uint32_t size, op, base;
};
struct state_value {
	uint32_t generation, consumed, produced, mask, esize;
	uint8_t data[32], source[32], dest[32];
};
#ifdef LAYOUT_REPLACEMENT
struct new_state_value {
	uint32_t epoch, generation, consumed, produced, mask, esize;
	uint8_t data[32], source[32], dest[32];
};
#else
#define new_state_value state_value
#endif
static unsigned int calls, map_checks, migrations;

static int lookup(int map, void *value)
{
	uint32_t key = 0;
	union bpf_attr attr = {};

	attr.map_fd = map;
	attr.key = (uintptr_t)&key;
	attr.value = (uintptr_t)value;
	if (syscall(__NR_bpf, BPF_MAP_LOOKUP_ELEM, &attr, sizeof(attr))) {
		printf("KFIFO_DYNAMIC_MIGRATE_LOOKUP_FAIL errno=%d\n", errno);
		return 1;
	}
	map_checks++;
	return 0;
}

static int load(int map, int replacement)
{
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
		.map_symbol = "state", .map_fd = map,
	};
	const char *path = replacement ? "/opt/kfifo/replacement.bpf.o" :
		"/opt/kfifo/dynamic_lifecycle.bpf.o";
	int program = ebpfos_load_program(path,
			"syscall/kfifo_dynamic_lifecycle", &opts);

	if (program < 0)
		printf("KFIFO_DYNAMIC_MIGRATE_LOAD_REJECT errno=%d\n", errno);
	return program;
}

static int run(int program, uint32_t size, uint32_t op,
	       uint32_t base, uint32_t expected)
{
	struct request request = { size, op, base };
	union bpf_attr attr = {};

	attr.test.prog_fd = program;
	attr.test.ctx_in = (uintptr_t)&request;
	attr.test.ctx_size_in = sizeof(request);
	if (syscall(__NR_bpf, BPF_PROG_TEST_RUN, &attr, sizeof(attr))) {
		printf("KFIFO_DYNAMIC_MIGRATE_RUN_FAIL size=%u op=%u errno=%d\n",
		       size, op, errno);
		return 1;
	}
	calls++;
	if (attr.test.retval != expected) {
		printf("KFIFO_DYNAMIC_MIGRATE_RETURN_MISMATCH size=%u op=%u expected=%u actual=%u\n",
		       size, op, expected, attr.test.retval);
		return 1;
	}
	return 0;
}

static int fill_pending(int program, int map, uint32_t size, uint32_t shift)
{
	struct state_value value = {};
	uint32_t elements = size / 2, mask = elements - 1;

	if (run(program, size, 0, 0, mask))
		return 1;
	for (uint32_t i = 0; i < elements; i++)
		if (run(program, size, 1, 3 + 2 * i, 1))
			return 1;
	for (uint32_t i = 0; i < shift; i++) {
		if (run(program, size, 2, 0, 1) || lookup(map, &value))
			return 1;
		if (value.dest[0] != 3 + 2 * i ||
		    value.dest[1] != 4 + 2 * i) {
			printf("KFIFO_DYNAMIC_MIGRATE_EARLY_READ_MISMATCH size=%u i=%u\n",
			       size, i);
			return 1;
		}
	}
	for (uint32_t i = elements; i < elements + shift; i++)
		if (run(program, size, 1, 3 + 2 * i, 1))
			return 1;
	if (lookup(map, &value))
		return 1;
	if (value.generation != 2 || value.mask != mask || value.esize != 2 ||
	    value.produced != elements + shift || value.consumed != shift) {
		printf("KFIFO_DYNAMIC_MIGRATE_PENDING_STATE_MISMATCH size=%u in=%u out=%u mask=%u\n",
		       size, value.produced, value.consumed, value.mask);
		return 1;
	}
	for (uint32_t i = shift; i < elements + shift; i++) {
		uint32_t index = (i & mask) * 2;
		if (value.data[index] != 3 + 2 * i ||
		    value.data[index + 1] != 4 + 2 * i) {
			printf("KFIFO_DYNAMIC_MIGRATE_PENDING_BYTE_MISMATCH size=%u i=%u index=%u\n",
			       size, i, index);
			return 1;
		}
	}
	return 0;
}

static int migrate_state(int old_map, int new_map)
{
	struct state_value old_value = {};
	struct new_state_value new_value = {}, observed = {};
	uint8_t *new_bytes = (uint8_t *)&new_value;
	const uint8_t *old_bytes = (const uint8_t *)&old_value;
	size_t init_count = sizeof(migration_inits) / sizeof(migration_inits[0]);
	uint32_t key = 0;
	union bpf_attr attr = {};

	if (OLD_VALUE_SIZE != sizeof(old_value) ||
	    NEW_VALUE_SIZE != sizeof(new_value) || lookup(old_map, &old_value)) {
		printf("KFIFO_DYNAMIC_MIGRATE_LAYOUT_MISMATCH\n");
		return 1;
	}
	for (size_t i = 0; i < sizeof(migration_copies) /
				  sizeof(migration_copies[0]); i++) {
		const struct migration_copy *copy = &migration_copies[i];
		memcpy(new_bytes + copy->new_offset,
		       old_bytes + copy->old_offset, copy->size);
	}
	for (size_t i = 0; i < init_count; i++) {
		const struct migration_init_u32 *init = &migration_inits[i];
		memcpy(new_bytes + init->new_offset, &init->value, 4);
	}
	attr.map_fd = new_map;
	attr.key = (uintptr_t)&key;
	attr.value = (uintptr_t)&new_value;
	attr.flags = BPF_ANY;
	if (syscall(__NR_bpf, BPF_MAP_UPDATE_ELEM, &attr, sizeof(attr)) ||
	    lookup(new_map, &observed)
#ifndef NEGATIVE_MIGRATION
	    || memcmp(&observed, &new_value, sizeof(observed))
#ifndef LAYOUT_REPLACEMENT
	    || memcmp(&new_value, &old_value, sizeof(old_value))
#endif
#endif
	    ) {
		printf("KFIFO_DYNAMIC_MIGRATE_COPY_MISMATCH errno=%d\n", errno);
		return 1;
	}
	migrations++;
	return 0;
}

static int drain(int program, int map, uint32_t size, uint32_t shift)
{
	struct new_state_value value = {};
	uint32_t elements = size / 2;

	for (uint32_t i = shift; i < elements + shift; i++) {
		if (run(program, size, 2, 0, 1) || lookup(map, &value))
			return 1;
		if (value.dest[0] != 3 + 2 * i ||
		    value.dest[1] != 4 + 2 * i ||
#ifdef LAYOUT_REPLACEMENT
		    value.epoch != 2 ||
#endif
		    value.produced != elements + shift || value.consumed != i + 1) {
			printf("KFIFO_DYNAMIC_MIGRATE_DRAIN_MISMATCH size=%u i=%u byte=%u in=%u out=%u\n",
			       size, i, value.dest[0], value.produced, value.consumed);
			return 1;
		}
	}
	if (run(program, size, 2, 0, 0))
		return 1;
	return 0;
}

int main(void)
{
#ifdef LAYOUT_REPLACEMENT
	const uint32_t sizes[] = {32}, shifts[] = {5};
#else
	const uint32_t sizes[] = {16, 32}, shifts[] = {3, 5};
#endif
	int map = ebpfos_create_array_map(4, sizeof(struct state_value), 1, 0);
	int program = -1;
	unsigned int loads = 0;
	size_t stages = sizeof(sizes) / sizeof(sizes[0]);

	if (map < 0) {
		printf("KFIFO_DYNAMIC_MIGRATE_MAP_FAIL errno=%d\n", errno);
		return 1;
	}
	program = load(map, 0);
	if (program < 0) {
		close(map);
		return 0;
	}
	loads++;
	for (size_t stage = 0; stage < stages; stage++) {
		int new_map;

		if (fill_pending(program, map, sizes[stage], shifts[stage]))
			goto fail;
		new_map = ebpfos_create_array_map(4, sizeof(struct new_state_value), 1, 0);
		if (new_map < 0 || migrate_state(map, new_map)) {
			if (new_map >= 0)
				close(new_map);
			goto fail;
		}
		close(program);
		close(map);
		map = new_map;
		program = load(map, 1);
		if (program < 0) {
			close(map);
			return 0;
		}
		loads++;
		if (drain(program, map, sizes[stage], shifts[stage]))
			goto fail;
	}
	printf("KFIFO_DYNAMIC_MIGRATE_EXEC_PASS loads=%u migrations=%u calls=%u map_checks=%u sizes=%zu\n",
	       loads, migrations, calls, map_checks, stages);
	close(program);
	close(map);
	return 0;
fail:
	close(program);
	close(map);
	return 1;
}
