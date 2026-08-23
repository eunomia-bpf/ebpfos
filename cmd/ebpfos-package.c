// SPDX-License-Identifier: MIT
#include "ebpfos-package.h"

#include "ebpfos-elf.h"
#include "ebpfos-json.h"
#include "ebpfos-sha256.h"

#include <endian.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#include <stdarg.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <unistd.h>

#define MANIFEST_MAX_BYTES (1U << 20)
#define MANIFEST_MAX_TOKENS 32768U
#define PACKAGE_MAX_FILES 64U
#define PACKAGE_MAX_POLICIES 8U
#define PACKAGE_MAX_ARTIFACTS 8U
#define PACKAGE_MAX_DESCRIPTORS 8U
#define PACKAGE_MAX_STATE_ADAPTERS 1U
#define PACKAGE_MAX_SIGNATURES 16U
#define PACKAGE_PATH_SIZE 256U
#define PACKAGE_NAME_SIZE 96U
#define PACKAGE_SECTION_SIZE 128U
#define PACKAGE_IO_SIZE 65536U
#define BPF_MAP_TYPE_ARRAY_ID 2U
#define PACKAGE_USE_SPLIT_READER 6U
#define PACKAGE_USE_SPLIT_WRITER 7U
#define PACKAGE_USE_SPLIT_V2_READER 8U
#define PACKAGE_USE_SPLIT_V2_WRITER 9U
#define PACKAGE_SPLIT_V2_VALUE_SIZE 2080U
#define PACKAGE_SPLIT_V2_MAX_ENTRIES 16386U

static const unsigned char policy_domain[] = "eBPFOS-policy-v1";
static const unsigned char admission_domain[] = "eBPFOS-admission-v1";
static const unsigned char content_domain[] = "eBPFOS-content-v1";
static const unsigned char state_adapter_domain[] =
	"eBPFOS-state-adapter-v1";
static const unsigned char state_adapter_content_domain[] =
	"eBPFOS-state-adapter-content-v1";
static const unsigned char state_adapter_program_domain[] =
	"eBPFOS-adapter-program-v1";
static const unsigned char state_adapter_role_domain[] =
	"eBPFOS-adapter-target-role-v1";

struct file_record {
	char file[PACKAGE_PATH_SIZE];
	unsigned char digest[EBPFOS_SHA256_SIZE];
	uint64_t size;
};

struct policy_entry {
	uint64_t generation;
	unsigned char record_digest[EBPFOS_SHA256_SIZE];
	struct file_record record;
	struct file_record payload;
};

struct artifact_entry {
	char id[PACKAGE_NAME_SIZE];
	char kind[PACKAGE_NAME_SIZE];
	char section[PACKAGE_SECTION_SIZE];
	char map_symbol[PACKAGE_NAME_SIZE];
	struct file_record object;
	unsigned char load_digest[EBPFOS_SHA256_SIZE];
	uint32_t instruction_count;
	uint32_t map_type;
	uint32_t key_size;
	uint32_t value_size;
	uint32_t max_entries;
};

struct descriptor_entry {
	char id[PACKAGE_NAME_SIZE];
	char artifact[PACKAGE_NAME_SIZE];
	uint32_t use;
	int test_only;
	uint64_t policy_generation;
	unsigned char policy_record_digest[EBPFOS_SHA256_SIZE];
	struct file_record descriptor;
	struct file_record payload;
	struct file_record object;
	struct file_record map_image;
	unsigned char content_digest[EBPFOS_SHA256_SIZE];
	unsigned char load_digest[EBPFOS_SHA256_SIZE];
	unsigned char initial_map_digest[EBPFOS_SHA256_SIZE];
	uint64_t canonical_bytes;
	uint32_t element_size;
	uint32_t map_type;
	uint32_t key_size;
	uint32_t value_size;
	uint32_t max_entries;
};

struct state_adapter_entry {
	char id[PACKAGE_NAME_SIZE];
	char source_reader_descriptor[PACKAGE_NAME_SIZE];
	char source_writer_descriptor[PACKAGE_NAME_SIZE];
	struct file_record record;
	struct file_record payload;
	unsigned char content_digest[EBPFOS_SHA256_SIZE];
};

struct signature_entry {
	char kind[PACKAGE_NAME_SIZE];
	char id[PACKAGE_NAME_SIZE];
	char file[PACKAGE_PATH_SIZE];
	struct file_record payload;
	uint32_t max_size;
};

struct file_snapshot {
	unsigned char *data;
	size_t size;
};

struct ebpfos_package {
	int directory_fd;
	char *manifest;
	struct ebpfos_json_token *tokens;
	struct ebpfos_json json;
	char profile[PACKAGE_NAME_SIZE];
	char realm_hex[EBPFOS_PACKAGE_REALM_HEX_SIZE + 1U];
	unsigned char realm[16];
	char root_bundle[PACKAGE_NAME_SIZE];
	char signer_class[PACKAGE_NAME_SIZE];
	unsigned char kernel_abi_digest[EBPFOS_SHA256_SIZE];
	unsigned char runtime_policy_digest[EBPFOS_SHA256_SIZE];
	int test_only;
	struct file_record request_manifest;
	struct file_record files[PACKAGE_MAX_FILES];
	size_t file_count;
	struct policy_entry policies[PACKAGE_MAX_POLICIES];
	size_t policy_count;
	struct artifact_entry artifacts[PACKAGE_MAX_ARTIFACTS];
	size_t artifact_count;
	struct descriptor_entry descriptors[PACKAGE_MAX_DESCRIPTORS];
	size_t descriptor_count;
	struct state_adapter_entry state_adapters[PACKAGE_MAX_STATE_ADAPTERS];
	size_t state_adapter_count;
	struct signature_entry signatures[PACKAGE_MAX_SIGNATURES];
	size_t signature_count;
};

struct ebpfos_prepared_component {
	int prog_fd;
	int map_fd;
	struct descriptor_entry entry;
	struct artifact_entry artifact;
	struct ebpfos_component_desc_v1 descriptor;
	struct file_snapshot signature;
};

struct ebpfos_prepared_state_adapter {
	int source_reader_admission_fd;
	int source_writer_admission_fd;
	struct state_adapter_entry entry;
	struct ebpfos_state_adapter_record_v1 record;
	struct file_snapshot signature;
};

_Static_assert(sizeof(struct ebpfos_policy_record_v1) ==
	       EBPFOS_POLICY_RECORD_V1_SIZE, "policy UAPI size drift");
_Static_assert(sizeof(struct ebpfos_resource_desc_v1) ==
	       EBPFOS_RESOURCE_DESC_V1_SIZE, "resource UAPI size drift");
_Static_assert(sizeof(struct ebpfos_component_desc_v1) ==
	       EBPFOS_COMPONENT_DESC_V1_SIZE, "descriptor UAPI size drift");
_Static_assert(sizeof(struct ebpfos_state_adapter_role_v1) ==
	       EBPFOS_STATE_ADAPTER_ROLE_V1_SIZE, "adapter role UAPI size drift");
_Static_assert(sizeof(struct ebpfos_state_adapter_program_v1) ==
	       EBPFOS_STATE_ADAPTER_PROGRAM_V1_SIZE,
	       "adapter program UAPI size drift");
_Static_assert(sizeof(struct ebpfos_state_adapter_record_v1) ==
	       EBPFOS_STATE_ADAPTER_RECORD_V1_SIZE,
	       "adapter record UAPI size drift");
_Static_assert(sizeof(struct ebpfos_ioc_policy_activate) == 272,
	       "policy activate UAPI size drift");
_Static_assert(sizeof(struct ebpfos_ioc_admission_seal) == 1168,
	       "admission seal UAPI size drift");
_Static_assert(sizeof(struct ebpfos_ioc_admission_info) == 1152,
	       "admission info UAPI size drift");
_Static_assert(sizeof(struct ebpfos_ioc_state_adapter_seal) == 768,
	       "state adapter seal UAPI size drift");
_Static_assert(sizeof(struct ebpfos_ioc_state_adapter_info) == 688,
	       "state adapter info UAPI size drift");

static int package_error(const char *format, ...)
{
	va_list arguments;

	fputs("ebpfos-package: ", stderr);
	va_start(arguments, format);
	vfprintf(stderr, format, arguments);
	va_end(arguments);
	fputc('\n', stderr);
	errno = EINVAL;
	return -1;
}

static int valid_identifier(const char *value)
{
	size_t index;

	if (!value[0])
		return 0;
	for (index = 0; value[index]; index++) {
		char byte = value[index];

		if (!((byte >= 'a' && byte <= 'z') ||
		      (byte >= 'A' && byte <= 'Z') ||
		      (byte >= '0' && byte <= '9') || byte == '-' ||
		      byte == '_' || byte == '.'))
			return 0;
	}
	return 1;
}

static int valid_relative_path(const char *path)
{
	const char *segment = path;
	const char *cursor;

	if (!path[0] || path[0] == '/' || strlen(path) >= PACKAGE_PATH_SIZE)
		return 0;
	for (cursor = path;; cursor++) {
		char byte = *cursor;
		size_t length;

		if (byte && byte != '/') {
			if (!((byte >= 'a' && byte <= 'z') ||
			      (byte >= 'A' && byte <= 'Z') ||
			      (byte >= '0' && byte <= '9') || byte == '-' ||
			      byte == '_' || byte == '.'))
				return 0;
			continue;
		}
		length = (size_t)(cursor - segment);
		if (!length || (length == 1U && segment[0] == '.') ||
		    (length == 2U && segment[0] == '.' && segment[1] == '.'))
			return 0;
		if (!byte)
			break;
		segment = cursor + 1;
	}
	return 1;
}

static int open_package_file(const struct ebpfos_package *package,
			     const char *path)
{
	char copy[PACKAGE_PATH_SIZE];
	char *cursor;
	int current;

	if (!valid_relative_path(path)) {
		package_error("unsafe package path: %s", path);
		return -1;
	}
	memcpy(copy, path, strlen(path) + 1U);
	current = fcntl(package->directory_fd, F_DUPFD_CLOEXEC, 3);
	if (current < 0)
		return -1;
	cursor = copy;
	for (;;) {
		char *slash = strchr(cursor, '/');
		int next;

		if (slash)
			*slash = '\0';
		next = openat(current, cursor,
			      O_RDONLY | O_CLOEXEC | O_NOFOLLOW |
			      (slash ? O_DIRECTORY : 0));
		close(current);
		if (next < 0)
			return -1;
		if (!slash)
			return next;
		current = next;
		cursor = slash + 1;
	}
}

static int stable_regular_file(int fd, uint64_t expected_size,
			       struct stat *before)
{
	if (fstat(fd, before) || !S_ISREG(before->st_mode) ||
	    before->st_size < 0 || (uint64_t)before->st_size != expected_size) {
		errno = EINVAL;
		return -1;
	}
	return 0;
}

static int unchanged_file(int fd, const struct stat *before)
{
	struct stat after;

	if (fstat(fd, &after) || before->st_dev != after.st_dev ||
	    before->st_ino != after.st_ino || before->st_size != after.st_size ||
	    before->st_mtim.tv_sec != after.st_mtim.tv_sec ||
	    before->st_mtim.tv_nsec != after.st_mtim.tv_nsec ||
	    before->st_ctim.tv_sec != after.st_ctim.tv_sec ||
	    before->st_ctim.tv_nsec != after.st_ctim.tv_nsec) {
		errno = ESTALE;
		return -1;
	}
	return 0;
}

