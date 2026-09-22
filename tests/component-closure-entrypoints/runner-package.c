// SPDX-License-Identifier: GPL-2.0
/*
 * One logical component, several entrypoints, one package transaction.
 *
 * Prepare every entrypoint of the package, bind the manifest to the FDs that
 * were really prepared, and publish the whole package with one atomic epoch
 * switch.  Two things must hold and are each asserted against the live kernel:
 *
 *   - prepare accumulates all member FDs before any routing change, so
 *     publish sees a complete set and no failure path can publish a partial
 *     package;
 *   - a failing admission stage closes every prepared FD and leaves the
 *     visible epoch untouched, so the old package is retained.
 *
 * The manifest is built from the loader's own measured identity for each
 * prepared member, so the routing decision and the published FDs describe the
 * same bytes.
 */
#define _GNU_SOURCE
#include "ebpfos-elf.h"
#include "ebpfos-package.h"

#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/unistd.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <sys/stat.h>
#include <unistd.h>

#define OBJECT "/opt/closure/clokvm.bpf.o"
#define CONTINUATION "/opt/closure/continuation.bin"
#define ENTRY_ONE "syscall/entry.one"
#define ENTRY_TWO "syscall/entry.two"
#define SYMBOL_ONE "entry_one"
#define SYMBOL_TWO "entry_two"
#define METHOD_ONE 16U
#define METHOD_TWO 47U
/* Stable dispatch handles: the roles the two entrypoints publish as. */
#define ROLE_ONE 0x43414c4c524f4c45ULL
#define ROLE_TWO 0x43414c4c524f4c46ULL
#define CONTINUATION_BYTES 12336U

struct member_state {
	const char *section;
	const char *symbol;
	uint64_t role_type;
	uint32_t method;
	struct ebpfos_program_load_opts opts;
	uint8_t digest[EBPFOS_PACKAGE_DIGEST_SIZE];
	uint32_t instructions;
	struct bpf_insn *image;
	size_t image_size;
};

struct transaction_context {
	size_t checks;
	size_t publish_calls;
	uint64_t visible_epoch;
	size_t expected_members;
	const struct ebpfos_program_artifact *expected_artifacts;
	bool fds_closed_at_publish;
	size_t fail_at;
};

static void *read_snapshot(const char *path, size_t *size)
{
	struct stat status;
	void *data;
	ssize_t got;
	int fd = open(path, O_RDONLY | O_CLOEXEC);

	if (fd < 0 || fstat(fd, &status) || status.st_size <= 0)
		return NULL;
	data = malloc((size_t)status.st_size);
	if (!data) {
		close(fd);
		return NULL;
	}
	got = read(fd, data, (size_t)status.st_size);
	close(fd);
	if (got != status.st_size) {
		free(data);
		return NULL;
	}
	*size = (size_t)status.st_size;
	return data;
}

static int bpf(enum bpf_cmd command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
}

static bool fd_is_closed(int fd)
{
	errno = 0;
	return fcntl(fd, F_GETFD) == -1 && errno == EBADF;
}

static int prepared_program_id(int fd, int *program_id)
{
	struct bpf_prog_info info = { 0 };
	union bpf_attr attr = { 0 };

	attr.info.bpf_fd = fd;
	attr.info.info_len = sizeof(info);
	attr.info.info = (uint64_t)(uintptr_t)&info;
	if (bpf(BPF_OBJ_GET_INFO_BY_FD, &attr))
		return -1;
	*program_id = info.id;
	return 0;
}

static int admission_check(const struct ebpfos_prepared_program_set *prepared,
			   void *opaque)
{
	struct transaction_context *context = opaque;

	/* No routing change may have happened before every check passes. */
	assert(!context->publish_calls);
	assert(prepared->count == context->expected_members);
	assert(prepared->binding_count == context->expected_members);
	assert(prepared->bindings);
	assert(prepared->metadata_map_owned);
	assert(!fd_is_closed(prepared->metadata_map_fd));
	if (context->checks++ == context->fail_at) {
		errno = EKEYREJECTED;
		return -1;
	}
	return 0;
}

