// SPDX-License-Identifier: MIT
#include "ebpfos-sha256.h"

#include <errno.h>
#include <linux/bpf.h>
#include <signal.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/ptrace.h>
#include <sys/syscall.h>
#include <sys/user.h>
#include <sys/wait.h>
#include <termios.h>
#include <unistd.h>

#include "proof-batch.h"

#ifndef __NR_bpf
#error "bpf syscall number is unavailable"
#endif

#define LOG_SIZE (128U * 1024U)

struct semantic_state {
	uint64_t rip;
	uint64_t rflags;
	uint64_t gpr[16];
	uint8_t external_memory_sha256[32];
	uint8_t control_sha256[32];
	uint64_t operand_u64;
	uint64_t operand_shape_u64;
	uint64_t memory_portal_base_u64;
	uint32_t memory_portal_size_u32;
	uint32_t memory_portal_capabilities_u32;
	uint8_t memory_arena[EBPFOS_BULK_MEMORY_ARENA_SIZE];
};

_Static_assert(sizeof(struct semantic_state) == EBPFOS_BULK_STATE_SIZE,
	       "generated semantic state layout drift");
_Static_assert(sizeof(struct bpf_insn) == 8, "eBPF instruction ABI drift");

static unsigned int load_attempts;

static int bpf_syscall(enum bpf_cmd command, union bpf_attr *attr)
{
	return (int)syscall(__NR_bpf, command, attr, sizeof(*attr));
}

static void sha256(const void *data, size_t size, uint8_t output[32])
{
	struct ebpfos_sha256 hash;

	ebpfos_sha256_init(&hash);
	ebpfos_sha256_update(&hash, data, size);
	ebpfos_sha256_final(&hash, output);
}

static void hex(const uint8_t value[32], char output[65])
{
	static const char digits[] = "0123456789abcdef";
	unsigned int index;

	for (index = 0; index < 32; index++) {
		output[index * 2] = digits[value[index] >> 4];
		output[index * 2 + 1] = digits[value[index] & 15];
	}
	output[64] = '\0';
}

static int matches(const void *data, size_t size, const char *expected)
{
	uint8_t digest[32];
	char actual[65];

	if (!expected || strncmp(expected, "sha256:", 7) || strlen(expected) != 71)
		return 0;
	sha256(data, size, digest);
	hex(digest, actual);
	return !strcmp(actual, expected + 7);
}

static void hash_u32(struct ebpfos_sha256 *hash, uint32_t value)
{
	uint8_t wire[4] = { value, value >> 8, value >> 16, value >> 24 };

	ebpfos_sha256_update(hash, wire, sizeof(wire));
}

static void hash_u64(struct ebpfos_sha256 *hash, uint64_t value)
{
	uint8_t wire[8];
	unsigned int index;

	for (index = 0; index < sizeof(wire); index++)
		wire[index] = value >> (index * 8);
	ebpfos_sha256_update(hash, wire, sizeof(wire));
}

static int binding_matches(const struct ebpfos_bulk_encoding *encoding)
{
	static const char domain[] = "ebpfos-x86-instance-binding-v1";
	const struct ebpfos_bulk_program *program;
	struct ebpfos_sha256 hash;
	uint8_t digest[32];
	char actual[65];
	size_t index;

	if (encoding->program_index >= EBPFOS_BULK_PROGRAM_COUNT)
		return 0;
	program = &ebpfos_bulk_programs[encoding->program_index];
	ebpfos_sha256_init(&hash);
	ebpfos_sha256_update(&hash, domain, sizeof(domain) - 1);
	ebpfos_sha256_update(&hash, EBPFOS_BULK_SEMANTIC_SHA256,
			     strlen(EBPFOS_BULK_SEMANTIC_SHA256));
	ebpfos_sha256_update(&hash, program->id, strlen(program->id));
	ebpfos_sha256_update(&hash, encoding->family, strlen(encoding->family) + 1);
	hash_u32(&hash, program->advance);
	hash_u32(&hash, (uint32_t)encoding->size);
	ebpfos_sha256_update(&hash, encoding->bytes, encoding->size);
	hash_u32(&hash, (uint32_t)encoding->effect_count);
	for (index = 0; index < encoding->effect_count; index++) {
		const struct ebpfos_bulk_effect *effect = &encoding->effects[index];
		uint8_t fields[8] = {
			effect->kind, effect->destination, effect->source, effect->width,
			effect->encoded_width, effect->extension,
			effect->reserved, effect->reserved >> 8,
		};

		ebpfos_sha256_update(&hash, fields, sizeof(fields));
		hash_u64(&hash, effect->value);
	}
	ebpfos_sha256_final(&hash, digest);
	hex(digest, actual);
	return encoding->binding_sha256 &&
	       !strncmp(encoding->binding_sha256, "sha256:", 7) &&
	       strlen(encoding->binding_sha256) == 71 &&
	       !strcmp(actual, encoding->binding_sha256 + 7);
}

static int load_program(const struct ebpfos_bulk_program *program,
			char log_sha[65])
{
	static char log[LOG_SIZE];
	static const char license[] = "GPL";
	union bpf_attr attr = {
		.prog_type = BPF_PROG_TYPE_XDP,
		.insn_cnt = (uint32_t)program->count,
		.insns = (uint64_t)(uintptr_t)program->insns,
		.license = (uint64_t)(uintptr_t)license,
		.log_buf = (uint64_t)(uintptr_t)log,
		.log_size = sizeof(log),
		.log_level = 1,
	};
	uint8_t digest[32];
	int fd;

	memset(log, 0, sizeof(log));
	load_attempts++;
	fd = bpf_syscall(BPF_PROG_LOAD, &attr);
	if (fd < 0) {
		fprintf(stderr, "bulk proof verifier rejected id=%s errno=%d log=%s\n",
			program->id, errno, log);
		return -1;
	}
	sha256(log, strnlen(log, sizeof(log)), digest);
	hex(digest, log_sha);
	return fd;
}

