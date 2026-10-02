// SPDX-License-Identifier: MIT
/* Hold one direct-I/O block fd across source IRQ cutover and rollback. */
#define _GNU_SOURCE
#include <bpf/libbpf.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos_restricted_vq_drain.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

static struct bpf_object *load(const char *path)
{
	struct bpf_object *object = bpf_object__open_file(path, NULL);

	if (libbpf_get_error(object) || bpf_object__load(object)) {
		printf("M3_VBLK_LOAD_FAIL path=%s\n", path);
		return NULL;
	}
	return object;
}

static int command(int control, unsigned long code,
		   struct ebpfos_restricted_vq_drain_request *request)
{
	int result = ioctl(control, code, request);

	if (result)
		printf("M3_VBLK_IOCTL code=%lu result=%d errno=%d\n",
		       code, result, errno);
	return result;
}

static int workload(int fd, const char *phase, int repeats, int seed)
{
	unsigned char *write_buffer, *read_buffer;
	unsigned int checksum = 0;
	int error = 1;

	if (posix_memalign((void **)&write_buffer, 4096, 4096) ||
	    posix_memalign((void **)&read_buffer, 4096, 4096))
		return 1;
	for (int i = 0; i < repeats; i++) {
		off_t offset = (i % 16) * 4096;
		ssize_t written, read_count;

		memset(write_buffer, seed + i, 4096);
		written = pwrite(fd, write_buffer, 4096, offset);
		read_count = pread(fd, read_buffer, 4096, offset);
		if (written != 4096 || read_count != 4096 ||
		    memcmp(write_buffer, read_buffer, 4096)) {
			printf("M3_VBLK_WORK_FAIL phase=%s step=%d write=%zd read=%zd errno=%d\n",
			       phase, i, written, read_count, errno);
			goto out;
		}
		for (int j = 0; j < 4096; j++)
			checksum += read_buffer[j];
	}
	printf("M3_VBLK_WORK phase=%s pairs=%d checksum=%u\n",
	       phase, repeats, checksum);
	error = 0;
out:
	free(read_buffer);
	free(write_buffer);
	return error;
}

int main(void)
{
	struct ebpfos_restricted_vq_drain_request request = {.prog_fd = -1};
	struct bpf_object *fault, *source;
	struct bpf_program *program;
	unsigned long long native_before, component_before, faults_before;
	int fd, control;

	setvbuf(stdout, NULL, _IONBF, 0);
	fd = open("/dev/vda", O_RDWR | O_DIRECT | O_CLOEXEC);
	control = open("/dev/ebpfos-restricted-vq-drain", O_RDWR | O_CLOEXEC);
	printf("M3_VBLK_OPEN fd=%d control=%d\n", fd, control);
	if (fd < 0 || control < 0 || workload(fd, "native", 4, 11))
		return 1;
	if (command(control, EBPFOS_RESTRICTED_VQ_DRAIN_NEXT, &request))
		return 1;
	printf("M3_VBLK_ROUTE id=%llu\n", request.id);
	fault = load("/fault.bpf.o");
	source = load("/source.bpf.o");
	if (!fault || !source)
		return 1;
	program = bpf_object__find_program_by_name(fault, "fault_irq");
	if (!program)
		return 1;
	request.prog_fd = bpf_program__fd(program);
	if (command(control, EBPFOS_RESTRICTED_VQ_DRAIN_ATTACH, &request) ||
	    command(control, EBPFOS_RESTRICTED_VQ_DRAIN_STATS, &request))
		return 1;
	faults_before = request.faults;
	request.active = 1;
	if (command(control, EBPFOS_RESTRICTED_VQ_DRAIN_SWITCH, &request) ||
	    workload(fd, "fault", 4, 31) ||
	    command(control, EBPFOS_RESTRICTED_VQ_DRAIN_STATS, &request))
		return 1;
	printf("M3_VBLK_FAULT faults=%llu active=%u native=%llu component=%llu\n",
	       request.faults, request.active, request.native_entries,
	       request.component_entries);
	if (request.faults <= faults_before || request.active ||
	    command(control, EBPFOS_RESTRICTED_VQ_DRAIN_DETACH, &request))
		return 1;
	faults_before = request.faults;
	program = bpf_object__find_program_by_name(
		source, "ebpfos_vq_request_drain_provider");
	if (!program)
		return 1;
	request.prog_fd = bpf_program__fd(program);
	request.active = 0;
	if (command(control, EBPFOS_RESTRICTED_VQ_DRAIN_ATTACH, &request) ||
	    workload(fd, "attached_native", 4, 51) ||
	    command(control, EBPFOS_RESTRICTED_VQ_DRAIN_STATS, &request))
		return 1;
	native_before = request.native_entries;
	component_before = request.component_entries;
	request.active = 1;
	if (command(control, EBPFOS_RESTRICTED_VQ_DRAIN_SWITCH, &request) ||
	    workload(fd, "component", 16, 71) ||
	    command(control, EBPFOS_RESTRICTED_VQ_DRAIN_STATS, &request))
		return 1;
	printf("M3_VBLK_TAKEOVER native=%llu component=%llu hardirq=%llu faults=%llu\n",
	       request.native_entries, request.component_entries,
	       request.hardirq_entries, request.faults);
	if (request.native_entries != native_before ||
	    request.component_entries <= component_before ||
	    !request.hardirq_entries || request.faults != faults_before)
		return 1;
	request.active = 0;
	if (command(control, EBPFOS_RESTRICTED_VQ_DRAIN_SWITCH, &request) ||
	    workload(fd, "return_native", 4, 91) ||
	    command(control, EBPFOS_RESTRICTED_VQ_DRAIN_STATS, &request))
		return 1;
	printf("M3_VBLK_RETURN native=%llu component=%llu\n",
	       request.native_entries, request.component_entries);
	if (request.native_entries <= native_before ||
	    command(control, EBPFOS_RESTRICTED_VQ_DRAIN_DETACH, &request))
		return 1;
	bpf_object__close(source);
	bpf_object__close(fault);
	close(control);
	close(fd);
	puts("M3_VBLK_PASS");
	return 0;
}
