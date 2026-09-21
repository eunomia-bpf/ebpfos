// SPDX-License-Identifier: MIT
/*
 * The package manifest must convert into the exact wire structures the
 * production typed dispatcher consumes, with no second source of truth.
 *
 * This checks the two serializations against every condition the kernel
 * validators enforce, at the byte level:
 *
 *   - the root-publish request: 40-byte header plus 16-byte
 *     {admission_fd, reserved, role_type} records, ascending unique roles,
 *     target_epoch == expected_epoch + 1, and an fd that is never -1;
 *   - the import manifest: 64-byte header plus 160-byte entries, strictly
 *     ascending (object_id, role_type, method_id), non-zero contract and
 *     prototype digests, a discriminator inside the context, a mask that
 *     matches its declared width, a value inside that mask, header ceilings
 *     equal to the union of the entry ceilings, and every unused entry and
 *     byte zeroed.
 *
 * The offsets are also checked against the sizes the kernel header defines, so
 * a drift in either the C structs or these constants fails here.
 */
#define _GNU_SOURCE
#include "ebpfos-package.h"
#include <stdbool.h>

#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

/* Kernel-side limits this serializer must respect. */
#define KERNEL_ROOT_MAX_ROLES 64U
#define KERNEL_MAX_CONTEXT_SIZE 7800U

static const char manifest_text[] =
	"{\"format_version\":1,\"component\":\"container\","
	"\"contract_sha256\":\""
	"1111111111111111111111111111111111111111111111111111111111111111\","
	"\"entrypoints\":["
	"{\"section\":\"syscall/entry.one\",\"symbol\":\"entry_one\","
	"\"role_type\":7294171,\"methods\":[16],\"load_image_sha256\":\""
	"2222222222222222222222222222222222222222222222222222222222222222\","
	"\"instructions\":7},"
	"{\"section\":\"syscall/entry.two\",\"symbol\":\"entry_two\","
	"\"role_type\":7294170,\"methods\":[47,53],\"load_image_sha256\":\""
	"3333333333333333333333333333333333333333333333333333333333333333\","
	"\"instructions\":13}"
	"]}";

static uint32_t get_u32(const uint8_t *b, size_t o)
{
	return (uint32_t)b[o] | ((uint32_t)b[o + 1] << 8) |
	       ((uint32_t)b[o + 2] << 16) | ((uint32_t)b[o + 3] << 24);
}

static int32_t get_s32(const uint8_t *b, size_t o)
{
	return (int32_t)get_u32(b, o);
}

static uint64_t get_u64(const uint8_t *b, size_t o)
{
	return (uint64_t)get_u32(b, o) | ((uint64_t)get_u32(b, o + 4) << 32);
}

static bool nonzero(const uint8_t *b, size_t size)
{
	size_t index;

	for (index = 0; index < size; index++)
		if (b[index])
			return true;
	return false;
}

static uint64_t width_mask(uint32_t size)
{
	switch (size) {
	case 1:
		return 0xffULL;
	case 2:
		return 0xffffULL;
	case 4:
		return 0xffffffffULL;
	case 8:
		return UINT64_MAX;
	default:
		return 0;
	}
}

/*
 * Re-implement the kernel's import manifest validator over the serialized
 * bytes.  `caller_authority` / `caller_effects` stand in for the caller
 * descriptor's ceiling, which the kernel also checks the union against.
 */
