// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"

#include <errno.h>
#include <linux/bpf.h>
#include <linux/unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

#ifndef __NR_bpf
#error "bpf syscall number is unavailable"
#endif

#define PROVIDER_FLAGS (BPF_F_SLEEPABLE | EBPFOS_BPF_F_PROVIDER)
#define V1_VALUE_SIZE 256U
#define V1_MAX_ENTRIES 131073U
#define LOG_SIZE (256U * 1024U)
#define MAX_INSNS 64U

#define INSN(_code, _dst, _src, _off, _imm) \
	((struct bpf_insn){ .code = (_code), .dst_reg = (_dst), \
		.src_reg = (_src), .off = (_off), .imm = (_imm) })
#define MOV64_REG(_dst, _src) \
	INSN(BPF_ALU64 | BPF_MOV | BPF_X, (_dst), (_src), 0, 0)
#define MOV64_IMM(_dst, _imm) \
	INSN(BPF_ALU64 | BPF_MOV | BPF_K, (_dst), 0, 0, (_imm))
#define ALU64_IMM(_op, _dst, _imm) \
	INSN(BPF_ALU64 | (_op) | BPF_K, (_dst), 0, 0, (_imm))
#define ALU64_REG(_op, _dst, _src) \
	INSN(BPF_ALU64 | (_op) | BPF_X, (_dst), (_src), 0, 0)
#define ST_MEM(_size, _dst, _off, _imm) \
	INSN(BPF_ST | (_size) | BPF_MEM, (_dst), 0, (_off), (_imm))
#define STX_MEM(_size, _dst, _src, _off) \
	INSN(BPF_STX | (_size) | BPF_MEM, (_dst), (_src), (_off), 0)
#define LDX_MEM(_size, _dst, _src, _off) \
	INSN(BPF_LDX | (_size) | BPF_MEM, (_dst), (_src), (_off), 0)
#define CALL_HELPER(_id) INSN(BPF_JMP | BPF_CALL, 0, 0, 0, (_id))
#define EXIT_INSN() INSN(BPF_JMP | BPF_EXIT, 0, 0, 0, 0)

struct program {
	struct bpf_insn insns[MAX_INSNS];
	size_t count;
};

static int bpf_syscall(enum bpf_cmd command, union bpf_attr *attr)
{
	return (int)syscall(__NR_bpf, command, attr, sizeof(*attr));
}

static void emit(struct program *program, struct bpf_insn insn)
{
	if (program->count >= MAX_INSNS) {
		fprintf(stderr, "internal verifier-test program overflow\n");
		_exit(125);
	}
	program->insns[program->count++] = insn;
}

static void emit_map_fd(struct program *program, unsigned int dst, int map_fd)
{
	emit(program, INSN(BPF_LD | BPF_DW | BPF_IMM, dst,
			   BPF_PSEUDO_MAP_FD, 0, map_fd));
	emit(program, INSN(0, 0, 0, 0, 0));
}

static void emit_map_lookup(struct program *program, int map_fd)
{
	emit(program, ST_MEM(BPF_W, BPF_REG_10, -4, 0));
	emit_map_fd(program, BPF_REG_1, map_fd);
	emit(program, MOV64_REG(BPF_REG_2, BPF_REG_10));
	emit(program, ALU64_IMM(BPF_ADD, BPF_REG_2, -4));
	emit(program, CALL_HELPER(BPF_FUNC_map_lookup_elem));
}

static void emit_exit(struct program *program)
{
	emit(program, MOV64_IMM(BPF_REG_0, 0));
	emit(program, EXIT_INSN());
}

static int load_program(const struct program *program, uint32_t flags,
			char *log, size_t log_size)
{
	static const char license[] = "GPL";
	union bpf_attr attr = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = flags,
		.insn_cnt = (uint32_t)program->count,
		.insns = (uint64_t)(uintptr_t)program->insns,
		.license = (uint64_t)(uintptr_t)license,
		.log_buf = (uint64_t)(uintptr_t)log,
		.log_size = (uint32_t)log_size,
		.log_level = 1,
	};

	memset(log, 0, log_size);
	return bpf_syscall(BPF_PROG_LOAD, &attr);
}

static int create_map(enum bpf_map_type type, uint32_t key_size,
		      uint32_t value_size, uint32_t max_entries,
		      uint32_t flags)
{
	union bpf_attr attr = {
		.map_type = type,
		.key_size = key_size,
		.value_size = value_size,
		.max_entries = max_entries,
		.map_flags = flags,
	};

	return bpf_syscall(BPF_MAP_CREATE, &attr);
}