static int hash_fd(int fd, uint64_t expected_size,
		   unsigned char digest[EBPFOS_SHA256_SIZE])
{
	struct ebpfos_sha256 hash;
	unsigned char buffer[PACKAGE_IO_SIZE];
	uint64_t consumed = 0;

	ebpfos_sha256_init(&hash);
	while (consumed < expected_size) {
		size_t wanted = sizeof(buffer);
		ssize_t count;

		if (expected_size - consumed < wanted)
			wanted = (size_t)(expected_size - consumed);
		count = read(fd, buffer, wanted);
		if (count < 0) {
			if (errno == EINTR)
				continue;
			return -1;
		}
		if (!count) {
			errno = EIO;
			return -1;
		}
		ebpfos_sha256_update(&hash, buffer, (size_t)count);
		consumed += (uint64_t)count;
	}
	for (;;) {
		ssize_t count = read(fd, buffer, 1);

		if (count < 0 && errno == EINTR)
			continue;
		if (count != 0) {
			if (count > 0)
				errno = EFBIG;
			return -1;
		}
		break;
	}
	ebpfos_sha256_final(&hash, digest);
	return 0;
}

static int verify_record(const struct ebpfos_package *package,
			 const struct file_record *record)
{
	unsigned char digest[EBPFOS_SHA256_SIZE];
	struct stat before;
	int fd = open_package_file(package, record->file);
	int result = -1;

	if (fd < 0)
		goto out;
	if (stable_regular_file(fd, record->size, &before) ||
	    hash_fd(fd, record->size, digest) || unchanged_file(fd, &before))
		goto out;
	if (memcmp(digest, record->digest, sizeof(digest))) {
		package_error("hash mismatch: %s", record->file);
		goto out;
	}
	result = 0;
out:
	if (fd >= 0)
		close(fd);
	if (result && errno != EINVAL)
		fprintf(stderr, "ebpfos-package: %s: %s\n", record->file,
			strerror(errno));
	return result;
}

static int snapshot_record(const struct ebpfos_package *package,
			   const struct file_record *record, size_t max_size,
			   struct file_snapshot *snapshot)
{
	unsigned char digest[EBPFOS_SHA256_SIZE];
	struct ebpfos_sha256 hash;
	struct stat before;
	size_t offset = 0;
	int fd = -1;

	memset(snapshot, 0, sizeof(*snapshot));
	if (!record->size || record->size > max_size || record->size > SIZE_MAX)
		return package_error("invalid snapshot size for %s", record->file);
	fd = open_package_file(package, record->file);
	if (fd < 0 || stable_regular_file(fd, record->size, &before))
		goto error;
	snapshot->data = malloc((size_t)record->size);
	if (!snapshot->data)
		goto error;
	snapshot->size = (size_t)record->size;
	ebpfos_sha256_init(&hash);
	while (offset < snapshot->size) {
		ssize_t count = read(fd, snapshot->data + offset,
				     snapshot->size - offset);

		if (count < 0) {
			if (errno == EINTR)
				continue;
			goto error;
		}
		if (!count) {
			errno = EIO;
			goto error;
		}
		ebpfos_sha256_update(&hash, snapshot->data + offset,
				     (size_t)count);
		offset += (size_t)count;
	}
	ebpfos_sha256_final(&hash, digest);
	if (unchanged_file(fd, &before) ||
	    memcmp(digest, record->digest, sizeof(digest))) {
		if (errno != ESTALE)
			package_error("hash mismatch: %s", record->file);
		goto error;
	}
	close(fd);
	return 0;

error:
	if (fd >= 0)
		close(fd);
	free(snapshot->data);
	memset(snapshot, 0, sizeof(*snapshot));
	return -1;
}

static void free_snapshot(struct file_snapshot *snapshot)
{
	free(snapshot->data);
	memset(snapshot, 0, sizeof(*snapshot));
}

static int hex_nibble(char byte)
{
	if (byte >= '0' && byte <= '9')
		return byte - '0';
	if (byte >= 'a' && byte <= 'f')
		return byte - 'a' + 10;
	return -1;
}

static int parse_hex(const char *text, size_t bytes, unsigned char *output)
{
	size_t index;

	if (strlen(text) != bytes * 2U)
		return -1;
	for (index = 0; index < bytes; index++) {
		int high = hex_nibble(text[index * 2U]);
		int low = hex_nibble(text[index * 2U + 1U]);

		if (high < 0 || low < 0)
			return -1;
		output[index] = (unsigned char)((high << 4) | low);
	}
	return 0;
}

static int parse_digest_text(const char *text,
			     unsigned char digest[EBPFOS_SHA256_SIZE])
{
	if (strlen(text) != EBPFOS_PACKAGE_SHA256_TEXT_SIZE ||
	    memcmp(text, "sha256:", 7) || parse_hex(text + 7, 32, digest))
		return -1;
	return 0;
}

static int required_token(const struct ebpfos_json *json, int object,
			  const char *name)
{
	int token = ebpfos_json_object_get(json, object, name);

	if (token < 0)
		package_error("missing or duplicate JSON field: %s", name);
	return token;
}

static int exact_object_keys(const struct ebpfos_json *json, int object,
			     const char *const *keys, size_t count,
			     const char *context)
{
	size_t index;

	if (ebpfos_json_object_size(json, object) != count)
		return package_error("unexpected JSON fields in %s", context);
	for (index = 0; index < count; index++)
		if (ebpfos_json_object_get(json, object, keys[index]) < 0)
			return package_error("missing JSON field %s.%s", context,
					     keys[index]);
	return 0;
}

static int required_string(const struct ebpfos_json *json, int object,
			   const char *name, char *output, size_t capacity)
{
	int token = required_token(json, object, name);

	if (token < 0 || ebpfos_json_string(json, token, output, capacity))
		return package_error("invalid JSON string: %s", name);
	return 0;
}

static int required_u64(const struct ebpfos_json *json, int object,
			const char *name, uint64_t *value)
{
	int token = required_token(json, object, name);

	if (token < 0 || ebpfos_json_u64(json, token, value))
		return package_error("invalid JSON integer: %s", name);
	return 0;
}

static int required_bool(const struct ebpfos_json *json, int object,
			 const char *name, int *value)
{
	int token = required_token(json, object, name);

	if (token < 0 || ebpfos_json_bool(json, token, value))
		return package_error("invalid JSON boolean: %s", name);
	return 0;
}

static int required_digest(const struct ebpfos_json *json, int object,
			   const char *name,
			   unsigned char digest[EBPFOS_SHA256_SIZE])
{
	char text[EBPFOS_PACKAGE_SHA256_TEXT_SIZE + 1U];

	if (required_string(json, object, name, text, sizeof(text)) ||
	    parse_digest_text(text, digest))
		return package_error("invalid SHA-256 field: %s", name);
	return 0;
}

static int parse_file_record(const struct ebpfos_json *json, int object,
			     struct file_record *record, int exact)
{
	char digest[EBPFOS_PACKAGE_SHA256_TEXT_SIZE + 1U];

	if (object < 0 || (exact && ebpfos_json_object_size(json, object) != 3U) ||
	    required_string(json, object, "file", record->file,
			    sizeof(record->file)) ||
	    required_string(json, object, "sha256", digest, sizeof(digest)) ||
	    required_u64(json, object, "size", &record->size) ||
	    !valid_relative_path(record->file) ||
	    parse_digest_text(digest, record->digest))
		return package_error("invalid package file record");
	return 0;
}

static int file_records_equal(const struct file_record *first,
			      const struct file_record *second)
{
	return !strcmp(first->file, second->file) && first->size == second->size &&
	       !memcmp(first->digest, second->digest, sizeof(first->digest));
}

static const struct file_record *find_trusted_file(
	const struct ebpfos_package *package, const char *path)
{
	size_t index;

	for (index = 0; index < package->file_count; index++)
		if (!strcmp(package->files[index].file, path))
			return &package->files[index];
	return NULL;
}

static int require_trusted_record(const struct ebpfos_package *package,
				  const struct file_record *record)
{
	const struct file_record *trusted = find_trusted_file(package, record->file);

	if (!trusted || !file_records_equal(trusted, record))
		return package_error("untrusted or inconsistent file record: %s",
				     record->file);
	return 0;
}

static int parse_trusted_files(struct ebpfos_package *package, int array)
{
	const struct ebpfos_json *json = &package->json;
	size_t count = ebpfos_json_array_size(json, array);
	size_t index;

	if (!count || count > PACKAGE_MAX_FILES)
		return package_error("invalid trusted_files count");
	for (index = 0; index < count; index++) {
		int item = ebpfos_json_array_get(json, array, index);

		if (parse_file_record(json, item, &package->files[index], 1))
			return -1;
		if (index && strcmp(package->files[index - 1U].file,
				    package->files[index].file) >= 0)
			return package_error("trusted_files must be strictly sorted");
	}
	package->file_count = count;
	return 0;
}

static int parse_policies(struct ebpfos_package *package, int array)
{
	const struct ebpfos_json *json = &package->json;
	size_t count = ebpfos_json_array_size(json, array);
	size_t index;

	if (!count || count > PACKAGE_MAX_POLICIES)
		return package_error("invalid policy count");
	for (index = 0; index < count; index++) {
		struct policy_entry *entry = &package->policies[index];
		int item = ebpfos_json_array_get(json, array, index);
		int record = required_token(json, item, "record");
		int payload = required_token(json, item, "signing_payload");

		if (required_u64(json, item, "generation", &entry->generation) ||
		    required_digest(json, item, "record_digest",
				    entry->record_digest) ||
		    parse_file_record(json, record, &entry->record, 1) ||
		    parse_file_record(json, payload, &entry->payload, 1) ||
		    require_trusted_record(package, &entry->record) ||
		    require_trusted_record(package, &entry->payload))
			return -1;
		if (!entry->generation ||
		    (index && entry->generation <=
			      package->policies[index - 1U].generation))
			return package_error("policy generations are not increasing");
	}
	package->policy_count = count;
	return 0;
}

static int u32_field(const struct ebpfos_json *json, int object,
		     const char *name, uint32_t *value)
{
	uint64_t wide = 0;

	if (required_u64(json, object, name, &wide) || wide > UINT32_MAX)
		return package_error("JSON field does not fit u32: %s", name);
	*value = (uint32_t)wide;
	return 0;
}

