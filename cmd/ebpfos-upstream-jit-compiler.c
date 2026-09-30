// SPDX-License-Identifier: MIT
#include "ebpfos-sha256.h"

#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/utsname.h>
#include <unistd.h>

#ifndef EBPFOS_LINUX_VERIFIER_SOURCE_SHA256
#error "pinned Linux verifier source identity is required"
#endif
#ifndef EBPFOS_LINUX_X86_JIT_SOURCE_SHA256
#error "pinned Linux x86 JIT source identity is required"
#endif

#define REQUEST_VERSION 8U
#define REQUEST_BTF_VERSION 9U
#define ARTIFACT_VERSION 4U
#define MAX_ARENAS 8U
#define MAX_KFUNC_RELOCATIONS 512U
#define MAX_TERMINAL_KOP_PAIRS 32U
#define MAX_COMPILER_BARRIER_KOP_SITES 512U
#define LOG_BYTES (4U * 1024U * 1024U)
#define ARTIFACT_F_DONOR_ASSISTED (1U << 0)

static const unsigned char request_magic[8] = "EBPFJIT1";
static const unsigned char artifact_magic[8] = "EBPFJIT4";

struct upstream_jit_request {
	unsigned char magic[8];
	uint32_t version;
	uint32_t header_bytes;
	uint32_t instruction_count;
	uint32_t arena_count;
	uint64_t program_offset;
	uint64_t arena_bytes[MAX_ARENAS];
	uint32_t kfunc_relocation_count;
	uint32_t kfunc_btf_id;
	uint32_t object_btf_id;
	uint32_t reserved;
	uint32_t kfunc_instruction_indices[MAX_KFUNC_RELOCATIONS];
	uint32_t terminal_kop_pair_count;
	uint32_t terminal_kop_btf_id;
	uint64_t terminal_kop_payload;
	uint32_t terminal_kop_instruction_indices[MAX_TERMINAL_KOP_PAIRS];
	uint32_t bounded_memory_kop_count;
	uint32_t bounded_memory_kop_btf_id;
	uint64_t bounded_memory_kop_payload;
	uint32_t bounded_memory_kop_instruction_index;
	uint32_t compiler_barrier_kop_count;
	uint64_t compiler_barrier_kop_payload;
	uint32_t compiler_barrier_kop_btf_id;
	uint32_t compiler_barrier_kop_instruction_indices[MAX_COMPILER_BARRIER_KOP_SITES];
	uint32_t program_btf_bytes;
};

struct upstream_jit_artifact {
	unsigned char magic[8];
	uint32_t version;
	uint32_t header_bytes;
	uint32_t compiler_calls;
	uint32_t flags;
	uint32_t program_id;
	uint32_t reserved;
	uint64_t request_bytes;
	uint64_t xlated_bytes;
	uint64_t jited_bytes;
	uint64_t jited_address;
	uint64_t cpu_features[4];
	unsigned char program_tag[8];
	unsigned char request_sha256[32];
	unsigned char xlated_sha256[32];
	unsigned char jited_sha256[32];
	char verifier_source_sha256[65];
	char x86_jit_source_sha256[65];
	unsigned char reserved_tail[6];
	uint32_t function_count;
	uint32_t function_record_bytes;
	unsigned char functions_sha256[32];
	/* Where this kernel's JIT wrote operands only it could resolve. Without
	 * them the frozen image cannot be placed anywhere else without guessing
	 * at its bytes, so the export carries them or carries nothing.
	 */
	uint32_t relocation_count;
	uint32_t relocation_record_bytes;
	unsigned char relocations_sha256[32];
	/* The fault fixups the JIT installed. An image whose accesses can fault
	 * is not enterable anywhere else without them.
	 */
	uint32_t exception_count;
	uint32_t exception_record_bytes;
	unsigned char exceptions_sha256[32];
};

struct upstream_jit_function {
	uint64_t address;
	uint64_t offset;
	uint32_t bytes;
	uint32_t reserved;
};

_Static_assert(sizeof(struct upstream_jit_artifact) == 456,
	       "upstream JIT artifact ABI drift");
_Static_assert(sizeof(struct bpf_jit_exentry) == 16,
	       "upstream JIT exception ABI drift");
_Static_assert(sizeof(struct bpf_jit_reloc) == 72,
	       "upstream JIT relocation ABI drift");
_Static_assert(sizeof(struct upstream_jit_function) == 24,
	       "upstream JIT function ABI drift");

_Static_assert(sizeof(struct upstream_jit_request) == 4392,
	       "upstream JIT request ABI drift");
_Static_assert(offsetof(struct upstream_jit_request,
		       terminal_kop_pair_count) == 2160,
	       "terminal KOperation count ABI drift");
_Static_assert(offsetof(struct upstream_jit_request,
		       terminal_kop_btf_id) == 2164,
	       "terminal KOperation BTF ID ABI drift");
_Static_assert(offsetof(struct upstream_jit_request,
		       terminal_kop_payload) == 2168,
	       "terminal KOperation payload ABI drift");
_Static_assert(offsetof(struct upstream_jit_request,
		       terminal_kop_instruction_indices) == 2176,
	       "terminal KOperation indices ABI drift");
_Static_assert(offsetof(struct upstream_jit_request,
		       bounded_memory_kop_count) == 2304,
	       "bounded-memory KOperation count ABI drift");
_Static_assert(offsetof(struct upstream_jit_request,
		       bounded_memory_kop_payload) == 2312,
	       "bounded-memory KOperation payload ABI drift");
_Static_assert(offsetof(struct upstream_jit_request,
		       compiler_barrier_kop_count) == 2324,
	       "compiler-barrier KOperation count ABI drift");
_Static_assert(offsetof(struct upstream_jit_request,
		       compiler_barrier_kop_payload) == 2328,
	       "compiler-barrier KOperation payload ABI drift");
_Static_assert(offsetof(struct upstream_jit_request,
		       compiler_barrier_kop_btf_id) == 2336,
	       "compiler-barrier KOperation BTF ID ABI drift");
_Static_assert(offsetof(struct upstream_jit_request,
		       compiler_barrier_kop_instruction_indices) == 2340,
	       "compiler-barrier KOperation indices ABI drift");
