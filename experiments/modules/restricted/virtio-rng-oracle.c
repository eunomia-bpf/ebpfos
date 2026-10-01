// SPDX-License-Identifier: MIT
/* Hold /dev/hwrng open across source callback cutover and rollback. */
#define _GNU_SOURCE
#include <bpf/libbpf.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos_restricted_completion.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

static struct bpf_object *load(const char *path)
{
	struct bpf_object *object = bpf_object__open_file(path, NULL);

	if (libbpf_get_error(object) || bpf_object__load(object)) {
		printf("M3_RNG_LOAD_FAIL path=%s\n", path);
		return NULL;
	}
	return object;
}

static int command(int control, unsigned long code,
		   struct ebpfos_restricted_completion_request *request)
{
	int result = ioctl(control, code, request);

	if (result)
		printf("M3_RNG_IOCTL code=%lu result=%d errno=%d\n",
		       code, result, errno);
	return result;
}

static int workload(int fd, const char *phase)
{
	unsigned char buffer[256];
	unsigned int checksum = 0;
	int result = 0;

	for (int i = 0; i < 4; i++) {
		size_t received = 0;
		while (received < sizeof(buffer)) {
			ssize_t count = read(fd, buffer + received,
					     sizeof(buffer) - received);
			if (count <= 0) {
				result = 1;
				break;
			}
			received += count;
		}
		if (received != sizeof(buffer))
			break;
		for (size_t j = 0; j < sizeof(buffer); j++)
			checksum += buffer[j];
	}
	printf("M3_RNG_READ phase=%s result=%d checksum=%u\n",
	       phase, result, checksum);
	return result;
}

int main(void)
{
	struct ebpfos_restricted_completion_request request = {.prog_fd = -1};
	struct bpf_object *fault, *source;
	struct bpf_program *program;
	unsigned long long native_before, component_before, faults_before;
	int fd, control;

	setvbuf(stdout, NULL, _IONBF, 0);
	fd = open("/dev/hwrng", O_RDONLY | O_CLOEXEC);
	control = open("/dev/ebpfos-restricted-completion", O_RDWR | O_CLOEXEC);
	printf("M3_RNG_OPEN fd=%d control=%d\n", fd, control);
	if (fd < 0 || control < 0 || workload(fd, "native"))
		return 1;
	if (command(control, EBPFOS_RESTRICTED_COMPLETION_NEXT, &request))
		return 1;
	printf("M3_RNG_ROUTE id=%llu\n", request.id);
	fault = load("/fault.bpf.o");
	source = load("/source.bpf.o");
	if (!fault || !source)
		return 1;
	program = bpf_object__find_program_by_name(fault, "fault_irq");
	if (!program)
		return 1;
	request.prog_fd = bpf_program__fd(program);
	if (command(control, EBPFOS_RESTRICTED_COMPLETION_ATTACH, &request) ||
	    command(control, EBPFOS_RESTRICTED_COMPLETION_STATS, &request))
		return 1;
	faults_before = request.faults;
	request.active = 1;
	if (command(control, EBPFOS_RESTRICTED_COMPLETION_SWITCH, &request) ||
	    workload(fd, "fault") ||
	    command(control, EBPFOS_RESTRICTED_COMPLETION_STATS, &request))
		return 1;
	printf("M3_RNG_FAULT faults=%llu active=%u native=%llu component=%llu\n",
	       request.faults, request.active, request.native_entries,
	       request.component_entries);
	if (request.faults <= faults_before || request.active ||
	    command(control, EBPFOS_RESTRICTED_COMPLETION_DETACH, &request))
		return 1;
	faults_before = request.faults;
	program = bpf_object__find_program_by_name(source,
				"ebpfos_vq_completion_provider");
	if (!program)
		return 1;
	request.prog_fd = bpf_program__fd(program);
	request.active = 0;
	if (command(control, EBPFOS_RESTRICTED_COMPLETION_ATTACH, &request) ||
	    workload(fd, "attached_native") ||
	    command(control, EBPFOS_RESTRICTED_COMPLETION_STATS, &request))
		return 1;
	native_before = request.native_entries;
	component_before = request.component_entries;
	request.active = 1;
	if (command(control, EBPFOS_RESTRICTED_COMPLETION_SWITCH, &request) ||
	    workload(fd, "component") ||
	    command(control, EBPFOS_RESTRICTED_COMPLETION_STATS, &request))
		return 1;
	printf("M3_RNG_TAKEOVER native=%llu component=%llu hardirq=%llu faults=%llu\n",
	       request.native_entries, request.component_entries,
	       request.hardirq_entries, request.faults);
	if (request.native_entries != native_before ||
	    request.component_entries <= component_before ||
	    !request.hardirq_entries || request.faults != faults_before)
		return 1;
	request.active = 0;
	if (command(control, EBPFOS_RESTRICTED_COMPLETION_SWITCH, &request) ||
	    workload(fd, "return_native") ||
	    command(control, EBPFOS_RESTRICTED_COMPLETION_STATS, &request))
		return 1;
	printf("M3_RNG_RETURN native=%llu component=%llu\n",
	       request.native_entries, request.component_entries);
	if (request.native_entries <= native_before ||
	    command(control, EBPFOS_RESTRICTED_COMPLETION_DETACH, &request))
		return 1;
	bpf_object__close(source);
	bpf_object__close(fault);
	close(control);
	close(fd);
	puts("M3_RNG_PASS");
	return 0;
}
