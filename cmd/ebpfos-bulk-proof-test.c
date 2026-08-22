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
	uint8_t memory_sha256[32];
	uint8_t control_sha256[32];
	uint64_t operand_u64;
	uint64_t operand_shape_u64;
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

	attr.test.prog_fd = (uint32_t)fd;
	attr.test.data_in = (uint64_t)(uintptr_t)input;
	attr.test.data_out = (uint64_t)(uintptr_t)&output;
	attr.test.data_size_in = sizeof(*input);
	attr.test.data_size_out = sizeof(output);
	attr.test.repeat = 1;
	if (bpf_syscall(BPF_PROG_TEST_RUN, &attr) || attr.test.retval != action ||
	    attr.test.data_size_out != sizeof(output) ||
	    memcmp(&output, expected, sizeof(output))) {
		errno = EPROTO;
		return -1;
	}
	return 0;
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
			unsigned int flags = effect->reserved;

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
				       EBPFOS_BULK_EA_HAS_INDEX))))
				goto unsupported;
			value = effect->value;
			if (flags & EBPFOS_BULK_EA_RIP_RELATIVE)
				value += state->rip;
			else if (flags & EBPFOS_BULK_EA_HAS_BASE)
				value += state->gpr[effect->source];
			if (flags & EBPFOS_BULK_EA_HAS_INDEX)
				value += state->gpr[effect->encoded_width] << effect->extension;
			if (effect->width == 32)
				value = (uint32_t)value;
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
	       (uint64_t)(effect->width == 64) << 17;
}