static int parse_artifacts(struct ebpfos_package *package, int array)
{
	const struct ebpfos_json *json = &package->json;
	size_t count = ebpfos_json_array_size(json, array);
	size_t index;

	if (!count || count > PACKAGE_MAX_ARTIFACTS)
		return package_error("invalid artifact count");
	for (index = 0; index < count; index++) {
		struct artifact_entry *entry = &package->artifacts[index];
		unsigned char elf_digest[EBPFOS_SHA256_SIZE];
		int item = ebpfos_json_array_get(json, array, index);
		int object = required_token(json, item, "object");
		int audit = required_token(json, item, "elf_audit");
		int program = required_token(json, audit, "program");
		int maps = required_token(json, audit, "maps");
		int map;

		if (required_string(json, item, "id", entry->id,
				    sizeof(entry->id)) ||
		    required_string(json, item, "kind", entry->kind,
				    sizeof(entry->kind)) ||
		    !valid_identifier(entry->id) || !valid_identifier(entry->kind) ||
		    parse_file_record(json, object, &entry->object, 1) ||
		    require_trusted_record(package, &entry->object) ||
		    required_digest(json, audit, "elf_sha256", elf_digest) ||
		    required_digest(json, audit, "load_image_sha256",
				    entry->load_digest) ||
		    required_string(json, program, "section", entry->section,
				    sizeof(entry->section)) ||
		    u32_field(json, program, "instructions",
			      &entry->instruction_count))
			return -1;
		if (ebpfos_json_array_size(json, maps) != 1U)
			return package_error("artifact must declare exactly one map");
		map = ebpfos_json_array_get(json, maps, 0);
		if (required_string(json, map, "symbol", entry->map_symbol,
				    sizeof(entry->map_symbol)) ||
		    u32_field(json, map, "type_id", &entry->map_type) ||
		    u32_field(json, map, "key_size", &entry->key_size) ||
		    u32_field(json, map, "value_size", &entry->value_size) ||
		    u32_field(json, map, "max_entries", &entry->max_entries) ||
		    !valid_identifier(entry->map_symbol) || !entry->section[0])
			return -1;
		if (memcmp(entry->object.digest, elf_digest, sizeof(elf_digest)))
			return package_error("artifact ELF digest mismatch");
		if (index && strcmp(package->artifacts[index - 1U].id, entry->id) >= 0)
			return package_error("artifacts must be strictly sorted by id");
	}
	package->artifact_count = count;
	return 0;
}

static const struct artifact_entry *find_artifact(
	const struct ebpfos_package *package, const char *id)
{
	size_t index;

	for (index = 0; index < package->artifact_count; index++)
		if (!strcmp(package->artifacts[index].id, id))
			return &package->artifacts[index];
	return NULL;
}

static const struct policy_entry *find_policy(
	const struct ebpfos_package *package, uint64_t generation);

static int parse_map_image(const struct ebpfos_json *json, int object,
			   struct descriptor_entry *entry)
{
	char format[PACKAGE_NAME_SIZE];
	uint64_t default_byte = UINT64_MAX;
	int tuple = required_token(json, object, "map_tuple");

	if (parse_file_record(json, object, &entry->map_image, 0) ||
	    required_string(json, object, "format", format, sizeof(format)) ||
	    strcmp(format, "array-value-slots-v1") ||
	    required_u64(json, object, "default_byte", &default_byte) ||
	    default_byte != 0 ||
	    required_u64(json, object, "canonical_bytes",
			 &entry->canonical_bytes) ||
	    u32_field(json, object, "element_size", &entry->element_size) ||
	    u32_field(json, tuple, "type_id", &entry->map_type) ||
	    u32_field(json, tuple, "key_size", &entry->key_size) ||
	    u32_field(json, tuple, "value_size", &entry->value_size) ||
	    u32_field(json, tuple, "max_entries", &entry->max_entries))
		return -1;
	if (entry->canonical_bytes != entry->map_image.size ||
	    entry->canonical_bytes !=
		(uint64_t)entry->element_size * entry->max_entries ||
	    entry->element_size !=
		(uint32_t)(((uint64_t)entry->value_size + 7U) / 8U * 8U))
		return package_error("inconsistent canonical ARRAY image");
	return 0;
}

static int parse_descriptors(struct ebpfos_package *package, int array)
{
	const struct ebpfos_json *json = &package->json;
	size_t count = ebpfos_json_array_size(json, array);
	size_t index;

	if (!count || count > PACKAGE_MAX_DESCRIPTORS)
		return package_error("invalid descriptor count");
	for (index = 0; index < count; index++) {
		struct descriptor_entry *entry = &package->descriptors[index];
		const struct artifact_entry *artifact;
		uint64_t use = 0;
		int item = ebpfos_json_array_get(json, array, index);
		int descriptor = required_token(json, item, "descriptor");
		int payload = required_token(json, item, "signing_payload");
		int object = required_token(json, item, "object");
		int map_image = required_token(json, item, "map_image");

		if (required_string(json, item, "id", entry->id,
				    sizeof(entry->id)) ||
		    required_string(json, item, "artifact", entry->artifact,
				    sizeof(entry->artifact)) ||
		    !valid_identifier(entry->id) || !valid_identifier(entry->artifact) ||
		    required_u64(json, item, "use_id", &use) || use > UINT32_MAX ||
		    required_bool(json, item, "test_only", &entry->test_only) ||
		    required_u64(json, item, "policy_generation",
				 &entry->policy_generation) ||
		    required_digest(json, item, "policy_record_digest",
				    entry->policy_record_digest) ||
		    parse_file_record(json, descriptor, &entry->descriptor, 1) ||
		    parse_file_record(json, payload, &entry->payload, 1) ||
		    parse_file_record(json, object, &entry->object, 1) ||
		    parse_map_image(json, map_image, entry) ||
		    required_digest(json, item, "content_digest",
				    entry->content_digest) ||
		    required_digest(json, item, "load_image_sha256",
				    entry->load_digest) ||
		    required_digest(json, item, "initial_map_sha256",
				    entry->initial_map_digest))
			return -1;
		entry->use = (uint32_t)use;
		artifact = find_artifact(package, entry->artifact);
		if (!artifact || !file_records_equal(&entry->object,
						      &artifact->object) ||
		    memcmp(entry->load_digest, artifact->load_digest, 32) ||
		    memcmp(entry->initial_map_digest, entry->map_image.digest, 32) ||
		    entry->map_type != artifact->map_type ||
		    entry->key_size != artifact->key_size ||
		    entry->value_size != artifact->value_size ||
		    entry->max_entries != artifact->max_entries ||
		    !find_policy(package, entry->policy_generation) ||
		    memcmp(entry->policy_record_digest,
			   find_policy(package, entry->policy_generation)->record_digest,
			   EBPFOS_SHA256_SIZE) ||
		    require_trusted_record(package, &entry->descriptor) ||
		    require_trusted_record(package, &entry->payload) ||
		    require_trusted_record(package, &entry->object) ||
		    require_trusted_record(package, &entry->map_image))
			return package_error("descriptor artifact/resource mismatch: %s",
					     entry->id);
	}
	package->descriptor_count = count;
	return 0;
}

static int parse_state_adapters(struct ebpfos_package *package, int array)
{
	static const char *const keys[] = {
		"content_digest", "id", "record", "signing_payload",
		"source_reader_descriptor", "source_writer_descriptor",
	};
	const struct ebpfos_json *json = &package->json;
	size_t count = ebpfos_json_array_size(json, array);
	size_t index;

	if (count > PACKAGE_MAX_STATE_ADAPTERS)
		return package_error("invalid state adapter count");
	for (index = 0; index < count; index++) {
		struct state_adapter_entry *entry = &package->state_adapters[index];
		int item = ebpfos_json_array_get(json, array, index);
		int record = required_token(json, item, "record");
		int payload = required_token(json, item, "signing_payload");

		if (exact_object_keys(json, item, keys,
				      sizeof(keys) / sizeof(keys[0]),
				      "state adapter") ||
		    required_string(json, item, "id", entry->id,
				    sizeof(entry->id)) ||
		    required_string(json, item, "source_reader_descriptor",
				    entry->source_reader_descriptor,
				    sizeof(entry->source_reader_descriptor)) ||
		    required_string(json, item, "source_writer_descriptor",
				    entry->source_writer_descriptor,
				    sizeof(entry->source_writer_descriptor)) ||
		    required_digest(json, item, "content_digest",
				    entry->content_digest) ||
		    parse_file_record(json, record, &entry->record, 1) ||
		    parse_file_record(json, payload, &entry->payload, 1) ||
		    !valid_identifier(entry->id) ||
		    !valid_identifier(entry->source_reader_descriptor) ||
		    !valid_identifier(entry->source_writer_descriptor) ||
		    require_trusted_record(package, &entry->record) ||
		    require_trusted_record(package, &entry->payload))
			return -1;
	}
	package->state_adapter_count = count;
	return 0;
}

static const struct state_adapter_entry *find_state_adapter(
	const struct ebpfos_package *package, const char *id)
{
	size_t index;

	for (index = 0; index < package->state_adapter_count; index++)
		if (!strcmp(package->state_adapters[index].id, id))
			return &package->state_adapters[index];
	return NULL;
}

static int parse_signatures(struct ebpfos_package *package, int object)
{
	static const char *const keys[] = {
		"request_manifest", "requests", "status",
	};
	const struct ebpfos_json *json = &package->json;
	char status[PACKAGE_NAME_SIZE];
	int request_manifest = required_token(json, object, "request_manifest");
	int requests = required_token(json, object, "requests");
	size_t count;
	size_t index;

	if (exact_object_keys(json, object, keys, sizeof(keys) / sizeof(keys[0]),
			      "signatures") ||
	    required_string(json, object, "status", status, sizeof(status)) ||
	    strcmp(status, "required-external") ||
	    parse_file_record(json, request_manifest, &package->request_manifest, 1))
		return package_error("invalid external-signature manifest");
	count = ebpfos_json_array_size(json, requests);
	if (!count || count > PACKAGE_MAX_SIGNATURES)
		return package_error("invalid signature request count");
	for (index = 0; index < count; index++) {
		struct signature_entry *entry = &package->signatures[index];
		char root[PACKAGE_NAME_SIZE];
		char signer[PACKAGE_NAME_SIZE];
		char format[PACKAGE_NAME_SIZE];
		uint64_t max_size = 0;
		int item = ebpfos_json_array_get(json, requests, index);
		int payload = required_token(json, item, "payload");

		if (required_string(json, item, "kind", entry->kind,
				    sizeof(entry->kind)) ||
		    required_string(json, item, "id", entry->id,
				    sizeof(entry->id)) ||
		    required_string(json, item, "root_bundle_id", root,
				    sizeof(root)) ||
		    required_string(json, item, "signer_class", signer,
				    sizeof(signer)) ||
		    required_string(json, item, "signature_format", format,
				    sizeof(format)) ||
		    required_string(json, item, "detached_signature_file",
				    entry->file, sizeof(entry->file)) ||
		    required_u64(json, item, "max_signature_bytes", &max_size) ||
		    parse_file_record(json, payload, &entry->payload, 1) ||
		    strcmp(root, package->root_bundle) ||
		    strcmp(signer, package->signer_class) ||
		    strcmp(format, "pkcs7-detached-der") ||
		    max_size != EBPFOS_ADMISSION_MAX_SIGNATURE ||
		    !valid_identifier(entry->id) || !valid_identifier(entry->kind) ||
		    !valid_relative_path(entry->file))
			return package_error("invalid signature request");
		entry->max_size = (uint32_t)max_size;
		{
			char expected[PACKAGE_PATH_SIZE];
			int length = snprintf(expected, sizeof(expected),
					      "signatures/%s.p7s", entry->id);

			if (length < 0 || (size_t)length >= sizeof(expected) ||
			    strcmp(entry->file, expected))
				return package_error("signature path is not fixed by id");
		}
	}
	package->signature_count = count;
	return 0;
}