_Static_assert(offsetof(struct upstream_jit_request,
		       program_btf_bytes) == 4388,
	       "program BTF byte count ABI drift");

static uint64_t kop_sidecar_payload(const struct bpf_insn *instruction)
{
	uint64_t payload = (uint64_t)(instruction->dst_reg & 0xf) |
	       ((uint64_t)(uint16_t)instruction->off << 4) |
	       ((uint64_t)(uint32_t)instruction->imm << 20);
	uint64_t original_low = (payload >> 4) & 0xf;

	if ((payload & 0xf) == BPF_REG_10 && original_low > BPF_REG_10)
		return ((payload >> 8) << 4) | original_low;
	return payload;
}

/* A KOperation is named twice in a request: by the header field the runtime
 * reads and by the imm of the call instruction the verifier reads. They are
 * resolved against one kernel, so a refresh that updates only one of them
 * leaves a request whose sequence check cannot be told apart from a malformed
 * one. The phase alone does not say that, so name the disagreement. */
static void report_kop_call_id(const char *kind, uint32_t index,
			       const struct bpf_insn *call, uint32_t btf_id)
{
	if (call->src_reg != BPF_PSEUDO_KOP_CALL ||
	    (uint32_t)call->imm == btf_id)
		return;
	fprintf(stderr,
		"EBPFOS_UPSTREAM_JIT_KOP_CALL_ID_MISMATCH kind=%s index=%u "
		"call_imm=%u header_btf_id=%u\n",
		kind, index, (uint32_t)call->imm, btf_id);
}

static int bpf_syscall(enum bpf_cmd command, union bpf_attr *attr)
{
	return (int)syscall(__NR_bpf, command, attr, sizeof(*attr));
}

static void sha256(const void *data, size_t bytes, unsigned char digest[32])
{
	struct ebpfos_sha256 hash;

	ebpfos_sha256_init(&hash);
	ebpfos_sha256_update(&hash, data, bytes);
	ebpfos_sha256_final(&hash, digest);
}

static int write_all(int fd, const void *data, size_t bytes)
{
	const unsigned char *cursor = data;

	while (bytes) {
		ssize_t written = write(fd, cursor, bytes);

		if (written <= 0)
			return -1;
		cursor += written;
		bytes -= written;
	}
	return 0;
}

#define EBPFOS_ARENA_BASE (1UL << 44)
#define EBPFOS_ARENA_SLOT_STRIDE (1UL << 25)

static int create_arena_map(uint32_t value_bytes, uint32_t slot,
			    uint32_t arena_slot)
{
	/* Exactly one map in the request is the BPF_ARENA: the dedicated
	 * address-space-cast arena, which the packer appends as the LAST entry.
	 * Every other entry (the slot-1 successor runtime layout, the slot-2
	 * immutable resource view and the slot-3+ object views) must remain
	 * BPF_MAP_TYPE_ARRAY: their canonical access is PSEUDO_MAP_VALUE, which
	 * for an arena map yields a scalar and would break their loads.
	 *
	 * The arena's user VMA base is the successor runtime-layout base
	 * (EBPFOS_ARENA_BASE + one stride), because the runtime stores pointer
	 * words as RUNTIME_LAYOUT_ARENA_USER_BASE + object offset and canonical
	 * BPF ADDR_SPACE_CASTs them before dereferencing.
	 */
	int is_arena = slot == arena_slot;
	uint64_t base = EBPFOS_ARENA_BASE + EBPFOS_ARENA_SLOT_STRIDE;
	union bpf_attr attr;
	int fd;
	void *user_vm;

	if (is_arena) {
		attr = (union bpf_attr) {
			.map_type = BPF_MAP_TYPE_ARENA,
			.max_entries = (value_bytes + 4095U) / 4096U,
			.map_flags = BPF_F_MMAPABLE,
			.map_extra = base,
		};
	} else {
		attr = (union bpf_attr) {
			.map_type = BPF_MAP_TYPE_ARRAY,
			.key_size = sizeof(uint32_t),
			.value_size = value_bytes,
			.max_entries = 1,
		};
	}
	fd = bpf_syscall(BPF_MAP_CREATE, &attr);
	if (fd < 0)
		return fd;
	if (is_arena) {
		user_vm = mmap((void *)base, (size_t)value_bytes,
			       PROT_READ | PROT_WRITE, MAP_SHARED | MAP_FIXED,
			       fd, 0);
		if (user_vm != (void *)base)
			return -1;
	}
	return fd;
}

static void cpu_features(uint64_t output[4])
{
#if defined(__x86_64__)
	uint32_t eax, ebx, ecx, edx;

	eax = 1;
	__asm__ volatile("cpuid" : "+a"(eax), "=b"(ebx), "=c"(ecx), "=d"(edx));
	output[0] = (uint64_t)edx << 32 | ecx;
	eax = 7;
	ecx = 0;
	__asm__ volatile("cpuid" : "+a"(eax), "=b"(ebx), "+c"(ecx), "=d"(edx));
	output[1] = (uint64_t)ecx << 32 | ebx;
	output[2] = edx;
	output[3] = 0x7838365f3634ULL;
#else
#error "the upstream compiler service currently requires x86_64"
#endif
}

static int program_info(int fd, struct bpf_prog_info *info,
			void *xlated, void *jited, uint64_t *ksyms,
			uint32_t *func_lens, struct bpf_jit_reloc *relocs,
			struct bpf_jit_exentry *exentries)
{
	union bpf_attr attr = { 0 };
	struct bpf_prog_info query = {
		.xlated_prog_len = xlated ? info->xlated_prog_len : 0,
		.xlated_prog_insns = (uint64_t)(uintptr_t)xlated,
		.jited_prog_len = jited ? info->jited_prog_len : 0,
		.jited_prog_insns = (uint64_t)(uintptr_t)jited,
		.nr_jited_ksyms = ksyms ? info->nr_jited_ksyms : 0,
		.jited_ksyms = (uint64_t)(uintptr_t)ksyms,
		.nr_jited_func_lens = func_lens ? info->nr_jited_func_lens : 0,
		.jited_func_lens = (uint64_t)(uintptr_t)func_lens,
		.nr_jited_relocs = relocs ? info->nr_jited_relocs : 0,
		.jited_relocs = (uint64_t)(uintptr_t)relocs,
		.nr_jited_exentries = exentries ? info->nr_jited_exentries : 0,
		.jited_exentries = (uint64_t)(uintptr_t)exentries,
	};
	int result;

