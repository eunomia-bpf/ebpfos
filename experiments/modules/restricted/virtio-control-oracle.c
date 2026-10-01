// SPDX-License-Identifier: MIT
/* Keep a virtio-serial fd open while host hotplug drives control IRQs. */
#define _GNU_SOURCE
#include <bpf/libbpf.h>
#include <fcntl.h>
#include <linux/ebpfos_restricted_work.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <unistd.h>

#ifdef M3_CONFIG_ROUTE
#define SOURCE_NAME "ebpfos_device_work_provider"
#else
#define SOURCE_NAME "ebpfos_vq_work_provider"
#endif

static struct bpf_object *load(const char *path)
{
	struct bpf_object *object = bpf_object__open_file(path, NULL);

	if (libbpf_get_error(object) || bpf_object__load(object)) {
		printf("M3_CONTROL_LOAD_FAIL path=%s\n", path);
		return NULL;
	}
	return object;
}

static int command(int control, unsigned long code,
		   struct ebpfos_restricted_work_request *request)
{
	int result = ioctl(control, code, request);

	if (result)
		printf("M3_CONTROL_IOCTL code=%lu result=%d\n", code, result);
	return result;
}

static int phase(int control, struct ebpfos_restricted_work_request *request,
		 int number, const char *label, int expected)
{
	char device[64];
	unsigned long long native = request->native_entries;
	unsigned long long component = request->component_entries;
	unsigned long long faults = request->faults;
	int fd = -1;

	printf("M3_CONTROL_TRIGGER phase=%d label=%s\n", number, label);
	snprintf(device, sizeof(device), "/dev/vport0p%d", number + 2);
	for (int i = 0; i < 100; i++) {
		fd = open(device, O_RDONLY | O_NONBLOCK | O_CLOEXEC);
		if (fd >= 0)
			break;
		usleep(100000);
	}
	if (fd >= 0)
		close(fd);
	if (command(control, EBPFOS_RESTRICTED_WORK_STATS, request))
		return 1;
	printf("M3_CONTROL_PHASE phase=%s device=%d native=%llu component=%llu hardirq=%llu faults=%llu active=%u\n",
	       label, fd >= 0, request->native_entries,
	       request->component_entries, request->hardirq_entries,
	       request->faults, request->active);
	if (fd < 0)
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
	int port, control;

	setvbuf(stdout, NULL, _IONBF, 0);
	port = open("/dev/vport0p1", O_RDONLY | O_NONBLOCK | O_CLOEXEC);
	control = open("/dev/ebpfos-restricted-work", O_RDWR | O_CLOEXEC);
	printf("M3_CONTROL_OPEN port=%d control=%d\n", port, control);
	if (port < 0 || control < 0 ||
	    command(control, EBPFOS_RESTRICTED_WORK_NEXT, &request) ||
#ifdef M3_CONFIG_ROUTE
	    command(control, EBPFOS_RESTRICTED_WORK_NEXT, &request) ||
#endif
	    command(control, EBPFOS_RESTRICTED_WORK_STATS, &request))
		return 1;
	printf("M3_CONTROL_ROUTE id=%llu\n", request.id);
	if (phase(control, &request, 0, "native", 0))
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
	    phase(control, &request, 1, "fault", 1) ||
	    command(control, EBPFOS_RESTRICTED_WORK_DETACH, &request))
		return 1;
	program = bpf_object__find_program_by_name(source, SOURCE_NAME);
	if (!program)
		return 1;
	request.prog_fd = bpf_program__fd(program);
	request.active = 1;
	if (command(control, EBPFOS_RESTRICTED_WORK_ATTACH, &request) ||
	    command(control, EBPFOS_RESTRICTED_WORK_SWITCH, &request) ||
	    command(control, EBPFOS_RESTRICTED_WORK_STATS, &request) ||
	    phase(control, &request, 2, "component", 2))
		return 1;
	request.active = 0;
	if (command(control, EBPFOS_RESTRICTED_WORK_SWITCH, &request) ||
	    command(control, EBPFOS_RESTRICTED_WORK_STATS, &request) ||
	    phase(control, &request, 3, "return_native", 0) ||
	    command(control, EBPFOS_RESTRICTED_WORK_DETACH, &request))
		return 1;
	bpf_object__close(source);
	bpf_object__close(fault);
	close(control);
	close(port);
	puts("M3_CONTROL_PASS");
	return 0;
}
