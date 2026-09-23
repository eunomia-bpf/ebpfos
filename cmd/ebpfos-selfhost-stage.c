// SPDX-License-Identifier: MIT
#define _GNU_SOURCE
#include "ebpfos-elf.h"
#include "ebpfos-package.h"
#include "ebpfos-sha256.h"
#include "successor-donor-contract.h"

#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/ebpfos_runtime.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

#define ROOT_DEVICE "/dev/ebpfos-root"

_Static_assert(sizeof(struct ebpfos_runtime_successor_transaction_header) ==
	       EBPFOS_SUCCESSOR_PUBLICATION_HEADER_BYTES,
	       "publication header ABI differs");
_Static_assert(sizeof(struct ebpfos_runtime_successor_transaction_record) ==
	       EBPFOS_SUCCESSOR_PUBLICATION_RECORD_BYTES,
	       "publication record ABI differs");
_Static_assert(offsetof(struct ebpfos_runtime_successor_app_state, pages) == 264,
	       "successor application state ABI differs");

#define EBPFOS_APPLICATION_ORACLE_MAGIC 0x454250464f53414fULL

struct ebpfos_application_oracle {
	volatile uint64_t magic;
	volatile uint64_t version;
	volatile uint64_t resume_count;
	volatile uint64_t sequence;
	volatile int64_t getpid_result;
	volatile int64_t write_result;
	volatile uint64_t alive_lines;
	volatile uint64_t user_counter;
	volatile uint64_t syscall_count;
	volatile uint64_t last_completed_counter;
};

__attribute__((section(".data"), aligned(64), used))
struct ebpfos_application_oracle ebpfos_successor_application_oracle = {
	.magic = EBPFOS_APPLICATION_ORACLE_MAGIC,
	.version = 1,
};

static void successor_application_workload(void)
{
	static const char marker[] =
		"EBPFOS_ALIVE\n";
	uint64_t counter;
	long result;

	ebpfos_successor_application_oracle.resume_count++;
	for (;;) {
		counter = ebpfos_successor_application_oracle.user_counter + 1;
		result = getpid();
		ebpfos_successor_application_oracle.getpid_result = result;
		result = write(STDOUT_FILENO, marker, sizeof(marker) - 1);
		ebpfos_successor_application_oracle.write_result = result;
		ebpfos_successor_application_oracle.alive_lines++;
		ebpfos_successor_application_oracle.syscall_count += 2;
		ebpfos_successor_application_oracle.user_counter = counter;
		ebpfos_successor_application_oracle.last_completed_counter = counter;
		/* Publish completion last so the monitor samples one coherent loop. */
		__atomic_store_n(&ebpfos_successor_application_oracle.sequence,
				 counter, __ATOMIC_RELEASE);
	}
}

static int digest_image(const void *image, size_t bytes,
			unsigned char digest[EBPFOS_SHA256_SIZE])
{
	struct ebpfos_sha256 sha;

	ebpfos_sha256_init(&sha);
	ebpfos_sha256_update(&sha, image, bytes);
	ebpfos_sha256_final(&sha, digest);
	return memcmp(digest, ebpfos_successor_image_sha256,
		      sizeof(ebpfos_successor_image_sha256)) ? -1 : 0;
}

static int digest_publication(const void *data, size_t bytes,
			      unsigned char digest[EBPFOS_SHA256_SIZE])
{
	struct ebpfos_sha256 sha;

	ebpfos_sha256_init(&sha);
	ebpfos_sha256_update(&sha, data, bytes);
	ebpfos_sha256_final(&sha, digest);
	return memcmp(digest, ebpfos_successor_publication_sha256,
		      sizeof(ebpfos_successor_publication_sha256)) ? -1 : 0;
}

static int nonzero_identity(const unsigned char identity[EBPFOS_SHA256_SIZE])
{
	unsigned int index;

	for (index = 0; index < EBPFOS_SHA256_SIZE; index++)
		if (identity[index])
			return 1;
	return 0;
}

static int append_sha256(char *line, size_t capacity, size_t *length,
			 const unsigned char digest[EBPFOS_SHA256_SIZE])
{
	unsigned int index;
	int written;

	for (index = 0; index < EBPFOS_SHA256_SIZE; index++) {
		written = snprintf(line + *length, capacity - *length, "%02x",
				   digest[index]);
		if (written != 2 || *length + (size_t)written >= capacity)
			return -1;
		*length += written;
	}
	return 0;
}

