// SPDX-License-Identifier: MIT
/* Hold /dev/vda open while QMP resizes its live virtio block backend. */
#define _GNU_SOURCE
#include <bpf/libbpf.h>
#include <fcntl.h>
#include <linux/ebpfos_restricted_work.h>
#include <linux/fs.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

static struct bpf_object *load(const char *path)
{
	struct bpf_object *object = bpf_object__open_file(path, NULL);

	if (libbpf_get_error(object) || bpf_object__load(object)) {
		printf("M3_BLK_LOAD_FAIL path=%s\n", path);
		return NULL;
	}
	return object;
}

static int command(int control, unsigned long code,
		   struct ebpfos_restricted_work_request *request)
{
	int result = ioctl(control, code, request);

	if (result)
		printf("M3_BLK_IOCTL code=%lu result=%d\n", code, result);
	return result;
}

static int phase(int fd, int control,
		 struct ebpfos_restricted_work_request *request,
		 int number, const char *label, int expected)
{
	const uint64_t size = (uint64_t)(20 + number * 4) << 20;
	unsigned long long native = request->native_entries;
	unsigned long long component = request->component_entries;
	unsigned long long faults = request->faults;
	unsigned char *buffer;
	uint64_t observed = 0;
	int result = 0;

	printf("M3_BLK_TRIGGER phase=%d label=%s\n", number, label);
	for (int i = 0; i < 100; i++) {
		if (ioctl(fd, BLKGETSIZE64, &observed) == 0 && observed == size)
			break;
		usleep(100000);
	}
	if (observed != size || posix_memalign((void **)&buffer, 4096, 4096))
		return 1;
	memset(buffer, 0x40 + number, 4096);
	if (pwrite(fd, buffer, 4096, size - 4096) != 4096)
		result = 1;
	memset(buffer, 0, 4096);
	if (pread(fd, buffer, 4096, size - 4096) != 4096)
		result = 1;
	for (int i = 0; i < 4096; i++)
		if (buffer[i] != 0x40 + number)
			result = 1;
	free(buffer);
	if (command(control, EBPFOS_RESTRICTED_WORK_STATS, request))
		return 1;
	printf("M3_BLK_PHASE phase=%s size=%llu io=%d native=%llu component=%llu hardirq=%llu faults=%llu active=%u\n",
	       label, (unsigned long long)observed, result,
	       request->native_entries, request->component_entries,
	       request->hardirq_entries, request->faults, request->active);
	if (result)
		return 1;
	if (expected == 0)
		return request->native_entries <= native ||
		       request->component_entries != component;
	if (expected == 1)
		return request->faults <= faults || request->active ||
		       request->native_entries <= native;
	return request->component_entries <= component ||
	       request->native_entries != native || request->faults != faults;
}

int main(void)
{
	struct ebpfos_restricted_work_request request = {.prog_fd = -1};
	struct bpf_object *fault, *source;
	struct bpf_program *program;
	uint64_t initial = 0;
	int fd, control;

	setvbuf(stdout, NULL, _IONBF, 0);
	fd = open("/dev/vda", O_RDWR | O_DIRECT | O_CLOEXEC);
	control = open("/dev/ebpfos-restricted-work", O_RDWR | O_CLOEXEC);
	if (fd >= 0)
		ioctl(fd, BLKGETSIZE64, &initial);
	printf("M3_BLK_OPEN fd=%d control=%d size=%llu\n",
	       fd, control, (unsigned long long)initial);
	if (fd < 0 || control < 0 || initial != (16ULL << 20) ||
	    command(control, EBPFOS_RESTRICTED_WORK_NEXT, &request) ||
	    command(control, EBPFOS_RESTRICTED_WORK_STATS, &request))
		return 1;
	printf("M3_BLK_ROUTE id=%llu\n", request.id);
	if (phase(fd, control, &request, 0, "native", 0))
		return 1;
	fault = load("/fault.bpf.o");
	source = load("/source.bpf.o");
	if (!fault || !source)
		return 1;
	program = bpf_object__find_program_by_name(fault, "fault_irq");
	if (!program)
		return 1;
	request.prog_fd = bpf_program__fd(program);
	request.active = 1;
	if (command(control, EBPFOS_RESTRICTED_WORK_ATTACH, &request) ||
	    command(control, EBPFOS_RESTRICTED_WORK_SWITCH, &request) ||
	    command(control, EBPFOS_RESTRICTED_WORK_STATS, &request) ||
	    phase(fd, control, &request, 1, "fault", 1) ||
	    command(control, EBPFOS_RESTRICTED_WORK_DETACH, &request))
		return 1;
	program = bpf_object__find_program_by_name(source,
				"ebpfos_device_work_provider");
	if (!program)
		return 1;
	request.prog_fd = bpf_program__fd(program);
	request.active = 1;
	if (command(control, EBPFOS_RESTRICTED_WORK_ATTACH, &request) ||
	    command(control, EBPFOS_RESTRICTED_WORK_SWITCH, &request) ||
	    command(control, EBPFOS_RESTRICTED_WORK_STATS, &request) ||
	    phase(fd, control, &request, 2, "component", 2))
		return 1;
	request.active = 0;
	if (command(control, EBPFOS_RESTRICTED_WORK_SWITCH, &request) ||
	    command(control, EBPFOS_RESTRICTED_WORK_STATS, &request) ||
	    phase(fd, control, &request, 3, "return_native", 0) ||
	    command(control, EBPFOS_RESTRICTED_WORK_DETACH, &request))
		return 1;
	bpf_object__close(source);
	bpf_object__close(fault);
	close(control);
	close(fd);
	puts("M3_BLK_PASS");
	return 0;
}
