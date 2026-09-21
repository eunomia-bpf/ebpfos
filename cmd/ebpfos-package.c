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
	size_t length;

	if (ebpfos_json_string(json, token, output, capacity))
		return -1;
	length = strlen(output);
	if (!length || strcspn(output, " \t") != length)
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
	int methods = ebpfos_json_object_get(json, object, "methods");
	int digest = ebpfos_json_object_get(json, object, "load_image_sha256");
	int instructions = ebpfos_json_object_get(json, object, "instructions");
	uint64_t count;
	size_t index;

	if (section < 0 || symbol < 0 || methods < 0 || digest < 0 ||
	    instructions < 0)
		return -1;
	if (copy_name(json, section, entry->section,
		      sizeof(entry->section)) ||
	    copy_name(json, symbol, entry->symbol, sizeof(entry->symbol)))
		return -1;
	if (parse_methods(json, methods, entry) ||
	    hex_digest(json, digest, entry->load_image_sha256) ||
	    ebpfos_json_u64(json, instructions, &count) || !count ||
	    count > UINT32_MAX)
		return -1;
	entry->instructions = (uint32_t)count;

	/* One entrypoint owns a method; a second claimant is ambiguous, and a
	 * repeated section would give one entrypoint two load identities. */
	for (index = 0; index < package->entry_count; index++) {
		const struct ebpfos_package_entry *other =
			&package->entries[index];
		size_t mine;

		if (!strcmp(other->section, entry->section))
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
		    ebpfos_json_object_size(&json, element) != 5)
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