static int emit_success_marker(
	int package_bound,
	const struct ebpfos_runtime_successor_stage *request,
	const struct ebpfos_runtime_successor_preflight *preflight,
	const unsigned char image_digest[EBPFOS_SHA256_SIZE],
	const unsigned char publication_digest[EBPFOS_SHA256_SIZE])
{
	static const char oracle[] =
		"EBPFOS_SELFHOST_SUCCESSOR_STAGE_ORACLE_PASS\n";
	char line[2048];
	size_t length;
	int written;

	written = snprintf(
		line, sizeof(line),
		"EBPFOS_SELFHOST_SUCCESSOR_STAGE_PASS bytes=%llu physical=%016llx "
		"cr3=%016llx idtr=%016llx lstar=%016llx cpu_root=%016llx "
		"mapped_pages=%llu idt_vectors=%u cpus=%u digest=sha256:",
		(unsigned long long)request->image_bytes,
		(unsigned long long)request->physical_base,
		(unsigned long long)request->cr3,
		(unsigned long long)request->idtr,
		(unsigned long long)request->lstar,
		(unsigned long long)request->cpu_root,
		(unsigned long long)request->mapped_pages,
		request->idt_vectors, request->cpus);
	if (written < 0 || (size_t)written >= sizeof(line))
		return -1;
	length = written;
	if (append_sha256(line, sizeof(line), &length, image_digest))
		return -1;
	written = snprintf(
		line + length, sizeof(line) - length,
		" publication_transaction=AUTHENTICATED publication_roots=%u "
		"publication_digest=sha256:",
		EBPFOS_SUCCESSOR_PUBLICATION_ROOTS);
	if (written < 0 || length + (size_t)written >= sizeof(line))
		return -1;
	length += written;
	if (append_sha256(line, sizeof(line), &length, publication_digest))
		return -1;
	written = snprintf(
		line + length, sizeof(line) - length,
		" publication_admission=PASS successor_owned_state=1 "
		"handoff_preflight=PASS successor_code_cpus=%u "
		"successor_cr3_roundtrip=PASS successor_cr3_cpus=%u "
		"successor_root_roundtrip=PASS successor_root_cpus=%u "
		"successor_reverification=PASS successor_reverified_cpus=%u "
		"successor_koperation_probe=PASS successor_koperation_cpus=%u "
		"component_probe_fuel=%llu component_probe_portal=%llu "
		"component_probe_portal_abi=%llu "
		"component_probe_idle_portal=%llu "
		"component_probe_idle_portal_abi=%llu "
		"successor_state_store=PASS successor_state_cpus=%u "
		"component_probe_store=%016llx component_probe_store_resource=%llu "
		"component_probe_store_bytes=%llu "
		"successor_idle_entry=PASS successor_idle_cpus=%u "
		"successor_component_probe=PASS successor_component_cpus=%u "
		"root_publication=NOT_PERFORMED execution_ready=0"
		/* Appended after every field the stage gate matches by exact
		 * adjacency, so the new evidence cannot displace an existing
		 * pair.  It records what validate_publication() bound: the
		 * published roots resolved to one coherent provider set, the
		 * CPU roots agreeing on their component and descriptor, every
		 * root identity distinct, and the three provider components
		 * distinct.  A reader cannot otherwise tell this run from one
		 * that only checked the operands.
		 */
		" publication_provider_set=BOUND publication_providers=3"
		/* The continuation segment this image carries, authenticated
		 * against the contract's session digest before staging.
		 */
		" continuation_segment=AUTHENTICATED"
		" continuation_providers=%u continuation_edges=%u"
		/* PUBLISHED only after every package member passed the real
		 * verifier/JIT path and the runtime root completed one atomic epoch
		 * switch; ABSENT when no package is present.
		 */
		" component_package=%s\n",
		preflight->observed_cpus, preflight->cr3_switched_cpus,
		preflight->root_register_cpus, preflight->reverified_cpus,
		preflight->koperation_cpus,
		(unsigned long long)EBPFOS_SUCCESSOR_COMPONENT_PROBE_FUEL,
		(unsigned long long)EBPFOS_SUCCESSOR_COMPONENT_PROBE_PORTAL,
		(unsigned long long)EBPFOS_SUCCESSOR_COMPONENT_PROBE_PORTAL_ABI,
		(unsigned long long)EBPFOS_SUCCESSOR_COMPONENT_PROBE_IDLE_PORTAL,
		(unsigned long long)EBPFOS_SUCCESSOR_COMPONENT_PROBE_IDLE_PORTAL_ABI,
		preflight->state_store_cpus,
		(unsigned long long)EBPFOS_SUCCESSOR_COMPONENT_PROBE_STORE_ADDRESS,
		(unsigned long long)EBPFOS_SUCCESSOR_COMPONENT_PROBE_STORE_RESOURCE,
		(unsigned long long)EBPFOS_SUCCESSOR_COMPONENT_PROBE_STORE_BYTES,
		preflight->idle_entry_cpus,
		preflight->component_cpus,
		EBPFOS_SUCCESSOR_CONTINUATION_PROVIDERS,
		EBPFOS_SUCCESSOR_CONTINUATION_EDGES,
		package_bound ? "PUBLISHED" : "ABSENT");
	if (written < 0 || length + (size_t)written >= sizeof(line))
		return -1;
	length += written;
	if (write(STDOUT_FILENO, line, length) != (ssize_t)length)
		return -1;
	return write(STDOUT_FILENO, oracle, sizeof(oracle) - 1) ==
		       (ssize_t)(sizeof(oracle) - 1) ? 0 : -1;
}

/*
 * The continuation manifest the image carries, and the provider set it
 * describes.  The donor contract exports where that segment is, how big it is,
 * which session it was built for, and the epoch the set is bound to; the image
 * carries the segment itself.  Checking one against the other here is what
 * makes the stage's later publication a statement about the providers this
 * image actually holds rather than about a description of them.
 *
 * The placed manifest's header is four 32-bit words followed by the 32-byte
 * session digest of the program set it was built for, so a segment left behind
 * by another image names a session this contract does not.
 */
#define CONTINUATION_HEADER_EDGE_OFFSET 4U
#define CONTINUATION_HEADER_SESSION_OFFSET 16U
#define CONTINUATION_HEADER_BYTES 48U

static int validate_continuation(const void *image)
{
	const unsigned char *segment;
	uint32_t edges;
	const unsigned int configured_edges =
		EBPFOS_SUCCESSOR_CONTINUATION_EDGES;
	const unsigned int provider_count =
		EBPFOS_SUCCESSOR_CONTINUATION_PROVIDERS;
	unsigned int index;

	/* A base successor publishes no additional component program set.  It
	 * therefore has no continuation segment to authenticate; absence on both
	 * sides is the complete state, not a missing contract. */
	if (!configured_edges && !provider_count)
		return 0;
	if (!configured_edges || !provider_count)
		return -1;
	if (EBPFOS_SUCCESSOR_CONTINUATION_SEGMENT_BYTES <
		    CONTINUATION_HEADER_BYTES ||
	    EBPFOS_SUCCESSOR_CONTINUATION_SEGMENT_OFFSET >
		    EBPFOS_SUCCESSOR_IMAGE_BYTES -
		    EBPFOS_SUCCESSOR_CONTINUATION_SEGMENT_BYTES)
		return -1;
	segment = (const unsigned char *)image +
		EBPFOS_SUCCESSOR_CONTINUATION_SEGMENT_OFFSET;
	memcpy(&edges, segment + CONTINUATION_HEADER_EDGE_OFFSET, sizeof(edges));
	if (edges != configured_edges)
		return -1;
	/* The bytes in the image must name the session the contract does. */
	if (memcmp(segment + CONTINUATION_HEADER_SESSION_OFFSET,
		   ebpfos_successor_continuation_session_digest,
		   EBPFOS_SHA256_SIZE))
		return -1;
	/* The contract and epoch bindings are what a later publication is
	 * checked against, so an absent one is refused here rather than
	 * carried forward as if it had been verified.
	 */
	if (!nonzero_identity(ebpfos_successor_continuation_contract_sha256) ||
	    !nonzero_identity(ebpfos_successor_continuation_epoch_binding) ||
	    !nonzero_identity(ebpfos_successor_continuation_session_digest))
		return -1;
	/* The provider set is published by ascending role, and one role is
	 * served by one provider, so a repeated or out-of-order role means the
	 * set is not the one the contract authenticated.
	 */
	for (index = 0; index < provider_count; index++) {
		if (index &&
		    ebpfos_successor_continuation_role_types[index] <=
		    ebpfos_successor_continuation_role_types[index - 1])
			return -1;
		if (!nonzero_identity(
			    ebpfos_successor_continuation_components[index]) ||
		    !nonzero_identity(
			    ebpfos_successor_continuation_contents[index]))
			return -1;
	}
	return 0;
}