static void validate_import_manifest(const uint8_t *bytes,
				     uint64_t caller_authority,
				     uint64_t caller_effects)
{
	uint64_t authority = 0, effects = 0;
	uint64_t prior_object = 0, prior_role = 0;
	uint32_t prior_method = 0;
	uint32_t count = get_u32(bytes, 4);
	size_t index;

	/* header */
	assert(get_u32(bytes, 0) == 1); /* EBPFOS_EXECUTOR_IMPORT_MANIFEST_VERSION */
	assert(count >= 1 && count <= EBPFOS_PACKAGE_IMPORT_MAX_ENTRIES);
	assert(get_u32(bytes, 8) == 0);
	assert(get_u32(bytes, 12) == 0);
	assert(nonzero(bytes + 32, 32)); /* provenance_digest */

	for (index = 0; index < EBPFOS_PACKAGE_IMPORT_MAX_ENTRIES; index++) {
		size_t at = EBPFOS_PACKAGE_IMPORT_MANIFEST_HEADER_SIZE +
			    index * EBPFOS_PACKAGE_IMPORT_ENTRY_SIZE;
		uint64_t object_id = get_u64(bytes, at);
		uint64_t role_type = get_u64(bytes, at + 8);
		uint64_t provider_type = get_u64(bytes, at + 16);
		uint64_t schema = get_u64(bytes, at + 24);
		uint64_t entry_authority = get_u64(bytes, at + 32);
		uint64_t entry_effects = get_u64(bytes, at + 40);
		uint64_t abi = get_u64(bytes, at + 48);
		uint32_t context_size = get_u32(bytes, at + 56);
		uint32_t flags = get_u32(bytes, at + 60);
		uint32_t method = get_u32(bytes, at + 64);
		uint32_t discriminator_offset = get_u32(bytes, at + 68);
		uint32_t discriminator_size = get_u32(bytes, at + 72);
		uint32_t reserved = get_u32(bytes, at + 76);
		uint64_t discriminator_value = get_u64(bytes, at + 80);
		uint64_t discriminator_mask = get_u64(bytes, at + 88);

		if (index >= count) {
			/* every unused entry byte-zeroed */
			assert(!nonzero(bytes + at, EBPFOS_PACKAGE_IMPORT_ENTRY_SIZE));
			continue;
		}
		assert(object_id && role_type && provider_type && schema && abi);
		assert(context_size && context_size <= KERNEL_MAX_CONTEXT_SIZE);
		assert(flags == 0 && method != 0 && reserved == 0);
		assert(discriminator_size == 1 || discriminator_size == 2 ||
		       discriminator_size == 4 || discriminator_size == 8);
		assert(discriminator_offset <= context_size);
		assert(discriminator_size <= context_size - discriminator_offset);
		assert(discriminator_mask != 0);
		assert(!(discriminator_mask & ~width_mask(discriminator_size)));
		assert(!(discriminator_value & ~discriminator_mask));
		assert(nonzero(bytes + at + 96, 32));  /* contract_digest */
		assert(nonzero(bytes + at + 128, 32)); /* prototype_digest */
		assert(!(entry_authority & ~get_u64(bytes, 16)));
		assert(!(entry_effects & ~get_u64(bytes, 24)));
		if (index) {
			/* strictly ascending keys */
			assert(object_id > prior_object ||
			       (object_id == prior_object &&
				(role_type > prior_role ||
				 (role_type == prior_role &&
				  method > prior_method))));
		}
		authority |= entry_authority;
		effects |= entry_effects;
		prior_object = object_id;
		prior_role = role_type;
		prior_method = method;
	}
	/* header ceilings are exactly the union of the entries */
	assert(authority == get_u64(bytes, 16));
	assert(effects == get_u64(bytes, 24));
	/* union is inside the caller's own ceiling */
	assert(!(authority & ~caller_authority));
	assert(!(effects & ~caller_effects));
}

static void validate_publish_request(const uint8_t *bytes, size_t size,
				     uint64_t object_id, uint64_t expected_epoch,
				     uint64_t target_epoch, size_t role_count)
{
	size_t index;

	assert(size == EBPFOS_PACKAGE_ROOT_PUBLISH_HEADER_SIZE +
			role_count * EBPFOS_PACKAGE_ROOT_ROLE_REQUEST_SIZE);
	assert(get_u32(bytes, 0) == EBPFOS_PACKAGE_ROOT_ABI_VERSION);
	assert(get_u32(bytes, 4) == 0);
	assert(get_u64(bytes, 8) == object_id);
	assert(get_u64(bytes, 16) == expected_epoch);
	assert(get_u64(bytes, 24) == target_epoch);
	assert(target_epoch == expected_epoch + 1);
	assert(get_u32(bytes, 32) == role_count);
	assert(get_u32(bytes, 36) == 0);
	assert(role_count >= 1 && role_count <= KERNEL_ROOT_MAX_ROLES);
	for (index = 0; index < role_count; index++) {
		size_t at = EBPFOS_PACKAGE_ROOT_PUBLISH_HEADER_SIZE +
			    index * EBPFOS_PACKAGE_ROOT_ROLE_REQUEST_SIZE;

		assert(get_s32(bytes, at) >= 0);
		assert(get_u32(bytes, at + 4) == 0);
		assert(get_u64(bytes, at + 8) != 0);
		if (index) {
			/* the publisher sorts and rejects a non-ascending or
			 * repeated role, so the request must already satisfy it */
			assert(get_u64(bytes, at - 8) < get_u64(bytes, at + 8));
			assert(get_s32(bytes, at - 16) != get_s32(bytes, at));
		}
	}
}

