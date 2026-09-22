// SPDX-License-Identifier: MIT
#include "ebpfos-package.h"
#include "ebpfos-json.h"

#include <errno.h>
#include <string.h>

/*
 * Token budget for the manifest itself.  A package is bounded at 16 entrypoints
 * with at most 8 methods each, so a document needing more tokens than this is
 * already outside the accepted shape and is rejected before parsing.
 */
#define EBPFOS_PACKAGE_MAX_TOKENS 1024U

static int hex_digest(const struct ebpfos_json *json, int token,
		      uint8_t digest[EBPFOS_PACKAGE_DIGEST_SIZE])
{
	static const char digits[] = "0123456789abcdef";
	char text[EBPFOS_PACKAGE_DIGEST_SIZE * 2U + 1U];
	size_t index;

	if (ebpfos_json_string(json, token, text, sizeof(text)))
		return -1;
	if (strlen(text) != EBPFOS_PACKAGE_DIGEST_SIZE * 2U)
		return -1;
	for (index = 0; index < EBPFOS_PACKAGE_DIGEST_SIZE; index++) {
		const char *high = strchr(digits, text[index * 2U]);
		const char *low = strchr(digits, text[index * 2U + 1U]);
		unsigned int value;

		if (!high || !low)
			return -1;
		value = (unsigned int)(high - digits) * 16U +
			(unsigned int)(low - digits);
		digest[index] = (uint8_t)value;
	}
	return 0;
}

/*
 * A name that is empty or carries whitespace or a NUL cannot identify an ELF
 * section unambiguously.  A '/' is ordinary in a section name such as
 * `syscall/entry.one`, so it is not rejected.
 */
static int copy_name(const struct ebpfos_json *json, int token, char *output,
		     size_t capacity)
{
	size_t length, index;

	if (ebpfos_json_string(json, token, output, capacity))
		return -1;
	length = strlen(output);
	if (!length)
		return -1;
	for (index = 0; index < length; index++)
		if (output[index] == ' ' || output[index] == '\t')
			return -1;
	return 0;
}

static int parse_methods(const struct ebpfos_json *json, int array,
			 struct ebpfos_package_entry *entry)
{
	size_t count = ebpfos_json_array_size(json, array);
	size_t index;

	if (!count || count > EBPFOS_PACKAGE_MAX_METHODS)
		return -1;
	for (index = 0; index < count; index++) {
		uint64_t method;

		if (ebpfos_json_u64(json,
				    ebpfos_json_array_get(json, array, index),
				    &method) || !method || method > UINT32_MAX)
			return -1;
		entry->methods[index] = (uint32_t)method;
	}
	entry->method_count = count;
	return 0;
}

static int parse_entry(const struct ebpfos_json *json, int object,
		       struct ebpfos_package_entry *entry,
		       const struct ebpfos_package *package)
{
	int section = ebpfos_json_object_get(json, object, "section");
	int symbol = ebpfos_json_object_get(json, object, "symbol");
	int role = ebpfos_json_object_get(json, object, "role_type");
	int methods = ebpfos_json_object_get(json, object, "methods");
	int digest = ebpfos_json_object_get(json, object, "load_image_sha256");
	int instructions = ebpfos_json_object_get(json, object, "instructions");
	uint64_t count;
	size_t index;

	if (section < 0 || symbol < 0 || role < 0 || methods < 0 ||
	    digest < 0 || instructions < 0)
		return -1;
	if (copy_name(json, section, entry->section,
		      sizeof(entry->section)) ||
	    copy_name(json, symbol, entry->symbol, sizeof(entry->symbol)))
		return -1;
	if (ebpfos_json_u64(json, role, &entry->role_type) || !entry->role_type)
		return -1;
	if (parse_methods(json, methods, entry) ||
	    hex_digest(json, digest, entry->load_image_sha256) ||
	    ebpfos_json_u64(json, instructions, &count) || !count ||
	    count > UINT32_MAX)
		return -1;
	entry->instructions = (uint32_t)count;

	/* One entrypoint owns a method and one role addresses one entrypoint;
	 * a second claimant of either is ambiguous. */
	for (index = 0; index < package->entry_count; index++) {
		const struct ebpfos_package_entry *other =
			&package->entries[index];
		size_t mine;

		if (!strcmp(other->section, entry->section) ||
		    other->role_type == entry->role_type)
			return -1;
		for (mine = 0; mine < entry->method_count; mine++) {
			size_t theirs;

			for (theirs = 0; theirs < other->method_count; theirs++)
				if (entry->methods[mine] ==
				    other->methods[theirs])
					return -1;
		}
	}
	return 0;
}

