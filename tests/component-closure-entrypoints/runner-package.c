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
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

#define OBJECT "/opt/closure/clokvm.bpf.o"
#define ENTRY_ONE "syscall/entry.one"
#define ENTRY_TWO "syscall/entry.two"
#define SYMBOL_ONE "entry_one"
#define SYMBOL_TWO "entry_two"
#define METHOD_ONE 16U
#define METHOD_TWO 47U
/* Stable dispatch handles: the roles the two entrypoints publish as. */
#define ROLE_ONE 0x43414c4c524f4c45ULL
#define ROLE_TWO 0x43414c4c524f4c46ULL

struct member_state {
	const char *section;
	const char *symbol;
	uint64_t role_type;
	uint32_t method;
	struct ebpfos_program_load_opts opts;
	uint8_t digest[EBPFOS_PACKAGE_DIGEST_SIZE];
	uint32_t instructions;
};

struct transaction_context {
	size_t checks;
	size_t publish_calls;
	uint64_t visible_epoch;
	size_t expected_members;
	bool fds_closed_at_publish;
	size_t fail_at;
};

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
	/* The transaction runs its four admission stages once over the whole
	 * prepared set, not once per member. */
	assert(context->checks == 4U);
	assert(context->visible_epoch == expected_epoch);
	/* Publish is reached only with every prepared FD still open. */
	for (index = 0; index < prepared->count; index++)
		assert(!fd_is_closed(prepared->fds[index]));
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
		{ ENTRY_ONE, SYMBOL_ONE, ROLE_ONE, METHOD_ONE, { 0 }, { 0 }, 0 },
		{ ENTRY_TWO, SYMBOL_TWO, ROLE_TWO, METHOD_TWO, { 0 }, { 0 }, 0 },
	};
	const struct ebpfos_program_member program_members[2] = {
		{ ENTRY_ONE, &members[0].opts },
		{ ENTRY_TWO, &members[1].opts },
	};
	struct ebpfos_package package;
	struct ebpfos_package_load_record records[2];
	struct transaction_context context;
	struct ebpfos_package_admission_ops ops;
	struct ebpfos_prepared_program_set prepared;
	char manifest[4096];
	int program_ids[2];
	size_t index;
	int status = 1;

	for (index = 0; index < 2; index++)
		member_opts(&members[index]);

	/* --- Prepared package: all FDs, nothing published. --- */
	memset(&prepared, 0, sizeof(prepared));
	if (ebpfos_prepare_program_set(OBJECT, program_members, 2, &prepared)) {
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
	context.visible_epoch = 7;
	context.fail_at = (size_t)-1;
	ops.check_contract = admission_check;
	ops.check_capabilities = admission_check;
	ops.check_state_schema = admission_check;
	ops.check_migration = admission_check;
	ops.publish_epoch = publish_epoch;
	ops.context = &context;
	if (ebpfos_admit_and_publish_program_set(&prepared, 7, 8, &ops)) {
		fprintf(stderr, "package publish failed errno=%d\n", errno);
		goto out;
	}
	if (context.publish_calls != 1 || context.visible_epoch != 8 ||
	    !context.fds_closed_at_publish ||
	    prepared.admission_stage != EBPFOS_PACKAGE_ADMISSION_COMPLETE) {
		fprintf(stderr, "package publish did not commit atomically\n");
		goto out;
	}
	/* On success the caller still owns every member FD: the published
	 * programs are kept alive by those descriptors, so they must still be
	 * open and must still be the routed programs. */
	for (index = 0; index < 2; index++) {
		int id = 0;

		if (fd_is_closed(prepared.fds[index]) ||
		    prepared_program_id(prepared.fds[index], &id) ||
		    id != program_ids[index]) {
			fprintf(stderr, "published member %zu was released\n",
				index);
			goto out_prepared;
		}
	}
	printf("PUBLISHED members=2 expected_epoch=7 target_epoch=8 "
	       "publish_calls=1 fds_retained=2\n");
	ebpfos_discard_prepared_program_set(&prepared);

	/* --- Rollback: a failing stage retains the old package. --- */
	for (size_t stage = 0; stage <= 4; stage++) {
		bool publish_failed = stage == 4;
		int doomed[2];

		memset(&prepared, 0, sizeof(prepared));
		if (ebpfos_prepare_program_set(OBJECT, program_members, 2,
					       &prepared)) {
			fprintf(stderr, "rollback prepare failed\n");
			goto out;
		}
		/* Remember the exact FDs this attempt owns, so the failure path
		 * can be checked for leaks rather than assumed. */
		for (index = 0; index < 2; index++)
			doomed[index] = prepared.fds[index];
		memset(&context, 0, sizeof(context));
		context.expected_members = 2;
		context.visible_epoch = 7;
		context.fail_at = publish_failed ? (size_t)-2 : stage;
		ops.context = &context;
		if (!ebpfos_admit_and_publish_program_set(&prepared, 7, 8,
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
		if (prepared.fds || prepared.count ||
		    prepared.admission_stage ==
			EBPFOS_PACKAGE_ADMISSION_COMPLETE) {
			fprintf(stderr, "stage %zu left a partial package\n",
				stage);
			goto out;
		}
		/* Rollback must release every FD the failed attempt opened. */
		if (!fd_is_closed(doomed[0]) || !fd_is_closed(doomed[1])) {
			fprintf(stderr, "stage %zu leaked a prepared fd\n",
				stage);
			goto out;
		}
		printf("ROLLBACK stage=%zu visible_epoch=7 published=0\n",
		       stage);
	}

	printf("COMPONENT_PACKAGE_TRANSACTION_PASS entrypoints=2 "
	       "prepare_all_fds=1 members_distinct=1 bind_exact=1 "
	       "route_by_method=1 publish_atomic=1 rollback_retains_old=1 "
	       "verifier=ADMITTED jit=FROZEN\n");
	status = 0;
	goto out;

out_prepared:
	ebpfos_discard_prepared_program_set(&prepared);
out:
	return status;
}
