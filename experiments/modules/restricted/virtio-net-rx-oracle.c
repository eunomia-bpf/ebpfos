// SPDX-License-Identifier: MIT
/* Hold a socket open while live virtio-net RX changes callback owner. */
#define _GNU_SOURCE
#include <bpf/libbpf.h>
#include <fcntl.h>
#include <linux/ebpfos_restricted_napi.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>

#ifdef M3_NAPI_TX
#define M3_NAPI_TAG "M3_TX"
#define M3_ROUTE_ORDINAL 2
#else
#define M3_NAPI_TAG "M3_RX"
#define M3_ROUTE_ORDINAL 1
#endif

static struct bpf_object *load(const char *path)
{
	struct bpf_object *object = bpf_object__open_file(path, NULL);

	if (libbpf_get_error(object) || bpf_object__load(object)) {
		printf(M3_NAPI_TAG "_LOAD_FAIL path=%s\n", path);
		return NULL;
	}
	return object;
}

static int command(int fd, unsigned long code,
		   struct ebpfos_restricted_napi_request *request)
{
	int result = ioctl(fd, code, request);

	if (result)
		printf(M3_NAPI_TAG "_IOCTL code=%lu result=%d\n", code, result);
	return result;
}

static int phase(int control, struct ebpfos_restricted_napi_request *request,
		 const char *label, int expected)
{
	unsigned long long before_native = request->native_entries;
	unsigned long long before_component = request->component_entries;
	unsigned long long before_faults = request->faults;
	int ping;

	printf(M3_NAPI_TAG "_TRIGGER phase=%s\n", label);
	ping = system("/bin/busybox ping -c 3 -W 2 10.0.2.2");
	if (command(control, EBPFOS_RESTRICTED_NAPI_STATS, request))
		return 1;
	printf(M3_NAPI_TAG "_PHASE phase=%s ping=%d native=%llu component=%llu hardirq=%llu faults=%llu active=%u\n",
	       label, ping, request->native_entries,
	       request->component_entries, request->hardirq_entries,
	       request->faults, request->active);
	if (ping)
		return 1;
	if (expected == 0)
		return request->native_entries <= before_native ||
		       request->component_entries != before_component;
	if (expected == 1)
		return request->faults <= before_faults || request->active ||
		       request->native_entries <= before_native;
	return request->component_entries <= before_component ||
	       request->native_entries != before_native ||
	       request->faults != before_faults ||
	       request->hardirq_entries == 0;
}

int main(void)
{
	struct ebpfos_restricted_napi_request request = {.prog_fd = -1};
	struct bpf_object *source;
#ifndef M3_TX_ZERO_WEIGHT
	struct bpf_object *fault;
#endif
	struct bpf_program *program;
	int socket_fd, control;

	setvbuf(stdout, NULL, _IONBF, 0);
	socket_fd = socket(AF_INET, SOCK_DGRAM, 0);
	control = open("/dev/ebpfos-restricted-napi", O_RDWR | O_CLOEXEC);
	if (socket_fd < 0 || control < 0)
		return 1;
	for (int i = 0; i < M3_ROUTE_ORDINAL; i++)
		if (command(control, EBPFOS_RESTRICTED_NAPI_NEXT, &request))
			return 1;
	if (command(control, EBPFOS_RESTRICTED_NAPI_STATS, &request))
		return 1;
	printf(M3_NAPI_TAG "_OPEN socket=%d control=%d route=%llu\n",
	       socket_fd, control, request.id);
#ifdef M3_TX_ZERO_WEIGHT
	source = load("/source.bpf.o");
	if (!source)
		return 1;
	program = bpf_object__find_program_by_name(source,
				"ebpfos_vq_napi_provider");
	if (!program)
		return 1;
	request.prog_fd = bpf_program__fd(program);
	request.active = 1;
	if (command(control, EBPFOS_RESTRICTED_NAPI_ATTACH, &request) ||
	    command(control, EBPFOS_RESTRICTED_NAPI_SWITCH, &request) ||
	    command(control, EBPFOS_RESTRICTED_NAPI_STATS, &request) ||
	    phase(control, &request, "zero_weight_native", 0) ||
	    !request.active || request.faults ||
	    command(control, EBPFOS_RESTRICTED_NAPI_DETACH, &request))
		return 1;
	bpf_object__close(source);
	close(control);
	close(socket_fd);
	puts("M3_TX_ZERO_WEIGHT_LIVE_PASS");
	return 0;
#else
	if (phase(control, &request, "native", 0))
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
	if (command(control, EBPFOS_RESTRICTED_NAPI_ATTACH, &request) ||
	    command(control, EBPFOS_RESTRICTED_NAPI_SWITCH, &request) ||
	    command(control, EBPFOS_RESTRICTED_NAPI_STATS, &request) ||
	    phase(control, &request, "fault", 1) ||
	    command(control, EBPFOS_RESTRICTED_NAPI_DETACH, &request))
		return 1;
	program = bpf_object__find_program_by_name(source,
				"ebpfos_vq_napi_provider");
	if (!program)
		return 1;
	request.prog_fd = bpf_program__fd(program);
	request.active = 1;
	if (command(control, EBPFOS_RESTRICTED_NAPI_ATTACH, &request) ||
	    command(control, EBPFOS_RESTRICTED_NAPI_SWITCH, &request) ||
	    command(control, EBPFOS_RESTRICTED_NAPI_STATS, &request) ||
	    phase(control, &request, "component", 2))
		return 1;
	request.active = 0;
	if (command(control, EBPFOS_RESTRICTED_NAPI_SWITCH, &request) ||
	    command(control, EBPFOS_RESTRICTED_NAPI_STATS, &request) ||
	    phase(control, &request, "return_native", 0) ||
	    command(control, EBPFOS_RESTRICTED_NAPI_DETACH, &request))
		return 1;
	bpf_object__close(source);
	bpf_object__close(fault);
	close(control);
	close(socket_fd);
	puts(M3_NAPI_TAG "_LIVE_PASS");
	return 0;
#endif
}
