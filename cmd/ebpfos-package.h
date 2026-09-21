/* SPDX-License-Identifier: MIT */
#ifndef EBPFOS_PACKAGE_H
#define EBPFOS_PACKAGE_H

#include <stddef.h>
#include <stdint.h>

/*
 * A component package is 1..N independently loaded BPF entrypoints, each with
 * its own method set and its own helper/BPF-to-BPF closure.  The package
 * manifest is what keeps a logical component from collapsing into "one
 * canonical function": it names every entrypoint, the stable dispatch handle
 * (role_type) that addresses it, the methods that entrypoint serves, and the
 * exact emitted bytes of that entrypoint's verifier unit.
 *
 * The manifest is the single parent-side routing authority.  The production
 * typed dispatcher resolves a call by (object_id, role_type, method_id), so the
 * manifest is convertible, without any second source of truth, into the
 * structures that path consumes:
 *
 *   - the root-publish role list: exactly one bound member FD per role_type,
 *     committed in one epoch switch; and
 *   - the caller's import table: one entry per (role_type, method_id), which
 *     the kernel binary-searches and then checks against the sealed provider.
 *
 * Routing is by contract, role_type and method id, never by symbol name and
 * never by a workload allowlist.
 */
#define EBPFOS_PACKAGE_MAX_ENTRIES 16U
#define EBPFOS_PACKAGE_MAX_METHODS 8U
#define EBPFOS_PACKAGE_NAME_SIZE 64U
#define EBPFOS_PACKAGE_DIGEST_SIZE 32U
#define EBPFOS_PACKAGE_MAX_BYTES (64U * 1024U)
#define EBPFOS_PACKAGE_MAX_IMPORTS \
	(EBPFOS_PACKAGE_MAX_ENTRIES * EBPFOS_PACKAGE_MAX_METHODS)

/* Kernel wire ABI the import table and role list must match exactly. */
#define EBPFOS_PACKAGE_IMPORT_ENTRY_SIZE 160U
#define EBPFOS_PACKAGE_IMPORT_MAX_ENTRIES 64U
#define EBPFOS_PACKAGE_IMPORT_MANIFEST_VERSION 1U
#define EBPFOS_PACKAGE_IMPORT_MANIFEST_HEADER_SIZE 64U
#define EBPFOS_PACKAGE_IMPORT_MANIFEST_SIZE \
	(EBPFOS_PACKAGE_IMPORT_MANIFEST_HEADER_SIZE + \
	 EBPFOS_PACKAGE_IMPORT_MAX_ENTRIES * EBPFOS_PACKAGE_IMPORT_ENTRY_SIZE)
#define EBPFOS_PACKAGE_ROOT_ABI_VERSION 1U
#define EBPFOS_PACKAGE_ROOT_MAX_ROLES 64U
#define EBPFOS_PACKAGE_ROOT_PUBLISH_HEADER_SIZE 40U
#define EBPFOS_PACKAGE_ROOT_ROLE_REQUEST_SIZE 16U

struct ebpfos_package_entry {
	char section[EBPFOS_PACKAGE_NAME_SIZE];
	char symbol[EBPFOS_PACKAGE_NAME_SIZE];
	/* Stable dispatch handle: the role this entrypoint is published as. */
	uint64_t role_type;
	uint32_t methods[EBPFOS_PACKAGE_MAX_METHODS];
	size_t method_count;
	/* Identity of this entrypoint's exact load image, closure included. */
	uint8_t load_image_sha256[EBPFOS_PACKAGE_DIGEST_SIZE];
	uint32_t instructions;
};

struct ebpfos_package {
	uint32_t format_version;
	char component[EBPFOS_PACKAGE_NAME_SIZE];
	uint8_t contract_sha256[EBPFOS_PACKAGE_DIGEST_SIZE];
	struct ebpfos_package_entry entries[EBPFOS_PACKAGE_MAX_ENTRIES];
	size_t entry_count;
};

/*
 * What the loader actually emitted for one prepared member.  The caller fills
 * this from the ebpfos_program_load_opts of the member it just prepared, so the
 * comparison is against the bytes that were handed to BPF_PROG_LOAD, not
 * against a re-derived or cached value.
 */
struct ebpfos_package_load_record {
	const char *section;
	uint32_t instructions;
	uint8_t load_image_sha256[EBPFOS_PACKAGE_DIGEST_SIZE];
};

/*
 * One member of the production root-publish role list.  `fd` is the prepared
 * member descriptor that must stay open until the package commits; the kernel
 * binds it to `role_type` and nothing else may serve that role.
 */
struct ebpfos_package_role_binding {
	uint64_t role_type;
	int fd;
	size_t entry_index;
};

/*
 * The sealed provider identity shared by every entrypoint of one package.  It
 * comes from the component descriptor, not from the manifest, so the manifest
 * never duplicates kernel ABI fields.
 */
