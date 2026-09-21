// SPDX-License-Identifier: MIT
/*
 * Prepare the production routing artifacts for one component package.
 *
 * Two modes, so the package manifest is exercised end to end rather than
 * assembled by hand:
 *
 *   measure  read the object, measure each entrypoint's exact load image with
 *            the loader's own closure extraction and image hashing, and write
 *            the package manifest JSON;
 *   emit     parse that manifest, bind it to those same records, and write the
 *            production import manifest plus the routing decision.
 *
 * `emit` refuses to run unless the manifest it parsed is the one `measure`
 * produced, because binding compares the recorded identity with the manifest's
 * and fails closed on any difference.
 */
#define _GNU_SOURCE
#include "ebpfos-elf.h"
#include "ebpfos-package.h"

#include <linux/bpf.h>
#include <linux/unistd.h>

#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *object_path;
static uint64_t object_id;
static uint64_t provider_type_id;
static uint64_t runtime_schema;
static uint64_t call_abi_id;
static uint64_t authority_ceiling;
static uint64_t effect_ceiling;
static uint32_t context_size = 304;
static uint32_t discriminator_offset = EBPFOS_PACKAGE_FRAME_METHOD_OFFSET;
static uint32_t discriminator_size = EBPFOS_PACKAGE_FRAME_METHOD_SIZE;
static uint8_t contract_digest[EBPFOS_PACKAGE_DIGEST_SIZE];
static uint8_t prototype_digest[EBPFOS_PACKAGE_DIGEST_SIZE];

struct entry_spec {
	char section[EBPFOS_PACKAGE_NAME_SIZE];
	char symbol[EBPFOS_PACKAGE_NAME_SIZE];
	uint64_t role_type;
	uint32_t method;
	struct ebpfos_package_load_record record;
};

static struct entry_spec entries[EBPFOS_PACKAGE_MAX_ENTRIES];
static size_t entry_count;

static int hex_nibble(char c)
{
	if (c >= '0' && c <= '9')
		return c - '0';
	if (c >= 'a' && c <= 'f')
		return c - 'a' + 10;
	if (c >= 'A' && c <= 'F')
		return c - 'A' + 10;
	return -1;
}

static int parse_digest(const char *text, uint8_t digest[32])
{
	size_t index;

	if (!text || strlen(text) != 64)
		return -1;
	for (index = 0; index < 32; index++) {
		int high = hex_nibble(text[index * 2]);
		int low = hex_nibble(text[index * 2 + 1]);

		if (high < 0 || low < 0)
			return -1;
		digest[index] = (uint8_t)((high << 4) | low);
	}
	return 0;
}

static int parse_u64(const char *text, uint64_t *value)
{
	char *end = NULL;
	unsigned long long parsed;

	errno = 0;
	parsed = strtoull(text, &end, 0);
	if (errno || !end || *end || end == text)
		return -1;
	*value = (uint64_t)parsed;
	return 0;
}

static int read_file(const char *path, void *buffer, size_t capacity,
		     size_t *size)
{
	FILE *file;
	long end;
	size_t total;

	if (!buffer || !capacity) {
		/* Size probe, used before allocating the object. */
		file = fopen(path, "rb");
		if (!file)
			return -1;
		if (fseek(file, 0, SEEK_END) || (end = ftell(file)) < 0) {
			fclose(file);
			return -1;
		}
		fclose(file);
		*size = (size_t)end;
		return 0;
	}
	file = fopen(path, "rb");
	if (!file)
		return -1;
	total = fread(buffer, 1, capacity, file);
	if (!feof(file)) {
		fclose(file);
		return -1;
	}
	fclose(file);
	*size = total;
	return 0;
}

static int write_file(const char *path, const void *buffer, size_t size)
{
	FILE *file = fopen(path, "wb");

	if (!file)
		return -1;
	if (fwrite(buffer, 1, size, file) != size) {
		fclose(file);
		return -1;
	}
	return fclose(file);
}

static void print_digest(FILE *out, const uint8_t digest[32])
{
	size_t index;

	for (index = 0; index < 32; index++)
		fprintf(out, "%02x", digest[index]);
}

/*
 * Measure one entrypoint exactly as the loader will: build the same
 * BPF_PROG_LOAD image, closure included, and hash it the way
 * bpf_prog_calc_tag() does.  This reuses the loader's own builder so the
 * manifest cannot measure a different image than the one that gets loaded.
 */