/*
 * Bind a parsed package to the provider set the donor contract publishes.
 *
 * The contract names the roles this image publishes, in ascending order, one
 * per provider; `ebpfos_package_role_bindings` requires the package to present
 * the same roles in the same order before it will build the publish request.
 * Checking the two against each other here means the package the stage is
 * about to prepare is the one the image was authenticated for, rather than a
 * package that merely parses.
 *
 * The role correspondence is what both ABIs define, so it is what is enforced.
 * The contract also carries a content digest per provider and the package
 * carries load_image_sha256 per entrypoint; those are not compared, because
 * nothing on main yet states that they are digests of the same bytes.  When
 * the authentic role contract lands and defines that correspondence, the
 * comparison belongs here -- asserting it now would either be a guess that
 * holds or a guess that refuses a valid contract.
 */
static int bind_package_to_contract(const struct ebpfos_package *package)
{
	size_t index;

	if (!package || package->entry_count !=
	    (size_t)EBPFOS_SUCCESSOR_CONTINUATION_PROVIDERS)
		return -1;
	for (index = 0; index < package->entry_count; index++) {
		if (package->entries[index].role_type !=
		    ebpfos_successor_continuation_role_types[index])
			return -1;
		/* One role, one provider: the publisher requires strictly
		 * ascending roles and will refuse a repeated one, so a package
		 * that disagrees here cannot be published under this contract.
		 */
		if (index && package->entries[index].role_type <=
		    package->entries[index - 1].role_type)
			return -1;
		if (!package->entries[index].method_count)
			return -1;
		/* cmd/ebpfos-package.c refuses method id 0, so a contract
		 * publishing one names a provider that can never be parsed
		 * into a package and therefore never published.  Refusing it
		 * here says so at the stage rather than at parse time, where
		 * it would read as a malformed document.
		 */
		if (!ebpfos_successor_continuation_method_ids[index])
			return -1;
	}
	return 0;
}

/* Beside the image and the publication transaction the contract already names.
 * The authentic role contract is not published yet; when it is, it lands here
 * and the stage binds it with no further change.
 */
#define COMPONENT_PACKAGE_PATH "/opt/ebpfos/component-package.json"
#define COMPONENT_PACKAGE_MAX_BYTES 65536U
#define COMPONENT_MEMBER_DIRECTORY "/opt/ebpfos"
#define COMPONENT_MEMBER_PREFIX "component-member-"
#define COMPONENT_MEMBER_SUFFIX ".bpf.bin"

/*
 * Locate a member by the section its package entry declares.
 *
 * Members used to be located by ordinal, which made the build and this loader
 * share an ordering contract that neither states.  A package whose entries and
 * member files disagree on order would pair the wrong bytes with a role, and
 * the only thing that would notice is the load-image digest comparison in
 * ebpfos_package_bind -- late, and reported as a disagreeing set rather than
 * as a member that was never where this loader looked.  The section is the
 * name both sides already agree on, so it is what the path is built from.
 *
 * ebpfos_package_parse only refuses spaces and tabs in a name, so a section
 * may contain anything else, including a path separator.  A member path is a
 * single file in one directory: a section that would leave that directory, or
 * name a hidden file, or not fit, is refused rather than resolved.
 */
static int member_path(char *path, size_t capacity, const char *directory,
		       const char *section)
{
	size_t index;
	int length;

	if (!path || !directory || !section || !*section)
		return -1;
	if (section[0] == '.')
		return -1;
	for (index = 0; section[index]; index++)
		if (section[index] == '/')
			return -1;
	length = snprintf(path, capacity, "%s/" COMPONENT_MEMBER_PREFIX "%s"
			  COMPONENT_MEMBER_SUFFIX, directory, section);
	if (length < 0 || (size_t)length >= capacity)
		return -1;
	return 0;
}

static void release_package_artifacts(void **snapshots, size_t count)
{
	size_t index;

	for (index = 0; index < count; index++) {
		free(snapshots[index]);
		snapshots[index] = NULL;
	}
}

static int load_package_artifacts(
	const char *directory, struct ebpfos_program_artifact *artifacts,
	void **snapshots, size_t count)
{
	size_t index;

	if (!directory || !artifacts || !snapshots || !count) {
		errno = EINVAL;
		return -1;
	}
	memset(snapshots, 0, count * sizeof(*snapshots));
	for (index = 0; index < count; index++) {
		char path[512];
		struct stat status;
		unsigned char *snapshot;
		size_t offset = 0;
		size_t expected =
			(size_t)artifacts[index].expected_insn_count *
			sizeof(struct bpf_insn);
		int fd;

		if (member_path(path, sizeof(path), directory,
				artifacts[index].section)) {
			errno = ENAMETOOLONG;
			release_package_artifacts(snapshots, count);
			return -1;
		}
		fd = open(path, O_RDONLY | O_CLOEXEC);
		if (fd < 0)
			goto fail;
		if (fstat(fd, &status)) {
			int saved_errno = errno;

			close(fd);
			errno = saved_errno;
			goto fail;
		}
		if (!S_ISREG(status.st_mode) || status.st_size <= 0 ||
		    (uintmax_t)status.st_size > SIZE_MAX ||
		    (size_t)status.st_size != expected) {
			close(fd);
			errno = EKEYREJECTED;
			goto fail;
		}
		snapshot = malloc(expected);
		if (!snapshot) {
			int saved_errno = errno;

			close(fd);
			errno = saved_errno;
			goto fail;
		}
		while (offset < expected) {
			ssize_t got = read(fd, snapshot + offset,
					   expected - offset);

			if (got < 0 && errno == EINTR)
				continue;
			if (got <= 0) {
				int saved_errno = got < 0 ? errno : EIO;

				free(snapshot);
				close(fd);
				errno = saved_errno;
				goto fail;
			}
			offset += (size_t)got;
		}
		close(fd);
		snapshots[index] = snapshot;
		artifacts[index].data = snapshot;
		artifacts[index].size = expected;
		artifacts[index].source = artifacts[index].section;
		artifacts[index].format = EBPFOS_PROGRAM_ARTIFACT_PACKED;
	}
	return 0;

fail:
	release_package_artifacts(snapshots, index);
	return -1;
}

/*
 * Load the published package and bind it, or say it is not there.
 *
 * Returns 1 when a package was loaded and bound, 0 when none is published, and
 * -1 when one is published that this image was not authenticated for.  The
 * three are kept apart deliberately: an absent package and a refused one must
 * never read the same, and neither may read as a bound one.
 */
static int load_component_package(struct ebpfos_package *package)
{
	static char text[COMPONENT_PACKAGE_MAX_BYTES];
	struct stat status;
	ssize_t got;
	int fd;

	fd = open(COMPONENT_PACKAGE_PATH, O_RDONLY | O_CLOEXEC);
	if (fd < 0)
		return 0;
	if (fstat(fd, &status) || status.st_size <= 0 ||
	    (size_t)status.st_size > sizeof(text)) {
		close(fd);
		return -1;
	}
	got = read(fd, text, (size_t)status.st_size);
	close(fd);
	if (got != (ssize_t)status.st_size)
		return -1;
	if (ebpfos_package_parse(text, (size_t)got, package))
		return -1;
	if (bind_package_to_contract(package))
		return -1;
	return 1;
}

