/* SPDX-License-Identifier: MIT */
#ifndef EBPFOS_PACKAGE_H
#define EBPFOS_PACKAGE_H

#include <stddef.h>
#include <stdint.h>

/*
 * A component package is 1..N independently loaded BPF entrypoints, each with
 * its own method set and its own helper/BPF-to-BPF closure.  The package
 * manifest is what keeps a logical component from collapsing into "one
 * canonical function": it names every entrypoint, the methods that entrypoint
 * serves, and the exact emitted bytes of that entrypoint's verifier unit.
 *
 * Routing is by contract and method id, never by symbol name, and the manifest
 * is the only place a method-to-entrypoint binding exists.
 */
#define EBPFOS_PACKAGE_MAX_ENTRIES 16U
#define EBPFOS_PACKAGE_MAX_METHODS 8U
#define EBPFOS_PACKAGE_NAME_SIZE 64U
#define EBPFOS_PACKAGE_DIGEST_SIZE 32U
#define EBPFOS_PACKAGE_MAX_BYTES (64U * 1024U)

struct ebpfos_package_entry {
	char section[EBPFOS_PACKAGE_NAME_SIZE];
	char symbol[EBPFOS_PACKAGE_NAME_SIZE];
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
 * Parse and structurally validate a manifest.  Fails closed on a malformed or
 * truncated document, an out-of-range entrypoint or method count, a duplicate
 * section, an empty method set, a method claimed by two entrypoints, or a
 * missing digest.  No routing decision may be made from a partially valid
 * manifest, so this either fills `package` completely or leaves it unusable.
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
 * and `ebpfos_package_route_method` may be used.  On failure errno is EKEYREJECTED
 * for an identity mismatch, EINVAL for a malformed argument.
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

#endif