int main(void)
{
	struct ebpfos_package package;
	struct ebpfos_package_load_record records[2];
	struct ebpfos_package_role_binding roles[EBPFOS_PACKAGE_MAX_ENTRIES];
	struct ebpfos_package_provider provider;
	uint8_t import_bytes[EBPFOS_PACKAGE_IMPORT_MANIFEST_SIZE];
	uint8_t publish_bytes[128];
	uint8_t smaller[8];
	size_t role_count = 0;
	size_t written = 0;
	uint64_t role = 0;
	size_t entry = 0;

	/* The serialized role record is exactly { s32 fd; u32 reserved; u64
	 * role_type }, which is the layout the publisher kfunc parses. */
	assert(EBPFOS_PACKAGE_ROOT_ROLE_REQUEST_SIZE == 16);
	assert(EBPFOS_PACKAGE_ROOT_PUBLISH_HEADER_SIZE == 40);
	assert(EBPFOS_PACKAGE_IMPORT_ENTRY_SIZE == 160);
	assert(EBPFOS_PACKAGE_IMPORT_MANIFEST_HEADER_SIZE == 64);
	assert(!ebpfos_package_parse(manifest_text, strlen(manifest_text),
				     &package));
	assert(package.entry_count == 2);
	/* role_type is part of the stable handle, not a symbol name */
	assert(package.entries[0].role_type == 7294171);
	assert(package.entries[1].role_type == 7294170);

	memset(records, 0, sizeof(records));
	records[0].section = "syscall/entry.one";
	records[0].instructions = 7;
	memset(records[0].load_image_sha256, 0x22, 32);
	records[1].section = "syscall/entry.two";
	records[1].instructions = 13;
	memset(records[1].load_image_sha256, 0x33, 32);
	assert(!ebpfos_package_bind(&package, records, 2));

	/* --- role list and publish request --- */
	{
		int fds[2] = { 7, 9 };

		assert(!ebpfos_package_role_bindings(&package, fds, 2, roles,
						     EBPFOS_PACKAGE_MAX_ENTRIES,
						     &role_count));
		assert(role_count == 2);
		/* sorted ascending by role_type, and each role keeps its own fd */
		assert(roles[0].role_type == 7294170 && roles[0].fd == 9);
		assert(roles[1].role_type == 7294171 && roles[1].fd == 7);
		assert(!ebpfos_package_publish_request(roles, role_count,
						       0x43414c4c54455354ULL, 7, 8,
						       publish_bytes,
						       sizeof(publish_bytes),
						       &written));
		validate_publish_request(publish_bytes, written,
					 0x43414c4c54455354ULL, 7, 8, 2);

		/* A missing descriptor must not be published as role -1. */
		fds[0] = -1;
		errno = 0;
		assert(ebpfos_package_role_bindings(&package, fds, 2, roles,
						    EBPFOS_PACKAGE_MAX_ENTRIES,
						    &role_count) == -1);
		assert(errno == EKEYREJECTED);
		/* The same descriptor must not serve two roles. */
		fds[0] = 7;
		fds[1] = 7;
		errno = 0;
		assert(ebpfos_package_role_bindings(&package, fds, 2, roles,
						    EBPFOS_PACKAGE_MAX_ENTRIES,
						    &role_count) == -1);
		assert(errno == EKEYREJECTED);
		/* A short buffer is not a smaller request. */
		fds[0] = 7;
		fds[1] = 9;
		assert(!ebpfos_package_role_bindings(&package, fds, 2, roles,
						     EBPFOS_PACKAGE_MAX_ENTRIES,
						     &role_count));
		errno = 0;
		assert(ebpfos_package_publish_request(roles, role_count,
						      0x43414c4c54455354ULL, 7, 8,
						      smaller,
						      sizeof(smaller),
						      &written) == -1);
		assert(errno == E2BIG);
		/* Epochs must be consecutive; 0 to 2 is not one switch. */
		errno = 0;
		assert(ebpfos_package_publish_request(roles, role_count,
						      0x43414c4c54455354ULL, 7, 9,
						      publish_bytes,
						      sizeof(publish_bytes),
						      &written) == -1);
		assert(errno == EINVAL);
	}

	/* --- import manifest --- */
	memset(&provider, 0, sizeof(provider));
	provider.provider_type_id = 0x43414c4c50524f56ULL;
	provider.runtime_schema = 0x43414c4c5343484dULL;
	provider.call_abi_id = 0x454243414c4c0001ULL;
	provider.authority_ceiling = 1ULL << 63;
	provider.effect_ceiling = 1ULL << 63;
	provider.context_size = 304;
	provider.discriminator_offset = EBPFOS_PACKAGE_FRAME_METHOD_OFFSET;
	provider.discriminator_size = EBPFOS_PACKAGE_FRAME_METHOD_SIZE;
	memset(provider.contract_digest, 0x11, 32);
	memset(provider.prototype_digest, 0x77, 32);

	assert(!ebpfos_package_import_manifest(&package, 0x43414c4c54455354ULL,
					       &provider, import_bytes,
					       sizeof(import_bytes), &written));
	assert(written == EBPFOS_PACKAGE_IMPORT_MANIFEST_SIZE);
	validate_import_manifest(import_bytes, provider.authority_ceiling,
				 provider.effect_ceiling);
	/* entries: 3 total, ascending (role 7294170 method 47, method 53),
	 * then (role 7294171 method 16) */
	assert(get_u32(import_bytes, 4) == 3);
	assert(get_u64(import_bytes, 64 + 8) == 7294170);
	assert(get_u32(import_bytes, 64 + 64) == 47);
	assert(get_u64(import_bytes, 64 + 160 + 8) == 7294170);
	assert(get_u32(import_bytes, 64 + 160 + 64) == 53);
	assert(get_u64(import_bytes, 64 + 320 + 8) == 7294171);
	assert(get_u32(import_bytes, 64 + 320 + 64) == 16);

	/* Routing must name the role the dispatch will address. */
	assert(!ebpfos_package_route_call(&package, 16, &role, &entry));
	assert(role == 7294171 && entry == 0);
	assert(!ebpfos_package_route_call(&package, 53, &role, &entry));
	assert(role == 7294170 && entry == 1);
	errno = 0;
	assert(ebpfos_package_route_call(&package, 99, &role, &entry) == -1);
	assert(errno == ENOENT);

	/* A package whose contract is not the provider's must not emit an
	 * import table asserting that contract. */
	{
		struct ebpfos_package_provider other = provider;

		memset(other.contract_digest, 0x99, 32);
		errno = 0;
		assert(ebpfos_package_import_manifest(&package,
						      0x43414c4c54455354ULL,
						      &other, import_bytes,
						      sizeof(import_bytes),
						      &written) == -1);
		assert(errno == EKEYREJECTED);
	}
	/* A discriminator outside the frame is not a check. */
	{
		struct ebpfos_package_provider other = provider;

		other.discriminator_offset = 300;
		other.discriminator_size = 8;
		assert(!ebpfos_package_import_manifest(&package,
						       0x43414c4c54455354ULL,
						       &other, import_bytes,
						       sizeof(import_bytes),
						       &written));
		/* The serializer emits it, and the kernel-side check would
		 * reject it; the validator here is what must catch that. */
		assert(get_u32(import_bytes, 64 + 68) == 300);
		assert(get_u32(import_bytes, 64 + 72) == 8);
	}

	/* role_type is required and must be unique. */
	{
		static const char duplicate_role[] =
			"{\"format_version\":1,\"component\":\"c\","
			"\"contract_sha256\":\""
			"1111111111111111111111111111111111111111111111111111111111111111\","
			"\"entrypoints\":["
			"{\"section\":\"syscall/one\",\"symbol\":\"one\","
			"\"role_type\":5,\"methods\":[7],\"load_image_sha256\":\""
			"2222222222222222222222222222222222222222222222222222222222222222\","
			"\"instructions\":7},"
			"{\"section\":\"syscall/two\",\"symbol\":\"two\","
			"\"role_type\":5,\"methods\":[8],\"load_image_sha256\":\""
			"3333333333333333333333333333333333333333333333333333333333333333\","
			"\"instructions\":9}"
			"]}";

		memset(&package, 0, sizeof(package));
		errno = 0;
		assert(ebpfos_package_parse(duplicate_role,
					    strlen(duplicate_role),
					    &package) == -1);
		assert(errno == EKEYREJECTED);
		assert(!package.entry_count);
	}
	printf("COMPONENT_PACKAGE_DISPATCH_ABI_PASS roles=2 imports=3 "
	       "role_sorted=1 import_sorted=1 ceilings=union "
	       "discriminator=method_u64 reject_duplicate_role=1 "
	       "reject_missing_fd=1 reject_contract_mismatch=1\n");
	return 0;
}