/*
 * Describe the package's members as the independently verified artifacts the
 * transaction loads.
 *
 * Every field the loader authenticates against comes from a source that
 * already agreed with another: the instruction count and load-image digest
 * from the package manifest, the role handle from both the manifest and the
 * contract (bind_package_to_contract refused them if they differed), and the
 * component identity from the contract's provider set.  Nothing is restated
 * here, so there is no third description to disagree with the other two.
 *
 * The member bytes are the caller's immutable snapshots; this fills only what
 * names and authenticates them.
 */
static int describe_package_artifacts(
	const struct ebpfos_package *package,
	const struct ebpfos_program_load_opts *opts,
	struct ebpfos_program_artifact *artifacts, size_t capacity)
{
	size_t index;

	if (!package || !artifacts || !opts ||
	    package->entry_count > capacity ||
	    package->entry_count !=
		    (size_t)EBPFOS_SUCCESSOR_CONTINUATION_PROVIDERS)
		return -1;
	memset(artifacts, 0, capacity * sizeof(*artifacts));
	for (index = 0; index < package->entry_count; index++) {
		const struct ebpfos_package_entry *entry =
			&package->entries[index];

		/* ebpfos_package_parse refuses an entrypoint with no method
		 * or a zero instruction count, and it is the only producer of
		 * this structure, so those are the parser's guarantees rather
		 * than conditions to re-test here.
		 */
		artifacts[index].section = entry->section;
		artifacts[index].opts = opts;
		artifacts[index].expected_insn_count = entry->instructions;
		memcpy(artifacts[index].expected_load_image_sha256,
		       entry->load_image_sha256,
		       sizeof(artifacts[index].expected_load_image_sha256));
		memcpy(artifacts[index].component_identity,
		       ebpfos_successor_continuation_components[index],
		       sizeof(artifacts[index].component_identity));
		memcpy(artifacts[index].contract_digest,
		       ebpfos_successor_continuation_contract_sha256,
		       sizeof(artifacts[index].contract_digest));
		artifacts[index].role_type = entry->role_type;
		/* One role serves one method here; the package may advertise
		 * more, and the first is the one this role is published for.
		 */
		artifacts[index].method_id = entry->methods[0];
	}
	/* The role and method are copied from the package, which
	 * bind_package_to_contract already refused unless it agreed with the
	 * contract, so re-comparing them here would compare a value with
	 * itself.  The caller's ordering is the guarantee; this function does
	 * not restate it.
	 */
	return 0;
}
/*
 * Decide which epoch transition this package may publish.
 *
 * Only the initial publication onto an empty root, 0 -> 1.
 *
 * A previous version of this function also republished onto a non-empty root
 * when the slot ids and count matched the package, treating that as proof the
 * root was this package's own.  It is not: slot ids are role numbers, and a
 * different publisher may hold the same roles with different live program FDs.
 * The per-slot program_tag and image_digest do not close the gap either, since
 * another process publishing the same bytes produces the same values.  Nothing
 * the root reports identifies the publisher that owns its FDs, so republishing
 * risks dropping live FDs belonging to someone else.
 *
 * Republication belongs to whoever holds those FDs.  This loader performs the
 * initial publication of one complete entrypoint set, which is what the
 * BusyBox bootstrap needs, and refuses a root that already has an owner.
 *
 * Returns 0 with the transition filled, or -1 with errno set.
 */
static int plan_publication_epoch(
	const struct ebpfos_runtime_root_snapshot *before,
	const struct ebpfos_package *package,
	uint64_t *expected_epoch, uint64_t *target_epoch)
{
	/* EBPFOS_PACKAGE_MAX_ENTRIES is 16 and the root carries 20 slots, so a
	 * parsed package cannot overrun the request; the parser's bound is the
	 * guarantee rather than a condition to re-test here.
	 */
	if (!before || !package || !expected_epoch || !target_epoch ||
	    !package->entry_count) {
		errno = EINVAL;
		return -1;
	}
	if (before->epoch || before->slot_count) {
		errno = EBUSY;
		return -1;
	}
	*expected_epoch = 0;
	*target_epoch = 1;
	return 0;
}

static int publish_prepared_package(
	int root_fd, const struct ebpfos_package *package,
	const struct ebpfos_program_artifact *artifacts,
	const struct ebpfos_prepared_program_set *prepared)
{
	struct ebpfos_runtime_root_snapshot before = { 0 };
	struct ebpfos_runtime_root_snapshot after = { 0 };
	struct ebpfos_runtime_root_publish request = {
		.version = EBPFOS_RUNTIME_ROOT_ABI_VERSION,
	};
	size_t index;

	if (root_fd < 0 || !package || !artifacts || !prepared ||
	    !package->entry_count ||
	    package->entry_count > EBPFOS_RUNTIME_ROOT_MAX_SLOTS ||
	    prepared->count != package->entry_count || !prepared->fds) {
		errno = EINVAL;
		return -1;
	}
	if (ioctl(root_fd, EBPFOS_RUNTIME_ROOT_IOC_READ, &before))
		return -1;
	{
		/* The request's epochs are __u64 in the uapi; take the plan
		 * through matching storage rather than aliasing them.
		 */
		uint64_t expected_epoch, target_epoch;

		if (plan_publication_epoch(&before, package, &expected_epoch,
					   &target_epoch))
			return -1;
		request.expected_epoch = expected_epoch;
		request.target_epoch = target_epoch;
	}
	request.slot_count = (uint32_t)package->entry_count;
	for (index = 0; index < package->entry_count; index++) {
		struct ebpfos_runtime_root_slot *slot = &request.slots[index];

		if (package->entries[index].role_type !=
			    artifacts[index].role_type ||
		    (index && package->entries[index - 1].role_type >=
				     package->entries[index].role_type)) {
			errno = EKEYREJECTED;
			return -1;
		}
		slot->slot_id = package->entries[index].role_type;
		slot->prog_fd = prepared->fds[index];
		if (ebpfos_program_tag(slot->prog_fd, slot->program_tag))
			return -1;
		memcpy(slot->image_digest,
		       artifacts[index].expected_load_image_sha256,
		       sizeof(slot->image_digest));
	}
	if (ioctl(root_fd, EBPFOS_RUNTIME_ROOT_IOC_PUBLISH, &request) ||
	    ioctl(root_fd, EBPFOS_RUNTIME_ROOT_IOC_READ, &after))
		return -1;
	if (after.epoch != request.target_epoch ||
	    after.slot_count != request.slot_count) {
		errno = EKEYREJECTED;
		return -1;
	}
	for (index = 0; index < package->entry_count; index++) {
		if (after.slots[index].slot_id != request.slots[index].slot_id ||
		    !after.slots[index].prog_id ||
		    memcmp(after.slots[index].program_tag,
			   request.slots[index].program_tag,
			   sizeof(after.slots[index].program_tag)) ||
		    memcmp(after.slots[index].image_digest,
			   request.slots[index].image_digest,
			   sizeof(after.slots[index].image_digest))) {
			errno = EKEYREJECTED;
			return -1;
		}
	}
	return 0;
}


