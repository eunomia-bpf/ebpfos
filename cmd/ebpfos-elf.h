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
	/* Optional admission identity of the exact BPF_PROG_LOAD image. */
	uint8_t *load_image_sha256;
	uint32_t *exact_insn_count;
	struct ebpfos_verifier_diagnostic *diagnostic;
};

struct ebpfos_program_member {
	const char *section;
	const struct ebpfos_program_load_opts *opts;
};

enum ebpfos_program_artifact_format {
	EBPFOS_PROGRAM_ARTIFACT_ELF = 0,
	EBPFOS_PROGRAM_ARTIFACT_PACKED = 1,
};

/* One independently emitted package member, already held in immutable memory. */
struct ebpfos_program_artifact {
	const void *data;
	size_t size;
	const char *source;
	const char *section;
	const struct ebpfos_program_load_opts *opts;
	enum ebpfos_program_artifact_format format;
	uint32_t expected_insn_count;
	uint8_t expected_load_image_sha256[32];
	uint8_t component_identity[32];
	uint64_t role_type;
	uint32_t method_id;
	uint8_t contract_digest[32];
};

/* One exact value of the caller's frozen P2 metadata array. */
struct ebpfos_metadata_value {
	uint32_t key;
	const void *data;
	size_t size;
};

/* Immutable identity paired with one prepared program FD by array index. */
struct ebpfos_prepared_program_binding {
	uint8_t component_identity[32];
	uint64_t role_type;
	uint32_t method_id;
	uint8_t content_digest[32];
	uint8_t contract_digest[32];
};

enum ebpfos_package_admission_stage {
	EBPFOS_PACKAGE_ADMISSION_NONE = 0,
	EBPFOS_PACKAGE_ADMISSION_CONTRACT,
	EBPFOS_PACKAGE_ADMISSION_CAPABILITIES,
	EBPFOS_PACKAGE_ADMISSION_STATE_SCHEMA,
	EBPFOS_PACKAGE_ADMISSION_MIGRATION,
	EBPFOS_PACKAGE_ADMISSION_PUBLICATION,
	EBPFOS_PACKAGE_ADMISSION_COMPLETE,
};

/*
 * A verifier-prepared set of program FDs.  This is deliberately not a
 * publication object: callers must finish contract, capability, state-schema,
 * and migration admission before making the containing package visible.
 */
struct ebpfos_prepared_program_set {
	int *fds;
	size_t count;
	int metadata_map_fd;
	uint8_t metadata_map_owned;
	struct ebpfos_prepared_program_binding *bindings;
	size_t binding_count;
	/* SIZE_MAX means no individual member was responsible. */
	size_t failed_member;
	int prepare_errno;
	enum ebpfos_package_admission_stage admission_stage;
	int admission_errno;
};

typedef int (*ebpfos_package_admission_check_fn)(
	const struct ebpfos_prepared_program_set *prepared, void *context);
typedef int (*ebpfos_package_epoch_publish_fn)(
	const struct ebpfos_prepared_program_set *prepared,
	uint64_t expected_epoch, uint64_t target_epoch, void *context);

/*
 * Adapters for the existing admission and epoch-publication machinery.  This
 * object owns no registry or epoch state; it only makes the required ordering
 * explicit around a prepared FD set.
 */
struct ebpfos_package_admission_ops {
	ebpfos_package_admission_check_fn check_contract;
	ebpfos_package_admission_check_fn check_capabilities;
	ebpfos_package_admission_check_fn check_state_schema;
	ebpfos_package_admission_check_fn check_migration;
	ebpfos_package_epoch_publish_fn publish_epoch;
	void *context;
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
 * Load from a caller-owned immutable snapshot.  Package admission uses this
 * entrypoint so whole-ELF hashing, parsing, relocation, and BPF_PROG_LOAD all
 * consume the same bytes instead of reopening a pathname.
 */
int ebpfos_load_program_snapshot(const void *data, size_t size,
				 const char *source, const char *section,
				 const struct ebpfos_program_load_opts *opts);

/*
 * Load an already packed BPF instruction image from immutable caller-owned
 * memory.  Unlike the ELF entrypoint above this performs no section lookup or
 * relocation: these exact bytes are measured and handed to BPF_PROG_LOAD.
 */
int ebpfos_load_packed_program_snapshot(
	const void *data, size_t size, const char *source, const char *entrypoint,
	const struct ebpfos_program_load_opts *opts);

/*
 * Build the exact BPF_PROG_LOAD image for one entrypoint without loading it.
 *
 * This is the same code path the loader uses: the entrypoint's reachable
 * BPF-to-BPF subprogram closure is extracted from the object and appended,
 * then every relocation is resolved against the resulting image.  It exists so
 * a package manifest can be measured against, and bound to, the bytes that
 * will actually be loaded rather than against a second, independent estimate.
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
 * set (including after any later package-admission check fails).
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

/*
 * Load independently emitted members from caller-owned immutable snapshots.
 * Every loaded image must match its authenticated instruction count and digest;
 * any mismatch closes the complete partial set and fails with EKEYREJECTED.
 */
int ebpfos_prepare_program_artifacts(
	const struct ebpfos_program_artifact *artifacts, size_t artifact_count,
	struct ebpfos_prepared_program_set *prepared);

/*
 * Materialize the exact P2 metadata records in one array map and freeze it.
 * The prepared set owns the returned map and closes it with every other FD.
 */
int ebpfos_prepare_metadata_map(
	struct ebpfos_prepared_program_set *prepared, uint32_t value_size,
	uint32_t max_entries, const struct ebpfos_metadata_value *values,
	size_t value_count);

/*
 * Bind the runtime's exact serialized P2 continuation manifest to the same
 * ordered immutable artifacts this transaction loads.  On success metadata
 * keys 0 (imports) and 1 (continuations) are frozen in one map before any
 * member becomes publishable.  A malformed manifest or any identity, handle,
 * content, contract, or session mismatch fails closed and leaves no owned FD.
 */
int ebpfos_prepare_continuation_artifacts(
	const struct ebpfos_program_artifact *artifacts, size_t artifact_count,
	const void *import_manifest, size_t import_manifest_size,
	const void *continuation_manifest, size_t continuation_manifest_size,
	struct ebpfos_prepared_program_set *prepared);

/*
 * Run all package admission checks before invoking the existing atomic epoch
 * publisher.  Every failure closes the prepared FDs; therefore no partially
 * admitted member remains owned by the transaction and publish_epoch is never
 * called after a failed prerequisite.  The supplied publisher must provide
 * its existing compare-and-publish guarantee: failure leaves expected_epoch
 * visible, while success moves the whole package to target_epoch atomically.
 */
int ebpfos_admit_and_publish_program_set(
	struct ebpfos_prepared_program_set *prepared,
	uint64_t expected_epoch, uint64_t target_epoch,
	const struct ebpfos_package_admission_ops *ops);

/* Publish transactionally, then release every caller-owned program/map FD. */
int ebpfos_publish_program_set_and_close(
	struct ebpfos_prepared_program_set *prepared,
	uint64_t expected_epoch, uint64_t target_epoch,
	const struct ebpfos_package_admission_ops *ops);

/*
 * Read the verifier-assigned tag of a JITed program.  Runtime-root
 * publication binds this kernel identity to the exact load-image digest the
 * loader already authenticated.
 */
int ebpfos_program_tag(int prog_fd, uint8_t tag[8]);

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