static int create_map_in_map(int inner_map_fd)
{
	union bpf_attr attr = {
		.map_type = BPF_MAP_TYPE_ARRAY_OF_MAPS,
		.key_size = sizeof(uint32_t),
		.value_size = sizeof(uint32_t),
		.max_entries = 1,
		.inner_map_fd = (uint32_t)inner_map_fd,
	};

	return bpf_syscall(BPF_MAP_CREATE, &attr);
}

static int update_fd_map(int map_fd, uint32_t key, int value_fd)
{
	uint32_t value = (uint32_t)value_fd;
	union bpf_attr attr = {
		.map_fd = (uint32_t)map_fd,
		.key = (uint64_t)(uintptr_t)&key,
		.value = (uint64_t)(uintptr_t)&value,
		.flags = BPF_ANY,
	};

	return bpf_syscall(BPF_MAP_UPDATE_ELEM, &attr);
}

static int delete_map_element(int map_fd, uint32_t key)
{
	union bpf_attr attr = {
		.map_fd = (uint32_t)map_fd,
		.key = (uint64_t)(uintptr_t)&key,
	};

	return bpf_syscall(BPF_MAP_DELETE_ELEM, &attr);
}

static int update_array_value(int map_fd, uint32_t key, const void *value)
{
	union bpf_attr attr = {
		.map_fd = (uint32_t)map_fd,
		.key = (uint64_t)(uintptr_t)&key,
		.value = (uint64_t)(uintptr_t)value,
		.flags = BPF_ANY,
	};

	return bpf_syscall(BPF_MAP_UPDATE_ELEM, &attr);
}

static int lookup_array_value(int map_fd, uint32_t key, void *value)
{
	union bpf_attr attr = {
		.map_fd = (uint32_t)map_fd,
		.key = (uint64_t)(uintptr_t)&key,
		.value = (uint64_t)(uintptr_t)value,
	};

	return bpf_syscall(BPF_MAP_LOOKUP_ELEM, &attr);
}

static int freeze_map(int map_fd)
{
	union bpf_attr attr = { .map_fd = (uint32_t)map_fd };

	return bpf_syscall(BPF_MAP_FREEZE, &attr);
}

static int expect_load_failure(const char *name, const struct program *program,
			       uint32_t flags, int wanted_errno,
			       const char *wanted_log, char *log)
{
	int fd;

	errno = 0;
	fd = load_program(program, flags, log, LOG_SIZE);
	if (fd >= 0) {
		close(fd);
		fprintf(stderr, "%s unexpectedly loaded\n", name);
		return -1;
	}
	if (errno != wanted_errno ||
	    (wanted_log && !strstr(log, wanted_log))) {
		fprintf(stderr, "%s failed for the wrong reason: errno=%d log=%s\n",
			name, errno, log);
		return -1;
	}
	printf("EBPFOS_PROVIDER_REJECT_PASS case=%s errno=%d\n", name,
	       wanted_errno);
	return 0;
}

static int expect_syscall_failure(const char *name, enum bpf_cmd command,
				  union bpf_attr *attr, int wanted_errno)
{
	errno = 0;
	if (bpf_syscall(command, attr) != -1 || errno != wanted_errno) {
		fprintf(stderr, "%s syscall mismatch: errno=%d\n", name, errno);
		return -1;
	}
	printf("EBPFOS_PROVIDER_REJECT_PASS case=%s errno=%d\n", name,
	       wanted_errno);
	return 0;
}

static struct program simple_program(int map_fd)
{
	struct program program = {};

	emit_map_lookup(&program, map_fd);
	emit_exit(&program);
	return program;
}

static struct program fixed_ctx_program(int map_fd, int write, int size,
					int offset)
{
	struct program program = {};

	emit(&program, MOV64_REG(BPF_REG_6, BPF_REG_1));
	emit_map_lookup(&program, map_fd);
	if (write)
		emit(&program, ST_MEM(size, BPF_REG_6, offset, 0));
	else
		emit(&program, LDX_MEM(size, BPF_REG_7, BPF_REG_6, offset));
	emit_exit(&program);
	return program;
}

static struct program variable_ctx_program(int map_fd, int base, int mask)
{
	struct program program = {};

	emit(&program, MOV64_REG(BPF_REG_6, BPF_REG_1));
	emit_map_lookup(&program, map_fd);
	emit(&program, LDX_MEM(BPF_DW, BPF_REG_7, BPF_REG_6, 0));
	emit(&program, ALU64_IMM(BPF_AND, BPF_REG_7, mask));
	emit(&program, MOV64_REG(BPF_REG_8, BPF_REG_6));
	emit(&program, ALU64_REG(BPF_ADD, BPF_REG_8, BPF_REG_7));
	emit(&program, LDX_MEM(BPF_DW, BPF_REG_9, BPF_REG_8, base));
	emit_exit(&program);
	return program;
}

