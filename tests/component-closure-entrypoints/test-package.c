// SPDX-License-Identifier: MIT
/*
 * One logical component is not one canonical function.
 *
 * The manifest names each entrypoint, the methods it serves, and the exact load
 * image of its verifier unit.  Binding must be exact -- a manifest that does not
 * describe the entrypoints actually loaded is rejected rather than repaired --
 * and routing must reach the entrypoint whose closure serves the method.
 */
#define _GNU_SOURCE
#include "ebpfos-package.h"

#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

static const char manifest[] =
	"{\"format_version\":1,\"component\":\"container\","
	"\"contract_sha256\":\""
	"1111111111111111111111111111111111111111111111111111111111111111\","
	"\"entrypoints\":["
	"{\"section\":\"syscall/entry.one\",\"symbol\":\"entry_one\",\"role_type\":1702,"
	"\"methods\":[16],\"load_image_sha256\":\""
	"2222222222222222222222222222222222222222222222222222222222222222\","
	"\"instructions\":7},"
	"{\"section\":\"syscall/entry.two\",\"symbol\":\"entry_two\",\"role_type\":906,"
	"\"methods\":[47,53],\"load_image_sha256\":\""
	"3333333333333333333333333333333333333333333333333333333333333333\","
	"\"instructions\":13}"
	"]}";

static void expect_parse_failure(const char *text, const char *what,
				 int expected_errno)
{
	struct ebpfos_package package;
	int rc;

	memset(&package, 0, sizeof(package));
	errno = 0;
	rc = ebpfos_package_parse(text, strlen(text), &package);
	if (rc != -1 || errno != expected_errno || package.entry_count) {
		fprintf(stderr, "case %s: rc=%d errno=%d (want %d) entries=%zu\n",
			what, rc, errno, expected_errno, package.entry_count);
		assert(0);
	}
}