static const struct signature_entry *find_signature(
	const struct ebpfos_package *package, const char *kind, const char *id,
	size_t *index_out)
{
	size_t index;

	for (index = 0; index < package->signature_count; index++) {
		const struct signature_entry *entry = &package->signatures[index];

		if (!strcmp(entry->kind, kind) && !strcmp(entry->id, id)) {
			if (index_out)
				*index_out = index;
			return entry;
		}
	}
	return NULL;
}

static const struct policy_entry *find_policy(const struct ebpfos_package *package,
					      uint64_t generation)
{
	size_t index;

	for (index = 0; index < package->policy_count; index++)
		if (package->policies[index].generation == generation)
			return &package->policies[index];
	return NULL;
}

static const struct descriptor_entry *find_descriptor(
	const struct ebpfos_package *package, const char *id)
{
	size_t index;

	for (index = 0; index < package->descriptor_count; index++)
		if (!strcmp(package->descriptors[index].id, id))
			return &package->descriptors[index];
	return NULL;
}

static int verify_inventory(struct ebpfos_package *package)
{
	static const char *const production_ids[] = {
		"production-v1", "production-v2",
	};
	static const char *const production_artifacts[] = {
		"file-v1", "file-v2",
	};
	static const uint32_t production_uses[] = { 1, 2 };
	static const char *const fault_ids[] = {
		"recovery-e2", "recovery-e3-fault", "recovery-e4",
		"split-reader", "split-writer", "split-v2-reader",
		"split-v2-writer",
	};
	static const char *const fault_artifacts[] = {
		"recovery-e2", "recovery-e3-fault", "recovery-e4",
		"recovery-e4", "recovery-e4", "split-v2", "split-v2",
	};
	static const uint32_t fault_uses[] = {
		3, 4, 5, PACKAGE_USE_SPLIT_READER, PACKAGE_USE_SPLIT_WRITER,
		PACKAGE_USE_SPLIT_V2_READER, PACKAGE_USE_SPLIT_V2_WRITER,
	};
	const char *const *ids;
	const char *const *artifact_ids;
	const uint32_t *uses;
	size_t expected_artifact_count;
	size_t expected_count;
	size_t index;

	if (package->test_only) {
		ids = fault_ids;
		artifact_ids = fault_artifacts;
		uses = fault_uses;
		expected_count = 7;
		expected_artifact_count = 4;
		if (package->state_adapter_count != 1)
			return package_error("fault-test state adapter inventory mismatch");
		if (package->policy_count != 2 ||
		    package->policies[0].generation != 1 ||
		    package->policies[1].generation != 2)
			return package_error("fault-test policy inventory mismatch");
	} else {
		ids = production_ids;
		artifact_ids = production_artifacts;
		uses = production_uses;
		expected_count = 2;
		expected_artifact_count = 2;
		if (package->state_adapter_count)
			return package_error("production state adapter inventory mismatch");
		if (package->policy_count != 1 ||
		    package->policies[0].generation != 1)
			return package_error("production policy inventory mismatch");
	}
	if (package->descriptor_count != expected_count ||
	    package->artifact_count != expected_artifact_count ||
	    package->signature_count != expected_count + package->policy_count +
					 (package->test_only ? 1U : 0U))
		return package_error("profile descriptor/signature inventory mismatch");
	for (index = 0; index < expected_count; index++) {
		const struct descriptor_entry *descriptor =
			find_descriptor(package, ids[index]);
		const struct signature_entry *signature;
		const struct artifact_entry *artifact;

		if (!descriptor || descriptor->use != uses[index] ||
		    descriptor->test_only != package->test_only ||
		    strcmp(descriptor->artifact, artifact_ids[index]))
			return package_error("cross-profile descriptor inventory");
		artifact = find_artifact(package, descriptor->artifact);
		if (!artifact ||
		    strcmp(artifact->kind,
			   package->test_only && descriptor->use == 4 ?
			   "fault-test-provider" : "compiler-provider") ||
		    (descriptor->use == 1 &&
		     (descriptor->map_type != BPF_MAP_TYPE_ARRAY_ID ||
		      descriptor->key_size != EBPFOS_FILE_V1_KEY_SIZE ||
		      descriptor->value_size != EBPFOS_FILE_V1_VALUE_SIZE ||
		      descriptor->max_entries != EBPFOS_FILE_V1_MAX_ENTRIES)) ||
		    (descriptor->use != 1 &&
		     descriptor->use != PACKAGE_USE_SPLIT_V2_READER &&
		     descriptor->use != PACKAGE_USE_SPLIT_V2_WRITER &&
		     (descriptor->map_type != BPF_MAP_TYPE_ARRAY_ID ||
		      descriptor->key_size != EBPFOS_FILE_V2_KEY_SIZE ||
		      descriptor->value_size != EBPFOS_FILE_V2_VALUE_SIZE ||
		      descriptor->max_entries != EBPFOS_FILE_V2_MAX_ENTRIES)) ||
		    ((descriptor->use == PACKAGE_USE_SPLIT_V2_READER ||
		      descriptor->use == PACKAGE_USE_SPLIT_V2_WRITER) &&
		     (descriptor->map_type != BPF_MAP_TYPE_ARRAY_ID ||
		      descriptor->key_size != sizeof(uint32_t) ||
		      descriptor->value_size != PACKAGE_SPLIT_V2_VALUE_SIZE ||
		      descriptor->max_entries != PACKAGE_SPLIT_V2_MAX_ENTRIES)))
			return package_error("descriptor map/profile inventory mismatch");
		signature = find_signature(package, "component-descriptor",
					   ids[index], NULL);
		if (!signature ||
		    !file_records_equal(&signature->payload, &descriptor->payload))
			return package_error("descriptor signature payload mismatch");
	}
	for (index = 0; index < package->policy_count; index++) {
		char id[PACKAGE_NAME_SIZE];
		const struct signature_entry *signature;

		if (snprintf(id, sizeof(id), "policy-g%llu",
			     (unsigned long long)package->policies[index].generation) < 0)
			return -1;
		signature = find_signature(package, "policy-record", id, NULL);
		if (!signature || !file_records_equal(&signature->payload,
							&package->policies[index].payload))
			return package_error("policy signature payload mismatch");
	}
	if (package->test_only) {
		const struct state_adapter_entry *entry =
			find_state_adapter(package, "split-v1-to-v2");
		const struct signature_entry *adapter =
			find_signature(package, "state-adapter",
				       "split-v1-to-v2", NULL);

		if (!entry || !adapter ||
		    strcmp(entry->source_reader_descriptor, "split-reader") ||
		    strcmp(entry->source_writer_descriptor, "split-writer") ||
		    strcmp(entry->record.file,
			   "adapters/split-v1-to-v2.record.bin") ||
		    entry->record.size != EBPFOS_STATE_ADAPTER_RECORD_V1_SIZE ||
		    strcmp(adapter->payload.file,
			   "adapters/split-v1-to-v2.signing-payload.bin") ||
		    !file_records_equal(&adapter->payload, &entry->payload) ||
		    require_trusted_record(package, &adapter->payload))
			return package_error("state-adapter signature payload mismatch");
	}
	return 0;
}

static int expect_manifest_identity(
	struct ebpfos_package *package,
	const struct ebpfos_package_expectation *expected)
{
	static const char *const wire_keys[] = {
		"byte_order", "component_descriptor_size", "component_magic_hex",
		"max_resources", "max_signature_bytes", "policy_magic_hex",
		"policy_record_size", "resource_descriptor_size",
		"state_adapter_magic_hex", "state_adapter_program_size",
		"state_adapter_record_size", "state_adapter_role_size",
	};
	const struct ebpfos_json *json = &package->json;
	char kind[PACKAGE_NAME_SIZE];
	char abi[EBPFOS_PACKAGE_SHA256_TEXT_SIZE + 1U];
	char runtime_sha[EBPFOS_PACKAGE_SHA256_TEXT_SIZE + 1U];
	uint64_t version = 0;
	int host_complete = 0;
	int signing_complete = 0;
	int enrollment_complete = 0;
	int admissible = 0;
	int trust = required_token(json, 0, "trust_anchors");
	int runtime = required_token(json, trust, "runtime_policy");
	int wire = required_token(json, 0, "wire");
	uint64_t value = 0;

	if (!expected || !expected->profile || !expected->realm_id ||
	    !expected->root_bundle_id || !expected->kernel_abi_sha256)
		return package_error("all package identity pins are mandatory");
	if (required_u64(json, 0, "format_version", &version) || version != 1 ||
	    required_string(json, 0, "artifact_kind", kind, sizeof(kind)) ||
	    strcmp(kind, "kernel-admission-package-foundation") ||
	    required_bool(json, 0, "host_compiler_admission_complete",
			  &host_complete) || !host_complete ||
	    required_bool(json, 0, "signing_complete", &signing_complete) ||
	    signing_complete ||
	    required_bool(json, 0, "runtime_enrollment_complete",
			  &enrollment_complete) || enrollment_complete ||
	    required_bool(json, 0, "package_admissible", &admissible) ||
	    admissible ||
	    required_string(json, 0, "profile", package->profile,
			    sizeof(package->profile)) ||
	    required_bool(json, 0, "test_only", &package->test_only) ||
	    required_string(json, 0, "realm_id", package->realm_hex,
			    sizeof(package->realm_hex)) ||
	    required_string(json, 0, "root_bundle_id", package->root_bundle,
			    sizeof(package->root_bundle)) ||
	    required_string(json, 0, "signer_class", package->signer_class,
			    sizeof(package->signer_class)) ||
	    required_string(json, trust, "kernel_abi_sha256", abi,
			    sizeof(abi)) ||
	    required_string(json, runtime, "sha256", runtime_sha,
			    sizeof(runtime_sha)) ||
	    strcmp(package->profile, expected->profile) ||
	    strcmp(package->realm_hex, expected->realm_id) ||
	    strcmp(package->root_bundle, expected->root_bundle_id) ||
	    strcmp(abi, expected->kernel_abi_sha256) ||
	    parse_hex(package->realm_hex, 16, package->realm) ||
	    parse_digest_text(abi, package->kernel_abi_digest) ||
	    parse_digest_text(runtime_sha, package->runtime_policy_digest) ||
	    !valid_identifier(package->root_bundle) ||
	    strcmp(package->signer_class, package->profile) ||
	    (strcmp(package->profile, "production") &&
	     strcmp(package->profile, "fault-test")) ||
	    package->test_only != !strcmp(package->profile, "fault-test"))
		return package_error("package identity/status does not match pins");
	if (exact_object_keys(json, wire, wire_keys,
			      sizeof(wire_keys) / sizeof(wire_keys[0]), "wire") ||
	    required_string(json, wire, "byte_order", kind, sizeof(kind)) ||
	    strcmp(kind, "little-endian") ||
	    required_u64(json, wire, "policy_record_size", &value) ||
	    value != EBPFOS_POLICY_RECORD_V1_SIZE ||
	    required_u64(json, wire, "component_descriptor_size", &value) ||
	    value != EBPFOS_COMPONENT_DESC_V1_SIZE ||
	    required_u64(json, wire, "resource_descriptor_size", &value) ||
	    value != EBPFOS_RESOURCE_DESC_V1_SIZE ||
	    required_u64(json, wire, "state_adapter_role_size", &value) ||
	    value != EBPFOS_STATE_ADAPTER_ROLE_V1_SIZE ||
	    required_u64(json, wire, "state_adapter_program_size", &value) ||
	    value != EBPFOS_STATE_ADAPTER_PROGRAM_V1_SIZE ||
	    required_u64(json, wire, "state_adapter_record_size", &value) ||
	    value != EBPFOS_STATE_ADAPTER_RECORD_V1_SIZE ||
	    required_u64(json, wire, "max_resources", &value) ||
	    value != EBPFOS_ADMISSION_MAX_RESOURCES ||
	    required_u64(json, wire, "max_signature_bytes", &value) ||
	    value != EBPFOS_ADMISSION_MAX_SIGNATURE ||
	    required_string(json, wire, "policy_magic_hex", kind, sizeof(kind)) ||
	    strcmp(kind, "45425046504f4c31") ||
	    required_string(json, wire, "component_magic_hex", kind,
			    sizeof(kind)) || strcmp(kind, "4542504644455331") ||
	    required_string(json, wire, "state_adapter_magic_hex", kind,
			    sizeof(kind)) || strcmp(kind, "4542504641445031"))
		return package_error("manifest wire ABI mismatch");
	return 0;
}