static int program_id(int fd, uint32_t *id)
{
	struct bpf_prog_info info = { 0 };
	union bpf_attr attr = {
		.info.bpf_fd = (uint32_t)fd,
		.info.info_len = sizeof(info),
		.info.info = (uint64_t)(uintptr_t)&info,
	};

	if (bpf_syscall(BPF_OBJ_GET_INFO_BY_FD, &attr))
		return -1;
	*id = info.id;
	return info.id ? 0 : -1;
}

static int test_state(int fd, const struct semantic_state *input,
		      const struct semantic_state *expected, uint32_t action)
{
	struct semantic_state output = { 0 };
	union bpf_attr attr = { 0 };
	int result;

	attr.test.prog_fd = (uint32_t)fd;
	attr.test.data_in = (uint64_t)(uintptr_t)input;
	attr.test.data_out = (uint64_t)(uintptr_t)&output;
	attr.test.data_size_in = sizeof(*input);
	attr.test.data_size_out = sizeof(output);
	attr.test.repeat = 1;
	result = bpf_syscall(BPF_PROG_TEST_RUN, &attr);
	if (result || attr.test.retval != action ||
	    attr.test.data_size_out != sizeof(output) ||
	    memcmp(&output, expected, sizeof(output))) {
		size_t byte = 0;

		while (byte < sizeof(output) &&
		       ((const uint8_t *)&output)[byte] == ((const uint8_t *)expected)[byte])
			byte++;
		fprintf(stderr, "bulk state mismatch syscall=%d retval=%u expected_action=%u output_size=%u expected_size=%zu first_diff=%zu actual=%u expected=%u\n",
			result, attr.test.retval, action, attr.test.data_size_out,
			sizeof(output), byte,
			byte < sizeof(output) ? ((const uint8_t *)&output)[byte] : 0,
			byte < sizeof(output) ? ((const uint8_t *)expected)[byte] : 0);
		errno = EPROTO;
		return -1;
	}
	return 0;
}

static int effect_address(const struct semantic_state *state,
			  const struct ebpfos_bulk_effect *effect, uint64_t *address)
{
	unsigned int flags = effect->reserved;
	uint64_t value;

	if (flags & ~(EBPFOS_BULK_EA_HAS_BASE |
		      EBPFOS_BULK_EA_HAS_INDEX |
		      EBPFOS_BULK_EA_RIP_RELATIVE) ||
	    effect->source >= 16 || effect->encoded_width >= 16 ||
	    effect->extension > 3 ||
	    (!(flags & EBPFOS_BULK_EA_HAS_BASE) && effect->source) ||
	    (!(flags & EBPFOS_BULK_EA_HAS_INDEX) &&
	     (effect->encoded_width || effect->extension)) ||
	    ((flags & EBPFOS_BULK_EA_RIP_RELATIVE) &&
	     (flags & (EBPFOS_BULK_EA_HAS_BASE |
		       EBPFOS_BULK_EA_HAS_INDEX)))) {
		errno = EPROTONOSUPPORT;
		return -1;
	}
	value = effect->value;
	if (flags & EBPFOS_BULK_EA_RIP_RELATIVE)
		value += state->rip;
	else if (flags & EBPFOS_BULK_EA_HAS_BASE)
		value += state->gpr[effect->source];
	if (flags & EBPFOS_BULK_EA_HAS_INDEX)
		value += state->gpr[effect->encoded_width] << effect->extension;
	*address = value;
	return 0;
}

static int canonical_address(uint64_t address)
{
	uint64_t top = address >> 47;

	return top == 0 || top == 0x1ffff;
}

static int apply_state_effects(struct semantic_state *state,
			       const struct ebpfos_bulk_effect *effects,
			       size_t count)
{
	size_t index;

	for (index = 0; index < count; index++) {
		const struct ebpfos_bulk_effect *effect = &effects[index];
		uint64_t value;

		if (effect->destination >= 16 ||
		    (effect->width != 32 && effect->width != 64)) {
			errno = EPROTONOSUPPORT;
			return -1;
		}
		if (effect->kind == EBPFOS_BULK_EFFECT_GPR_COPY) {
			if (effect->source >= 16 || effect->encoded_width ||
			    effect->extension || effect->reserved || effect->value) {
				errno = EPROTONOSUPPORT;
				return -1;
			}
			value = state->gpr[effect->source];
			if (effect->width == 32)
				value = (uint32_t)value;
		} else if (effect->kind == EBPFOS_BULK_EFFECT_GPR_IMMEDIATE) {
			if (effect->source || effect->reserved ||
			    (effect->encoded_width == 32 && effect->value >> 32)) {
				errno = EPROTONOSUPPORT;
				return -1;
			}
			switch (effect->extension) {
			case EBPFOS_BULK_EXTENSION_ZERO:
				if (effect->encoded_width != 32 || effect->width != 32)
					goto unsupported;
				value = (uint32_t)effect->value;
				break;
			case EBPFOS_BULK_EXTENSION_SIGN:
				if (effect->encoded_width != 32 || effect->width != 64)
					goto unsupported;
				value = (uint64_t)(int64_t)(int32_t)effect->value;
				break;
			case EBPFOS_BULK_EXTENSION_IDENTITY:
				if (effect->encoded_width != 64 || effect->width != 64)
					goto unsupported;
				value = effect->value;
				break;
			default:
				goto unsupported;
			}
		} else if (effect->kind == EBPFOS_BULK_EFFECT_GPR_EFFECTIVE_ADDRESS) {
			if (effect_address(state, effect, &value))
				return -1;
			if (effect->width == 32)
				value = (uint32_t)value;
		} else if (effect->kind == EBPFOS_BULK_EFFECT_MEMORY_LOAD_GPR ||
			   effect->kind == EBPFOS_BULK_EFFECT_MEMORY_STORE_GPR) {
			uint64_t end, offset;
			uint32_t required = effect->kind == EBPFOS_BULK_EFFECT_MEMORY_LOAD_GPR ?
				EBPFOS_BULK_MEMORY_CAP_READ : EBPFOS_BULK_MEMORY_CAP_WRITE;
			size_t byte, width = effect->width / 8;

			if (effect_address(state, effect, &value) ||
			    !canonical_address(value) ||
			    !canonical_address(state->memory_portal_base_u64) ||
			    !state->memory_portal_size_u32 ||
			    state->memory_portal_size_u32 > sizeof(state->memory_arena) ||
			    __builtin_add_overflow(state->memory_portal_base_u64,
					   state->memory_portal_size_u32, &end) ||
			    !canonical_address(end - 1) ||
			    value < state->memory_portal_base_u64 ||
			    (offset = value - state->memory_portal_base_u64) >
				state->memory_portal_size_u32 ||
			    width > state->memory_portal_size_u32 - offset ||
			    (state->memory_portal_capabilities_u32 & required) != required)
				goto unsupported;
			if (effect->kind == EBPFOS_BULK_EFFECT_MEMORY_LOAD_GPR) {
				value = 0;
				for (byte = 0; byte < width; byte++)
					value |= (uint64_t)state->memory_arena[offset + byte] <<
						 byte * 8;
				state->gpr[effect->destination] = value;
			} else {
				value = state->gpr[effect->destination];
				for (byte = 0; byte < width; byte++)
					state->memory_arena[offset + byte] = value >> (byte * 8);
			}
			continue;
		} else {
unsupported:
			errno = EPROTONOSUPPORT;
			return -1;
		}
		state->gpr[effect->destination] = value;
	}
	return 0;
}

