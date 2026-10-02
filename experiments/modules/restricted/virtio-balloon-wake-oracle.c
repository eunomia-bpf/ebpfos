// SPDX-License-Identifier: MIT
/* Exercise an IRQ wake route while QMP changes the live balloon target. */
#define _GNU_SOURCE
#include <bpf/libbpf.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos_restricted_irq_event.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <unistd.h>

static struct bpf_object *load(const char *path)
{
	struct bpf_object *object = bpf_object__open_file(path, NULL);

	if (libbpf_get_error(object) || bpf_object__load(object)) {
		printf("M3_BALLOON_LOAD_FAIL path=%s\n", path);
		return NULL;
	}
	return object;
}

static int command(int control, unsigned long code,
		   struct ebpfos_restricted_irq_event_request *request)
{
	int result = ioctl(control, code, request);

	if (result)
		printf("M3_BALLOON_IOCTL code=%lu errno=%d\n", code, errno);
	return result;
}

static int phase(int control, int number,
	 struct ebpfos_restricted_irq_event_request *request,
	 unsigned long long before, int metric)
{
	int observed = 0;

	printf("M3_BALLOON_TRIGGER phase=%d\n", number);
	for (int i = 0; i < 750; i++) {
		if (command(control, EBPFOS_RESTRICTED_IRQ_EVENT_STATS, request))
			return 1;
		observed = metric == 0 ? request->native_entries > before :
			metric == 1 ? request->faults > before :
			request->component_entries > before;
		if (observed)
			break;
		usleep(20000);
	}
	printf("M3_BALLOON_PHASE phase=%d observed=%d native=%llu component=%llu hardirq=%llu faults=%llu active=%u\n",
	       number, observed, request->native_entries,
	       request->component_entries, request->hardirq_entries,
	       request->faults, request->active);
	return !observed;
}

int main(void)
{
	struct ebpfos_restricted_irq_event_request request = {
		.fd = -1, .prog_fd = -1,
	};
	struct bpf_object *fault, *source;
	struct bpf_program *program;
	unsigned long long native_before, component_before, faults_before;
	int control;

	setvbuf(stdout, NULL, _IONBF, 0);
	control = open("/dev/ebpfos-restricted-irq-event", O_RDWR | O_CLOEXEC);
	printf("M3_BALLOON_OPEN control=%d\n", control);
	if (control < 0 ||
	    command(control, EBPFOS_RESTRICTED_IRQ_EVENT_NEXT, &request))
		return 1;
	printf("M3_BALLOON_ROUTE id=%u\n", request.id);
	if (command(control, EBPFOS_RESTRICTED_IRQ_EVENT_STATS, &request))
		return 1;
	native_before = request.native_entries;
	if (phase(control, 0, &request, native_before, 0))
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
	if (command(control, EBPFOS_RESTRICTED_IRQ_EVENT_STATS, &request))
		return 1;
	faults_before = request.faults;
	request.active = 1;
	if (command(control, EBPFOS_RESTRICTED_IRQ_EVENT_SWITCH, &request) ||
	    phase(control, 1, &request, faults_before, 1) || request.active ||
	    command(control, EBPFOS_RESTRICTED_IRQ_EVENT_DETACH, &request))
		return 1;
	program = bpf_object__find_program_by_name(source,
					    "ebpfos_vq_wake_provider");
	if (!program)
		return 1;
	request.prog_fd = bpf_program__fd(program);
	if (command(control, EBPFOS_RESTRICTED_IRQ_EVENT_ATTACH, &request) ||
	    command(control, EBPFOS_RESTRICTED_IRQ_EVENT_STATS, &request))
		return 1;
	native_before = request.native_entries;
	component_before = request.component_entries;
	faults_before = request.faults;
	request.active = 1;
	if (command(control, EBPFOS_RESTRICTED_IRQ_EVENT_SWITCH, &request) ||
	    phase(control, 2, &request, component_before, 2) ||
	    request.native_entries != native_before ||
	    !request.hardirq_entries || request.faults != faults_before)
		return 1;
	request.active = 0;
	if (command(control, EBPFOS_RESTRICTED_IRQ_EVENT_SWITCH, &request) ||
	    phase(control, 3, &request, native_before, 0) ||
	    command(control, EBPFOS_RESTRICTED_IRQ_EVENT_DETACH, &request))
		return 1;
	bpf_object__close(source);
	bpf_object__close(fault);
	close(control);
	puts("M3_BALLOON_PASS");
	return 0;
}