static int parse_manifest(struct ebpfos_package *package,
			  const struct ebpfos_package_expectation *expected)
{
	static const char *const top_keys[] = {
		"artifact_kind", "artifacts", "ceilings", "descriptors",
		"format_version", "host_compiler_admission_complete",
		"map_images", "native_bootstrap_content_digest",
		"package_admissible", "policies", "profile", "realm_id",
		"root_bundle_id", "runtime_enrollment_complete", "signatures",
		"signer_class", "signing_complete", "test_only", "trust_anchors",
		"trusted_files", "typed_authority", "wire", "state_adapters",
	};
	const struct ebpfos_json *json = &package->json;
	int trusted = required_token(json, 0, "trusted_files");
	int policies = required_token(json, 0, "policies");
	int artifacts = required_token(json, 0, "artifacts");
	int descriptors = required_token(json, 0, "descriptors");
	int state_adapters = required_token(json, 0, "state_adapters");
	int signatures = required_token(json, 0, "signatures");

	if (exact_object_keys(json, 0, top_keys,
			      sizeof(top_keys) / sizeof(top_keys[0]), "manifest") ||
	    trusted < 0 || policies < 0 || artifacts < 0 || descriptors < 0 ||
	    signatures < 0 || state_adapters < 0 ||
	    expect_manifest_identity(package, expected) ||
	    parse_trusted_files(package, trusted) ||
	    parse_policies(package, policies) ||
	    parse_artifacts(package, artifacts) ||
	    parse_descriptors(package, descriptors) ||
	    parse_state_adapters(package, state_adapters) ||
	    parse_signatures(package, signatures) || verify_inventory(package))
		return -1;
	return 0;
}

static int load_manifest(struct ebpfos_package *package)
{
	struct stat status;
	struct file_snapshot snapshot = { 0 };
	struct file_record record = {
		.file = "package.manifest.json",
	};
	int fd = open_package_file(package, record.file);
	int result = -1;

	if (fd < 0 || fstat(fd, &status) || !S_ISREG(status.st_mode) ||
	    status.st_size <= 0 || status.st_size > MANIFEST_MAX_BYTES)
		goto out;
	record.size = (uint64_t)status.st_size;
	/* The manifest has no self-digest; snapshot it once and parse that copy. */
	snapshot.data = malloc((size_t)record.size + 1U);
	if (!snapshot.data)
		goto out;
	while (snapshot.size < record.size) {
		ssize_t count = read(fd, snapshot.data + snapshot.size,
				     (size_t)record.size - snapshot.size);

		if (count < 0) {
			if (errno == EINTR)
				continue;
			goto out;
		}
		if (!count) {
			errno = EIO;
			goto out;
		}
		snapshot.size += (size_t)count;
	}
	if (unchanged_file(fd, &status))
		goto out;
	snapshot.data[snapshot.size] = '\0';
	package->manifest = (char *)snapshot.data;
	snapshot.data = NULL;
	package->tokens = calloc(MANIFEST_MAX_TOKENS, sizeof(*package->tokens));
	if (!package->tokens ||
	    ebpfos_json_parse(&package->json, package->manifest, snapshot.size,
			      package->tokens, MANIFEST_MAX_TOKENS))
		goto out;
	result = 0;
out:
	if (fd >= 0)
		close(fd);
	free_snapshot(&snapshot);
	return result;
}

int ebpfos_package_open(const char *directory,
			const struct ebpfos_package_expectation *expected,
			struct ebpfos_package **package_out)
{
	struct ebpfos_package *package;

	if (!directory || !expected || !package_out) {
		errno = EINVAL;
		return -1;
	}
	*package_out = NULL;
	package = calloc(1, sizeof(*package));
	if (!package)
		return -1;
	package->directory_fd = -1;
	package->directory_fd = open(directory,
				     O_RDONLY | O_CLOEXEC | O_DIRECTORY | O_NOFOLLOW);
	if (package->directory_fd < 0 || load_manifest(package) ||
	    parse_manifest(package, expected)) {
		ebpfos_package_close(package);
		return -1;
	}
	*package_out = package;
	return 0;
}

void ebpfos_package_close(struct ebpfos_package *package)
{
	if (!package)
		return;
	if (package->directory_fd >= 0)
		close(package->directory_fd);
	free(package->manifest);
	free(package->tokens);
	free(package);
}

static int excluded_path(const char *path, const char *const *excluded,
			 size_t excluded_count)
{
	size_t index;

	for (index = 0; index < excluded_count; index++)
		if (!strcmp(path, excluded[index]))
			return 1;
	return 0;
}

static int verify_trusted_except(struct ebpfos_package *package,
				 const char *const *excluded,
				 size_t excluded_count)
{
	size_t index;

	for (index = 0; index < package->file_count; index++)
		if (!excluded_path(package->files[index].file, excluded,
				   excluded_count) &&
		    verify_record(package, &package->files[index]))
			return -1;
	if (verify_record(package, &package->request_manifest))
		return -1;
	return 0;
}

static int der_total_size(const unsigned char *data, size_t size,
			  size_t *total, size_t *content_offset)
{
	size_t length;
	size_t offset;
	unsigned int count;
	unsigned int index;

	if (size < 2 || data[0] != 0x30U)
		return -1;
	if (!(data[1] & 0x80U)) {
		length = data[1];
		offset = 2;
	} else {
		count = data[1] & 0x7fU;
		if (!count || count > sizeof(size_t) || size < 2U + count ||
		    data[2] == 0)
			return -1;
		length = 0;
		for (index = 0; index < count; index++) {
			if (length > (SIZE_MAX - data[2U + index]) / 256U)
				return -1;
			length = length * 256U + data[2U + index];
		}
		if (length < 128U)
			return -1;
		offset = 2U + count;
	}
	if (length > SIZE_MAX - offset)
		return -1;
	*total = offset + length;
	*content_offset = offset;
	return *total == size ? 0 : -1;
}

static int snapshot_signature(const struct ebpfos_package *package,
			      const struct signature_entry *entry,
			      struct file_snapshot *snapshot)
{
	struct stat before;
	size_t total;
	size_t content_offset;
	size_t offset = 0;
	int fd = open_package_file(package, entry->file);
	static const unsigned char signed_data_prefix[] = {
		0x06, 0x09, 0x2a, 0x86, 0x48, 0x86,
		0xf7, 0x0d, 0x01, 0x07, 0x02, 0xa0,
	};

	memset(snapshot, 0, sizeof(*snapshot));
	if (fd < 0 || fstat(fd, &before) || !S_ISREG(before.st_mode) ||
	    before.st_size <= 0 || before.st_size > entry->max_size)
		goto error;
	snapshot->data = malloc((size_t)before.st_size);
	if (!snapshot->data)
		goto error;
	snapshot->size = (size_t)before.st_size;
	while (offset < snapshot->size) {
		ssize_t count = read(fd, snapshot->data + offset,
				     snapshot->size - offset);

		if (count < 0) {
			if (errno == EINTR)
				continue;
			goto error;
		}
		if (!count) {
			errno = EIO;
			goto error;
		}
		offset += (size_t)count;
	}
	if (unchanged_file(fd, &before) ||
	    der_total_size(snapshot->data, snapshot->size, &total,
			   &content_offset) ||
	    snapshot->size - content_offset < sizeof(signed_data_prefix) ||
	    memcmp(snapshot->data + content_offset, signed_data_prefix,
		   sizeof(signed_data_prefix)))
		goto error;
	close(fd);
	return 0;

error:
	if (fd >= 0)
		close(fd);
	free_snapshot(snapshot);
	return -1;
}

static int verify_signatures_except(struct ebpfos_package *package,
				    size_t excluded)
{
	size_t index;

	for (index = 0; index < package->signature_count; index++) {
		struct file_snapshot signature;

		if (index == excluded)
			continue;
		if (snapshot_signature(package, &package->signatures[index],
				       &signature)) {
			fprintf(stderr, "ebpfos-package: invalid or missing signature %s\n",
				package->signatures[index].file);
			return -1;
		}
		free_snapshot(&signature);
	}
	return 0;
}

int ebpfos_package_verify(struct ebpfos_package *package,
			  int require_detached_signatures)
{
	if (!package || verify_trusted_except(package, NULL, 0)) {
		errno = EINVAL;
		return -1;
	}
	if (require_detached_signatures &&
	    verify_signatures_except(package, SIZE_MAX))
		return -1;
	return 0;
}

static void hash_domain_record(const unsigned char *domain, size_t domain_size,
			       const void *record, size_t record_size,
			       unsigned char digest[EBPFOS_SHA256_SIZE])
{
	struct ebpfos_sha256 hash;

	ebpfos_sha256_init(&hash);
	ebpfos_sha256_update(&hash, domain, domain_size);
	ebpfos_sha256_update(&hash, record, record_size);
	ebpfos_sha256_final(&hash, digest);
}

static int exact_payload(const struct file_snapshot *payload,
			 const unsigned char *domain, size_t domain_size,
			 const struct file_snapshot *record)
{
	return payload && record && payload->data && record->data && domain &&
	       payload->size == domain_size + record->size &&
	       !memcmp(payload->data, domain, domain_size) &&
	       !memcmp(payload->data + domain_size, record->data, record->size) ?
		0 : -1;
}