int ebpfos_package_parse(const char *text, size_t size,
			 struct ebpfos_package *package)
{
	struct ebpfos_json_token tokens[EBPFOS_PACKAGE_MAX_TOKENS];
	struct ebpfos_json json;
	uint64_t version;
	int root;
	int version_token;
	int component;
	int contract;
	int entries;
	size_t count;
	size_t index;

	if (!text || !size || !package || size > EBPFOS_PACKAGE_MAX_BYTES) {
		errno = EINVAL;
		return -1;
	}
	memset(package, 0, sizeof(*package));
	if (ebpfos_json_parse(&json, text, size, tokens,
			      EBPFOS_PACKAGE_MAX_TOKENS))
		goto reject;
	root = 0;
	if (json.tokens[0].type != EBPFOS_JSON_OBJECT ||
	    json.tokens[0].parent != -1 ||
	    ebpfos_json_object_size(&json, root) != 4)
		goto reject;
	version_token = ebpfos_json_object_get(&json, root, "format_version");
	component = ebpfos_json_object_get(&json, root, "component");
	contract = ebpfos_json_object_get(&json, root, "contract_sha256");
	entries = ebpfos_json_object_get(&json, root, "entrypoints");
	if (version_token < 0 || component < 0 || contract < 0 || entries < 0)
		goto reject;
	if (ebpfos_json_u64(&json, version_token, &version) || version != 1)
		goto reject;
	if (copy_name(&json, component, package->component,
		      sizeof(package->component)) ||
	    hex_digest(&json, contract, package->contract_sha256))
		goto reject;
	count = ebpfos_json_array_size(&json, entries);
	if (!count || count > EBPFOS_PACKAGE_MAX_ENTRIES)
		goto reject;
	for (index = 0; index < count; index++) {
		int element = ebpfos_json_array_get(&json, entries, index);

		if (element < 0 ||
		    json.tokens[element].type != EBPFOS_JSON_OBJECT ||
		    ebpfos_json_object_size(&json, element) != 6)
			goto reject;
		/*
		 * entry_count stays at the number of entrypoints already
		 * accepted, so duplicate detection compares each new entrypoint
		 * against its predecessors and never against itself.
		 */
		if (parse_entry(&json, element, &package->entries[index],
				package))
			goto reject;
		package->entry_count = index + 1;
	}
	package->format_version = (uint32_t)version;
	return 0;

reject:
	memset(package, 0, sizeof(*package));
	errno = EKEYREJECTED;
	return -1;
}

int ebpfos_package_bind(const struct ebpfos_package *package,
			const struct ebpfos_package_load_record *records,
			size_t record_count)
{
	size_t index;

	if (!package || !records || !package->entry_count ||
	    record_count != package->entry_count) {
		errno = EINVAL;
		return -1;
	}
	for (index = 0; index < package->entry_count; index++) {
		const struct ebpfos_package_entry *entry =
			&package->entries[index];
		const struct ebpfos_package_load_record *record =
			&records[index];
		size_t other;

		if (!record->section ||
		    strcmp(entry->section, record->section) ||
		    entry->instructions != record->instructions ||
		    memcmp(entry->load_image_sha256, record->load_image_sha256,
			   EBPFOS_PACKAGE_DIGEST_SIZE)) {
			errno = EKEYREJECTED;
			return -1;
		}
		/* Every bound entrypoint must be a distinct loaded program. */
		for (other = 0; other < index; other++)
			if (!strcmp(records[other].section, record->section))
				break;
		if (other != index) {
			errno = EKEYREJECTED;
			return -1;
		}
	}
	return 0;
}

int ebpfos_package_route_method(const struct ebpfos_package *package,
				uint32_t method_id)
{
	size_t index;

	if (!package || !package->entry_count) {
		errno = EINVAL;
		return -1;
	}
	for (index = 0; index < package->entry_count; index++) {
		const struct ebpfos_package_entry *entry =
			&package->entries[index];
		size_t position;

		for (position = 0; position < entry->method_count; position++)
			if (entry->methods[position] == method_id)
				return (int)index;
	}
	errno = ENOENT;
	return -1;
}