struct ebpfos_package_provider {
	uint64_t provider_type_id;
	uint64_t runtime_schema;
	uint64_t call_abi_id;
	uint64_t authority_ceiling;
	uint64_t effect_ceiling;
	uint32_t context_size;
	/*
	 * Where in the call frame the dispatcher re-checks the method identity.
	 * The standard component frame carries method_id as a u64 at offset 8,
	 * and the kernel compares the masked frame word against the import's
	 * method, so a caller cannot name one method and send another.
	 */
	uint32_t discriminator_offset;
	uint32_t discriminator_size;
	uint8_t contract_digest[EBPFOS_PACKAGE_DIGEST_SIZE];
	uint8_t prototype_digest[EBPFOS_PACKAGE_DIGEST_SIZE];
};

/*
 * The standard component call frame lays method_id out as a u64 at offset 8.
 * These are the discriminator parameters the dispatcher must use for it.
 */
#define EBPFOS_PACKAGE_FRAME_METHOD_OFFSET 8U
#define EBPFOS_PACKAGE_FRAME_METHOD_SIZE 8U
#define EBPFOS_PACKAGE_FRAME_METHOD_MASK UINT64_MAX

/*
 * Parse and structurally validate a manifest.  Fails closed on a malformed or
 * truncated document, an out-of-range entrypoint or method count, a duplicate
 * section, an empty method set, a missing or repeated role_type, a method
 * claimed by two entrypoints, or a missing digest.  No routing decision may be
 * made from a partially valid manifest, so this either fills `package`
 * completely or leaves it unusable.
 */
int ebpfos_package_parse(const char *text, size_t size,
			 struct ebpfos_package *package);

/*
 * Bind the manifest to the entrypoints that were really loaded.  The records
 * must match the manifest one-to-one: same entrypoint count, same sections in
 * the same order, and the same exact emitted instruction count and load-image
 * digest for each.  A mismatch means the published package would not be the
 * package the manifest describes, so it is rejected rather than repaired.
 *
 * On success every manifest entrypoint is bound to a distinct loaded program
 * and the routing functions may be used.  On failure errno is EKEYREJECTED for
 * an identity mismatch, EINVAL for a malformed argument.
 */
int ebpfos_package_bind(const struct ebpfos_package *package,
			const struct ebpfos_package_load_record *records,
			size_t record_count);

/*
 * Route a typed call by method id to the entrypoint that serves it.  Returns
 * the entrypoint index, or -1 with ENOENT when no advertised entrypoint serves
 * the method.  This is the dispatcher's only method-to-entrypoint lookup: it
 * never matches on a symbol name or a workload identity.
 */
int ebpfos_package_route_method(const struct ebpfos_package *package,
				uint32_t method_id);

/*
 * The full production routing decision for one call: which stable handle
 * (role_type) the dispatcher must address, and which member that handle is
 * bound to.  Fails with ENOENT when no entrypoint advertises the method, so a
 * call can never be sent to a role the package does not publish for it.
 */
int ebpfos_package_route_call(const struct ebpfos_package *package,
			      uint32_t method_id, uint64_t *role_type,
			      size_t *entry_index);

/*
 * Turn the package into the root-publish role list, binding each entrypoint to
 * the prepared member descriptor at the same index.  `fds` must be the prepared
 * set in manifest order (the order `ebpfos_package_bind` accepted), so each role
 * is bound to the program whose exact bytes the manifest describes.
 *
 * Output is sorted by ascending role_type, which the publisher requires.  The
 * call fails closed if any member descriptor is missing, if a role would be
 * bound twice, or if the count does not match the manifest.
 */
int ebpfos_package_role_bindings(const struct ebpfos_package *package,
				 const int *fds, size_t fd_count,
				 struct ebpfos_package_role_binding *roles,
				 size_t capacity, size_t *role_count);

/*
 * Serialize the role list into the exact `struct ebpfos_executor_root_publish_request`
 * wire layout the publisher kfunc validates: a 40-byte header followed by
 * 16-byte {admission_fd, reserved, role_type} records, sorted by role_type.
 *
 * `bytes` must hold the whole request; the function fails closed if it does not,
 * if an fd is missing, or if the role count exceeds the kernel's limit.
 */
int ebpfos_package_publish_request(
	const struct ebpfos_package_role_binding *roles, size_t role_count,
	uint64_t object_id, uint64_t expected_epoch, uint64_t target_epoch,
	void *bytes, size_t capacity, size_t *written);

/*
 * Serialize the import table into the exact `struct ebpfos_executor_import_manifest`
 * wire layout the admission path validates: a 64-byte header followed by
 * 160-byte entries, ordered strictly ascending by (object_id, role_type,
 * method_id), with the header ceilings equal to the union of the entry
 * ceilings and every unused entry byte-zeroed.
 *
 * The package's own contract digest must equal the sealed provider's contract
 * digest; otherwise the table would describe a contract the provider does not
 * implement, which is rejected rather than emitted.
 */
int ebpfos_package_import_manifest(const struct ebpfos_package *package,
				   uint64_t object_id,
				   const struct ebpfos_package_provider *provider,
				   void *bytes, size_t capacity,
				   size_t *written);

#endif