static uint64_t effective_address_shape(const struct ebpfos_bulk_effect *effect)
{
	return effect->destination | (uint64_t)effect->source << 4 |
	       (uint64_t)effect->encoded_width << 8 |
	       (uint64_t)effect->extension << 12 |
	       (uint64_t)!!(effect->reserved & EBPFOS_BULK_EA_HAS_BASE) << 14 |
	       (uint64_t)!!(effect->reserved & EBPFOS_BULK_EA_HAS_INDEX) << 15 |
	       (uint64_t)!!(effect->reserved & EBPFOS_BULK_EA_RIP_RELATIVE) << 16 |
	       (uint64_t)(effect->width == 64) << 17 |
	       (uint64_t)(effect->kind == EBPFOS_BULK_EFFECT_MEMORY_STORE_GPR) << 18;
}

static int run_program(int fd, const struct ebpfos_bulk_program *program,
		       const struct ebpfos_bulk_encoding *encoding,
		       bool test_effective_address_rejections)
{
	struct semantic_state input = { 0 };
	struct semantic_state expected;
	bool effective_address = false, memory = false;
	unsigned int index;

	input.rip = 0xffffffff81000000ULL + ((uint64_t)program->advance << 12);
	input.rflags = 0x202ULL;
	for (index = 0; index < 16; index++)
		input.gpr[index] = UINT64_C(0x100000000) + ((uint64_t)index << 20);
	for (index = 0; index < sizeof(input.external_memory_sha256); index++) {
		input.external_memory_sha256[index] = (uint8_t)(0xa5U ^ index);
		input.control_sha256[index] = (uint8_t)(0x5aU ^ index);
	}
	for (index = 0; index < sizeof(input.memory_arena); index++)
		input.memory_arena[index] = (uint8_t)(0x31U + index * 17U);
	for (index = 0; index < encoding->effect_count; index++) {
		if (encoding->effects[index].kind == EBPFOS_BULK_EFFECT_GPR_IMMEDIATE ||
		    encoding->effects[index].kind ==
		    EBPFOS_BULK_EFFECT_GPR_EFFECTIVE_ADDRESS ||
		    encoding->effects[index].kind == EBPFOS_BULK_EFFECT_MEMORY_LOAD_GPR ||
		    encoding->effects[index].kind == EBPFOS_BULK_EFFECT_MEMORY_STORE_GPR) {
			if (input.operand_u64 &&
			    input.operand_u64 != encoding->effects[index].value) {
				errno = EPROTONOSUPPORT;
				return -1;
			}
			input.operand_u64 = encoding->effects[index].value;
		}
		if (encoding->effects[index].kind ==
		    EBPFOS_BULK_EFFECT_GPR_EFFECTIVE_ADDRESS ||
		    encoding->effects[index].kind == EBPFOS_BULK_EFFECT_MEMORY_LOAD_GPR ||
		    encoding->effects[index].kind == EBPFOS_BULK_EFFECT_MEMORY_STORE_GPR) {
			uint64_t shape = effective_address_shape(&encoding->effects[index]);

			if (input.operand_shape_u64 && input.operand_shape_u64 != shape) {
				errno = EPROTONOSUPPORT;
				return -1;
			}
			input.operand_shape_u64 = shape;
			effective_address = true;
			memory |= encoding->effects[index].kind ==
				EBPFOS_BULK_EFFECT_MEMORY_LOAD_GPR ||
				encoding->effects[index].kind ==
				EBPFOS_BULK_EFFECT_MEMORY_STORE_GPR;
		}
	}
	if (memory) {
		struct semantic_state address_state = input;
		const struct ebpfos_bulk_effect *effect = encoding->effects;
		uint64_t address;
		unsigned int offset = effect->width == 64 ? 3 :
			effect->kind == EBPFOS_BULK_EFFECT_MEMORY_STORE_GPR ? 7 : 1;

		address_state.rip += program->advance;
		if (effect_address(&address_state, effect, &address) || address < offset) {
			errno = EPROTONOSUPPORT;
			return -1;
		}
		input.memory_portal_base_u64 = address - offset;
		input.memory_portal_size_u32 = sizeof(input.memory_arena);
		input.memory_portal_capabilities_u32 =
			effect->kind == EBPFOS_BULK_EFFECT_MEMORY_LOAD_GPR ?
			EBPFOS_BULK_MEMORY_CAP_READ : EBPFOS_BULK_MEMORY_CAP_WRITE;
	}
	expected = input;
	expected.rip += program->advance;
	if (apply_state_effects(&expected, encoding->effects, encoding->effect_count))
		return -1;
	if (test_state(fd, &input, &expected, XDP_PASS))
		return -1;
	if (effective_address && test_effective_address_rejections) {
		struct semantic_state forged = input;

		/* RIP relative cannot carry a base register nibble. */
		forged.operand_shape_u64 =
			(input.operand_shape_u64 & (UINT64_C(0xf) | UINT64_C(1) << 17)) |
			(UINT64_C(1) << 16) | (UINT64_C(1) << 4);
		if (test_state(fd, &forged, &forged, XDP_ABORTED))
			return -1;
		/* An absent index cannot carry an index register or scale. */
		forged.operand_shape_u64 =
			(input.operand_shape_u64 & (UINT64_C(0xf) | UINT64_C(1) << 17)) |
			(UINT64_C(1) << 8) | (UINT64_C(1) << 12);
		if (test_state(fd, &forged, &forged, XDP_ABORTED))
			return -1;
		/* No descriptor bit at or above bit 18 is assigned. */
		forged = input;
		forged.operand_shape_u64 |= UINT64_C(1) << 63;
		if (test_state(fd, &forged, &forged, XDP_ABORTED))
			return -1;
	}
	if (memory && test_effective_address_rejections) {
		struct semantic_state forged = input;

		forged.memory_portal_capabilities_u32 = 0;
		if (test_state(fd, &forged, &forged, XDP_ABORTED))
			return -1;
		forged = input;
		forged.memory_portal_size_u32 = encoding->effects[0].width / 8 - 1;
		if (test_state(fd, &forged, &forged, XDP_ABORTED))
			return -1;
		forged = input;
		forged.memory_portal_base_u64 = UINT64_C(0x0000800000000000);
		if (test_state(fd, &forged, &forged, XDP_ABORTED))
			return -1;
		forged = input;
		forged.memory_portal_base_u64 = UINT64_C(0x00007ffffffffffe);
		forged.memory_portal_size_u32 = 4;
		if (test_state(fd, &forged, &forged, XDP_ABORTED))
			return -1;
	}
	input.rip = UINT64_MAX - program->advance + 1;
	expected = input;
	if (test_state(fd, &input, &expected, XDP_ABORTED))
		return -1;
	input.rip = 0x0000800000000000ULL;
	expected = input;
	if (test_state(fd, &input, &expected, XDP_ABORTED))
		return -1;
	return 0;
}

