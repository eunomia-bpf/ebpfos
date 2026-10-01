/* SPDX-License-Identifier: MIT */
#ifndef EBPFOS_ELF_H
#define EBPFOS_ELF_H

#include <stddef.h>
#include <stdint.h>

/* Only referenced by pointer here; the loader includes the real definition. */
struct bpf_insn;

/* Mirrors the pinned kernel fork without depending on the host's bpf.h. */
#define EBPFOS_BPF_F_PROVIDER (1U << 8)
#define EBPFOS_BPF_F_COMPONENT (1U << 10)

struct ebpfos_kfunc_relocation {
	const char *symbol;
	uint32_t btf_id;
	/* Zero keeps the ordinary kfunc ABI; KOperation is explicit. */
	uint32_t call_type;
};

struct ebpfos_map_relocation {
	const char *symbol;
	int fd;
};

#define EBPFOS_BPF_RELOC_KFUNC 0U
#define EBPFOS_BPF_RELOC_KOP 1U

/*
 * Exact diagnostics from the member's upstream BPF_PROG_LOAD attempt.  The
 * log is copied verbatim, including the verifier's global-subprogram context;
 * the loader does not infer or relabel a failing subprogram.
 */
struct ebpfos_verifier_diagnostic {
	char *log;
	size_t log_capacity;
	size_t log_size;
	uint32_t kernel_log_true_size;
	int load_errno;
	uint8_t kernel_log_truncated;
	uint8_t capture_truncated;
};

struct ebpfos_program_load_opts {
	uint32_t prog_type;
	uint32_t prog_flags;
	const char *map_symbol;
	int map_fd;
	const struct ebpfos_map_relocation *maps;
	size_t map_count;
	const struct ebpfos_kfunc_relocation *kfuncs;
	size_t kfunc_count;
	/* Optional diagnostics for the exact BPF_PROG_LOAD image. */
	uint8_t *load_image_sha256;
	uint32_t *exact_insn_count;
	struct ebpfos_verifier_diagnostic *diagnostic;
};

struct ebpfos_program_member {
	const char *section;
	const struct ebpfos_program_load_opts *opts;
};

/* A verifier-prepared set of program FDs, owned by the caller until discard. */
struct ebpfos_prepared_program_set {
	int *fds;
	size_t count;
	/* SIZE_MAX means no individual member was responsible. */
	size_t failed_member;
	int prepare_errno;
};

/* Compute the one bounded verifier-log retry allocation. */
int ebpfos_verifier_log_retry_size(uint32_t true_size, size_t current_size,
				    size_t *retry_size);

/* Hash instructions exactly as bpf_prog_calc_tag(), including map-FD zeroing. */
int ebpfos_measure_load_image(const void *instructions, size_t instruction_count,
			      uint8_t digest[32]);

/*
 * Load one ELF program section.  The deliberately narrow relocation path
 * accepts references to one caller-created map identity and a finite exact set
 * of caller-resolved vmlinux kfunc identities. A program may reference that
 * same map more than once; every relocation must name one declared identity.
 */
int ebpfos_load_program(const char *path, const char *section,
			const struct ebpfos_program_load_opts *opts);

/*
 * Load from a caller-owned immutable snapshot. Parsing, relocation, and
 * BPF_PROG_LOAD consume the same bytes instead of reopening a pathname.
 */
int ebpfos_load_program_snapshot(const void *data, size_t size,
				 const char *source, const char *section,
				 const struct ebpfos_program_load_opts *opts);

/*
 * Load an already packed BPF instruction image from immutable caller-owned
 * memory.  Unlike the ELF entrypoint above this performs no section lookup or
 * relocation: these exact bytes are handed to BPF_PROG_LOAD. Optional
 * measurements are returned through the load options.
 */
int ebpfos_load_packed_program_snapshot(
	const void *data, size_t size, const char *source, const char *entrypoint,
	const struct ebpfos_program_load_opts *opts);

/*
 * Build the exact BPF_PROG_LOAD image for one entrypoint without loading it.
 *
 * This is the same code path the loader uses: the entrypoint's reachable
 * BPF-to-BPF subprogram closure is extracted from the object and appended,
 * then every relocation is resolved against the resulting image. Callers can
 * inspect the instructions that will be submitted to BPF_PROG_LOAD.
 *
 * On success the caller owns *instructions and must free it.  On failure
 * errno is ENOEXEC for a malformed object or an unsupported relocation, EINVAL
 * for a malformed argument.
 */
int ebpfos_build_program_image(const void *data, size_t size,
			       const char *source, const char *section,
			       const struct ebpfos_program_load_opts *opts,
			       struct bpf_insn **instructions,
			       size_t *instruction_count);

/*
 * Independently verify every member against one immutable ELF snapshot.
 * On failure, all FDs prepared by this call are closed and *prepared remains
 * empty.  On success the caller owns the FDs and must eventually discard the
 * set after its own publication or rollback decision.
 */
int ebpfos_prepare_program_set_snapshot(
	const void *data, size_t size, const char *source,
	const struct ebpfos_program_member *members, size_t member_count,
	struct ebpfos_prepared_program_set *prepared);
int ebpfos_prepare_program_set(
	const char *path, const struct ebpfos_program_member *members,
	size_t member_count, struct ebpfos_prepared_program_set *prepared);
void ebpfos_discard_prepared_program_set(
	struct ebpfos_prepared_program_set *prepared);

int ebpfos_create_array_map(uint32_t key_size, uint32_t value_size,
			    uint32_t max_entries, uint32_t map_flags);
int ebpfos_map_freeze(int map_fd);
int ebpfos_map_lookup(int map_fd, const void *key, void *value);
int ebpfos_map_update(int map_fd, const void *key, const void *value,
			      uint64_t flags);

/*
 * Load one component ELF section using RAW_TRACEPOINT solely as its verifier
 * carrier.  The program is never attached to a Linux tracepoint.
 */
int ebpfos_load_component_program(const char *path, const char *section);

#endif
