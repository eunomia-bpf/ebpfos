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

	/* The bound package describes the artifacts the transaction loads. */
	{
		static char text[8192];
		/* The program type is the loader's business; this check is
		 * about what names and authenticates the members, so any
		 * non-null options object serves.
		 */
		static const struct ebpfos_program_load_opts opts = { 0 };
		struct ebpfos_program_artifact artifacts[EBPFOS_PACKAGE_MAX_ENTRIES];
		struct ebpfos_package package;
		int bytes = manifest_for(text, sizeof(text), providers, roles);
		unsigned slot;

		if (bytes < 0 ||
		    ebpfos_package_parse(text, (size_t)bytes, &package)) {
			fprintf(stderr, "FAIL artifacts: manifest setup\n");
			return 1;
		}
		if (describe_package_artifacts(&package, &opts, artifacts,
					       EBPFOS_PACKAGE_MAX_ENTRIES)) {
			fprintf(stderr, "FAIL artifacts:describe refused a bound package\n");
			failures++;
		}
		for (slot = 0; slot < providers; slot++) {
			if (artifacts[slot].role_type !=
			    ebpfos_successor_continuation_role_types[slot] ||
			    artifacts[slot].method_id !=
			    (uint32_t)ebpfos_successor_continuation_method_ids[slot] ||
			    !artifacts[slot].expected_insn_count ||
			    memcmp(artifacts[slot].component_identity,
				   ebpfos_successor_continuation_components[slot],
				   32) ||
			    memcmp(artifacts[slot].contract_digest,
				   ebpfos_successor_continuation_contract_sha256,
				   32) ||
			    memcmp(artifacts[slot].expected_load_image_sha256,
				   package.entries[slot].load_image_sha256, 32)) {
				fprintf(stderr,
					"FAIL artifacts: slot %u disagrees with "
					"its package entry or contract\n", slot);
				failures++;
			}
		}
		/* describe_package_artifacts does not assume its caller bound
		 * the package first, so a set of the wrong size is refused on
		 * its own terms.
		 */
		if (providers > 1) {
			static char small[8192];
			struct ebpfos_package fewer;
			int short_bytes = manifest_for(small, sizeof(small),
						       providers - 1, roles);

			if (short_bytes < 0 ||
			    ebpfos_package_parse(small, (size_t)short_bytes,
						 &fewer)) {
				fprintf(stderr, "FAIL artifacts: short manifest "
					"setup\n");
				failures++;
			} else if (!describe_package_artifacts(
					   &fewer, &opts, artifacts,
					   EBPFOS_PACKAGE_MAX_ENTRIES)) {
				fprintf(stderr, "FAIL artifacts: an unbound "
					"package of the wrong size was "
					"described\n");
				failures++;
			}
		}

		/* A capacity smaller than the set is refused, not truncated. */
		if (!describe_package_artifacts(&package, &opts, artifacts,
						providers - 1)) {
			fprintf(stderr, "FAIL artifacts: truncated capacity "
				"was accepted\n");
			failures++;
		}
		if (!describe_package_artifacts(&package, NULL, artifacts,
						EBPFOS_PACKAGE_MAX_ENTRIES)) {
			fprintf(stderr, "FAIL artifacts: absent load options "
				"were accepted\n");
			failures++;
		}
	}

	/* Which epoch transition a package may publish. */
	{
		static char text[8192];
		struct ebpfos_package package;
		struct ebpfos_runtime_root_snapshot before;
		uint64_t expected_epoch, target_epoch;
		int bytes = manifest_for(text, sizeof(text), providers, roles);
		unsigned slot;

		if (bytes < 0 ||
		    ebpfos_package_parse(text, (size_t)bytes, &package)) {
			fprintf(stderr, "FAIL epoch: manifest setup\n");
			return 1;
		}

		/* An empty root is the initial publication. */
		memset(&before, 0, sizeof(before));
		if (plan_publication_epoch(&before, &package, &expected_epoch,
					   &target_epoch) ||
		    expected_epoch != 0 || target_epoch != 1) {
			fprintf(stderr, "FAIL epoch: empty root is not 0->1\n");
			failures++;
		}

		/* A root that already has an owner is refused, including one
		 * whose slot ids and count match this package: role numbers
		 * are not proof that this loader holds those live FDs.
		 */
		memset(&before, 0, sizeof(before));
		before.epoch = 7;
		before.slot_count = providers;
		for (slot = 0; slot < providers; slot++)
			before.slots[slot].slot_id =
				package.entries[slot].role_type;
		if (!plan_publication_epoch(&before, &package, &expected_epoch,
					    &target_epoch) || errno != EBUSY) {
			fprintf(stderr, "FAIL epoch: a root with a matching "
				"slot set was republished over\n");
			failures++;
		}

		/* An epoch without slots, and slots without an epoch, are both
		 * roots with an owner.
		 */
		before.slot_count = 0;
		if (!plan_publication_epoch(&before, &package, &expected_epoch,
					    &target_epoch) || errno != EBUSY) {
			fprintf(stderr, "FAIL epoch: an epoch without slots "
				"was published over\n");
			failures++;
		}
		before.epoch = 0;
		before.slot_count = providers;
		if (!plan_publication_epoch(&before, &package, &expected_epoch,
					    &target_epoch) || errno != EBUSY) {
			fprintf(stderr, "FAIL epoch: slots without an epoch "
				"were published over\n");
			failures++;
		}
	}

	/* Members are located by the section their entry declares. */
	{
		char path[512];
		char small[40];

		if (member_path(path, sizeof(path), "/opt/ebpfos", "role0") ||
		    strcmp(path,
			   "/opt/ebpfos/component-member-role0.bpf.bin")) {
			fprintf(stderr, "FAIL member_path: %s\n", path);
			failures++;
		}
		/* A section is one file in one directory. */
		if (!member_path(path, sizeof(path), "/opt/ebpfos",
				 "../../etc/passwd")) {
			fprintf(stderr, "FAIL member_path: a traversing "
				"section was resolved\n");
			failures++;
		}
		if (!member_path(path, sizeof(path), "/opt/ebpfos",
				 "sub/role")) {
			fprintf(stderr, "FAIL member_path: a section with a "
				"separator was resolved\n");
			failures++;
		}
		if (!member_path(path, sizeof(path), "/opt/ebpfos", ".hidden")) {
			fprintf(stderr, "FAIL member_path: a hidden section "
				"was resolved\n");
			failures++;
		}
		if (!member_path(path, sizeof(path), "/opt/ebpfos", "")) {
			fprintf(stderr, "FAIL member_path: an empty section "
				"was resolved\n");
			failures++;
		}
		/* A path that does not fit is refused, not truncated. */
		if (!member_path(small, sizeof(small), "/opt/ebpfos",
				 "a-very-long-section-name-that-will-not-fit")) {
			fprintf(stderr, "FAIL member_path: an overlong path "
				"was truncated\n");
			failures++;
		}
		/* Two different sections never name one file. */
		{
			char first[512], second[512];

			if (member_path(first, sizeof(first), "/opt/ebpfos",
					"roleA") ||
			    member_path(second, sizeof(second), "/opt/ebpfos",
					"roleB") ||
			    !strcmp(first, second)) {
				fprintf(stderr, "FAIL member_path: two "
					"sections share a file\n");
				failures++;
			}
		}
	}

	if (failures) {
		fprintf(stderr, "%u package binding checks failed\n", failures);
		return 1;
	}
	printf("EBPFOS_PACKAGE_CONTRACT_BINDING_PASS providers=%u\n", providers);
	return 0;
}