static int validate_policy_bytes(const struct ebpfos_package *package,
				 const struct policy_entry *entry,
				 const struct file_snapshot *record)
{
	const struct ebpfos_policy_record_v1 *wire = (const void *)record->data;
	unsigned char digest[EBPFOS_SHA256_SIZE];
	uint32_t expected_flags = EBPFOS_POLICY_F_ALLOW_NATIVE_BOOTSTRAP |
		(package->test_only ? EBPFOS_POLICY_F_TEST_ONLY : 0U);
	uint32_t expected_domains = EBPFOS_COMPONENT_DOMAIN_FILE_MASK |
		(package->test_only ? ((1U << 2) |
		 EBPFOS_COMPONENT_DOMAIN_COMPONENT_MASK) : 0U);
	uint64_t expected_profiles = EBPFOS_VERIFIER_PROFILE_FILE_PROVIDER_MASK |
		(package->test_only ? ((1ULL << 2) |
		 EBPFOS_VERIFIER_PROFILE_COMPONENT_CALL_MASK) : 0ULL);
	uint64_t expected_capabilities = EBPFOS_CAP_FILE_ALL |
		(package->test_only ? ((1ULL << 3) | (1ULL << 4) |
		 (1ULL << 63)) : 0ULL);
	uint64_t expected_effects = EBPFOS_EFFECT_FILE_PROVIDER_ALL |
		(package->test_only ? ((1ULL << 6) | (1ULL << 63)) : 0ULL);

	if (record->size != sizeof(*wire) ||
	    memcmp(wire->magic, EBPFOS_POLICY_RECORD_V1_MAGIC, 8) ||
	    le16toh(wire->format_version) != EBPFOS_ADMISSION_FORMAT_VERSION ||
	    le16toh(wire->header_size) != sizeof(*wire) ||
	    le32toh(wire->total_size) != sizeof(*wire) ||
	    le32toh(wire->flags) != expected_flags ||
	    le32toh(wire->domain_mask) != expected_domains ||
	    memcmp(wire->realm_id, package->realm, sizeof(package->realm)) ||
	    le64toh(wire->generation) != entry->generation ||
	    le64toh(wire->verifier_profile_mask) != expected_profiles ||
	    le64toh(wire->capability_ceiling) != expected_capabilities ||
	    le64toh(wire->effect_ceiling) != expected_effects ||
	    memcmp(wire->kernel_abi_sha256, package->kernel_abi_digest, 32))
		return package_error("policy fixed record does not match package pins");
	hash_domain_record(policy_domain, sizeof(policy_domain), record->data,
			   record->size, digest);
	if (memcmp(digest, entry->record_digest, sizeof(digest)))
		return package_error("policy record digest mismatch");
	return 0;
}

int ebpfos_package_activate_policy(struct ebpfos_package *package,
				   int control_fd, uint64_t generation)
{
	struct ebpfos_ioc_policy_activate activate = { 0 };
	struct ebpfos_ioc_policy_status status = { 0 };
	struct file_snapshot record = { 0 };
	struct file_snapshot payload = { 0 };
	struct file_snapshot signature = { 0 };
	const struct signature_entry *signature_entry;
	const struct policy_entry *policy;
	const char *excluded[2];
	char signature_id[PACKAGE_NAME_SIZE];
	size_t signature_index;
	int result = -1;

	if (!package || control_fd < 0 || !(policy = find_policy(package, generation)))
		return package_error("unknown policy generation");
	if (snprintf(signature_id, sizeof(signature_id), "policy-g%llu",
		     (unsigned long long)generation) < 0)
		return -1;
	signature_entry = find_signature(package, "policy-record", signature_id,
					 &signature_index);
	if (!signature_entry)
		return package_error("missing policy signature request");
	excluded[0] = policy->record.file;
	excluded[1] = policy->payload.file;
	if (verify_trusted_except(package, excluded, 2) ||
	    verify_signatures_except(package, signature_index) ||
	    snapshot_record(package, &policy->record, sizeof(activate.record),
			    &record) ||
	    snapshot_record(package, &policy->payload,
			    sizeof(policy_domain) + sizeof(activate.record), &payload) ||
	    snapshot_signature(package, signature_entry, &signature) ||
	    exact_payload(&payload, policy_domain, sizeof(policy_domain), &record) ||
	    validate_policy_bytes(package, policy, &record))
		goto out;
	memcpy(&activate.record, record.data, sizeof(activate.record));
	activate.signature = (uintptr_t)signature.data;
	activate.signature_size = (uint32_t)signature.size;
	if (ioctl(control_fd, EBPFOS_IOC_POLICY_ACTIVATE, &activate) ||
	    ioctl(control_fd, EBPFOS_IOC_POLICY_STATUS, &status)) {
		perror("eBPFOS policy activation");
		goto out;
	}
	if (status.state != EBPFOS_POLICY_ACTIVE ||
	    status.policy_flags != le32toh(activate.record.flags) ||
	    memcmp(status.realm_id, package->realm, sizeof(package->realm)) ||
	    status.generation != generation ||
	    memcmp(status.policy_record_digest, policy->record_digest, 32)) {
		package_error("kernel policy status does not match activated record");
		goto out;
	}
	result = 0;
out:
	free_snapshot(&signature);
	free_snapshot(&payload);
	free_snapshot(&record);
	return result;
}

static int validate_descriptor_bytes(
	const struct ebpfos_package *package,
	const struct descriptor_entry *entry,
	const struct artifact_entry *artifact,
	const struct file_snapshot *descriptor)
{
	const struct ebpfos_component_desc_v1 *wire =
		(const void *)descriptor->data;
	const struct ebpfos_resource_desc_v1 *resource = &wire->resource;
	unsigned char content_digest[EBPFOS_SHA256_SIZE];
	uint32_t expected_flags = package->test_only ?
		EBPFOS_COMPONENT_F_TEST_ONLY : 0U;

	if (descriptor->size != sizeof(*wire) ||
	    memcmp(wire->magic, EBPFOS_COMPONENT_DESC_V1_MAGIC, 8) ||
	    le16toh(wire->format_version) != EBPFOS_ADMISSION_FORMAT_VERSION ||
	    le16toh(wire->header_size) != sizeof(*wire) ||
	    le32toh(wire->total_size) != sizeof(*wire) ||
	    le32toh(wire->flags) != expected_flags ||
	    le32toh(wire->domain) != EBPFOS_COMPONENT_DOMAIN_FILE ||
	    le32toh(wire->use) != entry->use ||
	    le32toh(wire->code_format) != EBPFOS_COMPONENT_CODE_BPF_ELF ||
	    le32toh(wire->verifier_profile) !=
		EBPFOS_VERIFIER_PROFILE_FILE_PROVIDER ||
	    memcmp(wire->realm_id, package->realm, sizeof(package->realm)) ||
	    le64toh(wire->policy_generation) != entry->policy_generation ||
	    memcmp(wire->policy_record_digest, entry->policy_record_digest, 32) ||
	    memcmp(wire->attested_elf_sha256, entry->object.digest, 32) ||
	    memcmp(wire->load_image_sha256, entry->load_digest, 32) ||
	    memcmp(wire->initial_map_sha256, entry->initial_map_digest, 32) ||
	    le32toh(wire->prog_type) != BPF_PROG_TYPE_SYSCALL ||
	    le32toh(wire->semantic_prog_flags) !=
		(BPF_F_SLEEPABLE | EBPFOS_BPF_F_PROVIDER) ||
	    le32toh(wire->exact_insn_count) != artifact->instruction_count ||
	    le32toh(wire->resource_count) != 1 ||
	    le32toh(resource->kind) != EBPFOS_RESOURCE_ARRAY_MAP ||
	    le32toh(resource->flags) != EBPFOS_RESOURCE_F_ALL ||
	    le32toh(resource->map_type) != entry->map_type ||
	    le32toh(resource->key_size) != entry->key_size ||
	    le32toh(resource->value_size) != entry->value_size ||
	    le32toh(resource->max_entries) != entry->max_entries ||
	    le32toh(resource->map_flags) != 0 ||
	    le64toh(resource->map_extra) != 0 ||
	    le64toh(resource->canonical_bytes) != entry->canonical_bytes)
		return package_error("component fixed descriptor mismatch: %s",
				     entry->id);
	hash_domain_record(content_domain, sizeof(content_domain), descriptor->data,
			   descriptor->size, content_digest);
	if (memcmp(content_digest, entry->content_digest, 32))
		return package_error("component content digest mismatch: %s", entry->id);
	return 0;
}

static int bytes_all_zero(const void *data, size_t size)
{
	const unsigned char *bytes = data;
	size_t index;

	for (index = 0; index < size; index++)
		if (bytes[index])
			return 0;
	return 1;
}

static int validate_state_adapter_role(
	const struct ebpfos_state_adapter_role_v1 *role, uint32_t expected_role,
	uint64_t expected_provider, uint64_t expected_capability,
	uint64_t target_schema)
{
	struct ebpfos_state_adapter_role_v1 canonical = *role;
	unsigned char digest[EBPFOS_SHA256_SIZE];

	if (le32toh(role->role) != expected_role || le32toh(role->reserved0) ||
	    le64toh(role->provider_type_id) != expected_provider ||
	    le64toh(role->transition_id) !=
		EBPFOS_STATE_ADAPTER_SPLIT_TRANSITION_ID ||
	    le64toh(role->runtime_schema_u64) != target_schema ||
	    le64toh(role->capability_mask) != expected_capability ||
	    !bytes_all_zero(role->reserved, sizeof(role->reserved)))
		return -1;
	memset(canonical.role_digest, 0, sizeof(canonical.role_digest));
	hash_domain_record(state_adapter_role_domain,
			   sizeof(state_adapter_role_domain), &canonical,
			   sizeof(canonical), digest);
	return memcmp(digest, role->role_digest, sizeof(digest)) ? -1 : 0;
}