static int validate_publication(const void *data, size_t bytes,
				const unsigned char image_digest[EBPFOS_SHA256_SIZE])
{
	const struct ebpfos_runtime_successor_transaction_header *header = data;
	const struct ebpfos_runtime_successor_transaction_record *records;
	unsigned int apic = 0, boot = 0, cpu_mask = 0, handoff = 0, index;
	unsigned int operand, uart = 0;
	/*
	 * The members this transaction publishes are independently loaded
	 * providers, and the record set has to be coherent about which
	 * provider each root belongs to.  Every root carries its own identity,
	 * so two roots sharing one is an aliased member; the four CPU roots
	 * are four entries into one CPU-entry component, so they must agree on
	 * that component and on its descriptor; and the CPU-entry, APIC-timer
	 * and UART providers are different components, so their identities
	 * must differ.  Collect the identities as the records are walked and
	 * decide after the loop, because a per-record check cannot see a
	 * collision with a record it has not reached.
	 */
	const unsigned char *cpu_component = NULL, *cpu_descriptor = NULL;
	const unsigned char *providers[3];
	unsigned int provider_count = 0, other;

	if (bytes != EBPFOS_SUCCESSOR_PUBLICATION_BYTES ||
	    bytes < sizeof(*header) || memcmp(header->magic, "EBPFOSRT", 8) ||
	    header->version != 1 || header->header_bytes != sizeof(*header) ||
	    header->record_bytes != sizeof(*records) ||
	    header->record_count != EBPFOS_SUCCESSOR_PUBLICATION_ROOTS ||
	    header->expected_epoch != EBPFOS_SUCCESSOR_PUBLICATION_EPOCH ||
	    header->flags != EBPFOS_RUNTIME_SUCCESSOR_PUBLICATION_FLAGS ||
	    sizeof(*header) + (size_t)header->record_count * sizeof(*records) !=
		bytes ||
	    memcmp(header->image_sha256, image_digest, EBPFOS_SHA256_SIZE) ||
	    memcmp(header->root_table_sha256,
		   ebpfos_successor_root_table_sha256, EBPFOS_SHA256_SIZE) ||
	    memcmp(header->entry_points_sha256,
		   ebpfos_successor_entry_points_sha256, EBPFOS_SHA256_SIZE) ||
	    memcmp(header->boot_state_sha256,
		   ebpfos_successor_boot_state_sha256, EBPFOS_SHA256_SIZE))
		return -1;
	records = (const void *)((const unsigned char *)data + sizeof(*header));
	for (index = 0; index < header->record_count; index++) {
		const struct ebpfos_runtime_successor_transaction_record *record =
			&records[index];

		if (record->flags !=
			EBPFOS_RUNTIME_SUCCESSOR_PUBLICATION_RECORD_FLAGS ||
		    !nonzero_identity(record->root_identity))
			return -1;
		switch (record->kind) {
		case EBPFOS_RUNTIME_SUCCESSOR_ROOT_KIND_CPU:
			if (record->cpu >= EBPFOS_RUNTIME_SUCCESSOR_CPUS ||
			    cpu_mask & (1U << record->cpu) ||
			    !nonzero_identity(record->component_identity) ||
			    !nonzero_identity(record->descriptor_identity) ||
			    record->operands[0] != EBPFOS_SUCCESSOR_CPU_ROOT_ENTRY ||
			    record->operands[1] !=
				ebpfos_successor_cpu_stacks[record->cpu] ||
			    record->operands[2] != EBPFOS_SUCCESSOR_LSTAR ||
			    record->operands[3] != EBPFOS_SUCCESSOR_IDT ||
			    record->operands[4] != 4095 ||
			    record->operands[5] != EBPFOS_SUCCESSOR_CR3 ||
			    record->operands[6] !=
				ebpfos_successor_cpu_contexts[record->cpu] ||
			    record->operands[7] !=
				ebpfos_successor_executor_stacks[record->cpu] ||
			    record->operands[8] != EBPFOS_SUCCESSOR_CPU_ENTRY_COMPONENT ||
			    record->operands[9] !=
				ebpfos_successor_percpu_instances[record->cpu] ||
			    record->operands[10] !=
				ebpfos_successor_percpu_gs_bases[record->cpu] ||
			    record->operands[11] !=
				ebpfos_successor_percpu_gdt[record->cpu] ||
			    record->operands[12] != EBPFOS_SUCCESSOR_GDT_LIMIT ||
			    record->operands[13] !=
				ebpfos_successor_percpu_tss[record->cpu] ||
			    record->operands[14] != EBPFOS_SUCCESSOR_TSS_SELECTOR ||
			    record->operands[15] !=
				EBPFOS_SUCCESSOR_COMPONENT_PROBE)
				return -1;
			if (!cpu_component) {
				cpu_component = record->component_identity;
				cpu_descriptor = record->descriptor_identity;
				providers[provider_count++] = cpu_component;
			} else if (memcmp(record->component_identity,
					  cpu_component, EBPFOS_SHA256_SIZE) ||
				   memcmp(record->descriptor_identity,
					  cpu_descriptor, EBPFOS_SHA256_SIZE)) {
				/* Four roots of one component cannot name two
				 * different components or two descriptors.
				 */
				return -1;
			}
			cpu_mask |= 1U << record->cpu;
			break;
		case EBPFOS_RUNTIME_SUCCESSOR_ROOT_KIND_BOOT_TASK_MM:
			if (record->cpu != UINT32_MAX || boot++ ||
			    !nonzero_identity(record->descriptor_identity) ||
			    !nonzero_identity(record->state_identity) ||
			    record->operands[0] != EBPFOS_SUCCESSOR_BOOT_TASK ||
			    record->operands[1] != EBPFOS_SUCCESSOR_BOOT_MM ||
			    record->operands[2] != EBPFOS_SUCCESSOR_BOOT_STACK ||
			    record->operands[3] != EBPFOS_SUCCESSOR_BOOT_MM_PGD ||
			    record->operands[4] != EBPFOS_SUCCESSOR_CR3 ||
			    record->operands[5] != ebpfos_successor_current_task_roots[0] ||
			    record->operands[6] != ebpfos_successor_current_task_roots[1] ||
			    record->operands[7] != ebpfos_successor_current_task_roots[2] ||
			    record->operands[8] != ebpfos_successor_current_task_roots[3])
				return -1;
			break;
		case EBPFOS_RUNTIME_SUCCESSOR_ROOT_KIND_APIC_TIMER:
			if (record->cpu != UINT32_MAX || apic++ ||
			    !nonzero_identity(record->component_identity) ||
			    record->operands[0] != EBPFOS_SUCCESSOR_APIC_TIMER_TARGET)
				return -1;
			providers[provider_count++] = record->component_identity;
			break;
		case EBPFOS_RUNTIME_SUCCESSOR_ROOT_KIND_UART_PIO:
			if (record->cpu != UINT32_MAX || uart++ ||
			    !nonzero_identity(record->component_identity) ||
			    record->operands[0] != EBPFOS_SUCCESSOR_UART_PIO_TARGET)
				return -1;
			providers[provider_count++] = record->component_identity;
			break;
		case EBPFOS_RUNTIME_SUCCESSOR_ROOT_KIND_HANDOFF_BRIDGE:
			if (record->cpu != UINT32_MAX || handoff++ ||
			    nonzero_identity(record->component_identity) ||
			    !nonzero_identity(record->descriptor_identity) ||
			    memcmp(record->descriptor_identity,
				   ebpfos_successor_handoff_descriptor_identity,
				   EBPFOS_SHA256_SIZE) ||
			    nonzero_identity(record->state_identity) ||
			    record->operands[0] != EBPFOS_SUCCESSOR_HANDOFF_PREFLIGHT ||
			    record->operands[1] != EBPFOS_SUCCESSOR_HANDOFF_ALIAS ||
			    record->operands[2] != EBPFOS_SUCCESSOR_HANDOFF_PHYSICAL ||
			    record->operands[3] != EBPFOS_SUCCESSOR_HANDOFF_BYTES ||
			    record->operands[4] != EBPFOS_SUCCESSOR_HANDOFF_MAGIC ||
			    record->operands[5] != EBPFOS_SUCCESSOR_HANDOFF_PUBLISH ||
			    record->operands[6] !=
				EBPFOS_SUCCESSOR_HANDOFF_PUBLISH_ALIAS ||
			    record->operands[7] !=
				EBPFOS_SUCCESSOR_HANDOFF_PUBLISH_PHYSICAL ||
			    record->operands[8] !=
				EBPFOS_SUCCESSOR_HANDOFF_PUBLISH_BYTES ||
			    record->operands[9] !=
				EBPFOS_SUCCESSOR_PUBLICATION_CPU_FLAGS ||
			    record->operands[10] !=
				EBPFOS_SUCCESSOR_PUBLICATION_CPU_FLAGS_BYTES)
				return -1;
			for (operand = 11; operand < 16; operand++)
				if (record->operands[operand])
					return -1;
			break;
		default:
			return -1;
		}
	}
	if (cpu_mask != 0xf || boot != 1 || apic != 1 || uart != 1 ||
	    handoff != 1)
		return -1;
	/* Every root is its own; a repeated root identity means two published
	 * roots claim to be the same member.
	 */
	for (index = 0; index < header->record_count; index++)
		for (other = index + 1; other < header->record_count; other++)
			if (!memcmp(records[index].root_identity,
				    records[other].root_identity,
				    EBPFOS_SHA256_SIZE))
				return -1;
	/* The CPU-entry, APIC-timer and UART components are distinct
	 * providers, so one identity may not stand for two of them.
	 */
	if (provider_count != 3)
		return -1;
	for (index = 0; index < provider_count; index++)
		for (other = index + 1; other < provider_count; other++)
			if (!memcmp(providers[index], providers[other],
				    EBPFOS_SHA256_SIZE))
				return -1;
	return 0;
}