	/* Counts returned by the size query are not buffer capacities.  In
	 * particular, replaying nr_map_ids or nr_prog_tags with NULL buffers
	 * makes the export query fail with EFAULT.  Request only owned buffers.
	 */
	attr.info.bpf_fd = (uint32_t)fd;
	attr.info.info_len = sizeof(query);
	attr.info.info = (uint64_t)(uintptr_t)&query;
	result = bpf_syscall(BPF_OBJ_GET_INFO_BY_FD, &attr);
	if (!result)
		*info = query;
	return result;
}

static size_t bounded_log_bytes(const char *log)
{
	size_t bytes = 0;

	if (!log)
		return 0;
	while (bytes < LOG_BYTES && log[bytes])
		bytes++;
	return bytes;
}

static void print_verifier_tail(const char *log, size_t bytes)
{
	const size_t tail_bytes = 8192;
	size_t start = bytes > tail_bytes ? bytes - tail_bytes : 0;

	if (!bytes)
		return;
	if (start) {
		while (start < bytes && log[start - 1] != '\n')
			start++;
	}
	fprintf(stderr,
		"EBPFOS_UPSTREAM_JIT_VERIFIER_TAIL log_bytes=%zu tail_bytes=%zu log=",
		bytes, bytes - start);
	fwrite(log + start, 1, bytes - start, stderr);
	if (log[bytes - 1] != '\n')
		fputc('\n', stderr);
}

/* The integration seam: once this kernel has verified and JITed the canonical
 * program, hand it its own export and let the runtime place it, install its
 * fault fixups at the new address, enter it and return. The export is only
 * authenticated against the image this kernel already holds -- no native bytes
 * cross into the kernel, and nothing here chooses an address or a target.
 */
static int publish_placement(int program_fd, int arena_fd,
			     const void *artifact, size_t artifact_bytes)
{
	struct ebpfos_ioc_jit_place request = { 0 };
	unsigned char context[64];
	int control;

	memset(context, 0, sizeof(context));
	control = open("/dev/ebpfos", O_RDWR);
	if (control < 0) {
		fprintf(stderr, "EBPFOS_UPSTREAM_JIT_PUBLISH_FAIL phase=control errno=%d\n",
			errno);
		return -1;
	}
	request.version = EBPFOS_JIT_PLACE_VERSION;
	request.prog_fd = program_fd;
	request.arena_map_fd = arena_fd;
	request.context = (uint64_t)(uintptr_t)context;
	request.context_size = sizeof(context);
	request.artifact = (uint64_t)(uintptr_t)artifact;
	request.artifact_size = artifact_bytes;
	if (ioctl(control, EBPFOS_IOC_JIT_PLACE, &request)) {
		fprintf(stderr, "EBPFOS_UPSTREAM_JIT_PUBLISH_FAIL phase=place errno=%d\n",
			errno);
		close(control);
		return -1;
	}
	close(control);
	printf("EBPFOS_UPSTREAM_JIT_PUBLISH_PASS authenticated=%u functions=%u "
	       "source=%llx placed=%llx jited=%u relocations=%u exentries=%u "
	       "retval=%u place_ns=%llu\n",
	       request.authenticated, request.functions,
	       (unsigned long long)request.source_address,
	       (unsigned long long)request.placed_address, request.jited_bytes,
	       request.relocations, request.exentries, request.retval,
	       (unsigned long long)request.place_ns);
	return 0;
}

/* The artifact is written inside the boot that produced it and does not
 * outlive it, so its identity has to leave by the console or not at all. These
 * are the digests the runtime authenticates against, so another party can say
 * whether an artifact it holds is this one without holding the bytes.
 */
static void print_hex(const char *label, const unsigned char *bytes,
		      size_t count)
{
	size_t i;

	printf(" %s=", label);
	for (i = 0; i < count; i++)
		printf("%02x", bytes[i]);
}

static void print_artifact_identity(const struct upstream_jit_artifact *a,
				    size_t bytes)
{
	printf("EBPFOS_UPSTREAM_JIT_ARTIFACT version=%u bytes=%lu functions=%u "
	       "relocations=%u exentries=%u jited_bytes=%lu "
	       "jited_address=%lx",
	       a->version, (unsigned long)bytes, a->function_count,
	       a->relocation_count, a->exception_count,
	       (unsigned long)a->jited_bytes, (unsigned long)a->jited_address);
	print_hex("program_tag", a->program_tag, sizeof(a->program_tag));
	print_hex("request_sha256", a->request_sha256,
		  sizeof(a->request_sha256));
	print_hex("xlated_sha256", a->xlated_sha256, sizeof(a->xlated_sha256));
	print_hex("jited_sha256", a->jited_sha256, sizeof(a->jited_sha256));
	print_hex("functions_sha256", a->functions_sha256,
		  sizeof(a->functions_sha256));
	print_hex("relocations_sha256", a->relocations_sha256,
		  sizeof(a->relocations_sha256));
	print_hex("exceptions_sha256", a->exceptions_sha256,
		  sizeof(a->exceptions_sha256));
	printf("\n");
}

/* A relocation count says how much was rebound; it does not say what. The
 * kinds are the interesting part, because each one is a different thing the
 * placement has to know how to move, and a count of 4036 looks identical
 * whether or not the image contains the one kind that would refuse.
 */