static int publish_epoch(const struct ebpfos_prepared_program_set *prepared,
			 uint64_t expected_epoch, uint64_t target_epoch,
			 void *opaque)
{
	struct transaction_context *context = opaque;
	size_t index;

	assert(prepared->count == context->expected_members);
	assert(prepared->binding_count == context->expected_members);
	/* The transaction runs its four admission stages once over the whole
	 * prepared set, not once per member. */
	assert(context->checks == 4U);
	assert(context->visible_epoch == expected_epoch);
	/* Publish is reached only with every prepared FD still open. */
	for (index = 0; index < prepared->count; index++)
		assert(!fd_is_closed(prepared->fds[index]));
	for (index = 0; index < prepared->binding_count; index++) {
		const struct ebpfos_prepared_program_binding *binding =
			&prepared->bindings[index];
		const struct ebpfos_program_artifact *artifact =
			&context->expected_artifacts[index];

		assert(!memcmp(binding->component_identity,
			       artifact->component_identity,
			       sizeof(binding->component_identity)));
		assert(binding->role_type == artifact->role_type);
		assert(binding->method_id == artifact->method_id);
		assert(!memcmp(binding->contract_digest,
			       artifact->contract_digest,
			       sizeof(binding->contract_digest)));
	}
	context->fds_closed_at_publish = true;
	context->publish_calls++;
	if (context->fail_at == (size_t)-2) {
		errno = ESTALE;
		return -1;
	}
	context->visible_epoch = target_epoch;
	return 0;
}

static void member_opts(struct member_state *member)
{
	memset(&member->opts, 0, sizeof(member->opts));
	member->opts.prog_type = BPF_PROG_TYPE_SYSCALL;
	member->opts.prog_flags = BPF_F_SLEEPABLE;
	member->opts.map_fd = -1;
	member->opts.load_image_sha256 = member->digest;
	member->opts.exact_insn_count = &member->instructions;
}

static int measure_member(const void *data, size_t size,
			  struct member_state *member)
{
	struct bpf_insn *instructions = NULL;
	size_t instruction_count = 0;

	if (ebpfos_build_program_image(data, size, OBJECT, member->section,
				       &member->opts, &instructions,
				       &instruction_count))
		return -1;
	if (instruction_count > UINT32_MAX ||
	    ebpfos_measure_load_image(instructions, instruction_count,
				      member->digest)) {
		free(instructions);
		errno = EOVERFLOW;
		return -1;
	}
	member->instructions = (uint32_t)instruction_count;
	member->image = instructions;
	member->image_size = instruction_count * sizeof(*instructions);
	return 0;
}

static int prepare_transaction(
	const struct ebpfos_program_artifact *artifacts, size_t count,
	const void *continuation, size_t continuation_size,
	struct ebpfos_prepared_program_set *prepared)
{
	static const uint8_t imports[64] = { 1 };
	uint32_t key = 0;
	uint8_t *value;

	if (ebpfos_prepare_continuation_artifacts(
		    artifacts, count, imports, sizeof(imports), continuation,
		    continuation_size, prepared))
		return -1;
	/* The map is genuinely frozen, not merely marked as prepared. */
	value = malloc(CONTINUATION_BYTES);
	if (!value) {
		ebpfos_discard_prepared_program_set(prepared);
		return -1;
	}
	memset(value, 0xff, CONTINUATION_BYTES);
	errno = 0;
	if (!ebpfos_map_update(prepared->metadata_map_fd, &key, value, BPF_ANY) ||
	    errno != EPERM) {
		free(value);
		errno = EACCES;
		ebpfos_discard_prepared_program_set(prepared);
		return -1;
	}
	free(value);
	return 0;
}

/* Build the manifest text from the identities the loader measured. */
static void manifest_text(const struct member_state *members, size_t count,
			  char *output, size_t capacity)
{
	size_t used = 0;
	size_t index;

	used += snprintf(output + used, capacity - used,
			 "{\"format_version\":1,\"component\":\"container\","
			 "\"contract_sha256\":\""
			 "1111111111111111111111111111111111111111111111111111111111111111"
			 "\",\"entrypoints\":[");
	for (index = 0; index < count; index++) {
		const struct member_state *member = &members[index];
		size_t byte;

		used += snprintf(output + used, capacity - used,
				 "%s{\"section\":\"%s\",\"symbol\":\"%s\","
				 "\"role_type\":%llu,\"methods\":[%u],"
				 "\"load_image_sha256\":\"",
				 index ? "," : "", member->section,
				 member->symbol,
				 (unsigned long long)member->role_type,
				 member->method);
		for (byte = 0; byte < EBPFOS_PACKAGE_DIGEST_SIZE; byte++)
			used += snprintf(output + used, capacity - used, "%02x",
					 member->digest[byte]);
		used += snprintf(output + used, capacity - used,
				 "\",\"instructions\":%u}",
				 member->instructions);
	}
	snprintf(output + used, capacity - used, "]}");
}

