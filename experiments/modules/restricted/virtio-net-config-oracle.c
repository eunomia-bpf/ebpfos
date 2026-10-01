// SPDX-License-Identifier: MIT
/* Keep a socket open while QMP changes a live virtio-net link. */
#define _GNU_SOURCE
#include <bpf/libbpf.h>
#include <fcntl.h>
#include <linux/ebpfos_restricted_work.h>
#include <net/if.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>

static struct bpf_object *load(const char *path)
{
	struct bpf_object *object = bpf_object__open_file(path, NULL);

	if (libbpf_get_error(object) || bpf_object__load(object)) {
		printf("M3_NET_LOAD_FAIL path=%s\n", path);
		return NULL;
	}
	return object;
}

static int command(int control, unsigned long code,
		   struct ebpfos_restricted_work_request *request)
{
	int result = ioctl(control, code, request);

	if (result)
		printf("M3_NET_IOCTL code=%lu result=%d\n", code, result);
	return result;
}

static int running(int fd, struct ifreq *ifr)
{
	if (ioctl(fd, SIOCGIFFLAGS, ifr))
		return -1;
	return !!(ifr->ifr_flags & IFF_RUNNING);
}

static int phase(int fd, int control, struct ifreq *ifr,
		 struct ebpfos_restricted_work_request *request,
		 int number, const char *label, int expected)
{
	unsigned long long native = request->native_entries;
	unsigned long long component = request->component_entries;
	unsigned long long faults = request->faults;
	int link = -1;

	printf("M3_NET_TRIGGER phase=%d label=%s\n", number, label);
	for (int i = 0; i < 100; i++) {
		link = running(fd, ifr);
		if (link == (number % 2))
			break;
		usleep(100000);
	}
	if (command(control, EBPFOS_RESTRICTED_WORK_STATS, request))
		return 1;
	printf("M3_NET_PHASE phase=%s link=%d native=%llu component=%llu hardirq=%llu faults=%llu active=%u\n",
	       label, link, request->native_entries,
	       request->component_entries, request->hardirq_entries,
	       request->faults, request->active);
	if (link != number % 2)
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
	struct if_nameindex *names, *entry;
	struct ifreq ifr = {};
	int fd, control;

	setvbuf(stdout, NULL, _IONBF, 0);
	fd = socket(AF_INET, SOCK_DGRAM, 0);
	control = open("/dev/ebpfos-restricted-work", O_RDWR | O_CLOEXEC);
	names = if_nameindex();
	if (!names)
		return 1;
	for (entry = names; entry->if_index; entry++)
		if (strcmp(entry->if_name, "lo")) {
			strncpy(ifr.ifr_name, entry->if_name, IFNAMSIZ - 1);
			break;
		}
	if_freenameindex(names);
	if (!ifr.ifr_name[0] || fd < 0 || control < 0 ||
	    ioctl(fd, SIOCGIFFLAGS, &ifr))
		return 1;
	ifr.ifr_flags |= IFF_UP;
	if (ioctl(fd, SIOCSIFFLAGS, &ifr))
		return 1;
	printf("M3_NET_OPEN fd=%d control=%d interface=%s link=%d\n",
	       fd, control, ifr.ifr_name, running(fd, &ifr));
	if (command(control, EBPFOS_RESTRICTED_WORK_NEXT, &request) ||
	    command(control, EBPFOS_RESTRICTED_WORK_STATS, &request))
		return 1;
	printf("M3_NET_ROUTE id=%llu\n", request.id);
	if (phase(fd, control, &ifr, &request, 0, "native", 0))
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
	    phase(fd, control, &ifr, &request, 1, "fault", 1) ||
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
	    phase(fd, control, &ifr, &request, 2, "component", 2))
		return 1;
	request.active = 0;
	if (command(control, EBPFOS_RESTRICTED_WORK_SWITCH, &request) ||
	    command(control, EBPFOS_RESTRICTED_WORK_STATS, &request) ||
	    phase(fd, control, &ifr, &request, 3, "return_native", 0) ||
	    command(control, EBPFOS_RESTRICTED_WORK_DETACH, &request))
		return 1;
	bpf_object__close(source);
	bpf_object__close(fault);
	close(control);
	close(fd);
	puts("M3_NET_PASS");
	return 0;
}