static int measure_entry(struct entry_spec *spec)
{
	struct bpf_insn *image = NULL;
	size_t count = 0;
	void *snapshot;
	size_t snapshot_size = 0;

	if (read_file(object_path, NULL, 0, &snapshot_size))
		return -1;
	{
		FILE *file = fopen(object_path, "rb");
		long end;

		if (!file)
			return -1;
		if (fseek(file, 0, SEEK_END) || (end = ftell(file)) <= 0 ||
		    fseek(file, 0, SEEK_SET)) {
			fclose(file);
			return -1;
		}
		snapshot_size = (size_t)end;
		snapshot = malloc(snapshot_size);
		if (!snapshot) {
			fclose(file);
			return -1;
		}
		if (fread(snapshot, 1, snapshot_size, file) != snapshot_size) {
			fclose(file);
			free(snapshot);
			return -1;
		}
		fclose(file);
	}
	{
		const struct ebpfos_program_load_opts opts = {
			.prog_type = BPF_PROG_TYPE_SYSCALL,
			.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
			.map_fd = -1,
		};

		if (ebpfos_build_program_image(snapshot, snapshot_size,
					       object_path, spec->section, &opts,
					       &image, &count)) {
			free(snapshot);
			return -1;
		}
	}
	free(snapshot);
	spec->record.section = spec->section;
	spec->record.instructions = (uint32_t)count;
	if (ebpfos_measure_load_image(image, count,
				      spec->record.load_image_sha256)) {
		free(image);
		return -1;
	}
	free(image);
	return 0;
}

static int write_manifest(const char *path)
{
	FILE *out = fopen(path, "w");
	size_t index;

	if (!out)
		return -1;
	fprintf(out,
		"{\"format_version\":1,\"component\":\"dispatch\","
		"\"contract_sha256\":\"");
	print_digest(out, contract_digest);
	fprintf(out, "\",\"entrypoints\":[");
	for (index = 0; index < entry_count; index++) {
		const struct entry_spec *spec = &entries[index];

		fprintf(out,
			"%s{\"section\":\"%s\",\"symbol\":\"%s\","
			"\"role_type\":%llu,\"methods\":[%u],"
			"\"load_image_sha256\":\"",
			index ? "," : "", spec->section, spec->symbol,
			(unsigned long long)spec->role_type, spec->method);
		print_digest(out, spec->record.load_image_sha256);
		fprintf(out, "\",\"instructions\":%u}",
			spec->record.instructions);
	}
	fprintf(out, "]}\n");
	return fclose(out);
}

static int run_emit(const char *manifest_path, const char *import_out,
		    const char *routes_out)
{
	static uint8_t text[EBPFOS_PACKAGE_MAX_BYTES];
	static uint8_t import_bytes[EBPFOS_PACKAGE_IMPORT_MANIFEST_SIZE];
	struct ebpfos_package package;
	struct ebpfos_package_provider provider;
	struct ebpfos_package_load_record records[EBPFOS_PACKAGE_MAX_ENTRIES];
	size_t text_size = 0;
	size_t written = 0;
	size_t index;
	FILE *routes;

	memset(&provider, 0, sizeof(provider));
	memset(records, 0, sizeof(records));
	provider.provider_type_id = provider_type_id;
	provider.runtime_schema = runtime_schema;
	provider.call_abi_id = call_abi_id;
	provider.authority_ceiling = authority_ceiling;
	provider.effect_ceiling = effect_ceiling;
	provider.context_size = context_size;
	provider.discriminator_offset = discriminator_offset;
	provider.discriminator_size = discriminator_size;
	memcpy(provider.contract_digest, contract_digest, 32);
	memcpy(provider.prototype_digest, prototype_digest, 32);

	if (read_file(manifest_path, text, sizeof(text), &text_size))
		goto bad;
	if (ebpfos_package_parse((const char *)text, text_size, &package)) {
		fprintf(stderr, "package manifest rejected errno=%d\n", errno);
		return 1;
	}
	if (package.entry_count != entry_count) {
		fprintf(stderr, "entry count %zu != %zu\n",
			package.entry_count, entry_count);
		goto bad;
	}
	for (index = 0; index < entry_count; index++) {
		records[index] = entries[index].record;
		/* the manifest must name the code the object really contains */
		if (strcmp(package.entries[index].section,
			   entries[index].section) ||
		    package.entries[index].role_type !=
			    entries[index].role_type) {
			fprintf(stderr,
				"entry %zu identity mismatch: %s/%llu vs %s/%llu\n",
				index, package.entries[index].section,
				(unsigned long long)package.entries[index].role_type,
				entries[index].section,
				(unsigned long long)entries[index].role_type);
			goto bad;
		}
	}
	if (ebpfos_package_bind(&package, records, entry_count)) {
		fprintf(stderr,
			"package bind rejected errno=%d (record insns=%u manifest=%u)\n",
			errno, records[0].instructions,
			package.entries[0].instructions);
		return 1;
	}
	if (ebpfos_package_import_manifest(&package, object_id, &provider,
					   import_bytes, sizeof(import_bytes),
					   &written)) {
		fprintf(stderr, "import manifest rejected errno=%d\n", errno);
		return 1;
	}
	if (write_file(import_out, import_bytes, written))
		goto bad;
	routes = fopen(routes_out, "w");
	if (!routes)
		goto bad;
	for (index = 0; index < package.entry_count; index++) {
		const struct ebpfos_package_entry *entry =
			&package.entries[index];
		size_t position;

		for (position = 0; position < entry->method_count; position++)
			fprintf(routes, "%llu %u %s\n",
				(unsigned long long)entry->role_type,
				entry->methods[position], entry->section);
	}
	if (fclose(routes))
		goto bad;
	printf("PACKAGE_EMIT_PASS entrypoints=%zu imports_bytes=%zu\n",
	       package.entry_count, written);
	return 0;

bad:
	fprintf(stderr, "emit failed errno=%d\n", errno);
	return 2;
}