int main(int argc, char **argv)
{
	int commit = argc == 2 && !strcmp(argv[1], "--commit");
	struct ebpfos_runtime_successor_stage request = {
		.version = EBPFOS_RUNTIME_ROOT_ABI_VERSION,
		.image_bytes = EBPFOS_SUCCESSOR_IMAGE_BYTES,
		.physical_base = EBPFOS_SUCCESSOR_PHYSICAL_LOAD_BASE,
		.virtual_base = EBPFOS_SUCCESSOR_VIRTUAL_BASE,
		.cr3 = EBPFOS_SUCCESSOR_CR3,
		.idtr = EBPFOS_SUCCESSOR_IDT,
		.lstar = EBPFOS_SUCCESSOR_LSTAR,
		.cpu_root = EBPFOS_SUCCESSOR_CPU_ROOT_ENTRY,
		.handoff_preflight = EBPFOS_SUCCESSOR_HANDOFF_PREFLIGHT,
		.component_probe = EBPFOS_SUCCESSOR_COMPONENT_PROBE,
		.handoff_alias = EBPFOS_SUCCESSOR_HANDOFF_ALIAS,
		.handoff_physical = EBPFOS_SUCCESSOR_HANDOFF_PHYSICAL,
		.handoff_bytes = EBPFOS_SUCCESSOR_HANDOFF_BYTES,
		.handoff_magic = EBPFOS_SUCCESSOR_HANDOFF_MAGIC,
		.handoff_publish = EBPFOS_SUCCESSOR_HANDOFF_PUBLISH,
		.handoff_publish_alias = EBPFOS_SUCCESSOR_HANDOFF_PUBLISH_ALIAS,
		.handoff_publish_physical =
			EBPFOS_SUCCESSOR_HANDOFF_PUBLISH_PHYSICAL,
		.handoff_publish_bytes = EBPFOS_SUCCESSOR_HANDOFF_PUBLISH_BYTES,
		.publication_cpu_flags = EBPFOS_SUCCESSOR_PUBLICATION_CPU_FLAGS,
		.publication_cpu_flags_bytes =
			EBPFOS_SUCCESSOR_PUBLICATION_CPU_FLAGS_BYTES,
		.publication_state = EBPFOS_SUCCESSOR_PUBLICATION_STATE,
		.publication_capacity = EBPFOS_SUCCESSOR_PUBLICATION_CAPACITY,
		.allocator_metadata = EBPFOS_SUCCESSOR_ALLOCATOR_METADATA,
		.allocator_metadata_bytes = 4096,
		.app_state = EBPFOS_SUCCESSOR_APPLICATION_STATE,
		.app_state_bytes = EBPFOS_SUCCESSOR_APPLICATION_STATE_BYTES,
		.app_page_arena = EBPFOS_SUCCESSOR_APPLICATION_PAGE_ARENA,
		.app_page_arena_physical =
			EBPFOS_SUCCESSOR_APPLICATION_PAGE_ARENA_PHYSICAL,
		.app_page_arena_bytes =
			EBPFOS_SUCCESSOR_APPLICATION_PAGE_ARENA_BYTES,
		.mapped_pages = EBPFOS_SUCCESSOR_MAPPED_PAGES,
		.idt_vectors = 256,
		.cpus = EBPFOS_RUNTIME_SUCCESSOR_CPUS,
	};
	struct ebpfos_runtime_successor_publish publication_request = {
		.version = EBPFOS_RUNTIME_ROOT_ABI_VERSION,
		.transaction_bytes = EBPFOS_SUCCESSOR_PUBLICATION_BYTES,
		.expected_epoch = EBPFOS_SUCCESSOR_PUBLICATION_EPOCH,
		.root_count = EBPFOS_SUCCESSOR_PUBLICATION_ROOTS,
	};
	struct ebpfos_runtime_successor_preflight preflight_request = {
		.version = EBPFOS_RUNTIME_ROOT_ABI_VERSION,
		.expected_epoch = EBPFOS_SUCCESSOR_PUBLICATION_EPOCH,
		.expected_magic = EBPFOS_SUCCESSOR_HANDOFF_MAGIC,
		.expected_cpus = EBPFOS_RUNTIME_SUCCESSOR_CPUS,
	};
	struct ebpfos_runtime_successor_commit commit_request = {
		.version = EBPFOS_RUNTIME_ROOT_ABI_VERSION,
		.expected_epoch = EBPFOS_SUCCESSOR_PUBLICATION_EPOCH,
		.expected_magic = EBPFOS_SUCCESSOR_HANDOFF_MAGIC,
		.expected_cpus = EBPFOS_RUNTIME_SUCCESSOR_CPUS,
	};
	static const struct ebpfos_program_load_opts component_member_opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE,
	};
	struct ebpfos_program_artifact
		component_artifacts[EBPFOS_PACKAGE_MAX_ENTRIES];
	void *component_member_snapshots[EBPFOS_PACKAGE_MAX_ENTRIES];
	struct ebpfos_prepared_program_set component_prepared = { 0 };
	struct ebpfos_package component_package;
	struct ebpfos_package_load_record
		component_load_records[EBPFOS_PACKAGE_MAX_ENTRIES];
	int component_package_bound;
	unsigned char digest[EBPFOS_SHA256_SIZE];
	unsigned char publication_digest[EBPFOS_SHA256_SIZE];
	struct stat status;
	void *image, *publication;
	int image_fd, publication_fd, root_fd = -1;
	size_t component_index;
	unsigned int cpu;

	if (argc > 2 || (argc == 2 && !commit)) {
		fprintf(stderr, "usage: %s [--commit]\n", argv[0]);
		return 9;
	}
	image_fd = open(EBPFOS_SUCCESSOR_IMAGE_PATH, O_RDONLY | O_CLOEXEC);
	if (image_fd < 0 || fstat(image_fd, &status) ||
	    status.st_size != (off_t)request.image_bytes) {
		fprintf(stderr, "successor image open/size failed errno=%d\n", errno);
		return 1;
	}
	image = mmap(NULL, request.image_bytes, PROT_READ, MAP_PRIVATE,
		     image_fd, 0);
	if (image == MAP_FAILED || digest_image(image, request.image_bytes, digest)) {
		fprintf(stderr, "successor image digest failed errno=%d\n", errno);
		return 2;
	}
	/* Before the first ioctl, so a refused provider set returns while the
	 * old epoch still stands: nothing below this point has been asked to
	 * stage, admit or commit anything.
	 */
	if (validate_continuation(image)) {
		fprintf(stderr,
			"successor continuation provider set failed errno=%d providers=%u edges=%u\n",
			errno, EBPFOS_SUCCESSOR_CONTINUATION_PROVIDERS,
			EBPFOS_SUCCESSOR_CONTINUATION_EDGES);
		return 12;
	}
	component_package_bound = load_component_package(&component_package);
	if (component_package_bound > 0) {
		/* A published package names members this transaction must
		 * load.  Describing them is what turns the manifest into the
		 * artifact set the loader authenticates, and it runs before
		 * the first ioctl so a package that cannot be described leaves
		 * the old epoch untouched.
		 *
		 * The immutable member snapshots are loaded and passed through
		 * the real verifier below. Publication remains a later transaction.
		 */
		if (describe_package_artifacts(&component_package,
					       &component_member_opts,
					       component_artifacts,
					       EBPFOS_PACKAGE_MAX_ENTRIES)) {
			fprintf(stderr,
				"successor component package artifacts refused errno=%d entries=%zu\n",
				errno, component_package.entry_count);
			return 14;
		}
		if (load_package_artifacts(
			    COMPONENT_MEMBER_DIRECTORY, component_artifacts,
			    component_member_snapshots,
			    component_package.entry_count)) {
			fprintf(stderr,
				"successor component member artifacts failed errno=%d entries=%zu\n",
				errno, component_package.entry_count);
			return 14;
		}
		if (ebpfos_prepare_program_artifacts(
			    component_artifacts, component_package.entry_count,
			    &component_prepared)) {
			fprintf(stderr,
				"successor component verifier refused errno=%d member=%zu\n",
				errno, component_prepared.failed_member);
			release_package_artifacts(component_member_snapshots,
						  component_package.entry_count);
			return 14;
		}
		for (component_index = 0;
		     component_index < component_package.entry_count;
		     component_index++) {
			component_load_records[component_index].section =
				component_artifacts[component_index].section;
			component_load_records[component_index].instructions =
				component_artifacts[component_index]
					.expected_insn_count;
			memcpy(component_load_records[component_index]
				       .load_image_sha256,
			       component_artifacts[component_index]
				       .expected_load_image_sha256,
			       EBPFOS_PACKAGE_DIGEST_SIZE);
		}
		if (ebpfos_package_bind(&component_package,
					component_load_records,
					component_package.entry_count)) {
			fprintf(stderr,
				"successor component loaded set disagrees with package errno=%d entries=%zu\n",
				errno, component_package.entry_count);
			ebpfos_discard_prepared_program_set(&component_prepared);
			release_package_artifacts(component_member_snapshots,
						  component_package.entry_count);
			return 14;
		}
		root_fd = open(ROOT_DEVICE, O_RDWR | O_CLOEXEC);
		if (root_fd < 0 ||
		    publish_prepared_package(root_fd, &component_package,
					     component_artifacts,
					     &component_prepared)) {
			fprintf(stderr,
				"successor component package publication failed errno=%d entries=%zu\n",
				errno, component_package.entry_count);
			ebpfos_discard_prepared_program_set(&component_prepared);
			release_package_artifacts(component_member_snapshots,
						  component_package.entry_count);
			return 15;
		}
		ebpfos_discard_prepared_program_set(&component_prepared);
		release_package_artifacts(component_member_snapshots,
					  component_package.entry_count);
		fprintf(stderr,
			"successor component package published entries=%zu epoch=1\n",
			component_package.entry_count);
	}
	if (component_package_bound < 0) {
		fprintf(stderr,
			"successor component package refused errno=%d providers=%u\n",
			errno, EBPFOS_SUCCESSOR_CONTINUATION_PROVIDERS);
		return 13;
	}
	request.user_address = (uint64_t)(uintptr_t)image;
	memcpy(request.image_sha256, digest, sizeof(digest));
	memcpy(request.handoff_sha256, ebpfos_successor_handoff_sha256,
	       sizeof(request.handoff_sha256));
	memcpy(request.handoff_descriptor_identity,
	       ebpfos_successor_handoff_descriptor_identity,
	       sizeof(request.handoff_descriptor_identity));
	memcpy(request.handoff_publish_sha256,
	       ebpfos_successor_handoff_publish_sha256,
	       sizeof(request.handoff_publish_sha256));
	publication_fd = open(EBPFOS_SUCCESSOR_PUBLICATION_PATH,
			      O_RDONLY | O_CLOEXEC);
	if (publication_fd < 0 || fstat(publication_fd, &status) ||
	    status.st_size != (off_t)EBPFOS_SUCCESSOR_PUBLICATION_BYTES) {
		fprintf(stderr, "successor publication open/size failed errno=%d\n",
			errno);
		return 3;
	}
	publication = mmap(NULL, EBPFOS_SUCCESSOR_PUBLICATION_BYTES, PROT_READ,
			   MAP_PRIVATE, publication_fd, 0);
	if (publication == MAP_FAILED ||
	    digest_publication(publication, EBPFOS_SUCCESSOR_PUBLICATION_BYTES,
			       publication_digest) ||
	    validate_publication(publication, EBPFOS_SUCCESSOR_PUBLICATION_BYTES,
				 digest)) {
		fprintf(stderr, "successor publication identity failed errno=%d\n",
			errno);
		return 4;
	}
	for (cpu = 0; cpu < EBPFOS_RUNTIME_SUCCESSOR_CPUS; cpu++) {
		request.cpu_stacks[cpu] = ebpfos_successor_cpu_stacks[cpu];
		request.cpu_contexts[cpu] = ebpfos_successor_cpu_contexts[cpu];
	}
	if (root_fd < 0)
		root_fd = open(ROOT_DEVICE, O_RDWR | O_CLOEXEC);
	if (root_fd < 0 ||
	    ioctl(root_fd, EBPFOS_RUNTIME_ROOT_IOC_SUCCESSOR_STAGE, &request) ||
	    !request.staged || request.mapped_pages != EBPFOS_SUCCESSOR_MAPPED_PAGES ||
	    request.idt_vectors != 256 || request.cpus != 4) {
		fprintf(stderr,
			"successor physical stage failed errno=%d staged=%u pages=%llu\n",
			errno, request.staged,
			(unsigned long long)request.mapped_pages);
		return 5;
	}
	publication_request.user_address = (uint64_t)(uintptr_t)publication;
	memcpy(publication_request.transaction_sha256, publication_digest,
	       sizeof(publication_digest));
	if (ioctl(root_fd, EBPFOS_RUNTIME_ROOT_IOC_SUCCESSOR_PUBLISH,
		  &publication_request) || !publication_request.admitted ||
	    publication_request.published || publication_request.user_address ||
	    publication_request.root_count != EBPFOS_SUCCESSOR_PUBLICATION_ROOTS) {
		fprintf(stderr,
			"successor publication admission failed errno=%d admitted=%u published=%u\n",
			errno, publication_request.admitted,
			publication_request.published);
		return 6;
	}
	memcpy(preflight_request.transaction_sha256, publication_digest,
	       sizeof(publication_digest));
	if (ioctl(root_fd, EBPFOS_RUNTIME_ROOT_IOC_SUCCESSOR_PREFLIGHT,
		  &preflight_request) || !preflight_request.preflighted ||
	    preflight_request.published ||
	    preflight_request.observed_cpus != EBPFOS_RUNTIME_SUCCESSOR_CPUS ||
	    preflight_request.cr3_switched_cpus !=
		EBPFOS_RUNTIME_SUCCESSOR_CPUS ||
	    preflight_request.root_register_cpus !=
		EBPFOS_RUNTIME_SUCCESSOR_CPUS ||
	    preflight_request.reverified_cpus !=
		EBPFOS_RUNTIME_SUCCESSOR_CPUS ||
	    preflight_request.koperation_cpus !=
		EBPFOS_RUNTIME_SUCCESSOR_CPUS ||
	    preflight_request.state_store_cpus !=
		EBPFOS_RUNTIME_SUCCESSOR_CPUS ||
	    preflight_request.idle_entry_cpus !=
		EBPFOS_RUNTIME_SUCCESSOR_CPUS ||
	    preflight_request.component_cpus !=
		EBPFOS_RUNTIME_SUCCESSOR_CPUS) {
		fprintf(stderr,
			"successor handoff preflight failed errno=%d preflighted=%u cpus=%u cr3_cpus=%u root_cpus=%u reverified_cpus=%u koperation_cpus=%u state_store_cpus=%u idle_entry_cpus=%u component_cpus=%u published=%u\n",
			errno, preflight_request.preflighted,
			preflight_request.observed_cpus,
			preflight_request.cr3_switched_cpus,
			preflight_request.root_register_cpus,
			preflight_request.reverified_cpus,
			preflight_request.koperation_cpus,
			preflight_request.state_store_cpus,
			preflight_request.idle_entry_cpus,
			preflight_request.component_cpus,
			preflight_request.published);
		return 7;
	}
	if (emit_success_marker(component_package_bound, &request,
				&preflight_request, digest,
				publication_digest)) {
		fprintf(stderr, "successor success marker write failed errno=%d\n",
			errno);
		return 8;
	}
	if (commit) {
		static const char armed[] =
			"EBPFOS_SELFHOST_SUCCESSOR_PUBLICATION_ARMED "
			"root_publication=IN_PROGRESS donor_return=FORBIDDEN\n";

		if (write(STDOUT_FILENO, armed, sizeof(armed) - 1) !=
		    (ssize_t)(sizeof(armed) - 1))
			return 10;
		memcpy(commit_request.transaction_sha256, publication_digest,
		       sizeof(publication_digest));
		if (ioctl(root_fd, EBPFOS_RUNTIME_ROOT_IOC_SUCCESSOR_COMMIT,
			  &commit_request)) {
			fprintf(stderr, "successor publication commit failed errno=%d\n",
				errno);
			return 11;
		}
		successor_application_workload();
	}
	return 0;
}