static int validate_state_adapter_bytes(
	const struct ebpfos_package *package,
	const struct state_adapter_entry *entry,
	const struct file_snapshot *snapshot)
{
	static const unsigned char adapter_id[16] = "split-v1-to-v2";
	const struct ebpfos_state_adapter_record_v1 *wire =
		(const void *)snapshot->data;
	const struct descriptor_entry *reader = find_descriptor(
		package, entry->source_reader_descriptor);
	const struct descriptor_entry *writer = find_descriptor(
		package, entry->source_writer_descriptor);
	const struct policy_entry *policy;
	unsigned char digest[EBPFOS_SHA256_SIZE];
	uint64_t target_schema;

	if (snapshot->size != sizeof(*wire) || !reader || !writer ||
	    memcmp(wire->magic, EBPFOS_STATE_ADAPTER_RECORD_V1_MAGIC, 8) ||
	    le16toh(wire->format_version) != EBPFOS_ADMISSION_FORMAT_VERSION ||
	    le16toh(wire->header_size) != sizeof(*wire) ||
	    le32toh(wire->total_size) != sizeof(*wire) ||
	    le32toh(wire->flags) != EBPFOS_STATE_ADAPTER_F_TEST_ONLY ||
	    !package->test_only ||
	    le32toh(wire->domain) != EBPFOS_COMPONENT_DOMAIN_FILE ||
	    le32toh(wire->adapter_kind) !=
		EBPFOS_STATE_ADAPTER_BOUNDED_COPY ||
	    le32toh(wire->reserved0) ||
	    memcmp(wire->realm_id, package->realm, sizeof(package->realm)) ||
	    memcmp(wire->host_policy_sha256, package->runtime_policy_digest, 32) ||
	    memcmp(wire->adapter_id, adapter_id, sizeof(adapter_id)) ||
	    le64toh(wire->adapter_version) != 1 ||
	    le64toh(wire->source_runtime_schema_u64) != EBPFOS_FILE_SCHEMA_V2 ||
	    memcmp(wire->source_reader_content_digest,
		   reader->content_digest, 32) ||
	    memcmp(wire->source_writer_content_digest,
		   writer->content_digest, 32) ||
	    reader->use != PACKAGE_USE_SPLIT_READER ||
	    writer->use != PACKAGE_USE_SPLIT_WRITER ||
	    reader->policy_generation != writer->policy_generation ||
	    le64toh(wire->policy_generation) != reader->policy_generation ||
	    memcmp(wire->policy_record_digest,
		   reader->policy_record_digest, 32) ||
	    memcmp(wire->policy_record_digest,
		   writer->policy_record_digest, 32))
		return package_error("state adapter fixed identity mismatch: %s",
				     entry->id);
	policy = find_policy(package, le64toh(wire->policy_generation));
	if (!policy || memcmp(policy->record_digest,
			      wire->policy_record_digest, 32))
		return package_error("state adapter policy identity mismatch");
	target_schema = le64toh(wire->target_runtime_schema_u64);
	if (target_schema != EBPFOS_STATE_ADAPTER_SPLIT_V2_SCHEMA ||
	    validate_state_adapter_role(
		&wire->target_reader, EBPFOS_STATE_ADAPTER_ROLE_READER,
		EBPFOS_STATE_ADAPTER_SPLIT_READER_PROVIDER_TYPE,
		EBPFOS_CAP_FILE_READ | EBPFOS_CAP_FILE_MIGRATE, target_schema) ||
	    validate_state_adapter_role(
		&wire->target_writer, EBPFOS_STATE_ADAPTER_ROLE_WRITER,
		EBPFOS_STATE_ADAPTER_SPLIT_WRITER_PROVIDER_TYPE,
		EBPFOS_CAP_FILE_APPEND | EBPFOS_CAP_FILE_MIGRATE, target_schema) ||
	    le64toh(wire->capability_mask) != EBPFOS_CAP_FILE_MIGRATE ||
	    le64toh(wire->effect_mask) != EBPFOS_STATE_ADAPTER_MIGRATE_EFFECTS)
		return package_error("state adapter target or authority mismatch");
	if (le32toh(wire->program.format) !=
		EBPFOS_STATE_ADAPTER_PROGRAM_BOUNDED_COPY_V1 ||
	    le32toh(wire->program.operation_count) != 1 ||
	    le64toh(wire->program.max_input_bytes) !=
		EBPFOS_STATE_ADAPTER_SPLIT_MAX_BYTES ||
	    le64toh(wire->program.max_output_bytes) !=
		EBPFOS_STATE_ADAPTER_SPLIT_MAX_BYTES ||
	    le32toh(wire->program.operation) !=
		EBPFOS_STATE_ADAPTER_OP_COPY_INPUT ||
	    le32toh(wire->program.reserved0) ||
	    le64toh(wire->program.source_offset) ||
	    le64toh(wire->program.target_offset) ||
	    le64toh(wire->program.max_length) !=
		EBPFOS_STATE_ADAPTER_SPLIT_MAX_BYTES)
		return package_error("state adapter bounded program mismatch");
	hash_domain_record(state_adapter_program_domain,
			   sizeof(state_adapter_program_domain), &wire->program,
			   sizeof(wire->program), digest);
	if (memcmp(digest, wire->program_sha256, sizeof(digest)) ||
	    le32toh(wire->refinement_rule) !=
		EBPFOS_STATE_ADAPTER_REFINES_VISIBLE_BYTES ||
	    le32toh(wire->source_abstraction) !=
		EBPFOS_STATE_ADAPTER_ALPHA_VISIBLE_BYTES_V1 ||
	    le32toh(wire->target_abstraction) !=
		EBPFOS_STATE_ADAPTER_ALPHA_VISIBLE_BYTES_V1 ||
	    le32toh(wire->reserved1) ||
	    !bytes_all_zero(wire->reserved, sizeof(wire->reserved)))
		return package_error("state adapter program/refinement mismatch");
	hash_domain_record(state_adapter_content_domain,
			   sizeof(state_adapter_content_domain), wire,
			   sizeof(*wire), digest);
	if (memcmp(digest, entry->content_digest, sizeof(digest)))
		return package_error("state adapter content digest mismatch");
	return 0;
}

static int initialize_map(const struct ebpfos_package *package,
			  const struct descriptor_entry *entry, int map_fd)
{
	struct ebpfos_sha256 hash;
	unsigned char digest[EBPFOS_SHA256_SIZE];
	unsigned char *slot = NULL;
	struct stat before;
	uint32_t key;
	int fd = open_package_file(package, entry->map_image.file);
	int result = -1;

	if (fd < 0 || stable_regular_file(fd, entry->map_image.size, &before))
		goto out;
	slot = malloc(entry->element_size);
	if (!slot)
		goto out;
	ebpfos_sha256_init(&hash);
	for (key = 0; key < entry->max_entries; key++) {
		size_t offset = 0;

		while (offset < entry->element_size) {
			ssize_t count = read(fd, slot + offset,
					     entry->element_size - offset);

			if (count < 0) {
				if (errno == EINTR)
					continue;
				goto out;
			}
			if (!count) {
				errno = EIO;
				goto out;
			}
			offset += (size_t)count;
		}
		ebpfos_sha256_update(&hash, slot, entry->element_size);
		if (entry->element_size > entry->value_size &&
		    memcmp(slot + entry->value_size,
			   (unsigned char[8]){ 0 },
			   entry->element_size - entry->value_size)) {
			package_error("nonzero ARRAY padding in %s",
				      entry->map_image.file);
			goto out;
		}
		if (ebpfos_map_update(map_fd, &key, slot, BPF_ANY))
			goto out;
	}
	ebpfos_sha256_final(&hash, digest);
	if (unchanged_file(fd, &before) ||
	    memcmp(digest, entry->map_image.digest, sizeof(digest))) {
		if (errno != ESTALE)
			package_error("map image hash mismatch: %s",
				      entry->map_image.file);
		goto out;
	}
	result = 0;
out:
	if (fd >= 0)
		close(fd);
	free(slot);
	return result;
}

int ebpfos_package_prepare_component(
	struct ebpfos_package *package, const char *descriptor_id,
	struct ebpfos_prepared_component **prepared_out)
{
	struct ebpfos_prepared_component *prepared = NULL;
	struct file_snapshot descriptor = { 0 };
	struct file_snapshot payload = { 0 };
	struct file_snapshot object = { 0 };
	struct file_snapshot signature = { 0 };
	const struct descriptor_entry *entry;
	const struct artifact_entry *artifact;
	const struct signature_entry *signature_entry;
	struct ebpfos_program_load_opts load = { 0 };
	const char *excluded[4];
	size_t signature_index;
	int result = -1;

	if (!package || !descriptor_id || !prepared_out)
		return package_error("invalid component preparation arguments");
	*prepared_out = NULL;
	entry = find_descriptor(package, descriptor_id);
	if (!entry || !(artifact = find_artifact(package, entry->artifact)))
		return package_error("unknown component descriptor: %s", descriptor_id);
	signature_entry = find_signature(package, "component-descriptor",
					 descriptor_id, &signature_index);
	if (!signature_entry)
		return package_error("missing descriptor signature request");
	excluded[0] = entry->descriptor.file;
	excluded[1] = entry->payload.file;
	excluded[2] = entry->object.file;
	excluded[3] = entry->map_image.file;
	if (verify_trusted_except(package, excluded, 4) ||
	    verify_signatures_except(package, signature_index) ||
	    snapshot_record(package, &entry->descriptor,
			    sizeof(struct ebpfos_component_desc_v1),
			    &descriptor) ||
	    snapshot_record(package, &entry->payload,
			    sizeof(admission_domain) +
			    sizeof(struct ebpfos_component_desc_v1),
			    &payload) ||
	    snapshot_record(package, &entry->object, MANIFEST_MAX_BYTES, &object) ||
	    snapshot_signature(package, signature_entry, &signature) ||
	    exact_payload(&payload, admission_domain, sizeof(admission_domain),
			  &descriptor) ||
	    validate_descriptor_bytes(package, entry, artifact, &descriptor))
		goto out;
	prepared = calloc(1, sizeof(*prepared));
	if (!prepared)
		goto out;
	prepared->prog_fd = -1;
	prepared->map_fd = ebpfos_create_array_map(entry->key_size,
						   entry->value_size,
						   entry->max_entries, 0);
	if (prepared->map_fd < 0 ||
	    initialize_map(package, entry, prepared->map_fd) ||
	    ebpfos_map_freeze(prepared->map_fd)) {
		perror("canonical ARRAY initialization");
		goto out;
	}
	load.prog_type = BPF_PROG_TYPE_SYSCALL;
	load.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_PROVIDER;
	load.map_symbol = artifact->map_symbol;
	load.map_fd = prepared->map_fd;
	prepared->prog_fd = ebpfos_load_program_snapshot(
		object.data, object.size, entry->object.file, artifact->section, &load);
	if (prepared->prog_fd < 0)
		goto out;
	prepared->entry = *entry;
	prepared->artifact = *artifact;
	memcpy(&prepared->descriptor, descriptor.data,
	       sizeof(prepared->descriptor));
	prepared->signature = signature;
	memset(&signature, 0, sizeof(signature));
	*prepared_out = prepared;
	prepared = NULL;
	result = 0;
out:
	ebpfos_prepared_component_close(prepared);
	free_snapshot(&signature);
	free_snapshot(&object);
	free_snapshot(&payload);
	free_snapshot(&descriptor);
	return result;
}

int ebpfos_prepared_component_build_seal(
	const struct ebpfos_prepared_component *prepared,
	struct ebpfos_ioc_admission_seal *request)
{
	if (!prepared || !request || prepared->prog_fd < 0 ||
	    prepared->map_fd < 0 || !prepared->signature.data ||
	    !prepared->signature.size) {
		errno = EINVAL;
		return -1;
	}
	memset(request, 0, sizeof(*request));
	request->prog_fd = prepared->prog_fd;
	request->map_fd = prepared->map_fd;
	request->signature_size = (uint32_t)prepared->signature.size;
	request->signature = (uintptr_t)prepared->signature.data;
	request->descriptor = prepared->descriptor;
	request->admission_fd = -1;
	return 0;
}

int ebpfos_package_accept_seal(
	struct ebpfos_prepared_component *prepared, int control_fd,
	struct ebpfos_ioc_admission_seal *request,
	struct ebpfos_admitted_component *component)
{
	struct ebpfos_ioc_admission_info info = { .admission_fd = -1 };