static int load_after_grace(const struct program *program, uint32_t flags,
			    char *log)
{
	unsigned int attempt;

	for (attempt = 0; attempt < 1000; attempt++) {
		int fd = load_program(program, flags, log, LOG_SIZE);

		if (fd >= 0)
			return fd;
		if (errno != EBUSY)
			return -1;
		usleep(5000);
	}
	errno = ETIMEDOUT;
	return -1;
}

int main(void)
{
	static const char ctx_log[] =
		"eBPFOS provider context range crosses a forbidden or differently-permissioned region";
	struct program program;
	union bpf_attr attr = {};
	static char log[LOG_SIZE];
	unsigned char value[V1_VALUE_SIZE] = {};
	uint32_t zero = 0;
	int correct = -1, second = -1, wrong = -1, unfrozen = -1;
	int generic = -1, provider = -1, accepted = -1;
	int outer = -1, prog_array = -1;
	int failures = 0;

	correct = create_map(BPF_MAP_TYPE_ARRAY, 4, V1_VALUE_SIZE,
			     V1_MAX_ENTRIES, 0);
	wrong = create_map(BPF_MAP_TYPE_ARRAY, 4, V1_VALUE_SIZE - 1,
			   V1_MAX_ENTRIES, 0);
	unfrozen = create_map(BPF_MAP_TYPE_ARRAY, 4, V1_VALUE_SIZE,
				V1_MAX_ENTRIES, 0);
	if (correct < 0 || wrong < 0 || unfrozen < 0 || freeze_map(correct) ||
	    freeze_map(wrong)) {
		perror("create/freeze verifier maps");
		failures++;
		goto out;
	}

	program = (struct program){};
	emit_exit(&program);
	failures += expect_load_failure(
		"no-map", &program, PROVIDER_FLAGS, EINVAL,
		"eBPFOS provider must reference exactly one map", log) != 0;

	program = simple_program(wrong);
	failures += expect_load_failure(
		"wrong-tuple", &program, PROVIDER_FLAGS, EINVAL,
		"does not match the V1, V2, or split-v2 tuple", log) != 0;

	program = simple_program(unfrozen);
	failures += expect_load_failure(
		"unfrozen-map", &program, PROVIDER_FLAGS, EPERM,
		"must be frozen before program load", log) != 0;

	second = create_map(BPF_MAP_TYPE_ARRAY, 4, V1_VALUE_SIZE,
			    V1_MAX_ENTRIES, 0);
	if (second < 0 || freeze_map(second)) {
		perror("second provider map");
		failures++;
	} else {
		program = (struct program){};
		emit_map_lookup(&program, correct);
		emit_map_lookup(&program, second);
		emit_exit(&program);
		failures += expect_load_failure(
			"two-maps", &program, PROVIDER_FLAGS, EINVAL,
			"cannot reference more than one map", log) != 0;
	}

	program = (struct program){};
	emit_map_lookup(&program, correct);
	emit(&program, CALL_HELPER(BPF_FUNC_get_current_pid_tgid));
	emit_exit(&program);
	failures += expect_load_failure(
		"forbidden-helper", &program, PROVIDER_FLAGS, EINVAL,
		"program of this type cannot use helper", log) != 0;

	program = fixed_ctx_program(correct, 1, BPF_W, 0);
	failures += expect_load_failure("input-store", &program, PROVIDER_FLAGS,
					EACCES, ctx_log, log) != 0;
	program = fixed_ctx_program(correct, 0, BPF_DW, 96);
	failures += expect_load_failure("reserved-load", &program, PROVIDER_FLAGS,
					EACCES, ctx_log, log) != 0;
	program = fixed_ctx_program(correct, 0, BPF_B, 1152);
	failures += expect_load_failure(
		"ctx-out-of-bounds", &program, PROVIDER_FLAGS, EACCES,
		"invalid access to context, ctx_size=1152", log) != 0;
	program = fixed_ctx_program(correct, 0, BPF_DW, 65);
	failures += expect_load_failure(
		"ctx-unaligned", &program, PROVIDER_FLAGS, EACCES,
		"misaligned context access", log) != 0;
	program = variable_ctx_program(correct, 56, 8);
	failures += expect_load_failure("ctx-variable-cross", &program,
					PROVIDER_FLAGS, EACCES, ctx_log, log) != 0;

	outer = create_map_in_map(second);
	if (outer < 0 || update_fd_map(outer, zero, correct)) {
		perror("map-in-map external writer setup");
		failures++;
	} else {
		program = simple_program(correct);
		failures += expect_load_failure(
			"map-in-map-blocks-provider", &program, PROVIDER_FLAGS,
			EBUSY, "exclusively owned by another BPF program", log) != 0;
		if (delete_map_element(outer, zero)) {
			perror("delete map-in-map provider candidate");
			failures++;
		}
	}

	program = variable_ctx_program(correct, 128, 1016);
	accepted = load_after_grace(&program, PROVIDER_FLAGS, log);
	if (accepted < 0) {
		fprintf(stderr, "valid variable data access rejected: %s\n", log);
		failures++;
	} else {
		puts("EBPFOS_PROVIDER_ACCEPT_PASS case=ctx-variable-data");
		close(accepted);
		accepted = -1;
	}

	program = simple_program(correct);
	generic = load_after_grace(&program, BPF_F_SLEEPABLE, log);
	if (generic < 0) {
		fprintf(stderr, "generic owner setup failed: %s\n", log);
		failures++;
	} else {
		failures += expect_load_failure(
			"generic-owner-blocks-provider", &program, PROVIDER_FLAGS,
			EBUSY, "exclusively owned by another BPF program", log) != 0;
		close(generic);
		generic = -1;
	}

	provider = load_after_grace(&program, PROVIDER_FLAGS, log);
	if (provider < 0) {
		fprintf(stderr, "provider did not acquire map after grace: errno=%d %s\n",
			errno, log);
		failures++;
		goto out;
	}
	puts("EBPFOS_PROVIDER_ACCEPT_PASS case=exclusive-owner");
	failures += expect_load_failure(
		"provider-owner-blocks-generic", &program, BPF_F_SLEEPABLE,
		EBUSY, "exclusively owned by another BPF program", log) != 0;

	attr.prog_bind_map.prog_fd = (uint32_t)provider;
	attr.prog_bind_map.map_fd = (uint32_t)wrong;
	failures += expect_syscall_failure("provider-bind-map",
					    BPF_PROG_BIND_MAP, &attr, EPERM) != 0;
	memset(&attr, 0, sizeof(attr));
	attr.test.prog_fd = (uint32_t)provider;
	failures += expect_syscall_failure("provider-test-run",
					    BPF_PROG_TEST_RUN, &attr, EPERM) != 0;

	prog_array = create_map(BPF_MAP_TYPE_PROG_ARRAY, sizeof(uint32_t),
				sizeof(uint32_t), 1, 0);
	if (prog_array < 0) {
		perror("create provider PROG_ARRAY test map");
		failures++;
	} else {
		errno = 0;
		if (update_fd_map(prog_array, zero, provider) != -1 ||
		    errno != EPERM) {
			fprintf(stderr, "provider PROG_ARRAY insertion errno=%d\n",
				errno);
			failures++;
		} else {
			printf("EBPFOS_PROVIDER_REJECT_PASS case=prog-array errno=%d\n",
			       EPERM);
		}
	}

	if (outer >= 0) {
		errno = 0;
		if (update_fd_map(outer, zero, correct) != -1 || errno != EBUSY) {
			fprintf(stderr,
				"provider-owned map-in-map insertion errno=%d\n",
				errno);
			failures++;
		} else {
			printf("EBPFOS_PROVIDER_REJECT_PASS case=provider-map-in-map errno=%d\n",
			       EBUSY);
		}
	}

	errno = 0;
	if (update_array_value(correct, zero, value) != -1 || errno != EPERM) {
		fprintf(stderr, "frozen provider map update errno=%d\n", errno);
		failures++;
	} else if (lookup_array_value(correct, zero, value)) {
		perror("frozen provider map lookup");
		failures++;
	} else {
		puts("EBPFOS_PROVIDER_FROZEN_MAP_PASS");
	}

	if (!failures)
		puts("EBPFOS_PROVIDER_VERIFIER_KVM_PASS");
out:
	if (provider >= 0)
		close(provider);
	if (generic >= 0)
		close(generic);
	if (accepted >= 0)
		close(accepted);
	if (prog_array >= 0)
		close(prog_array);
	if (outer >= 0)
		close(outer);
	if (second >= 0)
		close(second);
	if (unfrozen >= 0)
		close(unfrozen);
	if (wrong >= 0)
		close(wrong);
	if (correct >= 0)
		close(correct);
	return failures ? 1 : 0;
}