int main(void)
{
	struct ebpfos_package package;
	struct ebpfos_package_load_record records[2];
	struct ebpfos_package_load_record mismatch[2];
	int index;

	assert(!ebpfos_package_parse(manifest, strlen(manifest), &package));
	assert(package.format_version == 1);
	assert(package.entry_count == 2);
	assert(!strcmp(package.component, "container"));
	assert(!strcmp(package.entries[0].section, "syscall/entry.one"));
	assert(!strcmp(package.entries[0].symbol, "entry_one"));
	assert(package.entries[0].method_count == 1);
	assert(package.entries[0].methods[0] == 16);
	assert(package.entries[0].instructions == 7);
	assert(package.entries[1].method_count == 2);
	assert(package.entries[1].methods[0] == 47);
	assert(package.entries[1].methods[1] == 53);
	assert(package.entries[1].instructions == 13);

	/*
	 * Routing is by method identity: each entrypoint only answers for the
	 * methods it advertised, so a call cannot land on a sibling entrypoint
	 * whose closure does not implement it.
	 */
	assert(ebpfos_package_route_method(&package, 16) == 0);
	assert(ebpfos_package_route_method(&package, 47) == 1);
	assert(ebpfos_package_route_method(&package, 53) == 1);
	errno = 0;
	assert(ebpfos_package_route_method(&package, 99) == -1);
	assert(errno == ENOENT);

	/* Binding against the entrypoints that were really loaded. */
	memset(records, 0, sizeof(records));
	records[0].section = "syscall/entry.one";
	records[0].instructions = 7;
	/* The manifest declares 64 hex digits, i.e. every byte 0x22 / 0x33. */
	memset(records[0].load_image_sha256, 0x22,
	       EBPFOS_PACKAGE_DIGEST_SIZE);
	records[1].section = "syscall/entry.two";
	records[1].instructions = 13;
	memset(records[1].load_image_sha256, 0x33,
	       EBPFOS_PACKAGE_DIGEST_SIZE);
	assert(!ebpfos_package_bind(&package, records, 2));
	assert(ebpfos_package_route_method(&package, 47) == 1);

	/*
	 * Every way the loaded set can fail to be the manifest's set is a
	 * rejection, not a repair: wrong section identity, wrong instruction
	 * count, wrong bytes, or a duplicated entrypoint.
	 */
	memcpy(mismatch, records, sizeof(mismatch));
	mismatch[0].section = "syscall/entry.other";
	errno = 0;
	assert(ebpfos_package_bind(&package, mismatch, 2) == -1);
	assert(errno == EKEYREJECTED);

	memcpy(mismatch, records, sizeof(mismatch));
	mismatch[1].instructions = 14;
	errno = 0;
	assert(ebpfos_package_bind(&package, mismatch, 2) == -1);
	assert(errno == EKEYREJECTED);

	memcpy(mismatch, records, sizeof(mismatch));
	mismatch[1].load_image_sha256[31] = 0x99;
	errno = 0;
	assert(ebpfos_package_bind(&package, mismatch, 2) == -1);
	assert(errno == EKEYREJECTED);

	memcpy(mismatch, records, sizeof(mismatch));
	mismatch[1].section = records[0].section;
	errno = 0;
	assert(ebpfos_package_bind(&package, mismatch, 2) == -1);
	assert(errno == EKEYREJECTED);

	/* A missing entrypoint is not a smaller package. */
	errno = 0;
	assert(ebpfos_package_bind(&package, records, 1) == -1);
	assert(errno == EINVAL);

	/* A method claimed by two entrypoints has no unique route. */
	expect_parse_failure(
		"{\"format_version\":1,\"component\":\"c\","
		"\"contract_sha256\":\""
		"1111111111111111111111111111111111111111111111111111111111111111\","
		"\"entrypoints\":["
		"{\"section\":\"syscall/one\",\"symbol\":\"one\",\"role_type\":1807,\"methods\":[7],"
		"\"load_image_sha256\":\""
		"2222222222222222222222222222222222222222222222222222222222222222\","
		"\"instructions\":7},"
		"{\"section\":\"syscall/two\",\"symbol\":\"two\",\"role_type\":1002,\"methods\":[7],"
		"\"load_image_sha256\":\""
		"3333333333333333333333333333333333333333333333333333333333333333\","
		"\"instructions\":9}"
		"]}",
		"duplicate method", EKEYREJECTED);

	/* A repeated section cannot carry two load identities. */
	expect_parse_failure(
		"{\"format_version\":1,\"component\":\"c\","
		"\"contract_sha256\":\""
		"1111111111111111111111111111111111111111111111111111111111111111\","
		"\"entrypoints\":["
		"{\"section\":\"syscall/one\",\"symbol\":\"one\",\"role_type\":1493,\"methods\":[7],"
		"\"load_image_sha256\":\""
		"2222222222222222222222222222222222222222222222222222222222222222\","
		"\"instructions\":7},"
		"{\"section\":\"syscall/one\",\"symbol\":\"two\",\"role_type\":1688,\"methods\":[8],"
		"\"load_image_sha256\":\""
		"3333333333333333333333333333333333333333333333333333333333333333\","
		"\"instructions\":9}"
		"]}",
		"duplicate section", EKEYREJECTED);

	/* An entrypoint that serves nothing is not routable but also not a
	 * package member with a purpose. */
	expect_parse_failure(
		"{\"format_version\":1,\"component\":\"c\","
		"\"contract_sha256\":\""
		"1111111111111111111111111111111111111111111111111111111111111111\","
		"\"entrypoints\":["
		"{\"section\":\"syscall/one\",\"symbol\":\"one\",\"role_type\":1227,\"methods\":[],"
		"\"load_image_sha256\":\""
		"2222222222222222222222222222222222222222222222222222222222222222\","
		"\"instructions\":7}"
		"]}",
		"empty method set", EKEYREJECTED);

	/* Malformed and truncated documents fail closed. */
	expect_parse_failure("{\"format_version\":1", "truncated", EKEYREJECTED);
	expect_parse_failure("", "empty", EINVAL);
	expect_parse_failure("[]", "not an object", EKEYREJECTED);
	expect_parse_failure(
		"{\"format_version\":2,\"component\":\"c\","
		"\"contract_sha256\":\""
		"1111111111111111111111111111111111111111111111111111111111111111\","
		"\"entrypoints\":[]}", "wrong version", EKEYREJECTED);

	/* A non-hex digest is not an identity. */
	expect_parse_failure(
		"{\"format_version\":1,\"component\":\"c\","
		"\"contract_sha256\":\"not-a-digest\","
		"\"entrypoints\":["
		"{\"section\":\"syscall/one\",\"symbol\":\"one\",\"role_type\":1104,\"methods\":[7],"
		"\"load_image_sha256\":\""
		"2222222222222222222222222222222222222222222222222222222222222222\","
		"\"instructions\":7}"
		"]}",
		"bad contract digest", EKEYREJECTED);

	/* An array of entrypoints needs at least one member. */
	expect_parse_failure(
		"{\"format_version\":1,\"component\":\"c\","
		"\"contract_sha256\":\""
		"1111111111111111111111111111111111111111111111111111111111111111\","
		"\"entrypoints\":[]}", "no entrypoints", EKEYREJECTED);

	/* A parse failure must leave nothing routeable behind. */
	{
		struct ebpfos_package empty;

		memset(&empty, 0, sizeof(empty));
		errno = 0;
		assert(ebpfos_package_route_method(&empty, 7) == -1);
		assert(errno == EINVAL);
	}
	for (index = 0; index < 2; index++)
		assert(package.entries[index].method_count);

	printf("COMPONENT_PACKAGE_MANIFEST_PASS entrypoints=2 methods=3 "
	       "route_by_method=1 bind_exact=1 reject_mismatch=1 "
	       "fail_closed=1\n");
	return 0;
}