int ebpfos_package_route_call(const struct ebpfos_package *package,
			      uint32_t method_id, uint64_t *role_type,
			      size_t *entry_index)
{
	int index;

	if (!role_type || !entry_index) {
		errno = EINVAL;
		return -1;
	}
	index = ebpfos_package_route_method(package, method_id);
	if (index < 0)
		return -1;
	*role_type = package->entries[index].role_type;
	*entry_index = (size_t)index;
	return 0;
}

static int compare_role_binding(const void *left, const void *right)
{
	const struct ebpfos_package_role_binding *a = left;
	const struct ebpfos_package_role_binding *b = right;

	return a->role_type < b->role_type ? -1 : a->role_type != b->role_type;
}

/*
 * The stage links -nostdlib, so qsort is not available.  Both call sites
 * sort small bounded arrays (at most 16 role rows, at most 128 import rows);
 * insertion sort produces the same total order deterministically, with no
 * allocation.  Equal keys, if any, are rejected by the caller's own
 * duplicate check after the sort.
 */
static void package_insertion_sort(void *items, size_t count, size_t size,
				   int (*compare)(const void *, const void *))
{
	size_t position, lower;
	uint8_t scratch[EBPFOS_PACKAGE_IMPORT_ENTRY_SIZE];

	if (size > sizeof(scratch))
		return;
	for (position = 1; position < count; position++) {
		lower = position;
		while (lower && compare((const uint8_t *)items +
					 (lower - 1) * size,
					 (const uint8_t *)items +
					 lower * size) > 0) {
			memcpy(scratch, (const uint8_t *)items +
			       (lower - 1) * size, size);
			memcpy((uint8_t *)items + (lower - 1) * size,
			       (const uint8_t *)items + lower * size,
			       size);
			memcpy((uint8_t *)items + lower * size, scratch,
			       size);
			lower--;
		}
	}
}

int ebpfos_package_role_bindings(const struct ebpfos_package *package,
				 const int *fds, size_t fd_count,
				 struct ebpfos_package_role_binding *roles,
				 size_t capacity, size_t *role_count)
{
	size_t index;

	if (!package || !fds || !roles || !role_count ||
	    !package->entry_count || fd_count != package->entry_count ||
	    capacity < package->entry_count) {
		errno = EINVAL;
		return -1;
	}
	for (index = 0; index < package->entry_count; index++) {
		size_t other;

		/*
		 * A role must be bound to a live prepared descriptor, and to
		 * exactly one: a missing fd or a reused one would publish a role
		 * the package cannot actually serve.
		 */
		if (fds[index] < 0) {
			errno = EKEYREJECTED;
			return -1;
		}
		roles[index].role_type = package->entries[index].role_type;
		roles[index].fd = fds[index];
		roles[index].entry_index = index;
		for (other = 0; other < index; other++)
			if (roles[other].fd == roles[index].fd ||
			    roles[other].role_type == roles[index].role_type) {
				errno = EKEYREJECTED;
				return -1;
			}
	}
	package_insertion_sort(roles, package->entry_count,
			       sizeof(*roles), compare_role_binding);
	*role_count = package->entry_count;
	return 0;
}

/*
 * One row of the import table before serialization.  This mirrors the fields
 * the dispatcher searches and validates; the wire layout is produced
 * separately so a change here cannot silently move a byte in the ABI.
 */
struct ebpfos_package_import {
	uint64_t object_id;
	uint64_t role_type;
	uint64_t provider_type_id;
	uint64_t runtime_schema;
	uint64_t authority_ceiling;
	uint64_t effect_ceiling;
	uint64_t call_abi_id;
	uint32_t context_size;
	uint32_t method_id;
	uint8_t contract_digest[EBPFOS_PACKAGE_DIGEST_SIZE];
	uint8_t prototype_digest[EBPFOS_PACKAGE_DIGEST_SIZE];
};

static void put_u32(uint8_t *bytes, size_t offset, uint32_t value)
{
	bytes[offset] = (uint8_t)value;
	bytes[offset + 1] = (uint8_t)(value >> 8);
	bytes[offset + 2] = (uint8_t)(value >> 16);
	bytes[offset + 3] = (uint8_t)(value >> 24);
}

