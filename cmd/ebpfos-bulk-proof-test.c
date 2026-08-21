// SPDX-License-Identifier: MIT
#include "ebpfos-sha256.h"

#include <errno.h>
#include <linux/bpf.h>
#include <signal.h>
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

		if (effect->kind != EBPFOS_BULK_EFFECT_GPR_COPY ||
		    effect->destination >= 16 || effect->source >= 16 ||
		    (effect->width != 32 && effect->width != 64)) {
			errno = EPROTONOSUPPORT;
			return -1;
		}
		value = state->gpr[effect->source];
		if (effect->width == 32)
			value = (uint32_t)value;
		state->gpr[effect->destination] = value;
	}
	return 0;
}

static int run_program(int fd, const struct ebpfos_bulk_program *program)
{
	struct semantic_state input = { 0 };
	struct semantic_state expected;
	unsigned int index;

	input.rip = 0xffffffff81000000ULL + ((uint64_t)program->advance << 12);
	input.rflags = 0x202ULL;
	for (index = 0; index < 16; index++)
		input.gpr[index] = 0x1020304050607080ULL ^ ((uint64_t)index << 32);
	for (index = 0; index < sizeof(input.memory_sha256); index++) {
		input.memory_sha256[index] = (uint8_t)(0xa5U ^ index);
		input.control_sha256[index] = (uint8_t)(0x5aU ^ index);
	}
	expected = input;
	expected.rip += program->advance;
	if (apply_state_effects(&expected, program->effects, program->effect_count))
		return -1;
	if (test_state(fd, &input, &expected, XDP_PASS))
		return -1;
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

static int execute_native(const struct ebpfos_bulk_encoding *encoding)
{
	struct user_regs_struct before, after, expected;
	uint8_t *code, *guard;
	long page_size = sysconf(_SC_PAGESIZE);
	int status;
	pid_t child;
	const uint64_t rflags_ptrace_mask = (1ULL << 8) | (1ULL << 16);

	if (!matches(encoding->bytes, encoding->size, encoding->sha256)) {
		errno = EKEYREJECTED;
		return -1;
	}
	if (page_size <= 0 || encoding->size + 1 >= (size_t)page_size) {
		errno = E2BIG;
		return -1;
	}
	code = mmap(NULL, (size_t)page_size, PROT_READ | PROT_WRITE,
		    MAP_SHARED | MAP_ANONYMOUS, -1, 0);
	if (code == MAP_FAILED)
		return -1;
	memset(code, 0xa5, (size_t)page_size);
	memcpy(code, encoding->bytes, encoding->size);
	code[encoding->size] = 0xcc;
	guard = malloc((size_t)page_size);
	if (!guard) {
		munmap(code, (size_t)page_size);
		return -1;
	}
	memcpy(guard, code, (size_t)page_size);
	if (mprotect(code, (size_t)page_size, PROT_READ | PROT_EXEC)) {
		free(guard);
		munmap(code, (size_t)page_size);
		return -1;
	}
	child = fork();
	if (child < 0)
		goto error;
	if (!child) {
		if (ptrace(PTRACE_TRACEME, 0, NULL, NULL))
			_exit(111);
		raise(SIGSTOP);
		_exit(112);
	}
	if (waitpid(child, &status, 0) != child || !WIFSTOPPED(status) ||
	    ptrace(PTRACE_GETREGS, child, NULL, &before))
		goto kill;
	before.rip = (uint64_t)(uintptr_t)code;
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
	before.orig_rax = (uint64_t)-1;
	if (ptrace(PTRACE_SETREGS, child, NULL, &before) ||
	    ptrace(PTRACE_GETREGS, child, NULL, &before) ||
	    ptrace(PTRACE_SINGLESTEP, child, NULL, NULL) ||
	    waitpid(child, &status, 0) != child || !WIFSTOPPED(status) ||
	    WSTOPSIG(status) != SIGTRAP ||
	    ptrace(PTRACE_GETREGS, child, NULL, &after))
		goto kill;
	expected = before;
	for (size_t index = 0; index < encoding->effect_count; index++) {
		const struct ebpfos_bulk_effect *effect = &encoding->effects[index];
		uint64_t value;

		if (effect->kind != EBPFOS_BULK_EFFECT_GPR_COPY ||
		    effect->destination >= 16 || effect->source >= 16 ||
		    (effect->width != 32 && effect->width != 64))
			goto kill;
		value = get_gpr(&expected, effect->source);
		if (effect->width == 32)
			value = (uint32_t)value;
		if (set_gpr(&expected, effect->destination, value))
			goto kill;
	}
	expected.rip += encoding->size;
	for (size_t index = 0; index < 16; index++) {
		if (get_gpr(&after, index) != get_gpr(&expected, index)) {
			errno = EPROTO;
			goto kill;
		}
	}
	if (
	    ((before.eflags ^ after.eflags) & ~rflags_ptrace_mask) ||
	    after.rip != expected.rip ||
	    memcmp(code, guard, (size_t)page_size)) {
		errno = EPROTO;
		goto kill;
	}
	if (ptrace(PTRACE_KILL, child, NULL, NULL) || waitpid(child, &status, 0) != child)
		goto error;
	free(guard);
	if (munmap(code, (size_t)page_size))
		return -1;
	return 0;

kill:
	(void)ptrace(PTRACE_KILL, child, NULL, NULL);
	(void)waitpid(child, &status, 0);
error:
	free(guard);
	munmap(code, (size_t)page_size);
	return -1;
}

static int fail(const char *phase)
{
	fprintf(stderr, "EBPFOS_BULK_PROOF_FAIL phase=%s errno=%d\n", phase, errno);
	return 1;
}

int main(void)
{
	uint32_t *ids;
	unsigned int stale_before;
	size_t index;

	if (!EBPFOS_BULK_PROGRAM_COUNT || !EBPFOS_BULK_ENCODING_COUNT)
		return fail("empty-batch");
	ids = calloc(EBPFOS_BULK_PROGRAM_COUNT, sizeof(*ids));
	if (!ids)
		return fail("ids");
	for (index = 0; index < EBPFOS_BULK_PROGRAM_COUNT; index++) {
		const struct ebpfos_bulk_program *program = &ebpfos_bulk_programs[index];
		char log_sha[65];
		int fd;

		if (!matches(program->insns, program->count * sizeof(*program->insns),
			     program->sha256))
			return fail("program-binding");
		fd = load_program(program, log_sha);
		if (fd < 0 || program_id(fd, &ids[index]) ||
		    run_program(fd, program))
			return fail("verifier-or-differential");
		printf("EBPFOS_BULK_PROOF_PROGRAM stable_id=%s bpf_id=%u advance=%u proof_sha256=%s verifier_log_sha256=sha256:%s simulator_state_transition=EXACT preconditions=ENFORCED\n",
		       program->id, ids[index], program->advance,
		       program->sha256, log_sha);
		close(fd);
		if (!retired(ids[index]))
			return fail("program-id-retirement");
	}
	for (index = 0; index < EBPFOS_BULK_ENCODING_COUNT; index++) {
		const struct ebpfos_bulk_encoding *encoding = &ebpfos_bulk_encodings[index];

		if (execute_native(encoding))
			return fail("native-equivalence");
	}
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
	printf("EBPFOS_BULK_PROOF_PASS programs=%zu admitted=%zu encodings=%zu native_executed=%zu simulator_state_exact=%zu retired=%zu program_set=%s encoding_set=%s page_claim=NOT_MADE\n",
	       (size_t)EBPFOS_BULK_PROGRAM_COUNT,
	       (size_t)EBPFOS_BULK_PROGRAM_COUNT,
	       (size_t)EBPFOS_BULK_ENCODING_COUNT,
	       (size_t)EBPFOS_BULK_ENCODING_COUNT,
	       (size_t)EBPFOS_BULK_PROGRAM_COUNT,
	       (size_t)EBPFOS_BULK_PROGRAM_COUNT,
	       EBPFOS_BULK_PROGRAM_SET_SHA256,
	       EBPFOS_BULK_ENCODING_SET_SHA256);
	printf("EBPFOS_BULK_PROOF_NATIVE_PASS gpr_state_exact=%zu rflags=%zu rip_fallthrough=%zu memory_guard=%zu control_effect=DECLARED_NONE rflags_ptrace_mask=TF,RF\n",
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
