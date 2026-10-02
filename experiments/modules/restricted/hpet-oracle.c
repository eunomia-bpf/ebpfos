// SPDX-License-Identifier: MIT
/* A single live HPET fd across native, fallback, takeover and rollback. */
#define _GNU_SOURCE
#include <bpf/libbpf.h>
#include <fcntl.h>
#include <linux/ebpfos_restricted_irq_event.h>
#include <linux/hpet.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

static int command(int control, unsigned long code,
                   struct ebpfos_restricted_irq_event_request *request)
{
	int result = ioctl(control, code, request);
	if (result)
		printf("M3_HPET_IOCTL code=%lu result=%d\n", code, result);
	return result;
}

static int workload(int fd, const char *phase)
{
	unsigned long count = 0;
	int result;
	sleep(1);
	result = read(fd, &count, sizeof(count));
	printf("M3_HPET_READ phase=%s result=%d count=%lu\n", phase, result, count);
	return result != sizeof(count) || !count;
}

static struct bpf_object *load(const char *path)
{
	struct bpf_object *object = bpf_object__open_file(path, NULL);
	if (libbpf_get_error(object) || bpf_object__load(object)) {
		printf("M3_HPET_LOAD_FAIL path=%s\n", path);
		return NULL;
	}
	return object;
}

int main(void)
{
	struct ebpfos_restricted_irq_event_request request = {.prog_fd = -1};
	struct bpf_object *fault, *source;
	struct bpf_program *program;
	unsigned long long native_before, native_mode, component_before;
	int fd, control;

	setvbuf(stdout, NULL, _IONBF, 0);
	fd = open("/dev/hpet", O_RDONLY | O_NONBLOCK | O_CLOEXEC);
	control = open("/dev/ebpfos-restricted-irq-event", O_RDWR | O_CLOEXEC);
	printf("M3_HPET_OPEN fd=%d control=%d\n", fd, control);
	if (fd < 0 || control < 0)
		return 1;
	request.fd = fd;
	if (ioctl(fd, HPET_IRQFREQ, 64UL) || ioctl(fd, HPET_EPI, 0) ||
	    ioctl(fd, HPET_IE_ON, 0) || workload(fd, "native"))
		return 1;
	fault = load("/fault.bpf.o");
	source = load("/source.bpf.o");
	if (!fault || !source)
		return 1;
	program = bpf_object__find_program_by_name(fault, "fault_irq");
	if (!program)
		return 1;
	request.prog_fd = bpf_program__fd(program);
	if (command(control, EBPFOS_RESTRICTED_IRQ_EVENT_ATTACH, &request))
		return 1;
	request.active = 1;
	if (command(control, EBPFOS_RESTRICTED_IRQ_EVENT_SWITCH, &request) ||
	    workload(fd, "fault") ||
	    command(control, EBPFOS_RESTRICTED_IRQ_EVENT_STATS, &request))
		return 1;
	printf("M3_HPET_FAULT faults=%llu active=%u native=%llu component=%llu\n",
	       request.faults, request.active, request.native_entries,
	       request.component_entries);
	if (request.faults != 1 || request.active || !request.native_entries ||
	    request.component_entries ||
	    command(control, EBPFOS_RESTRICTED_IRQ_EVENT_DETACH, &request))
		return 1;
	program = bpf_object__find_program_by_name(source, "ebpfos_irq_provider");
	if (!program)
		return 1;
	request.prog_fd = bpf_program__fd(program);
	request.active = 0;
	if (command(control, EBPFOS_RESTRICTED_IRQ_EVENT_ATTACH, &request) ||
	    workload(fd, "attached_native") ||
	    command(control, EBPFOS_RESTRICTED_IRQ_EVENT_STATS, &request))
		return 1;
	native_before = request.native_entries;
	request.active = 1;
	if (command(control, EBPFOS_RESTRICTED_IRQ_EVENT_SWITCH, &request) ||
	    workload(fd, "component") ||
	    command(control, EBPFOS_RESTRICTED_IRQ_EVENT_STATS, &request))
		return 1;
	printf("M3_HPET_TAKEOVER native=%llu component=%llu hardirq=%llu faults=%llu\n",
	       request.native_entries, request.component_entries,
	       request.hardirq_entries, request.faults);
	if (request.native_entries != native_before || !request.component_entries ||
	    !request.hardirq_entries || request.faults)
		return 1;
	if (ioctl(fd, HPET_IE_OFF, 0) || ioctl(fd, HPET_DPI, 0) ||
	    ioctl(fd, HPET_IE_ON, 0) ||
	    command(control, EBPFOS_RESTRICTED_IRQ_EVENT_STATS, &request))
		return 1;
	component_before = request.component_entries;
	if (workload(fd, "nonperiodic_native") ||
	    command(control, EBPFOS_RESTRICTED_IRQ_EVENT_STATS, &request))
		return 1;
	printf("M3_HPET_MODE_NATIVE native=%llu component=%llu active=%u\n",
	       request.native_entries, request.component_entries, request.active);
	if (request.native_entries <= native_before ||
	    request.component_entries != component_before || !request.active)
		return 1;
	native_mode = request.native_entries;
	if (ioctl(fd, HPET_IE_OFF, 0) || ioctl(fd, HPET_EPI, 0) ||
	    ioctl(fd, HPET_IE_ON, 0) || workload(fd, "periodic_component") ||
	    command(control, EBPFOS_RESTRICTED_IRQ_EVENT_STATS, &request))
		return 1;
	printf("M3_HPET_MODE_COMPONENT native=%llu component=%llu active=%u\n",
	       request.native_entries, request.component_entries, request.active);
	if (request.native_entries != native_mode ||
	    request.component_entries <= component_before || !request.active ||
	    request.faults)
		return 1;
	component_before = request.component_entries;
	request.active = 0;
	if (command(control, EBPFOS_RESTRICTED_IRQ_EVENT_SWITCH, &request) ||
	    workload(fd, "return_native") ||
	    command(control, EBPFOS_RESTRICTED_IRQ_EVENT_STATS, &request))
		return 1;
	printf("M3_HPET_RETURN native=%llu component=%llu\n",
	       request.native_entries, request.component_entries);
	if (request.native_entries <= native_mode ||
	    request.component_entries != component_before ||
	    command(control, EBPFOS_RESTRICTED_IRQ_EVENT_DETACH, &request))
		return 1;
	bpf_object__close(source);
	bpf_object__close(fault);
	close(control);
	close(fd);
	puts("M3_HPET_PASS");
	return 0;
}