static void print_relocation_kinds(const struct bpf_jit_reloc *relocs,
				   uint32_t count)
{
	static const char * const name[] = {
		[BPF_JIT_RELOC_HELPER_CALL] = "helper_call",
		[BPF_JIT_RELOC_KFUNC_CALL] = "kfunc_call",
		[BPF_JIT_RELOC_INTERNAL_CALL] = "internal_call",
		[BPF_JIT_RELOC_PSEUDO_IMM64] = "pseudo_imm64",
		[BPF_JIT_RELOC_ARENA_BASE] = "arena_base",
		[BPF_JIT_RELOC_KOP_CALL] = "kop_call",
		[BPF_JIT_RELOC_ARENA_USER_BASE] = "arena_user_base",
		[BPF_JIT_RELOC_PERCPU_OFFSET] = "percpu_offset",
		[BPF_JIT_RELOC_PRIV_STACK] = "priv_stack",
		[BPF_JIT_RELOC_UNDESCRIBED] = "undescribed",
		[BPF_JIT_RELOC_THUNK_JUMP] = "thunk_jump",
		[BPF_JIT_RELOC_KOP_CALL_PIC] = "kop_call_pic",
	};
	uint32_t tally[sizeof(name) / sizeof(name[0])] = { 0 };
	uint32_t other = 0;
	uint32_t i;

	if (!relocs)
		return;
	for (i = 0; i < count; i++) {
		uint16_t kind = relocs[i].kind;

		if (kind < sizeof(tally) / sizeof(tally[0]) && name[kind])
			tally[kind]++;
		else
			other++;
	}
	printf("EBPFOS_UPSTREAM_JIT_RELOCATION_KINDS total=%u", count);
	for (i = 0; i < sizeof(tally) / sizeof(tally[0]); i++)
		if (tally[i])
			printf(" %s=%u", name[i], tally[i]);
	if (other)
		printf(" unnamed=%u", other);
	printf("\n");
}

static int fail(const char *phase, const char *log)
{
	int error = errno;
	size_t log_bytes = bounded_log_bytes(log);

	print_verifier_tail(log, log_bytes);
	fprintf(stderr, "EBPFOS_UPSTREAM_JIT_COMPILER_FAIL phase=%s errno=%d log=",
		phase, error);
	if (log)
		fputs("verifier-tail-above", stderr);
	else
		fputs("none", stderr);
	fputc('\n', stderr);
	return 1;
}

/* Execute a scalar-ABI component through the kernel's real test-run path.
 * The authenticated independent-unit adapter reads argument zero at ctx+40.
 * This is an opt-in execution oracle; ordinary compiler requests are unchanged.
 */
static int test_scalar_component(int program_fd, const char *input_text,
				 const char *expected_text)
{
	uint64_t context[6] = { 0 };
	union bpf_attr attr = { 0 };
	char *end;
	unsigned long long input, expected;

	errno = 0;
	input = strtoull(input_text, &end, 0);
	if (errno || !input_text[0] || *end)
		return fail("test-scalar-input", NULL);
	errno = 0;
	expected = strtoull(expected_text, &end, 0);
	if (errno || !expected_text[0] || *end || expected > UINT32_MAX)
		return fail("test-scalar-expected", NULL);
	context[5] = input;
	attr.test.prog_fd = program_fd;
	attr.test.ctx_in = (uint64_t)(uintptr_t)context;
	attr.test.ctx_size_in = sizeof(context);
	if (bpf_syscall(BPF_PROG_TEST_RUN, &attr))
		return fail("test-scalar-run", NULL);
	if (attr.test.retval != expected) {
		fprintf(stderr,
			"EBPFOS_COMPONENT_SCALAR_EXEC_FAIL input=%llu expected=%llu actual=%u\n",
			input, expected, attr.test.retval);
		errno = ERANGE;
		return fail("test-scalar-result", NULL);
	}
	printf("EBPFOS_COMPONENT_SCALAR_EXEC_PASS input=%llu result=%u verifier=ADMITTED jit=EXECUTED\n",
	       input, attr.test.retval);
	return 0;
}

