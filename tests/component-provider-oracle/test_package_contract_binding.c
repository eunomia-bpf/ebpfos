// SPDX-License-Identifier: MIT
/* Binding a real parsed package to the contract's published provider set.
 *
 * The manifests here are parsed by cmd/ebpfos-package.c's own parser, so the
 * `struct ebpfos_package` under test is the one the stage will hold, not a
 * hand-filled struct.  The contract's provider set comes from the donor
 * generator's own emitters.
 *
 * The stage's binding is compiled from its own source with its entry point
 * renamed, so the shipping code path answers.
 */
#define main ebpfos_selfhost_stage_main
#include "ebpfos-selfhost-stage.c"
#undef main

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned failures;

/* A manifest publishing `count` roles, ascending from the contract's first. */
static int manifest_for(char *text, size_t capacity, size_t count,
			const uint64_t *roles)
{
	size_t used = 0;
	int written;
	size_t index;

	written = snprintf(text, capacity,
			   "{\"format_version\":1,\"component\":\"successor\","
			   "\"contract_sha256\":\"%064x\",\"entrypoints\":[",
			   1);
	if (written < 0 || (size_t)written >= capacity)
		return -1;
	used = (size_t)written;
	for (index = 0; index < count; index++) {
		written = snprintf(text + used, capacity - used,
				   "%s{\"section\":\"role%zu\","
				   "\"symbol\":\"entry%zu\","
				   "\"role_type\":%llu,\"methods\":[%zu],"
				   "\"load_image_sha256\":\"%064zx\","
				   "\"instructions\":%zu}",
				   index ? "," : "", index, index,
				   (unsigned long long)roles[index], index + 1,
				   index + 1, index + 8);
		if (written < 0 || (size_t)written >= capacity - used)
			return -1;
		used += (size_t)written;
	}
	written = snprintf(text + used, capacity - used, "]}");
	if (written < 0 || (size_t)written >= capacity - used)
		return -1;
	return (int)(used + (size_t)written);
}

static void expect(const char *what, size_t count, const uint64_t *roles,
		   int wanted)
{
	static char text[8192];
	struct ebpfos_package package;
	int bytes = manifest_for(text, sizeof(text), count, roles);
	int seen;

	if (bytes < 0) {
		fprintf(stderr, "FAIL %s: manifest did not fit\n", what);
		failures++;
		return;
	}
	if (ebpfos_package_parse(text, (size_t)bytes, &package)) {
		fprintf(stderr, "FAIL %s: the real parser refused the manifest "
			"(errno=%d)\n", what, errno);
		failures++;
		return;
	}
	seen = bind_package_to_contract(&package);
	if (seen != wanted) {
		fprintf(stderr, "FAIL %s: bind=%d wanted=%d\n", what, seen,
			wanted);
		failures++;
	}
}

int main(void)
{
	const unsigned providers = EBPFOS_SUCCESSOR_CONTINUATION_PROVIDERS;
	uint64_t roles[8];
	unsigned index;

	if (providers > sizeof(roles) / sizeof(roles[0])) {
		fprintf(stderr, "contract publishes more roles than this test "
			"carries\n");
		return 2;
	}
	for (index = 0; index < providers; index++)
		roles[index] = ebpfos_successor_continuation_role_types[index];

	/* The package publishes exactly the contract's roles, in order. */
	expect("package matches the contract", providers, roles, 0);

	/* One fewer provider than the contract publishes. */
	if (providers > 1)
		expect("too few providers", providers - 1, roles, -1);

	/* A role the contract does not publish. */
	roles[providers - 1] ^= 0x4000;
	expect("unpublished role", providers, roles, -1);
	roles[providers - 1] ^= 0x4000;

	/* Roles present but out of the published order. */
	if (providers > 1) {
		uint64_t first = roles[0];

		roles[0] = roles[providers - 1];
		roles[providers - 1] = first;
		expect("roles out of order", providers, roles, -1);
		roles[providers - 1] = roles[0];
		roles[0] = first;
	}

	/* A null package is not a package. */
	if (bind_package_to_contract(NULL) != -1) {
		fprintf(stderr, "FAIL null package was bound\n");
		failures++;
	}

	if (failures) {
		fprintf(stderr, "%u package binding checks failed\n", failures);
		return 1;
	}
	printf("EBPFOS_PACKAGE_CONTRACT_BINDING_PASS providers=%u\n", providers);
	return 0;
}