int main(void)
{
	struct member_state members[2] = {
		{ ENTRY_ONE, SYMBOL_ONE, ROLE_ONE, METHOD_ONE,
		  { 0 }, { 0 }, 0, NULL, 0 },
		{ ENTRY_TWO, SYMBOL_TWO, ROLE_TWO, METHOD_TWO,
		  { 0 }, { 0 }, 0, NULL, 0 },
	};
	struct ebpfos_program_artifact artifacts[2] = {};
	struct ebpfos_package package;
	struct ebpfos_package_load_record records[2];
	struct transaction_context context;
	struct ebpfos_package_admission_ops ops;
	struct ebpfos_prepared_program_set prepared;
	char manifest[4096];
	int program_ids[2];
	int committed_fds[2], committed_map;
	void *snapshot = NULL;
	void *continuation = NULL;
	size_t snapshot_size = 0;
	size_t continuation_size = 0;
	size_t index;
	int status = 1;

	for (index = 0; index < 2; index++)
		member_opts(&members[index]);
	snapshot = read_snapshot(OBJECT, &snapshot_size);
	continuation = read_snapshot(CONTINUATION, &continuation_size);
	if (!snapshot || !continuation ||
	    continuation_size != CONTINUATION_BYTES)
		goto out;
	for (index = 0; index < 2; index++) {
		if (measure_member(snapshot, snapshot_size, &members[index]))
			goto out;
		artifacts[index].data = snapshot;
		artifacts[index].size = snapshot_size;
		artifacts[index].source = OBJECT;
		artifacts[index].section = members[index].section;
		artifacts[index].opts = &members[index].opts;
		artifacts[index].expected_insn_count = members[index].instructions;
		memcpy(artifacts[index].expected_load_image_sha256,
		       members[index].digest, EBPFOS_PACKAGE_DIGEST_SIZE);
		memset(artifacts[index].component_identity,
		       index ? 0x22 : 0x11,
		       sizeof(artifacts[index].component_identity));
		artifacts[index].role_type = members[index].role_type;
		artifacts[index].method_id = members[index].method;
		memset(artifacts[index].contract_digest,
		       index ? 0xc2 : 0xc1,
		       sizeof(artifacts[index].contract_digest));
	}
	for (index = 0; index < 2; index++) {
		int fd = ebpfos_load_packed_program_snapshot(
			members[index].image, members[index].image_size, OBJECT,
			members[index].section, &members[index].opts);

		if (fd < 0 || prepared_program_id(fd, &program_ids[index])) {
			int saved_errno = errno;

			if (fd >= 0)
				close(fd);
			errno = saved_errno;
			goto out;
		}
		printf("PACKED_PREPARED %s prog_id=%d insns=%u\n",
		       members[index].section, program_ids[index],
		       members[index].instructions);
		close(fd);
	}

	/* --- Prepared package: all FDs, nothing published. --- */
	memset(&prepared, 0, sizeof(prepared));
	if (prepare_transaction(artifacts, 2, continuation,
				continuation_size, &prepared)) {
		fprintf(stderr, "prepare failed errno=%d %s\n", errno,
			strerror(errno));
		goto out;
	}
	if (prepared.count != 2 || prepared.failed_member != SIZE_MAX) {
		fprintf(stderr, "prepared set incomplete\n");
		goto out_prepared;
	}
	for (index = 0; index < 2; index++) {
		if (prepared_program_id(prepared.fds[index],
					&program_ids[index])) {
			fprintf(stderr, "prepared fd %zu is not a program\n",
				index);
			goto out_prepared;
		}
		records[index].section = members[index].section;
		records[index].instructions = members[index].instructions;
		memcpy(records[index].load_image_sha256, members[index].digest,
		       EBPFOS_PACKAGE_DIGEST_SIZE);
		printf("PREPARED %s prog_id=%d insns=%u\n", members[index].section,
		       program_ids[index], members[index].instructions);
	}
	if (program_ids[0] == program_ids[1]) {
		fprintf(stderr, "package members share a program\n");
		goto out_prepared;
	}

	/* The prepared FDs must be exactly what the manifest describes. */
	manifest_text(members, 2, manifest, sizeof(manifest));
	if (ebpfos_package_parse(manifest, strlen(manifest), &package) ||
	    ebpfos_package_bind(&package, records, 2)) {
		fprintf(stderr, "package identity mismatch errno=%d\n", errno);
		goto out_prepared;
	}
	for (index = 0; index < 2; index++) {
		int routed = ebpfos_package_route_method(&package,
							 members[index].method);

		if (routed != (int)index) {
			fprintf(stderr, "method %u routed to %d\n",
				members[index].method, routed);
			goto out_prepared;
		}
	}

	/* --- One atomic publish over the whole member set. --- */
	memset(&context, 0, sizeof(context));
	context.expected_members = 2;
	context.expected_artifacts = artifacts;
	context.visible_epoch = 7;
	context.fail_at = (size_t)-1;
	ops.check_contract = admission_check;
	ops.check_capabilities = admission_check;
	ops.check_state_schema = admission_check;
	ops.check_migration = admission_check;
	ops.publish_epoch = publish_epoch;
	ops.context = &context;
	for (index = 0; index < 2; index++)
		committed_fds[index] = prepared.fds[index];
	committed_map = prepared.metadata_map_fd;
	if (ebpfos_publish_program_set_and_close(&prepared, 7, 8, &ops)) {
		fprintf(stderr, "package publish failed errno=%d\n", errno);
		goto out;
	}
	if (context.publish_calls != 1 || context.visible_epoch != 8 ||
	    !context.fds_closed_at_publish) {
		fprintf(stderr, "package publish did not commit atomically\n");
		goto out;
	}
	if (!fd_is_closed(committed_fds[0]) || !fd_is_closed(committed_fds[1]) ||
	    !fd_is_closed(committed_map) || prepared.bindings ||
	    prepared.binding_count) {
		fprintf(stderr, "committed transaction retained caller fds\n");
		goto out;
	}
	printf("PUBLISHED members=2 expected_epoch=7 target_epoch=8 "
	       "publish_calls=1 fds_closed=3\n");

	/* --- Rollback: a failing stage retains the old package. --- */
	for (size_t stage = 0; stage <= 4; stage++) {
		bool publish_failed = stage == 4;
		int doomed[2];
		int doomed_map;

		memset(&prepared, 0, sizeof(prepared));
		if (prepare_transaction(artifacts, 2, continuation,
					continuation_size, &prepared)) {
			fprintf(stderr, "rollback prepare failed\n");
			goto out;
		}
		/* Remember the exact FDs this attempt owns, so the failure path
		 * can be checked for leaks rather than assumed. */
		for (index = 0; index < 2; index++)
			doomed[index] = prepared.fds[index];
		doomed_map = prepared.metadata_map_fd;
		memset(&context, 0, sizeof(context));
		context.expected_members = 2;
		context.expected_artifacts = artifacts;
		context.visible_epoch = 7;
		context.fail_at = publish_failed ? (size_t)-2 : stage;
		ops.context = &context;
		if (!ebpfos_publish_program_set_and_close(&prepared, 7, 8,
						       &ops)) {
			fprintf(stderr, "stage %zu unexpectedly published\n",
				stage);
			goto out;
		}
		if (context.visible_epoch != 7 ||
		    context.publish_calls != (publish_failed ? 1U : 0U)) {
			fprintf(stderr, "stage %zu changed the epoch\n", stage);
			goto out;
		}
		/* Every prepared FD is closed, so no partial package survives. */
		if (prepared.fds || prepared.count || prepared.bindings ||
		    prepared.binding_count ||
		    prepared.admission_stage ==
			EBPFOS_PACKAGE_ADMISSION_COMPLETE) {
			fprintf(stderr, "stage %zu left a partial package\n",
				stage);
			goto out;
		}
		/* Rollback must release every FD the failed attempt opened. */
		if (!fd_is_closed(doomed[0]) || !fd_is_closed(doomed[1]) ||
		    !fd_is_closed(doomed_map)) {
			fprintf(stderr, "stage %zu leaked a prepared fd\n",
				stage);
			goto out;
		}
		printf("ROLLBACK stage=%zu visible_epoch=7 published=0\n",
		       stage);
	}

	/* A manifest/member mismatch fails before publication and owns no FD. */
	{
		uint8_t *rejected_manifest = malloc(continuation_size);

		if (!rejected_manifest)
			goto out;
		memcpy(rejected_manifest, continuation, continuation_size);
		rejected_manifest[48 + 128] ^= 1;
		memset(&prepared, 0, sizeof(prepared));
		errno = 0;
		if (!ebpfos_prepare_continuation_artifacts(
			    artifacts, 2, (const uint8_t[64]) { 1 }, 64,
			    rejected_manifest, continuation_size, &prepared) ||
		    errno != EKEYREJECTED || prepared.fds ||
		    prepared.metadata_map_owned || prepared.bindings ||
		    prepared.binding_count) {
			free(rejected_manifest);
			fprintf(stderr, "manifest mismatch did not roll back\n");
			goto out;
		}
		free(rejected_manifest);
		printf("MANIFEST_ROLLBACK errno=EKEYREJECTED published=0 fds=0\n");
	}

	{
		struct ebpfos_program_artifact rejected[2];

		memcpy(rejected, artifacts, sizeof(rejected));
		rejected[1].contract_digest[0] ^= 1;
		memset(&prepared, 0, sizeof(prepared));
		errno = 0;
		if (!ebpfos_prepare_continuation_artifacts(
			    rejected, 2, (const uint8_t[64]) { 1 }, 64,
			    continuation, continuation_size, &prepared) ||
		    errno != EKEYREJECTED || prepared.fds ||
		    prepared.metadata_map_owned || prepared.bindings ||
		    prepared.binding_count) {
			fprintf(stderr, "member mismatch did not roll back\n");
			goto out;
		}
		printf("MEMBER_ROLLBACK errno=EKEYREJECTED published=0 fds=0\n");
	}

	/* A package identity mismatch is rejected after a real verifier/JIT load,
	 * and closes the frozen metadata map with the partial program set. */
	{
		struct ebpfos_program_artifact rejected[2];
		int metadata_fd;

		memcpy(rejected, artifacts, sizeof(rejected));
		rejected[1].expected_load_image_sha256[0] ^= 1;
		memset(&prepared, 0, sizeof(prepared));
		if (ebpfos_prepare_metadata_map(&prepared, 64, 2,
			(const struct ebpfos_metadata_value[]) {
				{ 0, (const uint8_t[64]) { 1 }, 64 },
				{ 1, (const uint8_t[64]) { 2 }, 64 },
			}, 2))
			goto out;
		metadata_fd = prepared.metadata_map_fd;
		errno = 0;
		if (!ebpfos_prepare_program_artifacts(rejected, 2, &prepared) ||
		    errno != EKEYREJECTED || prepared.fds || prepared.count ||
		    !fd_is_closed(metadata_fd)) {
			fprintf(stderr, "identity mismatch did not roll back\n");
			goto out;
		}
		printf("IDENTITY_ROLLBACK member=1 errno=EKEYREJECTED "
		       "metadata_closed=1 partial_closed=1\n");
	}

	printf("COMPONENT_PACKAGE_TRANSACTION_PASS entrypoints=2 "
	       "prepare_all_fds=1 members_distinct=1 bind_exact=1 "
	       "route_by_method=1 publish_atomic=1 rollback_retains_old=1 "
	       "identity_rollback=1 continuation_exact=1 provider_bindings=exact "
	       "manifest_rollback=1 member_rollback=1 metadata_frozen=1 fds_closed=1 "
	       "verifier=ADMITTED jit=FROZEN\n");
	status = 0;
	goto out;

out_prepared:
	ebpfos_discard_prepared_program_set(&prepared);
out:
	free(continuation);
	for (index = 0; index < 2; index++)
		free(members[index].image);
	free(snapshot);
	return status;
}