/*
 * Both modes take the same eight object-level inputs first, so a manifest can
 * never describe a different package than the one that was measured:
 *
 *   OBJECT OBJECT_ID PROVIDER_TYPE SCHEMA CALL_ABI CONTRACT PROTOTYPE CEILING
 *
 * then one trailing input file that differs per mode.
 */
static int parse_common(int argc, char **argv)
{
	if (argc < 11)
		return -1;
	object_path = argv[2];
	if (parse_u64(argv[3], &object_id) || !object_id ||
	    parse_u64(argv[4], &provider_type_id) || !provider_type_id ||
	    parse_u64(argv[5], &runtime_schema) || !runtime_schema ||
	    parse_u64(argv[6], &call_abi_id) || !call_abi_id ||
	    parse_digest(argv[7], contract_digest) ||
	    parse_digest(argv[8], prototype_digest) ||
	    parse_u64(argv[9], &authority_ceiling) || !authority_ceiling ||
	    parse_u64(argv[10], &effect_ceiling))
		return -1;
	return 0;
}

/*
 * Measure one non-component program (the caller or the publisher) with the same
 * loader builder, resolving its declared map and kfunc relocations, and print
 * SECTION INSTRUCTIONS DIGEST.  The descriptor's exact_insn_count and
 * load_image_sha256 must be these values, because the kernel re-measures the
 * loaded image and compares.
 */
static int run_identity(const char *section, const char *map_symbol,
			const char *kfunc_symbol, uint64_t kfunc_btf_id,
			uint64_t flags)
{
	struct ebpfos_program_load_opts opts;
	struct ebpfos_kfunc_relocation kfunc;
	struct bpf_insn *image = NULL;
	void *snapshot;
	size_t snapshot_size = 0;
	size_t count = 0;
	uint8_t digest[EBPFOS_PACKAGE_DIGEST_SIZE];
	size_t index;

	memset(&opts, 0, sizeof(opts));
	opts.prog_type = BPF_PROG_TYPE_SYSCALL;
	opts.prog_flags = (uint32_t)flags;
	opts.map_fd = -1;
	if (map_symbol && *map_symbol) {
		opts.map_symbol = map_symbol;
		opts.map_fd = 5;
	}
	if (kfunc_symbol && *kfunc_symbol) {
		if (!kfunc_btf_id)
			return -1;
		kfunc.symbol = kfunc_symbol;
		kfunc.btf_id = (uint32_t)kfunc_btf_id;
		kfunc.call_type = EBPFOS_BPF_RELOC_KFUNC;
		opts.kfuncs = &kfunc;
		opts.kfunc_count = 1;
	}
	if (read_file(object_path, NULL, 0, &snapshot_size))
		return -1;
	{
		FILE *file = fopen(object_path, "rb");
		long end;

		if (!file)
			return -1;
		if (fseek(file, 0, SEEK_END) || (end = ftell(file)) <= 0 ||
		    fseek(file, 0, SEEK_SET)) {
			fclose(file);
			return -1;
		}
		snapshot_size = (size_t)end;
		snapshot = malloc(snapshot_size);
		if (!snapshot) {
			fclose(file);
			return -1;
		}
		if (fread(snapshot, 1, snapshot_size, file) != snapshot_size) {
			fclose(file);
			free(snapshot);
			return -1;
		}
		fclose(file);
	}
	if (ebpfos_build_program_image(snapshot, snapshot_size, object_path,
				       section, &opts, &image, &count)) {
		fprintf(stderr, "identity: cannot build %s\n", section);
		free(snapshot);
		return -1;
	}
	free(snapshot);
	if (ebpfos_measure_load_image(image, count, digest)) {
		free(image);
		return -1;
	}
	free(image);
	printf("%s %zu ", section, count);
	for (index = 0; index < EBPFOS_PACKAGE_DIGEST_SIZE; index++)
		printf("%02x", digest[index]);
	printf("\n");
	return 0;
}