int main(int argc, char **argv)
{
	static const char license[] = "GPL";
	struct upstream_jit_artifact artifact = {
		.version = ARTIFACT_VERSION,
		.header_bytes = sizeof(artifact),
		.compiler_calls = 1,
		.flags = ARTIFACT_F_DONOR_ASSISTED,
	};
	struct upstream_jit_request *request;
	struct bpf_jit_reloc *relocs = NULL;
	struct bpf_jit_exentry *exentries = NULL;
	size_t relocation_bytes = 0;
	size_t exception_bytes = 0;
	struct bpf_prog_info info = { 0 };
	struct bpf_insn *instructions;
	struct stat status;
	union bpf_attr attr = { 0 };
	uint64_t *ksyms = NULL;
	uint32_t *func_lens = NULL;
	struct upstream_jit_function *functions;
	size_t function_bytes;
	uint64_t function_offset = 0;
	unsigned char request_digest[32];
	void *input, *log, *xlated, *jited;
	int maps[MAX_ARENAS];
	int input_fd, output_fd, program_fd, btf_fd;
	void *program_btf, *func_info;
	uint32_t func_info_count;
	int silent_load_errno = 0, diagnostic_load_errno = 0;
	unsigned int index;

	if (argc != 3 &&
	    ((argc != 4 && argc != 5) || strcmp(argv[3], "--publish")) &&
	    (argc != 8 || strcmp(argv[3], "--test-scalar")))
		return fail("arguments", NULL);
	memset(maps, -1, sizeof(maps));
	input_fd = open(argv[1], O_RDONLY | O_CLOEXEC);
	if (input_fd < 0 || fstat(input_fd, &status) ||
	    status.st_size < (off_t)sizeof(struct upstream_jit_request))
		return fail("request-open", NULL);
	input = mmap(NULL, status.st_size, PROT_READ | PROT_WRITE, MAP_PRIVATE,
		     input_fd, 0);
	if (input == MAP_FAILED)
		return fail("request-map", NULL);
	request = input;
	if (memcmp(request->magic, request_magic, sizeof(request_magic)) ||
	    (request->version != REQUEST_VERSION &&
	     request->version != REQUEST_BTF_VERSION) ||
	    request->header_bytes != sizeof(*request) ||
	    request->program_offset != sizeof(*request) ||
	    !request->instruction_count || request->arena_count > MAX_ARENAS ||
	    request->kfunc_relocation_count > MAX_KFUNC_RELOCATIONS ||
	    (!request->kfunc_relocation_count &&
	     (request->kfunc_btf_id || request->object_btf_id)) ||
	    (request->kfunc_relocation_count &&
	     (!request->kfunc_btf_id || !request->object_btf_id)) ||
	    request->reserved ||
	    request->terminal_kop_pair_count > MAX_TERMINAL_KOP_PAIRS ||
	    (!request->terminal_kop_pair_count &&
	     (request->terminal_kop_btf_id || request->terminal_kop_payload)) ||
	    (request->terminal_kop_pair_count &&
	     (!request->terminal_kop_btf_id ||
	      request->terminal_kop_payload != request->terminal_kop_btf_id)) ||
	    request->bounded_memory_kop_count > 1 ||
	    (!request->bounded_memory_kop_count &&
	     (request->bounded_memory_kop_btf_id ||
	      request->bounded_memory_kop_payload ||
	      request->bounded_memory_kop_instruction_index)) ||
	    (request->bounded_memory_kop_count &&
	     (!request->bounded_memory_kop_btf_id ||
	      !request->bounded_memory_kop_payload ||
	      !request->bounded_memory_kop_instruction_index)) ||
	    (request->bounded_memory_kop_count &&
	     request->bounded_memory_kop_payload > INT32_MAX) ||
	    request->compiler_barrier_kop_count > MAX_COMPILER_BARRIER_KOP_SITES ||
	    (!request->compiler_barrier_kop_count &&
	     (request->compiler_barrier_kop_btf_id ||
	      request->compiler_barrier_kop_payload)) ||
	    (request->compiler_barrier_kop_count &&
	     (!request->compiler_barrier_kop_btf_id ||
	      !request->compiler_barrier_kop_payload)) ||
	    (request->version == REQUEST_VERSION && request->program_btf_bytes) ||
	    request->program_offset +
		(uint64_t)request->instruction_count * sizeof(*instructions) +
		request->program_btf_bytes > (uint64_t)status.st_size ||
	    ((uint64_t)status.st_size - request->program_offset -
	     (uint64_t)request->instruction_count * sizeof(*instructions) -
	     request->program_btf_bytes) % sizeof(struct bpf_func_info))
		return fail("request-abi", NULL);
	instructions = (void *)((unsigned char *)input + request->program_offset);
	program_btf = (unsigned char *)instructions +
		request->instruction_count * sizeof(*instructions);
	func_info = (unsigned char *)program_btf + request->program_btf_bytes;
	func_info_count = ((unsigned char *)input + status.st_size -
			   (unsigned char *)func_info) / sizeof(struct bpf_func_info);
	if (request->program_btf_bytes && !func_info_count)
		return fail("request-func-info", NULL);
	for (index = 0; index < MAX_KFUNC_RELOCATIONS; index++) {
		uint32_t instruction_index =
			request->kfunc_instruction_indices[index];
		unsigned int previous;

		if (index >= request->kfunc_relocation_count) {
			if (instruction_index)
				return fail("kfunc-relocation-padding", NULL);
			continue;
		}
		if (instruction_index >= request->instruction_count)
			return fail("kfunc-relocation-index", NULL);
		for (previous = 0; previous < index; previous++)
			if (request->kfunc_instruction_indices[previous] ==
			    instruction_index)
				return fail("kfunc-relocation-duplicate", NULL);
	}
	/* A kfunc relocation is the only thing that resolves a canonical
	 * PSEUDO_CALL marker.  A request that advertises none is therefore
	 * coherent only if its program carries none: otherwise the marker
	 * would reach the verifier as an unresolved call.  Refuse that here
	 * rather than let it fail later with a displaced diagnostic.
	 */
	if (!request->kfunc_relocation_count) {
		for (index = 0; index < request->instruction_count; index++) {
			const struct bpf_insn *instruction = &instructions[index];

			if (instruction->code == (BPF_JMP | BPF_CALL) &&
			    instruction->src_reg == BPF_PSEUDO_CALL &&
			    !instruction->off && instruction->imm == -1)
				return fail("kfunc-relocation-absent", NULL);
		}
	}
	for (index = 0; index < MAX_TERMINAL_KOP_PAIRS; index++) {
		uint32_t instruction_index =
			request->terminal_kop_instruction_indices[index];
		struct bpf_insn *sidecar, *call, *backedge;
		int64_t target;
		unsigned int previous, kfunc;

		if (index >= request->terminal_kop_pair_count) {
			if (instruction_index)
				return fail("terminal-kop-padding", NULL);
			continue;
		}
		if (!instruction_index ||
		    instruction_index >= request->instruction_count)
			return fail("terminal-kop-index", NULL);
		for (previous = 0; previous < index; previous++) {
			uint32_t prior =
				request->terminal_kop_instruction_indices[previous];

			if (instruction_index == prior ||
			    (instruction_index > prior &&
			     instruction_index - prior <= 2) ||
			    (prior > instruction_index &&
			     prior - instruction_index <= 2))
				return fail("terminal-kop-overlap", NULL);
		}
		for (kfunc = 0; kfunc < request->kfunc_relocation_count; kfunc++) {
			uint32_t pointer_call =
				request->kfunc_instruction_indices[kfunc];

			if (pointer_call == instruction_index - 1 ||
			    pointer_call == instruction_index ||
			    pointer_call == instruction_index + 1)
				return fail("terminal-kop-kfunc-overlap", NULL);
		}
		if (instruction_index + 1 >= request->instruction_count)
			return fail("terminal-kop-index", NULL);
		sidecar = &instructions[instruction_index - 1];
		call = &instructions[instruction_index];
		backedge = &instructions[instruction_index + 1];
		target = (int64_t)instruction_index + 2 + backedge->off;
		if (sidecar->code != (BPF_ALU64 | BPF_MOV | BPF_K) ||
		    sidecar->src_reg != BPF_PSEUDO_KOP_SIDECAR ||
		    kop_sidecar_payload(sidecar) != request->terminal_kop_payload ||
		    call->code != (BPF_JMP | BPF_CALL) || call->dst_reg ||
		    call->src_reg != BPF_PSEUDO_KOP_CALL || call->off ||
		    (uint32_t)call->imm != request->terminal_kop_btf_id ||
		    backedge->code != (BPF_JMP | BPF_JA) ||
		    backedge->dst_reg || backedge->src_reg || backedge->imm ||
		    backedge->off > -3 || target < 0 ||
		    target > (int64_t)instruction_index - 1 ||
		    (target && instructions[target - 1].code ==
		     (BPF_LD | BPF_DW | BPF_IMM)))
		{
			report_kop_call_id("terminal", instruction_index, call,
					   request->terminal_kop_btf_id);
			return fail("terminal-kop-sequence", NULL);
		}
	}
	if (request->bounded_memory_kop_count) {
		uint32_t call_index =
			request->bounded_memory_kop_instruction_index;
		struct bpf_insn *sidecar, *call;

		if (!call_index || call_index >= request->instruction_count)
			return fail("bounded-memory-kop-index", NULL);
		sidecar = &instructions[call_index - 1];
		call = &instructions[call_index];
		if (sidecar->code != (BPF_ALU64 | BPF_MOV | BPF_K) ||
		    sidecar->src_reg != BPF_PSEUDO_KOP_SIDECAR ||
		    kop_sidecar_payload(sidecar) !=
			request->bounded_memory_kop_payload ||
		    call->code != (BPF_JMP | BPF_CALL) || call->dst_reg ||
		    call->src_reg != BPF_PSEUDO_KOP_CALL || call->off ||
		    (uint32_t)call->imm !=
			request->bounded_memory_kop_btf_id)
		{
			report_kop_call_id("bounded-memory", call_index, call,
					   request->bounded_memory_kop_btf_id);
			return fail("bounded-memory-kop-sequence", NULL);
		}
	}
	if (request->compiler_barrier_kop_count) {
		for (index = 0; index < MAX_COMPILER_BARRIER_KOP_SITES; index++) {
			uint32_t call_index =
				request->compiler_barrier_kop_instruction_indices[index];
			struct bpf_insn *sidecar, *call;

			if (index >= request->compiler_barrier_kop_count) {
				if (call_index)
					return fail("compiler-barrier-kop-padding", NULL);
				continue;
			}
			if (!call_index || call_index >= request->instruction_count)
				return fail("compiler-barrier-kop-index", NULL);
			sidecar = &instructions[call_index - 1];
			call = &instructions[call_index];
			if (sidecar->code != (BPF_ALU64 | BPF_MOV | BPF_K) ||
			    sidecar->src_reg != BPF_PSEUDO_KOP_SIDECAR ||
			    kop_sidecar_payload(sidecar) !=
				request->compiler_barrier_kop_payload ||
			    call->code != (BPF_JMP | BPF_CALL) || call->dst_reg ||
			    call->src_reg != BPF_PSEUDO_KOP_CALL || call->off ||
			    (uint32_t)call->imm !=
				request->compiler_barrier_kop_btf_id)
			{
				report_kop_call_id("compiler-barrier", call_index,
						    call,
						    request->compiler_barrier_kop_btf_id);
				return fail("compiler-barrier-kop-sequence", NULL);
			}
		}
	}
	for (index = 0; index < request->instruction_count; index++) {
		struct bpf_insn *instruction = &instructions[index];
		int is_sidecar =
			instruction->code == (BPF_ALU64 | BPF_MOV | BPF_K) &&
			instruction->src_reg == BPF_PSEUDO_KOP_SIDECAR;
		int is_call = instruction->code == (BPF_JMP | BPF_CALL) &&
			instruction->src_reg == BPF_PSEUDO_KOP_CALL;
		int listed = 0, listed_backedge = 0;
		unsigned int pair, site;

		for (pair = 0; pair < request->terminal_kop_pair_count; pair++) {
			uint32_t call_index =
				request->terminal_kop_instruction_indices[pair];

			if ((is_sidecar && index == call_index - 1) ||
			    (is_call && index == call_index)) {
				listed = 1;
			}
			if (index == call_index + 1)
				listed_backedge = 1;
		}
		if ((is_sidecar && index + 1 ==
		     request->bounded_memory_kop_instruction_index) ||
		    (is_call && index ==
		     request->bounded_memory_kop_instruction_index))
			listed = 1;
		for (site = 0; site < request->compiler_barrier_kop_count; site++) {
			uint32_t call_index =
				request->compiler_barrier_kop_instruction_indices[site];

			if ((is_sidecar && index == call_index - 1) ||
			    (is_call && index == call_index))
				listed = 1;
		}
		if ((is_sidecar || is_call) && !listed)
			return fail("terminal-kop-unlisted", NULL);
		if (!listed_backedge &&
		    (BPF_CLASS(instruction->code) == BPF_JMP ||
		     BPF_CLASS(instruction->code) == BPF_JMP32) &&
		    BPF_OP(instruction->code) != BPF_EXIT &&
		    BPF_OP(instruction->code) != BPF_CALL) {
			int64_t target = (int64_t)index + 1 +
				(instruction->code == (BPF_JMP32 | BPF_JA) ?
				 instruction->imm : instruction->off);

			for (pair = 0;
			     pair < request->terminal_kop_pair_count; pair++)
				if (target == (int64_t)
					request->terminal_kop_instruction_indices[pair] + 1)
					return fail("terminal-kop-bypass", NULL);
		}
	}
	sha256(input, status.st_size, request_digest);
	for (index = 0; index < request->kfunc_relocation_count; index++) {
		uint32_t instruction_index = request->kfunc_instruction_indices[index];
		struct bpf_insn *instruction;

		if (instruction_index >= request->instruction_count)
			return fail("kfunc-relocation-index", NULL);
		instruction = &instructions[instruction_index];
		if (instruction->code != (BPF_JMP | BPF_CALL) ||
		    instruction->src_reg != BPF_PSEUDO_CALL || instruction->off ||
		    instruction->imm != -1)
			return fail("kfunc-relocation-site", NULL);
		instruction->src_reg = BPF_PSEUDO_KFUNC_CALL;
		instruction->imm = request->kfunc_btf_id;
	}
	for (index = 0; index < request->arena_count; index++) {
		if (!request->arena_bytes[index] || request->arena_bytes[index] > UINT32_MAX)
			return fail("arena-size", NULL);
		maps[index] = create_arena_map((uint32_t)request->arena_bytes[index],
					       (uint32_t)index,
					       request->arena_count - 1U);
		if (maps[index] < 0)
			return fail("arena-map", NULL);
	}
	for (index = 0; index < request->instruction_count; index++) {
		struct bpf_insn *instruction = &instructions[index];
		uint32_t slot;

		if (instruction->code != (BPF_LD | BPF_DW | BPF_IMM) ||
		    (instruction->src_reg != BPF_PSEUDO_MAP_VALUE &&
		     instruction->src_reg != BPF_PSEUDO_MAP_FD))
			continue;
		slot = (uint32_t)instruction->imm;
		if (!slot || slot > request->arena_count || maps[slot - 1] < 0)
			return fail("arena-relocation", NULL);
		instruction->imm = maps[slot - 1];
		index++;
	}
	log = mmap(NULL, LOG_BYTES, PROT_READ | PROT_WRITE,
		   MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
	if (log == MAP_FAILED)
		return fail("log-map", NULL);
	btf_fd = -1;
	if (request->program_btf_bytes) {
		attr = (union bpf_attr) { 0 };
		attr.btf = (uint64_t)(uintptr_t)program_btf;
		attr.btf_size = request->program_btf_bytes;
		attr.btf_log_buf = (uint64_t)(uintptr_t)log;
		attr.btf_log_size = LOG_BYTES;
		attr.btf_log_level = 1;
		btf_fd = bpf_syscall(BPF_BTF_LOAD, &attr);
		if (btf_fd < 0)
			return fail("upstream-btf-load", log);
	}
	attr = (union bpf_attr) { 0 };
	attr.prog_type = BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = BPF_F_SLEEPABLE | BPF_F_EBPFOS_INVARIANTS;
	attr.insn_cnt = request->instruction_count;
	attr.insns = (uint64_t)(uintptr_t)instructions;
	attr.license = (uint64_t)(uintptr_t)license;
	if (btf_fd >= 0) {
		attr.prog_btf_fd = btf_fd;
		attr.func_info_rec_size = sizeof(struct bpf_func_info);
		attr.func_info = (uint64_t)(uintptr_t)func_info;
		attr.func_info_cnt = func_info_count;
	}
	attr.log_buf = (uint64_t)(uintptr_t)log;
	attr.log_size = LOG_BYTES;
	/* The log is diagnostics. A canonical program's log does not fit any
	 * fixed buffer -- 142k instructions overflow four megabytes -- and a
	 * program that verifies must not be rejected for want of log space. So
	 * load without one, and only ask for the log when there is a failure to
	 * report.
	 */
	attr.log_buf = 0;
	attr.log_size = 0;
	attr.log_level = 0;
	program_fd = bpf_syscall(BPF_PROG_LOAD, &attr);
	if (program_fd < 0) {
		silent_load_errno = errno;
		/* BTF_LOAD can leave a successful type dump in this shared
		 * buffer.  Clear it before asking PROG_LOAD for its own verdict,
		 * otherwise an early func_info rejection is hidden by stale BTF.
		 */
		memset(log, 0, LOG_BYTES);
		attr.log_buf = (uint64_t)(uintptr_t)log;
		attr.log_size = LOG_BYTES;
		attr.log_level = 1;
		attr.log_true_size = 0;
		program_fd = bpf_syscall(BPF_PROG_LOAD, &attr);
		if (program_fd < 0)
			diagnostic_load_errno = errno;
	}
	if (program_fd < 0) {
		/* A load that fails on a BTF id is almost always a request whose
		 * ids name a different kernel than the one booted, and the
		 * verifier only says which id it disliked. Say where each id in
		 * this request came from, so the mismatch is readable without a
		 * hunt through the program.
		 */
		fprintf(stderr,
			"EBPFOS_UPSTREAM_JIT_REQUEST_IDS kfunc_btf_id=%u "
			"object_btf_id=%u terminal_kop_btf_id=%u "
			"bounded_memory_kop_btf_id=%u\n",
			request->kfunc_btf_id, request->object_btf_id,
			request->terminal_kop_btf_id,
			request->bounded_memory_kop_btf_id);
		fprintf(stderr,
			"EBPFOS_UPSTREAM_JIT_LOAD_ERRORS silent_errno=%d "
			"diagnostic_errno=%d log_true_size=%u log_buffer_size=%u\n",
			silent_load_errno, diagnostic_load_errno,
			attr.log_true_size, LOG_BYTES);
		errno = silent_load_errno;
		return fail("upstream-bpf-prog-load", log);
	}
	if (program_info(program_fd, &info, NULL, NULL, NULL, NULL, NULL,
			 NULL) ||
	    !info.id || !info.xlated_prog_len || !info.jited_prog_len)
		return fail("upstream-program-info", NULL);
	xlated = mmap(NULL, info.xlated_prog_len, PROT_READ | PROT_WRITE,
		      MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
	jited = mmap(NULL, info.jited_prog_len, PROT_READ | PROT_WRITE,
		     MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
	if (xlated == MAP_FAILED || jited == MAP_FAILED)
		return fail("artifact-map", NULL);
	if (info.nr_jited_ksyms) {
		ksyms = mmap(NULL, (size_t)info.nr_jited_ksyms * sizeof(*ksyms),
			      PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS,
			      -1, 0);
		if (ksyms == MAP_FAILED)
			return fail("ksym-map", NULL);
	}
	if (info.nr_jited_exentries) {
		exentries = mmap(NULL,
				 (size_t)info.nr_jited_exentries * sizeof(*exentries),
				 PROT_READ | PROT_WRITE,
				 MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
		if (exentries == MAP_FAILED)
			return fail("exentry-map", NULL);
	}
	if (info.nr_jited_relocs) {
		relocs = mmap(NULL, (size_t)info.nr_jited_relocs * sizeof(*relocs),
			      PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS,
			      -1, 0);
		if (relocs == MAP_FAILED)
			return fail("reloc-map", NULL);
	}
	if (info.nr_jited_func_lens) {
		func_lens = mmap(NULL,
			(size_t)info.nr_jited_func_lens * sizeof(*func_lens),
			PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
		if (func_lens == MAP_FAILED)
			return fail("func-lens-map", NULL);
	}
	if (program_info(program_fd, &info, xlated, jited, ksyms, func_lens,
			 relocs, exentries))
		return fail("upstream-artifact-read", NULL);
	if (!info.nr_jited_ksyms ||
	    info.nr_jited_ksyms != info.nr_jited_func_lens)
		return fail("upstream-function-layout", NULL);
	function_bytes = (size_t)info.nr_jited_ksyms * sizeof(*functions);
	functions = mmap(NULL, function_bytes, PROT_READ | PROT_WRITE,
			 MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
	if (functions == MAP_FAILED)
		return fail("function-layout-map", NULL);
	for (index = 0; index < info.nr_jited_ksyms; index++) {
		if (!ksyms[index] || !func_lens[index] ||
		    ksyms[index] > UINT64_MAX - func_lens[index])
			return fail("upstream-function-extent", NULL);
		functions[index].address = ksyms[index];
		functions[index].offset = function_offset;
		functions[index].bytes = func_lens[index];
		function_offset += func_lens[index];
	}
	if (function_offset != info.jited_prog_len)
		return fail("upstream-function-coverage", NULL);
	memcpy(artifact.magic, artifact_magic, sizeof(artifact.magic));
	artifact.program_id = info.id;
	artifact.request_bytes = status.st_size;
	artifact.xlated_bytes = info.xlated_prog_len;
	artifact.jited_bytes = info.jited_prog_len;
	artifact.jited_address = info.nr_jited_ksyms && ksyms ? ksyms[0] : 0;
	memcpy(artifact.program_tag, info.tag, sizeof(artifact.program_tag));
	cpu_features(artifact.cpu_features);
	memcpy(artifact.request_sha256, request_digest,
	       sizeof(artifact.request_sha256));
	sha256(xlated, info.xlated_prog_len, artifact.xlated_sha256);
	sha256(jited, info.jited_prog_len, artifact.jited_sha256);
	artifact.function_count = info.nr_jited_ksyms;
	artifact.function_record_bytes = sizeof(*functions);
	sha256(functions, function_bytes, artifact.functions_sha256);
	relocation_bytes = (size_t)info.nr_jited_relocs * sizeof(*relocs);
	artifact.relocation_count = info.nr_jited_relocs;
	artifact.relocation_record_bytes = sizeof(*relocs);
	sha256(relocs, relocation_bytes, artifact.relocations_sha256);
	exception_bytes = (size_t)info.nr_jited_exentries * sizeof(*exentries);
	artifact.exception_count = info.nr_jited_exentries;
	artifact.exception_record_bytes = sizeof(*exentries);
	sha256(exentries, exception_bytes, artifact.exceptions_sha256);
	memcpy(artifact.verifier_source_sha256,
	       EBPFOS_LINUX_VERIFIER_SOURCE_SHA256, 65);
	memcpy(artifact.x86_jit_source_sha256,
	       EBPFOS_LINUX_X86_JIT_SOURCE_SHA256, 65);
	output_fd = open(argv[2], O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0600);
	if (output_fd < 0 || write_all(output_fd, &artifact, sizeof(artifact)) ||
	    write_all(output_fd, functions, function_bytes) ||
	    write_all(output_fd, jited, info.jited_prog_len) ||
	    write_all(output_fd, xlated, info.xlated_prog_len) ||
	    (relocation_bytes && write_all(output_fd, relocs, relocation_bytes)) ||
	    (exception_bytes && write_all(output_fd, exentries, exception_bytes)) ||
	    close(output_fd))
		return fail("artifact-write", NULL);
	print_artifact_identity(&artifact,
				sizeof(artifact) + function_bytes +
					info.jited_prog_len +
					info.xlated_prog_len +
					relocation_bytes + exception_bytes);
	if (argc == 8 && !strcmp(argv[3], "--test-scalar")) {
		if (test_scalar_component(program_fd, argv[4], argv[5]) ||
		    test_scalar_component(program_fd, argv[6], argv[7]))
			return 1;
	}
	if (argc > 3 && !strcmp(argv[3], "--publish")) {
		/* Placing once says the mechanism works; placing repeatedly says
		 * it keeps working, which is what a resident runtime needs from
		 * the allocator and from kallsyms at this many functions.
		 */
		unsigned int repeat = argc > 4 ? (unsigned int)atoi(argv[4]) : 1;
		unsigned int attempt;
		size_t artifact_bytes = sizeof(artifact) + function_bytes +
			info.jited_prog_len + info.xlated_prog_len +
			relocation_bytes + exception_bytes;
		void *image = mmap(NULL, artifact_bytes, PROT_READ | PROT_WRITE,
				   MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
		unsigned char *cursor;

		if (image == MAP_FAILED)
			return fail("publish-map", NULL);
		cursor = image;
		memcpy(cursor, &artifact, sizeof(artifact));
		cursor += sizeof(artifact);
		memcpy(cursor, functions, function_bytes);
		cursor += function_bytes;
		memcpy(cursor, jited, info.jited_prog_len);
		cursor += info.jited_prog_len;
		memcpy(cursor, xlated, info.xlated_prog_len);
		cursor += info.xlated_prog_len;
		if (relocation_bytes) {
			memcpy(cursor, relocs, relocation_bytes);
			cursor += relocation_bytes;
		}
		if (exception_bytes)
			memcpy(cursor, exentries, exception_bytes);
		if (!repeat)
			return fail("publish-repeat", NULL);
		/* Naming the arena is a check the runtime makes for callers that
		 * know which map it is, and this one does: create_arena_map()
		 * puts the single BPF_ARENA last, every earlier entry being an
		 * array map. Naming the first would fail a placement that is
		 * fine as soon as a request carries more than one entry.
		 */
		for (attempt = 0; attempt < repeat; attempt++)
			if (publish_placement(program_fd,
					      request->arena_count ?
						      maps[request->arena_count - 1] : -1,
					      image, artifact_bytes))
				return fail("publish", NULL);
	}
	print_relocation_kinds(relocs, info.nr_jited_relocs);
	printf("EBPFOS_UPSTREAM_JIT_COMPILER_PASS program_id=%u xlated=%u jited=%u "
	       "ksyms=%u relocs=%u exentries=%u terminal_kop_pairs=%u compiler_calls=1 "
	       "donor_assisted=1 zero_donor=0 "
	       "business_data_path_donor_entries=0\n",
	       info.id, info.xlated_prog_len, info.jited_prog_len,
	       info.nr_jited_ksyms, info.nr_jited_relocs,
	       info.nr_jited_exentries, request->terminal_kop_pair_count);
	return 0;
}