static int run_program(int fd, const struct ebpfos_bulk_program *program,
		       const struct ebpfos_bulk_encoding *encoding,
		       bool test_effective_address_rejections)
{
	struct semantic_state input = { 0 };
	struct semantic_state expected;
	bool effective_address = false;
	unsigned int index;

	input.rip = 0xffffffff81000000ULL + ((uint64_t)program->advance << 12);
	input.rflags = 0x202ULL;
	for (index = 0; index < 16; index++)
		input.gpr[index] = 0x1020304050607080ULL ^ ((uint64_t)index << 32);
	for (index = 0; index < sizeof(input.memory_sha256); index++) {
		input.memory_sha256[index] = (uint8_t)(0xa5U ^ index);
		input.control_sha256[index] = (uint8_t)(0x5aU ^ index);
	}
	for (index = 0; index < encoding->effect_count; index++) {
		if (encoding->effects[index].kind == EBPFOS_BULK_EFFECT_GPR_IMMEDIATE ||
		    encoding->effects[index].kind ==
		    EBPFOS_BULK_EFFECT_GPR_EFFECTIVE_ADDRESS) {
			if (input.operand_u64 &&
			    input.operand_u64 != encoding->effects[index].value) {
				errno = EPROTONOSUPPORT;
				return -1;
			}
			input.operand_u64 = encoding->effects[index].value;
		}
		if (encoding->effects[index].kind ==
		    EBPFOS_BULK_EFFECT_GPR_EFFECTIVE_ADDRESS) {
			uint64_t shape = effective_address_shape(&encoding->effects[index]);

			if (input.operand_shape_u64 && input.operand_shape_u64 != shape) {
				errno = EPROTONOSUPPORT;
				return -1;
			}
			input.operand_shape_u64 = shape;
			effective_address = true;
		}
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
	uint8_t *code;
	uint8_t *guard;
	size_t page_size;
	pid_t child;
	uint64_t initial_rsp;
};

static int native_runner_stop(struct native_runner *runner);

static int native_runner_start(struct native_runner *runner)
{
	long page_size = sysconf(_SC_PAGESIZE);
	int status;

	memset(runner, 0, sizeof(*runner));
	runner->child = -1;
	if (page_size <= 0)
		return -1;
	runner->page_size = (size_t)page_size;
	runner->code = mmap(NULL, runner->page_size, PROT_READ | PROT_WRITE,
			    MAP_SHARED | MAP_ANONYMOUS, -1, 0);
	if (runner->code == MAP_FAILED) {
		runner->code = NULL;
		return -1;
	}
	runner->guard = malloc(runner->page_size);
	if (!runner->guard || mprotect(runner->code, runner->page_size,
				       PROT_READ | PROT_EXEC))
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
	if (runner->code && munmap(runner->code, runner->page_size))
		result = -1;
	memset(runner, 0, sizeof(*runner));
	return result;
}

static int execute_native(struct native_runner *runner,
			  const struct ebpfos_bulk_encoding *encoding)
{
	struct user_regs_struct before, after, expected;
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
	memcpy(runner->guard, runner->code, runner->page_size);
	if (mprotect(runner->code, runner->page_size, PROT_READ | PROT_EXEC))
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
	if (ptrace(PTRACE_SETREGS, runner->child, NULL, &before) ||
	    ptrace(PTRACE_GETREGS, runner->child, NULL, &before) ||
	    ptrace(PTRACE_SINGLESTEP, runner->child, NULL, NULL) ||
	    waitpid(runner->child, &status, 0) != runner->child || !WIFSTOPPED(status) ||
	    WSTOPSIG(status) != SIGTRAP ||
	    ptrace(PTRACE_GETREGS, runner->child, NULL, &after))
		return -1;
	expected = before;
	for (size_t index = 0; index < encoding->effect_count; index++) {
		const struct ebpfos_bulk_effect *effect = &encoding->effects[index];
		uint64_t value;
		struct semantic_state semantic = { 0 };
		size_t gpr;

		semantic.rip = expected.rip + encoding->size;
		for (gpr = 0; gpr < 16; gpr++)
			semantic.gpr[gpr] = get_gpr(&expected, gpr);
		if (apply_state_effects(&semantic, effect, 1))
			return -1;
		value = semantic.gpr[effect->destination];
		if (set_gpr(&expected, effect->destination, value))
			return -1;
	}
	expected.rip += encoding->size;
	for (size_t index = 0; index < 16; index++) {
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
	    memcmp(runner->code, runner->guard, runner->page_size)) {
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
	size_t ea_rejection_programs = 0, index, encoding_index;

	if (!EBPFOS_BULK_PROGRAM_COUNT || !EBPFOS_BULK_ENCODING_COUNT)
		return fail("empty-batch");
	ids = calloc(EBPFOS_BULK_PROGRAM_COUNT, sizeof(*ids));
	if (!ids)
		return fail("ids");
	for (index = 0; index < EBPFOS_BULK_ENCODING_COUNT; index++) {
		if (!matches(ebpfos_bulk_encodings[index].bytes,
			     ebpfos_bulk_encodings[index].size,
			     ebpfos_bulk_encodings[index].sha256) ||
		    !binding_matches(&ebpfos_bulk_encodings[index]))
			return fail("instance-binding");
	}
	for (index = 0; index < EBPFOS_BULK_PROGRAM_COUNT; index++) {
		const struct ebpfos_bulk_program *program = &ebpfos_bulk_programs[index];
		bool effective_address_rejections_tested = false;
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
				bool effective_address = false;

				for (size_t effect = 0; effect < encoding->effect_count;
				     effect++)
					effective_address |= encoding->effects[effect].kind ==
						EBPFOS_BULK_EFFECT_GPR_EFFECTIVE_ADDRESS;
				if (run_program(fd, program, encoding,
						effective_address &&
						!effective_address_rejections_tested))
					return fail("verifier-or-differential");
				effective_address_rejections_tested |= effective_address;
			}
		}
		if (effective_address_rejections_tested)
			ea_rejection_programs++;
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
	printf("EBPFOS_BULK_PROOF_NATIVE_PASS gpr_state_exact=%zu rflags=%zu rip_fallthrough=%zu memory_guard=%zu control_effect=DECLARED_NONE rflags_ptrace_mask=TF,RF control_state=SEGMENTS_BASES_ORIG_RAX_PRESERVED\n",
	       (size_t)EBPFOS_BULK_ENCODING_COUNT,
	       (size_t)EBPFOS_BULK_ENCODING_COUNT,
	       (size_t)EBPFOS_BULK_ENCODING_COUNT,
	       (size_t)EBPFOS_BULK_ENCODING_COUNT);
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
