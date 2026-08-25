// SPDX-License-Identifier: MIT
#define _GNU_SOURCE
#include "ebpfos-sha256.h"
#include "successor-donor-contract.h"

#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos_runtime.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

#define ROOT_DEVICE "/dev/ebpfos-root"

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

int main(void)
{
	struct ebpfos_runtime_successor_stage request = {
		.version = EBPFOS_RUNTIME_ROOT_ABI_VERSION,
		.image_bytes = EBPFOS_SUCCESSOR_IMAGE_BYTES,
		.physical_base = EBPFOS_SUCCESSOR_PHYSICAL_LOAD_BASE,
		.virtual_base = EBPFOS_SUCCESSOR_VIRTUAL_BASE,
		.cr3 = EBPFOS_SUCCESSOR_CR3,
		.idtr = EBPFOS_SUCCESSOR_IDT,
		.lstar = EBPFOS_SUCCESSOR_LSTAR,
		.cpu_root = EBPFOS_SUCCESSOR_CPU_ROOT_ENTRY,
		.mapped_pages = EBPFOS_SUCCESSOR_MAPPED_PAGES,
		.idt_vectors = 256,
		.cpus = EBPFOS_RUNTIME_SUCCESSOR_CPUS,
	};
	unsigned char digest[EBPFOS_SHA256_SIZE];
	struct stat status;
	void *image;
	int image_fd, root_fd;
	unsigned int cpu;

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
	request.user_address = (uint64_t)(uintptr_t)image;
	memcpy(request.image_sha256, digest, sizeof(digest));
	for (cpu = 0; cpu < EBPFOS_RUNTIME_SUCCESSOR_CPUS; cpu++) {
		request.cpu_stacks[cpu] = ebpfos_successor_cpu_stacks[cpu];
		request.cpu_contexts[cpu] = ebpfos_successor_cpu_contexts[cpu];
	}
	root_fd = open(ROOT_DEVICE, O_RDWR | O_CLOEXEC);
	if (root_fd < 0 ||
	    ioctl(root_fd, EBPFOS_RUNTIME_ROOT_IOC_SUCCESSOR_STAGE, &request) ||
	    !request.staged || request.mapped_pages != EBPFOS_SUCCESSOR_MAPPED_PAGES ||
	    request.idt_vectors != 256 || request.cpus != 4) {
		fprintf(stderr,
			"successor physical stage failed errno=%d staged=%u pages=%llu\n",
			errno, request.staged,
			(unsigned long long)request.mapped_pages);
		return 3;
	}
	printf("EBPFOS_SELFHOST_SUCCESSOR_STAGE_PASS bytes=%llu physical=%016llx "
	       "cr3=%016llx idtr=%016llx lstar=%016llx cpu_root=%016llx "
	       "mapped_pages=%llu idt_vectors=%u cpus=%u digest=sha256:",
	       (unsigned long long)request.image_bytes,
	       (unsigned long long)request.physical_base,
	       (unsigned long long)request.cr3,
	       (unsigned long long)request.idtr,
	       (unsigned long long)request.lstar,
	       (unsigned long long)request.cpu_root,
	       (unsigned long long)request.mapped_pages,
	       request.idt_vectors, request.cpus);
	for (cpu = 0; cpu < sizeof(digest); cpu++)
		printf("%02x", digest[cpu]);
	puts(" root_publication=NOT_PERFORMED execution_ready=0");
	return 0;
}