	if (!prepared || control_fd < 0 || !request || !component) {
		errno = EINVAL;
		return -1;
	}
	memset(component, 0, sizeof(*component));
	component->admission_fd = -1;
	component->prog_fd = -1;
	component->map_fd = -1;
	if (request->prog_fd != prepared->prog_fd ||
	    request->map_fd != prepared->map_fd || request->flags ||
	    request->signature_size != prepared->signature.size ||
	    request->signature != (uintptr_t)prepared->signature.data ||
	    memcmp(&request->descriptor, &prepared->descriptor,
		   sizeof(request->descriptor)) ||
	    request->admission_fd < 0 ||
	    request->admission_state != EBPFOS_ADMISSION_FRESH ||
	    !request->grant_id || !request->prog_id || !request->map_id ||
	    memcmp(request->content_digest, prepared->entry.content_digest, 32) ||
	    memcmp(request->program_digest, prepared->entry.load_digest, 32) ||
	    memcmp(request->map_digest, prepared->entry.initial_map_digest, 32)) {
		if (request->admission_fd >= 0) {
			close(request->admission_fd);
			request->admission_fd = -1;
		}
		return package_error("kernel SEAL identity mismatch");
	}
	info.admission_fd = request->admission_fd;
	if (ioctl(control_fd, EBPFOS_IOC_ADMISSION_INFO, &info) ||
	    info.grant_id != request->grant_id ||
	    info.admission_state != EBPFOS_ADMISSION_FRESH ||
	    info.prog_id != request->prog_id || info.map_id != request->map_id ||
	    memcmp(info.content_digest, request->content_digest, 32) ||
	    memcmp(info.program_digest, request->program_digest, 32) ||
	    memcmp(info.map_digest, request->map_digest, 32) ||
	    memcmp(&info.descriptor, &request->descriptor,
		   sizeof(info.descriptor))) {
		if (request->admission_fd >= 0) {
			close(request->admission_fd);
			request->admission_fd = -1;
		}
		return package_error("kernel admission-info identity mismatch");
	}
	component->admission_fd = request->admission_fd;
	component->grant_id = request->grant_id;
	component->prog_id = request->prog_id;
	component->map_id = request->map_id;
	memcpy(component->content_digest, request->content_digest, 32);
	memcpy(component->program_digest, request->program_digest, 32);
	memcpy(component->map_digest, request->map_digest, 32);
	request->admission_fd = -1;
	return 0;
}

int ebpfos_package_seal_prepared(
	struct ebpfos_prepared_component *prepared, int control_fd,
	struct ebpfos_admitted_component *component)
{
	struct ebpfos_ioc_admission_seal request;

	if (ebpfos_prepared_component_build_seal(prepared, &request))
		return -1;
	if (ioctl(control_fd, EBPFOS_IOC_ADMISSION_SEAL, &request)) {
		perror("eBPFOS admission seal");
		return -1;
	}
	return ebpfos_package_accept_seal(prepared, control_fd, &request,
					  component);
}

void ebpfos_prepared_component_close(struct ebpfos_prepared_component *prepared)
{
	if (!prepared)
		return;
	if (prepared->prog_fd >= 0)
		close(prepared->prog_fd);
	if (prepared->map_fd >= 0)
		close(prepared->map_fd);
	free_snapshot(&prepared->signature);
	free(prepared);
}

int ebpfos_package_seal_component(struct ebpfos_package *package,
				  int control_fd, const char *descriptor_id,
				  struct ebpfos_admitted_component *component)
{
	struct ebpfos_prepared_component *prepared = NULL;
	int result;

	if (ebpfos_package_prepare_component(package, descriptor_id, &prepared))
		return -1;
	result = ebpfos_package_seal_prepared(prepared, control_fd, component);
	if (!result) {
		component->prog_fd = prepared->prog_fd;
		component->map_fd = prepared->map_fd;
		prepared->prog_fd = -1;
		prepared->map_fd = -1;
	}
	ebpfos_prepared_component_close(prepared);
	return result;
}

void ebpfos_admitted_component_close(struct ebpfos_admitted_component *component)
{
	if (!component)
		return;
	if (component->admission_fd >= 0)
		close(component->admission_fd);
	if (component->prog_fd >= 0)
		close(component->prog_fd);
	if (component->map_fd >= 0)
		close(component->map_fd);
	memset(component, 0, sizeof(*component));
	component->admission_fd = -1;
	component->prog_fd = -1;
	component->map_fd = -1;
}

int ebpfos_package_prepare_state_adapter(
	struct ebpfos_package *package, const char *adapter_id,
	int source_reader_admission_fd, int source_writer_admission_fd,
	struct ebpfos_prepared_state_adapter **prepared_out)
{
	struct ebpfos_prepared_state_adapter *prepared = NULL;
	struct file_snapshot record = { 0 };
	struct file_snapshot payload = { 0 };
	struct file_snapshot signature = { 0 };
	const struct state_adapter_entry *entry;
	const struct signature_entry *signature_entry;
	const char *excluded[2];
	size_t signature_index;
	int result = -1;

	if (!package || !adapter_id || !prepared_out ||
	    source_reader_admission_fd < 0 || source_writer_admission_fd < 0)
		return package_error("invalid state adapter preparation arguments");
	*prepared_out = NULL;
	entry = find_state_adapter(package, adapter_id);
	signature_entry = find_signature(package, "state-adapter", adapter_id,
					 &signature_index);
	if (!entry || !signature_entry)
		return package_error("unknown or unsigned state adapter: %s",
				     adapter_id);
	excluded[0] = entry->record.file;
	excluded[1] = entry->payload.file;
	if (verify_trusted_except(package, excluded, 2) ||
	    verify_signatures_except(package, signature_index) ||
	    snapshot_record(package, &entry->record,
			    sizeof(struct ebpfos_state_adapter_record_v1), &record) ||
	    snapshot_record(package, &entry->payload,
			    sizeof(state_adapter_domain) +
			    sizeof(struct ebpfos_state_adapter_record_v1), &payload) ||
	    snapshot_signature(package, signature_entry, &signature) ||
	    exact_payload(&payload, state_adapter_domain,
			  sizeof(state_adapter_domain), &record) ||
	    validate_state_adapter_bytes(package, entry, &record))
		goto out;
	prepared = calloc(1, sizeof(*prepared));
	if (!prepared)
		goto out;
	prepared->source_reader_admission_fd = -1;
	prepared->source_writer_admission_fd = -1;
	prepared->source_reader_admission_fd =
		fcntl(source_reader_admission_fd, F_DUPFD_CLOEXEC, 3);
	prepared->source_writer_admission_fd =
		fcntl(source_writer_admission_fd, F_DUPFD_CLOEXEC, 3);
	if (prepared->source_reader_admission_fd < 0 ||
	    prepared->source_writer_admission_fd < 0)
		goto out;
	prepared->entry = *entry;
	memcpy(&prepared->record, record.data, sizeof(prepared->record));
	prepared->signature = signature;
	memset(&signature, 0, sizeof(signature));
	*prepared_out = prepared;
	prepared = NULL;
	result = 0;
out:
	ebpfos_prepared_state_adapter_close(prepared);
	free_snapshot(&signature);
	free_snapshot(&payload);
	free_snapshot(&record);
	return result;
}

int ebpfos_prepared_state_adapter_build_seal(
	const struct ebpfos_prepared_state_adapter *prepared,
	struct ebpfos_ioc_state_adapter_seal *request)
{
	if (!prepared || !request ||
	    prepared->source_reader_admission_fd < 0 ||
	    prepared->source_writer_admission_fd < 0 ||
	    !prepared->signature.data || !prepared->signature.size) {
		errno = EINVAL;
		return -1;
	}
	memset(request, 0, sizeof(*request));
	request->source_reader_admission_fd =
		prepared->source_reader_admission_fd;
	request->source_writer_admission_fd =
		prepared->source_writer_admission_fd;
	request->signature_size = (uint32_t)prepared->signature.size;
	request->signature = (uintptr_t)prepared->signature.data;
	request->record = prepared->record;
	request->adapter_fd = -1;
	return 0;
}

static int ebpfos_package_accept_state_adapter(
	const struct ebpfos_prepared_state_adapter *prepared, int control_fd,
	struct ebpfos_ioc_state_adapter_seal *request,
	struct ebpfos_admitted_state_adapter *adapter)
{
	struct ebpfos_ioc_state_adapter_info info = { .adapter_fd = -1 };

	if (!prepared || control_fd < 0 || !request || !adapter) {
		errno = EINVAL;
		return -1;
	}
	memset(adapter, 0, sizeof(*adapter));
	adapter->adapter_fd = -1;
	if (request->source_reader_admission_fd !=
		prepared->source_reader_admission_fd ||
	    request->source_writer_admission_fd !=
		prepared->source_writer_admission_fd ||
	    request->flags ||
	    request->signature_size != prepared->signature.size ||
	    request->signature != (uintptr_t)prepared->signature.data ||
	    memcmp(&request->record, &prepared->record,
		   sizeof(request->record)) ||
	    request->adapter_fd < 0 ||
	    request->adapter_state != EBPFOS_STATE_ADAPTER_SEALED ||
	    memcmp(request->content_digest, prepared->entry.content_digest, 32) ||
	    memcmp(request->target_reader_role_digest,
		   prepared->record.target_reader.role_digest, 32) ||
	    memcmp(request->target_writer_role_digest,
		   prepared->record.target_writer.role_digest, 32))
		goto mismatch;
	info.adapter_fd = request->adapter_fd;
	if (ioctl(control_fd, EBPFOS_IOC_STATE_ADAPTER_INFO, &info) ||
	    info.adapter_state != EBPFOS_STATE_ADAPTER_SEALED ||
	    memcmp(info.content_digest, request->content_digest, 32) ||
	    memcmp(&info.record, &request->record, sizeof(info.record)))
		goto mismatch;
	adapter->adapter_fd = request->adapter_fd;
	memcpy(adapter->content_digest, request->content_digest, 32);
	memcpy(adapter->target_reader_role_digest,
	       request->target_reader_role_digest, 32);
	memcpy(adapter->target_writer_role_digest,
	       request->target_writer_role_digest, 32);
	request->adapter_fd = -1;
	return 0;

mismatch:
	if (request->adapter_fd >= 0) {
		close(request->adapter_fd);
		request->adapter_fd = -1;
	}
	return package_error("kernel state adapter identity mismatch");
}

int ebpfos_package_seal_prepared_state_adapter(
	struct ebpfos_prepared_state_adapter *prepared, int control_fd,
	struct ebpfos_admitted_state_adapter *adapter)
{
	struct ebpfos_ioc_state_adapter_seal request;

	if (ebpfos_prepared_state_adapter_build_seal(prepared, &request))
		return -1;
	if (ioctl(control_fd, EBPFOS_IOC_STATE_ADAPTER_SEAL, &request)) {
		perror("eBPFOS state adapter seal");
		return -1;
	}
	return ebpfos_package_accept_state_adapter(prepared, control_fd,
						   &request, adapter);
}

void ebpfos_prepared_state_adapter_close(
	struct ebpfos_prepared_state_adapter *prepared)
{
	if (!prepared)
		return;
	if (prepared->source_reader_admission_fd >= 0)
		close(prepared->source_reader_admission_fd);
	if (prepared->source_writer_admission_fd >= 0)
		close(prepared->source_writer_admission_fd);
	free_snapshot(&prepared->signature);
	free(prepared);
}

void ebpfos_admitted_state_adapter_close(
	struct ebpfos_admitted_state_adapter *adapter)
{
	if (!adapter)
		return;
	if (adapter->adapter_fd >= 0)
		close(adapter->adapter_fd);
	memset(adapter, 0, sizeof(*adapter));
	adapter->adapter_fd = -1;
}