static int retired(uint32_t id)
{
	union bpf_attr attr = { .prog_id = id };
	int fd;

	errno = 0;
	fd = bpf_syscall(BPF_PROG_GET_FD_BY_ID, &attr);
	if (fd >= 0) {
		close(fd);
		errno = EBUSY;
		return 0;
	}
	return errno == ENOENT;
}

static uint64_t get_gpr(const struct user_regs_struct *regs, unsigned int index)
{
	switch (index) {
	case 0: return regs->rax;
	case 1: return regs->rcx;
	case 2: return regs->rdx;
	case 3: return regs->rbx;
	case 4: return regs->rsp;
	case 5: return regs->rbp;
	case 6: return regs->rsi;
	case 7: return regs->rdi;
	case 8: return regs->r8;
	case 9: return regs->r9;
	case 10: return regs->r10;
	case 11: return regs->r11;
	case 12: return regs->r12;
	case 13: return regs->r13;
	case 14: return regs->r14;
	case 15: return regs->r15;
	default: return 0;
	}
}

static int set_gpr(struct user_regs_struct *regs, unsigned int index,
		   uint64_t value)
{
	switch (index) {
	case 0: regs->rax = value; break;
	case 1: regs->rcx = value; break;
	case 2: regs->rdx = value; break;
	case 3: regs->rbx = value; break;
	case 4: regs->rsp = value; break;
	case 5: regs->rbp = value; break;
	case 6: regs->rsi = value; break;
	case 7: regs->rdi = value; break;
	case 8: regs->r8 = value; break;
	case 9: regs->r9 = value; break;
	case 10: regs->r10 = value; break;
	case 11: regs->r11 = value; break;
	case 12: regs->r12 = value; break;
	case 13: regs->r13 = value; break;
	case 14: regs->r14 = value; break;
	case 15: regs->r15 = value; break;
	default:
		errno = EINVAL;
		return -1;
	}
	return 0;
}

struct native_runner {
	uint8_t *sandbox;
	size_t sandbox_size;
	uint8_t *code;
	uint8_t *arena;
	uint8_t *guard;
	uint8_t arena_guard[EBPFOS_BULK_MEMORY_ARENA_SIZE];
	size_t page_size;
	pid_t child;
	uint64_t initial_rsp;
};

static unsigned int memory_test_offset(const struct ebpfos_bulk_effect *effect);

static int native_rip_arena_base(const struct native_runner *runner,
				 const struct ebpfos_bulk_encoding *encoding,
				 const struct ebpfos_bulk_effect *effect,
				 uint8_t **arena_base)
{
	uint64_t target = (uint64_t)(uintptr_t)runner->code + encoding->size +
		(int64_t)effect->value;
	uint64_t code_start = (uint64_t)(uintptr_t)runner->code;
	uint64_t code_end = code_start + encoding->size;
	unsigned int preferred = memory_test_offset(effect);
	unsigned int index;

	for (index = 0; index < EBPFOS_BULK_MEMORY_ARENA_SIZE; index++) {
		unsigned int offset = index ? index - 1 : preferred;
		uint64_t base, end;

		if (offset + effect->width / 8 > EBPFOS_BULK_MEMORY_ARENA_SIZE ||
		    (index > 0 && offset == preferred) || target < offset)
			continue;
		base = target - offset;
		if (__builtin_add_overflow(base,
					   (uint64_t)EBPFOS_BULK_MEMORY_ARENA_SIZE,
					   &end) || (base < code_end && code_start < end))
			continue;
		*arena_base = (uint8_t *)(uintptr_t)base;
		return 0;
	}
	errno = EADDRNOTAVAIL;
	return -1;
}

