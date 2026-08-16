// SPDX-License-Identifier: MIT
#include "ebpfos-package.h"

#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static void usage(const char *program)
{
	fprintf(stderr,
		"usage:\n"
		"  %s verify-foundation PACKAGE PROFILE REALM ROOT KERNEL_ABI_SHA256\n"
		"  %s verify-staged PACKAGE PROFILE REALM ROOT KERNEL_ABI_SHA256\n"
		"  %s activate PACKAGE PROFILE REALM ROOT KERNEL_ABI_SHA256 GENERATION\n"
		"  %s seal PACKAGE PROFILE REALM ROOT KERNEL_ABI_SHA256 DESCRIPTOR\n",
		program, program, program, program);
}

static int parse_generation(const char *text, uint64_t *generation)
{
	char *end = NULL;
	unsigned long long value;

	errno = 0;
	value = strtoull(text, &end, 10);
	if (errno || !end || !text[0] || *end || !value)
		return -1;
	*generation = (uint64_t)value;
	return 0;
}

static void print_digest(const unsigned char digest[32])
{
	size_t index;

	for (index = 0; index < 32; index++)
		printf("%02x", digest[index]);
}

int main(int argc, char **argv)
{
	struct ebpfos_package_expectation expected;
	struct ebpfos_package *package = NULL;
	struct ebpfos_admitted_component component;
	const char *device;
	uint64_t generation;
	int control = -1;
	int result = 1;

	if ((argc != 7 && argc != 8) ||
	    (strcmp(argv[1], "verify-foundation") &&
	     strcmp(argv[1], "verify-staged") && strcmp(argv[1], "activate") &&
	     strcmp(argv[1], "seal"))) {
		usage(argv[0]);
		return 2;
	}
	if ((!strcmp(argv[1], "verify-foundation") ||
	     !strcmp(argv[1], "verify-staged")) && argc != 7) {
		usage(argv[0]);
		return 2;
	}
	if ((!strcmp(argv[1], "activate") || !strcmp(argv[1], "seal")) &&
	    argc != 8) {
		usage(argv[0]);
		return 2;
	}
	expected.profile = argv[3];
	expected.realm_id = argv[4];
	expected.root_bundle_id = argv[5];
	expected.kernel_abi_sha256 = argv[6];
	if (ebpfos_package_open(argv[2], &expected, &package))
		goto out;
	if (!strcmp(argv[1], "verify-foundation") ||
	    !strcmp(argv[1], "verify-staged")) {
		if (ebpfos_package_verify(package,
					  !strcmp(argv[1], "verify-staged")))
			goto out;
		printf("package-ok profile=%s realm=%s root=%s signatures=%s\n",
		       expected.profile, expected.realm_id, expected.root_bundle_id,
		       !strcmp(argv[1], "verify-staged") ?
		       "bounded-pkcs7-der-present" : "not-required");
		result = 0;
		goto out;
	}
	device = getenv("EBPFOS_DEVICE");
	if (!device)
		device = "/dev/ebpfos";
	control = open(device, O_RDWR | O_CLOEXEC | O_NOFOLLOW);
	if (control < 0) {
		perror(device);
		goto out;
	}
	if (!strcmp(argv[1], "activate")) {
		if (parse_generation(argv[7], &generation)) {
			fprintf(stderr, "invalid policy generation: %s\n", argv[7]);
			result = 2;
			goto out;
		}
		if (ebpfos_package_activate_policy(package, control, generation))
			goto out;
		printf("policy-active profile=%s realm=%s generation=%llu\n",
		       expected.profile, expected.realm_id,
		       (unsigned long long)generation);
		result = 0;
		goto out;
	}
	if (ebpfos_package_seal_component(package, control, argv[7], &component))
		goto out;
	printf("admission-fresh descriptor=%s grant=%llu prog=%u map=%u content=",
	       argv[7], (unsigned long long)component.grant_id, component.prog_id,
	       component.map_id);
	print_digest(component.content_digest);
	putchar('\n');
	ebpfos_admitted_component_close(&component);
	result = 0;
out:
	if (control >= 0)
		close(control);
	ebpfos_package_close(package);
	return result;
}