static void put_u64(uint8_t *bytes, size_t offset, uint64_t value)
{
	put_u32(bytes, offset, (uint32_t)value);
	put_u32(bytes, offset + 4, (uint32_t)(value >> 32));
}

static void put_s32(uint8_t *bytes, size_t offset, int32_t value)
{
	put_u32(bytes, offset, (uint32_t)value);
}

int ebpfos_package_publish_request(
	const struct ebpfos_package_role_binding *roles, size_t role_count,
	uint64_t object_id, uint64_t expected_epoch, uint64_t target_epoch,
	void *bytes, size_t capacity, size_t *written)
{
	uint8_t *output = bytes;
	size_t needed;
	size_t index;

	if (!roles || !bytes || !written || !role_count || !object_id ||
	    expected_epoch == UINT64_MAX || target_epoch != expected_epoch + 1 ||
	    role_count > EBPFOS_PACKAGE_ROOT_MAX_ROLES) {
		errno = EINVAL;
		return -1;
	}
	needed = EBPFOS_PACKAGE_ROOT_PUBLISH_HEADER_SIZE +
		 role_count * EBPFOS_PACKAGE_ROOT_ROLE_REQUEST_SIZE;
	if (capacity < needed) {
		errno = E2BIG;
		return -1;
	}
	memset(output, 0, needed);
	put_u32(output, 0, EBPFOS_PACKAGE_ROOT_ABI_VERSION);
	put_u32(output, 4, 0);
	put_u64(output, 8, object_id);
	put_u64(output, 16, expected_epoch);
	put_u64(output, 24, target_epoch);
	put_u32(output, 32, (uint32_t)role_count);
	put_u32(output, 36, 0);
	for (index = 0; index < role_count; index++) {
		size_t at = EBPFOS_PACKAGE_ROOT_PUBLISH_HEADER_SIZE +
			    index * EBPFOS_PACKAGE_ROOT_ROLE_REQUEST_SIZE;
		size_t prior;

		/* A missing descriptor must not become role -1 in the request,
		 * and the publisher requires ascending, unique roles. */
		if (roles[index].fd < 0) {
			errno = EKEYREJECTED;
			return -1;
		}
		for (prior = 0; prior < index; prior++)
			if (roles[prior].role_type >= roles[index].role_type ||
			    roles[prior].fd == roles[index].fd) {
				errno = EKEYREJECTED;
				return -1;
			}
		put_s32(output, at, roles[index].fd);
		put_u32(output, at + 4, 0);
		put_u64(output, at + 8, roles[index].role_type);
	}
	*written = needed;
	return 0;
}

static int compare_import_key(const struct ebpfos_package_import *a,
			      const struct ebpfos_package_import *b)
{
	if (a->object_id != b->object_id)
		return a->object_id < b->object_id ? -1 : 1;
	if (a->role_type != b->role_type)
		return a->role_type < b->role_type ? -1 : 1;
	return a->method_id < b->method_id ? -1 : a->method_id != b->method_id;
}

static int compare_import(const void *left, const void *right)
{
	return compare_import_key(left, right);
}