/* One line per entrypoint: SECTION SYMBOL ROLE_TYPE METHOD. */
static int read_entry_specs(const char *path)
{
	static char text[4096];
	size_t size = 0;
	char *line, *save = NULL;

	if (read_file(path, text, sizeof(text) - 1, &size))
		return -1;
	text[size] = '\0';
	for (line = strtok_r(text, "\n", &save); line;
	     line = strtok_r(NULL, "\n", &save)) {
		struct entry_spec *spec;
		char section[EBPFOS_PACKAGE_NAME_SIZE];
		char symbol[EBPFOS_PACKAGE_NAME_SIZE];
		char role_text[32], method_text[32];
		uint64_t role, method;

		if (entry_count == EBPFOS_PACKAGE_MAX_ENTRIES)
			return -1;
		if (sscanf(line, "%63s %63s %31s %31s", section, symbol,
			   role_text, method_text) != 4)
			return -1;
		if (parse_u64(role_text, &role) || !role ||
		    parse_u64(method_text, &method) || !method ||
		    method > UINT32_MAX)
			return -1;
		spec = &entries[entry_count];
		memset(spec, 0, sizeof(*spec));
		snprintf(spec->section, EBPFOS_PACKAGE_NAME_SIZE, "%s", section);
		snprintf(spec->symbol, EBPFOS_PACKAGE_NAME_SIZE, "%s", symbol);
		spec->role_type = role;
		spec->method = (uint32_t)method;
		if (measure_entry(spec)) {
			fprintf(stderr, "cannot measure %s\n", section);
			return -1;
		}
		entry_count++;
	}
	return entry_count ? 0 : -1;
}

int main(int argc, char **argv)
{
	const char *mode;

	if (argc < 2)
		goto usage;
	mode = argv[1];
	if (parse_common(argc, argv))
		goto usage;
	if (!strcmp(mode, "measure")) {
		/* measure ... MANIFEST_OUT SPECS_FILE */
		if (argc != 13)
			goto usage;
		if (read_entry_specs(argv[12]) || write_manifest(argv[11]))
			goto usage;
		printf("PACKAGE_MEASURE_PASS entrypoints=%zu\n", entry_count);
		return 0;
	}
	if (!strcmp(mode, "identity")) {
		/*
		 * identity ... SECTION MAP_SYMBOL KFUNC_SYMBOL KFUNC_BTF_ID FLAGS
		 *
		 * An empty symbol means "no such relocation", so one mode serves the
		 * caller (map + kfunc) and the publisher (map + kfunc) alike.
		 */
		const char *section, *map_symbol, *kfunc_symbol;
		uint64_t btf_id = 0, flags = 0;

		if (argc != 16)
			goto usage;
		section = argv[11];
		map_symbol = argv[12];
		kfunc_symbol = argv[13];
		if (parse_u64(argv[14], &btf_id) || parse_u64(argv[15], &flags))
			goto usage;
		if (run_identity(section, map_symbol[0] ? map_symbol : NULL,
				 kfunc_symbol[0] ? kfunc_symbol : NULL,
				 btf_id, flags))
			return 2;
		return 0;
	}
	if (!strcmp(mode, "emit")) {
		/*
		 * emit ... ROUTES_OUT IMPORT_OUT MANIFEST_IN [SPECS_FILE]
		 *
		 * The specs are re-measured here from the same object, so binding
		 * compares the manifest against a fresh build of the very images
		 * that will be loaded rather than against a cached value.
		 */
		if (argc != 14 && argc != 15)
			goto usage;
		if (read_entry_specs(argc == 15 ? argv[14] : argv[13]))
			goto usage;
		return run_emit(argv[13], argv[12], argv[11]);
	}
usage:
	fprintf(stderr,
		"usage: %s measure OBJECT OBJECT_ID PROVIDER_TYPE SCHEMA "
		"CALL_ABI CONTRACT PROTOTYPE AUTHORITY EFFECT MANIFEST_OUT "
		"SPECS_FILE\n"
		"       %s emit    OBJECT OBJECT_ID PROVIDER_TYPE SCHEMA "
		"CALL_ABI CONTRACT PROTOTYPE AUTHORITY EFFECT ROUTES_OUT "
		"IMPORT_OUT MANIFEST_IN SPECS_FILE\n"
		"       %s identity OBJECT OBJECT_ID PROVIDER_TYPE SCHEMA "
		"CALL_ABI CONTRACT PROTOTYPE AUTHORITY EFFECT SECTION "
		"MAP_SYMBOL KFUNC_SYMBOL KFUNC_BTF_ID FLAGS\n",
		argv[0], argv[0], argv[0]);
	return 2;
}