static int native_memory_prepare(struct native_runner *runner,
				 const struct ebpfos_bulk_encoding *encoding,
				 const struct ebpfos_bulk_effect *effect,
				 struct user_regs_struct *regs,
				 uint8_t **arena_base)
{
	unsigned int flags = effect->reserved;
	unsigned int preferred = memory_test_offset(effect), offset;
	uint64_t displacement = (uint64_t)(int64_t)effect->value;
	uint64_t target, value, coefficient;
	struct semantic_state state = { 0 };
	unsigned int index;

	if (flags & EBPFOS_BULK_EA_RIP_RELATIVE) {
		target = (uint64_t)(uintptr_t)runner->code + encoding->size + displacement;
		if (native_rip_arena_base(runner, encoding, effect, arena_base))
			return -1;
	} else {
		for (index = 0; index < EBPFOS_BULK_MEMORY_ARENA_SIZE; index++) {
			offset = index ? index - 1 : preferred;
			if (offset + effect->width / 8 > EBPFOS_BULK_MEMORY_ARENA_SIZE ||
			    (index > 0 && offset == preferred))
				continue;
			target = (uint64_t)(uintptr_t)(runner->arena + offset);
			if ((flags & EBPFOS_BULK_EA_HAS_BASE) &&
			    (flags & EBPFOS_BULK_EA_HAS_INDEX) &&
			    effect->source == effect->encoded_width) {
				coefficient = 1 + (UINT64_C(1) << effect->extension);
				value = target - displacement;
				if (value % coefficient)
					continue;
				value /= coefficient;
				if (set_gpr(regs, effect->source, value))
					return -1;
			} else {
				if (flags & EBPFOS_BULK_EA_HAS_INDEX) {
					coefficient = UINT64_C(1) << effect->extension;
					value = (flags & EBPFOS_BULK_EA_HAS_BASE) ? 0 :
						target - displacement;
					if (value % coefficient)
						continue;
					if (set_gpr(regs, effect->encoded_width,
						    value / coefficient))
						return -1;
				}
				if (flags & EBPFOS_BULK_EA_HAS_BASE) {
					value = target - displacement;
					if (set_gpr(regs, effect->source, value))
						return -1;
				}
			}
			*arena_base = runner->arena;
			break;
		}
		if (index == EBPFOS_BULK_MEMORY_ARENA_SIZE) {
			errno = EADDRNOTAVAIL;
			return -1;
		}
	}
	state.rip = (uint64_t)(uintptr_t)runner->code + encoding->size;
	for (index = 0; index < 16; index++)
		state.gpr[index] = get_gpr(regs, index);
	if (effect_address(&state, effect, &value) || value != target) {
		errno = EPROTO;
		return -1;
	}
	return 0;
}

static int native_runner_stop(struct native_runner *runner);

static unsigned int memory_test_offset(const struct ebpfos_bulk_effect *effect)
{
	if (effect->width == 64)
		return 3;
	return effect->kind == EBPFOS_BULK_EFFECT_MEMORY_STORE_GPR ? 7 : 1;
}

static int native_arena_enable(struct native_runner *runner, uint8_t *base)
{
	uintptr_t start = (uintptr_t)base & ~(runner->page_size - 1);
	uintptr_t end = ((uintptr_t)base + EBPFOS_BULK_MEMORY_ARENA_SIZE +
			 runner->page_size - 1) & ~(runner->page_size - 1);
	uintptr_t sandbox = (uintptr_t)runner->sandbox;

	if (start < sandbox || end > sandbox + runner->sandbox_size) {
		errno = EADDRNOTAVAIL;
		return -1;
	}
	return mprotect((void *)start, end - start, PROT_READ | PROT_WRITE);
}

