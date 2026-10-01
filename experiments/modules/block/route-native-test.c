// SPDX-License-Identifier: MIT
/* Keep direct I/O active while the generated block route switches epochs. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <linux/ebpfos_bops_route.h>

#define PAGE_BYTES 4096
#define PAGES 512

static atomic_int progress;
static int block_fd;

static void *write_pages(void *unused)
{
	unsigned char *page;

	(void)unused;
	if (posix_memalign((void **)&page, PAGE_BYTES, PAGE_BYTES))
		return (void *)1;
	for (int i = 0; i < PAGES; i++) {
		memset(page, (unsigned char)(i * 73), PAGE_BYTES);
		if (pwrite(block_fd, page, PAGE_BYTES, (off_t)i * PAGE_BYTES) != PAGE_BYTES) {
			perror("pwrite");
			free(page);
			return (void *)1;
		}
		atomic_store(&progress, i + 1);
		if (i % 8 == 0)
			usleep(1000);
	}
	free(page);
	return NULL;
}

int main(void)
{
	struct ebpfos_bops_route_request req = {
		.handle = 0x4252440000000001ULL, .role = 1,
	};
	unsigned char *page;
	void *thread_result;
	pthread_t worker;
	int control, at_switch;

	block_fd = open("/dev/ram0", O_RDWR | O_DIRECT);
	control = open("/dev/ebpfos-block-route", O_RDWR);
	if (block_fd < 0 || control < 0) {
		perror("open");
		return 1;
	}
	req.fd = block_fd;
	if (ioctl(control, EBPFOS_BOPS_ROUTE_IOC_ATTACH, &req)) {
		perror("attach");
		return 1;
	}
	if (pthread_create(&worker, NULL, write_pages, NULL))
		return 1;
	while (atomic_load(&progress) < 32)
		usleep(1000);
	at_switch = atomic_load(&progress);
	req.flags = EBPFOS_BOPS_ROUTE_F_COMPONENT;
	if (at_switch >= PAGES ||
	    ioctl(control, EBPFOS_BOPS_ROUTE_IOC_QUIESCE, &req) ||
	    ioctl(control, EBPFOS_BOPS_ROUTE_IOC_SWITCH, &req) ||
	    ioctl(control, EBPFOS_BOPS_ROUTE_IOC_RESUME, &req)) {
		perror("route switch");
		return 1;
	}
	pthread_join(worker, &thread_result);
	if (thread_result || posix_memalign((void **)&page, PAGE_BYTES, PAGE_BYTES))
		return 1;
	for (int i = 0; i < PAGES; i++) {
		if (pread(block_fd, page, PAGE_BYTES, (off_t)i * PAGE_BYTES) != PAGE_BYTES) {
			perror("pread");
			return 1;
		}
		for (int j = 0; j < PAGE_BYTES; j++)
			if (page[j] != (unsigned char)(i * 73)) {
				fprintf(stderr, "mismatch page=%d byte=%d\n", i, j);
				return 1;
			}
	}
	free(page);
	if (ioctl(control, EBPFOS_BOPS_ROUTE_IOC_STATS, &req) ||
	    !req.linux_entries || !req.faults || req.component_entries ||
	    ioctl(control, EBPFOS_BOPS_ROUTE_IOC_DETACH, &req)) {
		perror("route stats/detach");
		return 1;
	}
	printf("M1_ROUTE_FAULT_ROLLBACK_OK switch_page=%d linux_entries=%llu faults=%llu\n",
	       at_switch, (unsigned long long)req.linux_entries,
	       (unsigned long long)req.faults);
	return 0;
}