int ebpfos_package_import_manifest(const struct ebpfos_package *package,
				   uint64_t object_id,
				   const struct ebpfos_package_provider *provider,
				   void *bytes, size_t capacity,
				   size_t *written)
{
	struct ebpfos_package_import entries[EBPFOS_PACKAGE_MAX_IMPORTS];
	uint8_t *output = bytes;
	uint64_t authority = 0;
	uint64_t effects = 0;
	size_t total = 0;
	size_t index;

	if (!package || !provider || !bytes || !written || !object_id ||
	    !package->entry_count) {
		errno = EINVAL;
		return -1;
	}
	if (capacity < EBPFOS_PACKAGE_IMPORT_MANIFEST_SIZE) {
		errno = E2BIG;
		return -1;
	}
	/*
	 * The table asserts the contract the caller expects.  If the package's
	 * own contract is not the provider's sealed contract, the table would
	 * describe a contract the provider does not implement.
	 */
	if (memcmp(package->contract_sha256, provider->contract_digest,
		   EBPFOS_PACKAGE_DIGEST_SIZE)) {
		errno = EKEYREJECTED;
		return -1;
	}
	for (index = 0; index < package->entry_count; index++) {
		const struct ebpfos_package_entry *entry =
			&package->entries[index];
		size_t position;

		for (position = 0; position < entry->method_count; position++) {
			struct ebpfos_package_import *import;

			if (total == EBPFOS_PACKAGE_MAX_IMPORTS) {
				errno = E2BIG;
				return -1;
			}
			import = &entries[total++];
			memset(import, 0, sizeof(*import));
			import->object_id = object_id;
			import->role_type = entry->role_type;
			import->method_id = entry->methods[position];
			import->provider_type_id = provider->provider_type_id;
			import->runtime_schema = provider->runtime_schema;
			import->authority_ceiling = provider->authority_ceiling;
			import->effect_ceiling = provider->effect_ceiling;
			import->call_abi_id = provider->call_abi_id;
			import->context_size = provider->context_size;
			memcpy(import->contract_digest,
			       provider->contract_digest,
			       EBPFOS_PACKAGE_DIGEST_SIZE);
			memcpy(import->prototype_digest,
			       provider->prototype_digest,
			       EBPFOS_PACKAGE_DIGEST_SIZE);
		}
	}
	if (!total || total > EBPFOS_PACKAGE_IMPORT_MAX_ENTRIES) {
		errno = E2BIG;
		return -1;
	}
	package_insertion_sort(entries, total, sizeof(*entries),
			       compare_import);
	for (index = 0; index < total; index++) {
		/* The dispatcher binary-searches this table, so the keys must be
		 * strictly ascending; a repeat would make the search order-
		 * dependent instead of a lookup. */
		if (index && compare_import_key(&entries[index - 1],
						&entries[index]) >= 0) {
			errno = EKEYREJECTED;
			return -1;
		}
		authority |= entries[index].authority_ceiling;
		effects |= entries[index].effect_ceiling;
	}
	memset(output, 0, EBPFOS_PACKAGE_IMPORT_MANIFEST_SIZE);
	put_u32(output, 0, EBPFOS_PACKAGE_IMPORT_MANIFEST_VERSION);
	put_u32(output, 4, (uint32_t)total);
	put_u32(output, 8, 0);
	put_u32(output, 12, 0);
	put_u64(output, 16, authority);
	put_u64(output, 24, effects);
	/* Provenance must be non-zero; it is the package contract, which
	 * already matched the provider above and cannot be all zeroes. */
	memcpy(output + 32, package->contract_sha256,
	       EBPFOS_PACKAGE_DIGEST_SIZE);
	for (index = 0; index < total; index++) {
		const struct ebpfos_package_import *import = &entries[index];
		size_t at = EBPFOS_PACKAGE_IMPORT_MANIFEST_HEADER_SIZE +
			    index * EBPFOS_PACKAGE_IMPORT_ENTRY_SIZE;

		put_u64(output, at, import->object_id);
		put_u64(output, at + 8, import->role_type);
		put_u64(output, at + 16, import->provider_type_id);
		put_u64(output, at + 24, import->runtime_schema);
		put_u64(output, at + 32, import->authority_ceiling);
		put_u64(output, at + 40, import->effect_ceiling);
		put_u64(output, at + 48, import->call_abi_id);
		put_u32(output, at + 56, import->context_size);
		put_u32(output, at + 60, 0);
		put_u32(output, at + 64, import->method_id);
		put_u32(output, at + 68, provider->discriminator_offset);
		put_u32(output, at + 72, provider->discriminator_size);
		put_u32(output, at + 76, 0);
		/*
		 * The standard frame carries method_id as a u64, so the
		 * dispatcher re-checks the exact method the caller named
		 * against the frame word it actually sent.
		 */
		put_u64(output, at + 80, import->method_id);
		put_u64(output, at + 88,
			provider->discriminator_size == 8 ? UINT64_MAX :
			(uint64_t)((1ULL << (provider->discriminator_size * 8)) -
				   1));
		memcpy(output + at + 96, import->contract_digest,
		       EBPFOS_PACKAGE_DIGEST_SIZE);
		memcpy(output + at + 128, import->prototype_digest,
		       EBPFOS_PACKAGE_DIGEST_SIZE);
	}
	*written = EBPFOS_PACKAGE_IMPORT_MANIFEST_SIZE;
	return 0;
}