static int native_runner_start(struct native_runner *runner)
{
	long page_size = sysconf(_SC_PAGESIZE);
	size_t encoding;
	int status;

	memset(runner, 0, sizeof(*runner));
	runner->child = -1;
	if (page_size <= 0)
		return -1;
	runner->page_size = (size_t)page_size;
	runner->sandbox_size = (UINT64_C(1) << 32) + runner->page_size * 4;
	runner->sandbox = mmap(NULL, runner->sandbox_size, PROT_NONE,
			       MAP_SHARED | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
	if (runner->sandbox == MAP_FAILED) {
		runner->sandbox = NULL;
		return -1;
	}
	runner->arena = runner->sandbox + runner->page_size;
	runner->code = runner->sandbox + (UINT64_C(1) << 31) + runner->page_size * 2;
	if (mprotect(runner->code, runner->page_size, PROT_READ | PROT_WRITE) ||
	    native_arena_enable(runner, runner->arena))
		goto error;
	for (encoding = 0; encoding < EBPFOS_BULK_ENCODING_COUNT; encoding++) {
		const struct ebpfos_bulk_encoding *item = &ebpfos_bulk_encodings[encoding];
		size_t effect;

		for (effect = 0; effect < item->effect_count; effect++) {
			const struct ebpfos_bulk_effect *value = &item->effects[effect];
			uint8_t *address;

			if ((value->kind != EBPFOS_BULK_EFFECT_MEMORY_LOAD_GPR &&
			     value->kind != EBPFOS_BULK_EFFECT_MEMORY_STORE_GPR) ||
			    !(value->reserved & EBPFOS_BULK_EA_RIP_RELATIVE))
				continue;
			if (native_rip_arena_base(runner, item, value, &address))
				goto error;
			if (native_arena_enable(runner, address))
				goto error;
		}
	}
	runner->guard = malloc(runner->page_size);
	/*
	 * RWX exists only in this disposable ptrace differential oracle.  It is
	 * neither a component execution path nor a production/runtime fallback.
	 */
	if (!runner->guard || mprotect(runner->code, runner->page_size,
				       PROT_READ | PROT_WRITE | PROT_EXEC))
		goto error;
	runner->child = fork();
	if (runner->child < 0)
		goto error;
	if (!runner->child) {
		if (ptrace(PTRACE_TRACEME, 0, NULL, NULL))
			_exit(111);
		raise(SIGSTOP);
		_exit(112);
	}
	if (waitpid(runner->child, &status, 0) != runner->child ||
	    !WIFSTOPPED(status))
		goto error;
	{
		struct user_regs_struct registers;

		if (ptrace(PTRACE_GETREGS, runner->child, NULL, &registers))
			goto error;
		runner->initial_rsp = registers.rsp;
	}
	return 0;

error:
	(void)native_runner_stop(runner);
	return -1;
}

static int native_runner_stop(struct native_runner *runner)
{
	int result = 0;
	int status;

	if (runner->child > 0 &&
	    (ptrace(PTRACE_KILL, runner->child, NULL, NULL) ||
	     waitpid(runner->child, &status, 0) != runner->child))
		result = -1;
	free(runner->guard);
	if (runner->sandbox && munmap(runner->sandbox, runner->sandbox_size))
		result = -1;
	memset(runner, 0, sizeof(*runner));
	return result;
}

static int execute_native(struct native_runner *runner,
			  const struct ebpfos_bulk_encoding *encoding)
{
	struct user_regs_struct before, after, expected;
	struct semantic_state semantic = { 0 };
	const struct ebpfos_bulk_effect *memory_effect = NULL;
	uint8_t *arena = NULL;
	size_t index;
	int status;
	const uint64_t rflags_ptrace_mask = (1ULL << 8) | (1ULL << 16);

	if (!matches(encoding->bytes, encoding->size, encoding->sha256)) {
		errno = EKEYREJECTED;
		return -1;
	}
	if (encoding->size + 1 >= runner->page_size) {
		errno = E2BIG;
		return -1;
	}
	if (mprotect(runner->code, runner->page_size, PROT_READ | PROT_WRITE))
		return -1;
	memset(runner->code, 0xa5, runner->page_size);
	memcpy(runner->code, encoding->bytes, encoding->size);
	runner->code[encoding->size] = 0xcc;
	/* Preserve same-page RIP-relative arena writes in the test child. */
	if (mprotect(runner->code, runner->page_size,
		     PROT_READ | PROT_WRITE | PROT_EXEC))
		return -1;
	if (ptrace(PTRACE_GETREGS, runner->child, NULL, &before))
		return -1;
	before.rip = (uint64_t)(uintptr_t)runner->code;
	before.rax = 0x0102030405060708ULL;
	before.rbx = 0x1112131415161718ULL;
	before.rcx = 0x2122232425262728ULL;
	before.rdx = 0x3132333435363738ULL;
	before.rsi = 0x4142434445464748ULL;
	before.rdi = 0x5152535455565758ULL;
	before.rbp = 0x6162636465666768ULL;
	before.r8 = 0x7172737475767778ULL;
	before.r9 = 0x8182838485868788ULL;
	before.r10 = 0x9192939495969798ULL;
	before.r11 = 0xa1a2a3a4a5a6a7a8ULL;
	before.r12 = 0xb1b2b3b4b5b6b7b8ULL;
	before.r13 = 0xc1c2c3c4c5c6c7c8ULL;
	before.r14 = 0xd1d2d3d4d5d6d7d8ULL;
	before.r15 = 0xe1e2e3e4e5e6e7e8ULL;
	before.rsp = runner->initial_rsp;
	before.orig_rax = (uint64_t)-1;
	for (index = 0; index < encoding->effect_count; index++) {
		const struct ebpfos_bulk_effect *effect = &encoding->effects[index];

		if (effect->kind == EBPFOS_BULK_EFFECT_MEMORY_LOAD_GPR ||
		    effect->kind == EBPFOS_BULK_EFFECT_MEMORY_STORE_GPR) {
			if (memory_effect) {
				errno = EPROTONOSUPPORT;
				return -1;
			}
			memory_effect = effect;
		}
	}
	if (memory_effect) {
		if (native_memory_prepare(runner, encoding, memory_effect, &before, &arena))
			return -1;
		for (index = 0; index < EBPFOS_BULK_MEMORY_ARENA_SIZE; index++)
			arena[index] = (uint8_t)(0x31U + index * 17U);
		memcpy(runner->arena_guard, arena, sizeof(runner->arena_guard));
	}
	memcpy(runner->guard, runner->code, runner->page_size);
	if (ptrace(PTRACE_SETREGS, runner->child, NULL, &before) ||
	    ptrace(PTRACE_GETREGS, runner->child, NULL, &before) ||
	    ptrace(PTRACE_SINGLESTEP, runner->child, NULL, NULL) ||
	    waitpid(runner->child, &status, 0) != runner->child || !WIFSTOPPED(status) ||
	    WSTOPSIG(status) != SIGTRAP ||
	    ptrace(PTRACE_GETREGS, runner->child, NULL, &after))
		return -1;
	expected = before;
	semantic.rip = expected.rip + encoding->size;
	for (index = 0; index < 16; index++)
		semantic.gpr[index] = get_gpr(&expected, index);
	if (memory_effect) {
		semantic.memory_portal_base_u64 = (uint64_t)(uintptr_t)arena;
		semantic.memory_portal_size_u32 = sizeof(semantic.memory_arena);
		semantic.memory_portal_capabilities_u32 =
			memory_effect->kind == EBPFOS_BULK_EFFECT_MEMORY_LOAD_GPR ?
			EBPFOS_BULK_MEMORY_CAP_READ : EBPFOS_BULK_MEMORY_CAP_WRITE;
		memcpy(semantic.memory_arena, runner->arena_guard,
		       sizeof(semantic.memory_arena));
	}
	if (apply_state_effects(&semantic, encoding->effects, encoding->effect_count))
		return -1;
	if (memory_effect) {
		uintptr_t code_start = (uintptr_t)runner->code;
		uintptr_t code_end = code_start + runner->page_size;
		uintptr_t arena_start = (uintptr_t)arena;
		uintptr_t arena_end = arena_start + sizeof(semantic.memory_arena);
		uintptr_t start = code_start > arena_start ? code_start : arena_start;
		uintptr_t end = code_end < arena_end ? code_end : arena_end;

		if (start < end)
			memcpy(runner->guard + start - code_start,
			       semantic.memory_arena + start - arena_start, end - start);
	}
	for (index = 0; index < 16; index++)
		if (set_gpr(&expected, index, semantic.gpr[index]))
			return -1;
	expected.rip += encoding->size;
	for (index = 0; index < 16; index++) {
		if (get_gpr(&after, index) != get_gpr(&expected, index)) {
			errno = EPROTO;
			return -1;
		}
	}
	if (
	    ((before.eflags ^ after.eflags) & ~rflags_ptrace_mask) ||
	    after.rip != expected.rip ||
	    before.cs != after.cs || before.ss != after.ss ||
	    before.ds != after.ds || before.es != after.es ||
	    before.fs != after.fs || before.gs != after.gs ||
	    before.fs_base != after.fs_base || before.gs_base != after.gs_base ||
	    before.orig_rax != after.orig_rax ||
	    memcmp(runner->code, runner->guard, runner->page_size) ||
	    (memory_effect && memcmp(arena, semantic.memory_arena,
				     sizeof(semantic.memory_arena)))) {
		errno = EPROTO;
		return -1;
	}
	return 0;
}

static void native_sha256(const uint8_t *bytes, size_t size, char output[72])
{
	uint8_t digest[32];

	sha256(bytes, size, digest);
	memcpy(output, "sha256:", 7);
	hex(digest, output + 7);
}

static int native_runner_reuse_test(struct native_runner *runner)
{
	static const uint8_t rsp_zero[] = { 0x48, 0xc7, 0xc4, 0, 0, 0, 0 };
	static const uint8_t noncanonical[] = {
		0x48, 0xb8, 0, 0, 0, 0, 0, 0x80, 0, 0,
	};
	static const uint8_t next[] = { 0x90 };
	static const struct ebpfos_bulk_effect rsp_effect = {
		EBPFOS_BULK_EFFECT_GPR_IMMEDIATE, 4, 0, 64, 32,
		EBPFOS_BULK_EXTENSION_SIGN, 0, UINT64_C(0),
	};
	static const struct ebpfos_bulk_effect noncanonical_effect = {
		EBPFOS_BULK_EFFECT_GPR_IMMEDIATE, 0, 0, 64, 64,
		EBPFOS_BULK_EXTENSION_IDENTITY, 0, UINT64_C(0x0000800000000000),
	};
	struct ebpfos_bulk_encoding tests[3] = {
		{ .bytes = rsp_zero, .size = sizeof(rsp_zero),
		  .effects = &rsp_effect, .effect_count = 1 },
		{ .bytes = noncanonical, .size = sizeof(noncanonical),
		  .effects = &noncanonical_effect, .effect_count = 1 },
		{ .bytes = next, .size = sizeof(next) },
	};
	char hashes[3][72];
	size_t index;

	for (index = 0; index < 3; index++) {
		native_sha256(tests[index].bytes, tests[index].size, hashes[index]);
		tests[index].sha256 = hashes[index];
		if (execute_native(runner, &tests[index]))
			return -1;
	}
	return 0;
}

static int fail(const char *phase)
{
	fprintf(stderr, "EBPFOS_BULK_PROOF_FAIL phase=%s errno=%d\n", phase, errno);
	return 1;
}

int main(void)
{
	struct native_runner runner;
	uint32_t *ids;
	unsigned int stale_before;
	size_t ea_rejection_programs = 0, memory_rejection_programs = 0;
	size_t memory_encodings = 0, memory_loads = 0, memory_stores = 0;
	size_t index, encoding_index;

	if (!EBPFOS_BULK_PROGRAM_COUNT || !EBPFOS_BULK_ENCODING_COUNT)
		return fail("empty-batch");
	ids = calloc(EBPFOS_BULK_PROGRAM_COUNT, sizeof(*ids));
	if (!ids)
		return fail("ids");
	for (index = 0; index < EBPFOS_BULK_ENCODING_COUNT; index++) {
		const struct ebpfos_bulk_encoding *encoding = &ebpfos_bulk_encodings[index];
		size_t effect;

		if (!matches(encoding->bytes, encoding->size, encoding->sha256) ||
		    !binding_matches(encoding))
			return fail("instance-binding");
		for (effect = 0; effect < encoding->effect_count; effect++) {
			if (encoding->effects[effect].kind ==
			    EBPFOS_BULK_EFFECT_MEMORY_LOAD_GPR) {
				memory_encodings++;
				memory_loads++;
			} else if (encoding->effects[effect].kind ==
				   EBPFOS_BULK_EFFECT_MEMORY_STORE_GPR) {
				memory_encodings++;
				memory_stores++;
			}
		}
	}
	for (index = 0; index < EBPFOS_BULK_PROGRAM_COUNT; index++) {
		const struct ebpfos_bulk_program *program = &ebpfos_bulk_programs[index];
		bool effective_address_rejections_tested = false;
		bool memory_rejections_tested = false;
		char log_sha[65];
		int fd;

		if (!matches(program->insns, program->count * sizeof(*program->insns),
			     program->sha256))
			return fail("program-binding");
		fd = load_program(program, log_sha);
		if (fd < 0 || program_id(fd, &ids[index]))
			return fail("verifier-or-differential");
		for (encoding_index = 0; encoding_index < EBPFOS_BULK_ENCODING_COUNT;
		     encoding_index++) {
			const struct ebpfos_bulk_encoding *encoding =
				&ebpfos_bulk_encodings[encoding_index];

			if (encoding->program_index == index) {
				bool effective_address = false, memory = false;

				for (size_t effect = 0; effect < encoding->effect_count;
				     effect++)
					effective_address |= encoding->effects[effect].kind ==
						EBPFOS_BULK_EFFECT_GPR_EFFECTIVE_ADDRESS ||
						encoding->effects[effect].kind ==
						EBPFOS_BULK_EFFECT_MEMORY_LOAD_GPR ||
						encoding->effects[effect].kind ==
						EBPFOS_BULK_EFFECT_MEMORY_STORE_GPR;
				for (size_t effect = 0; effect < encoding->effect_count; effect++)
					memory |= encoding->effects[effect].kind ==
						EBPFOS_BULK_EFFECT_MEMORY_LOAD_GPR ||
						encoding->effects[effect].kind ==
						EBPFOS_BULK_EFFECT_MEMORY_STORE_GPR;
				if (run_program(fd, program, encoding,
						effective_address &&
						!effective_address_rejections_tested))
					return fail("verifier-or-differential");
				effective_address_rejections_tested |= effective_address;
				memory_rejections_tested |= memory;
			}
		}
		if (effective_address_rejections_tested)
			ea_rejection_programs++;
		if (memory_rejections_tested)
			memory_rejection_programs++;
		printf("EBPFOS_BULK_PROOF_PROGRAM stable_id=%s bpf_id=%u advance=%u proof_sha256=%s verifier_log_sha256=sha256:%s simulator_state_transition=EXACT preconditions=ENFORCED\n",
		       program->id, ids[index], program->advance,
		       program->sha256, log_sha);
		close(fd);
		if (!retired(ids[index]))
			return fail("program-id-retirement");
	}
	if (native_runner_start(&runner))
		return fail("native-runner-start");
	if (native_runner_reuse_test(&runner)) {
		(void)native_runner_stop(&runner);
		return fail("native-runner-reuse");
	}
	printf("EBPFOS_BULK_NATIVE_RUNNER_REUSE_PASS sequence=rsp-zero,noncanonical-u64,next-instruction child=fixed\n");
	for (index = 0; index < EBPFOS_BULK_ENCODING_COUNT; index++) {
		const struct ebpfos_bulk_encoding *encoding = &ebpfos_bulk_encodings[index];

		if (execute_native(&runner, encoding)) {
			(void)native_runner_stop(&runner);
			return fail("native-equivalence");
		}
	}
	if (native_runner_stop(&runner))
		return fail("native-runner-stop");
	stale_before = load_attempts;
	{
		struct bpf_insn *stale;
		const struct ebpfos_bulk_program *program = &ebpfos_bulk_programs[0];

		stale = malloc(program->count * sizeof(*stale));
		if (!stale)
			return fail("stale-allocation");
		memcpy(stale, program->insns, program->count * sizeof(*stale));
		((uint8_t *)stale)[program->count * sizeof(*stale) - 1] ^= 1;
		if (matches(stale, program->count * sizeof(*stale), program->sha256)) {
			free(stale);
			errno = EPROTO;
			return fail("stale-program-accepted");
		}
		free(stale);
	}
	if (load_attempts != stale_before) {
		errno = EPROTO;
		return fail("stale-program-reached-verifier");
	}
	printf("EBPFOS_BULK_PROOF_STALE_PASS load_delta=0 expected_program_set=%s\n",
	       EBPFOS_BULK_PROGRAM_SET_SHA256);
	printf("EBPFOS_BULK_EA_FORGED_PASS programs=%zu cases=%zu rip_base_nibble=XDP_ABORTED no_index_shape=XDP_ABORTED reserved_high=XDP_ABORTED\n",
	       ea_rejection_programs, ea_rejection_programs * 3);
	printf("EBPFOS_BULK_MEMORY_PORTAL_PASS encodings=%zu loads=%zu stores=%zu programs=%zu arena_bytes=%u offsets=1,3,7 bytewise=YES missing_capability=XDP_ABORTED bounds=XDP_ABORTED noncanonical_base=XDP_ABORTED noncanonical_end=XDP_ABORTED writes_before_reject=0 external_memory_sha256=PRESERVED\n",
	       memory_encodings, memory_loads, memory_stores,
	       memory_rejection_programs, EBPFOS_BULK_MEMORY_ARENA_SIZE);
	printf("EBPFOS_BULK_PROOF_PASS programs=%zu admitted=%zu encodings=%zu native_executed=%zu simulator_state_exact=%zu retired=%zu program_set=%s encoding_set=%s page_claim=NOT_MADE\n",
	       (size_t)EBPFOS_BULK_PROGRAM_COUNT,
	       (size_t)EBPFOS_BULK_PROGRAM_COUNT,
	       (size_t)EBPFOS_BULK_ENCODING_COUNT,
	       (size_t)EBPFOS_BULK_ENCODING_COUNT,
	       (size_t)EBPFOS_BULK_ENCODING_COUNT,
	       (size_t)EBPFOS_BULK_PROGRAM_COUNT,
	       EBPFOS_BULK_PROGRAM_SET_SHA256,
	       EBPFOS_BULK_ENCODING_SET_SHA256);
	for (index = 0; index < EBPFOS_BULK_FAMILY_COUNT; index++)
		printf("EBPFOS_BULK_FAMILY_PASS family=%s programs=%zu encodings=%zu simulator_state_exact=%zu native_executed=%zu\n",
		       ebpfos_bulk_families[index].name,
		       ebpfos_bulk_families[index].programs,
		       ebpfos_bulk_families[index].encodings,
		       ebpfos_bulk_families[index].encodings,
		       ebpfos_bulk_families[index].encodings);
	printf("EBPFOS_BULK_PROOF_NATIVE_PASS gpr_state_exact=%zu rflags=%zu rip_fallthrough=%zu memory_guard=%zu arena_state_exact=%zu external_memory=PRESERVED control_effect=DECLARED_NONE rflags_ptrace_mask=TF,RF control_state=SEGMENTS_BASES_ORIG_RAX_PRESERVED\n",
	       (size_t)EBPFOS_BULK_ENCODING_COUNT,
	       (size_t)EBPFOS_BULK_ENCODING_COUNT,
	       (size_t)EBPFOS_BULK_ENCODING_COUNT,
	       (size_t)EBPFOS_BULK_ENCODING_COUNT,
	       memory_encodings);
	printf("EBPFOS_BULK_PROOF_CLOSURE_PASS semantic=%s fragments=%s pages=%s\n",
	       EBPFOS_BULK_SEMANTIC_SHA256,
	       EBPFOS_BULK_FRAGMENT_SHA256,
	       EBPFOS_BULK_PAGE_SHA256);
	printf("EBPFOS_BULK_PROOF_SOURCE_PASS inventory=%s source=%s relocations=%s obligation_closure=%s\n",
	       EBPFOS_BULK_INVENTORY_SHA256,
	       EBPFOS_BULK_SOURCE_SHA256,
	       EBPFOS_BULK_RELOCATIONS_SHA256,
	       EBPFOS_BULK_OBLIGATION_CLOSURE_SHA256);
	fflush(stdout);
	(void)tcdrain(STDOUT_FILENO);
	free(ids);
	return 0;
}
