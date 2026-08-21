/* SPDX-License-Identifier: MIT */
#ifndef EBPFOS_PACKAGE_H
#define EBPFOS_PACKAGE_H

#include <stddef.h>
#include <stdint.h>

#define EBPFOS_PACKAGE_REALM_HEX_SIZE 32U
#define EBPFOS_PACKAGE_SHA256_TEXT_SIZE 71U

struct ebpfos_package;
struct ebpfos_prepared_component;
struct ebpfos_prepared_state_adapter;
struct ebpfos_ioc_admission_seal;
struct ebpfos_ioc_state_adapter_seal;

struct ebpfos_package_expectation {
	const char *profile;
	const char *realm_id;
	const char *root_bundle_id;
	const char *kernel_abi_sha256;
};

struct ebpfos_admitted_component {
	int admission_fd;
	int prog_fd;
	int map_fd;
	uint64_t grant_id;
	uint32_t prog_id;
	uint32_t map_id;
	unsigned char content_digest[32];
	unsigned char program_digest[32];
	unsigned char map_digest[32];
};

struct ebpfos_admitted_state_adapter {
	int adapter_fd;
	unsigned char content_digest[32];
	unsigned char target_reader_role_digest[32];
	unsigned char target_writer_role_digest[32];
};

int ebpfos_package_open(const char *directory,
			const struct ebpfos_package_expectation *expected,
			struct ebpfos_package **package_out);
void ebpfos_package_close(struct ebpfos_package *package);

/*
 * Verify every manifest trusted-file hash and size.  When requested, also
 * require bounded, structurally complete DER at every fixed signature path;
 * cryptographic verification remains in POLICY_ACTIVATE/ADMISSION_SEAL.
 */
int ebpfos_package_verify(struct ebpfos_package *package,
			  int require_detached_signatures);

/* The kernel is the PKCS#7 verifier; both calls consume private snapshots. */
int ebpfos_package_activate_policy(struct ebpfos_package *package,
				   int control_fd, uint64_t generation);

/*
 * Preparation stops before SEAL and keeps the exact program, map, descriptor,
 * and detached-signature snapshots alive.  Tests may build the raw ioctl
 * request, deliberately fault copyout, and retry with the same objects.
 */
int ebpfos_package_prepare_component(
	struct ebpfos_package *package, const char *descriptor_id,
	struct ebpfos_prepared_component **prepared_out);
int ebpfos_prepared_component_build_seal(
	const struct ebpfos_prepared_component *prepared,
	struct ebpfos_ioc_admission_seal *request);
int ebpfos_package_accept_seal(
	struct ebpfos_prepared_component *prepared, int control_fd,
	struct ebpfos_ioc_admission_seal *request,
	struct ebpfos_admitted_component *component);
int ebpfos_package_seal_prepared(
	struct ebpfos_prepared_component *prepared, int control_fd,
	struct ebpfos_admitted_component *component);
void ebpfos_prepared_component_close(struct ebpfos_prepared_component *prepared);

int ebpfos_package_seal_component(struct ebpfos_package *package,
				  int control_fd, const char *descriptor_id,
				  struct ebpfos_admitted_component *component);
void ebpfos_admitted_component_close(struct ebpfos_admitted_component *component);

int ebpfos_package_prepare_state_adapter(
	struct ebpfos_package *package, const char *adapter_id,
	int source_reader_admission_fd, int source_writer_admission_fd,
	struct ebpfos_prepared_state_adapter **prepared_out);
int ebpfos_prepared_state_adapter_build_seal(
	const struct ebpfos_prepared_state_adapter *prepared,
	struct ebpfos_ioc_state_adapter_seal *request);
int ebpfos_package_seal_prepared_state_adapter(
	struct ebpfos_prepared_state_adapter *prepared, int control_fd,
	struct ebpfos_admitted_state_adapter *adapter);
void ebpfos_prepared_state_adapter_close(
	struct ebpfos_prepared_state_adapter *prepared);
void ebpfos_admitted_state_adapter_close(
	struct ebpfos_admitted_state_adapter *adapter);

#endif
