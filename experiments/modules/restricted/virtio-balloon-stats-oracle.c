// SPDX-License-Identifier: MIT
/* Check a live virtio balloon stats IRQ across native and BPF routes. */
#define _GNU_SOURCE
#include <bpf/libbpf.h>
#include <errno.h>
#include <fcntl.h>
#include <glob.h>
#include <linux/ebpfos_restricted_work.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

static int command(int fd, unsigned long code,
		   struct ebpfos_restricted_work_request *request)
{
	int result = ioctl(fd, code, request);

	if (result)
		printf("M3_STATS_IOCTL code=%lu errno=%d\n", code, errno);
	return result;
}

static struct bpf_object *load(const char *path)
{
	struct bpf_object *object = bpf_object__open_file(path, NULL);

	if (libbpf_get_error(object) || bpf_object__load(object)) {
		printf("M3_STATS_LOAD_FAIL path=%s\n", path);
		return NULL;
	}
	return object;
}

static int driver_command(const char *action, const char *device)
{
	char path[96];
	char name[48];
	int fd, result;

	snprintf(path, sizeof(path), "/sys/bus/virtio/drivers/virtio_balloon/%s",
		 action);
	snprintf(name, sizeof(name), "%s\n", device);
	fd = open(path, O_WRONLY | O_CLOEXEC);
	if (fd < 0)
		return -1;
	result = write(fd, name, strlen(name)) == (ssize_t)strlen(name) ? 0 : -1;
	close(fd);
	return result;
}

static int phase(int fd, int number,
		 struct ebpfos_restricted_work_request *request,
		 int metric)
{
	unsigned long long native = request->native_entries;
	unsigned long long component = request->component_entries;
	unsigned long long faults = request->faults;
	int observed = 0;

	printf("M3_STATS_TRIGGER phase=%d\n", number);
	for (int i = 0; i < 400; i++) {
		if (command(fd, EBPFOS_RESTRICTED_WORK_STATS, request))
			return 1;
		observed = metric == 0 ? request->native_entries > native :
			metric == 1 ? request->faults > faults :
			request->component_entries > component;
		if (observed)
			break;
		usleep(20000);
	}
	printf("M3_STATS_PHASE phase=%d observed=%d native=%llu component=%llu hardirq=%llu faults=%llu active=%u\n",
	       number, observed, request->native_entries,
	       request->component_entries, request->hardirq_entries,
	       request->faults, request->active);
	if (!observed)
		return 1;
	if (metric == 1)
		return request->active || request->native_entries <= native;
	if (metric == 2)
		return request->native_entries != native ||
			request->faults != faults || !request->hardirq_entries ||
			!request->active;
	return request->component_entries != component || request->active;
}

static int rebind(int control, const char *device,
		  struct ebpfos_restricted_work_request *request)
{
	unsigned long long old_id = request->id;
	int removed = 0;

	printf("M3_STATS_UNBIND device=%s old_id=%llu active=%u\n",
	       device, old_id, request->active);
	if (driver_command("unbind", device))
		return 1;
	for (int i = 0; i < 500; i++) {
		struct ebpfos_restricted_work_request probe = {.prog_fd = -1};

		if (ioctl(control, EBPFOS_RESTRICTED_WORK_NEXT, &probe) < 0 &&
		    errno == ENOENT) {
			removed = 1;
			break;
		}
		usleep(20000);
	}
	if (!removed) {
		puts("M3_STATS_REMOVE_FAIL");
		return 1;
	}
	printf("M3_STATS_REMOVED old_id=%llu\n", old_id);
	if (driver_command("bind", device))
		return 1;
	for (int i = 0; i < 500; i++) {
		struct ebpfos_restricted_work_request probe = {.prog_fd = -1};

		if (!ioctl(control, EBPFOS_RESTRICTED_WORK_NEXT, &probe) &&
		    probe.id > old_id) {
			*request = probe;
			printf("M3_STATS_ADDED new_id=%llu\n", request->id);
			return 0;
		}
		usleep(20000);
	}
	puts("M3_STATS_ADD_FAIL");
	return 1;
}

int main(void)
{
	struct ebpfos_restricted_work_request request = {.prog_fd = -1};
	struct bpf_object *fault, *source;
	struct bpf_program *program;
	glob_t matches = {};
	char device[48];
	int control;

	setvbuf(stdout, NULL, _IONBF, 0);
	control = open("/dev/ebpfos-restricted-work", O_RDWR | O_CLOEXEC);
	if (control < 0 ||
	    command(control, EBPFOS_RESTRICTED_WORK_NEXT, &request) ||
	    command(control, EBPFOS_RESTRICTED_WORK_STATS, &request))
		return 1;
	printf("M3_STATS_ROUTE id=%llu\n", request.id);
	if (phase(control, 0, &request, 0))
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
	    phase(control, 1, &request, 1) ||
	    command(control, EBPFOS_RESTRICTED_WORK_DETACH, &request))
		return 1;
	program = bpf_object__find_program_by_name(source,
					    "ebpfos_vq_pm_work_provider");
	if (!program)
		return 1;
	request.prog_fd = bpf_program__fd(program);
	request.active = 1;
	if (command(control, EBPFOS_RESTRICTED_WORK_ATTACH, &request) ||
	    command(control, EBPFOS_RESTRICTED_WORK_SWITCH, &request) ||
	    command(control, EBPFOS_RESTRICTED_WORK_STATS, &request) ||
	    phase(control, 2, &request, 2))
		return 1;
	request.active = 0;
	if (command(control, EBPFOS_RESTRICTED_WORK_SWITCH, &request) ||
	    command(control, EBPFOS_RESTRICTED_WORK_STATS, &request) ||
	    phase(control, 3, &request, 0) ||
	    command(control, EBPFOS_RESTRICTED_WORK_DETACH, &request))
		return 1;
	if (glob("/sys/bus/virtio/drivers/virtio_balloon/virtio*",
		 GLOB_NOSORT, NULL, &matches) || matches.gl_pathc != 1)
		return 1;
	snprintf(device, sizeof(device), "%s",
		 strrchr(matches.gl_pathv[0], '/') + 1);
	globfree(&matches);
	if (rebind(control, device, &request) ||
	    command(control, EBPFOS_RESTRICTED_WORK_STATS, &request) ||
	    phase(control, 4, &request, 0))
		return 1;
	request.prog_fd = bpf_program__fd(program);
	request.active = 1;
	if (command(control, EBPFOS_RESTRICTED_WORK_ATTACH, &request) ||
	    command(control, EBPFOS_RESTRICTED_WORK_SWITCH, &request) ||
	    command(control, EBPFOS_RESTRICTED_WORK_STATS, &request) ||
	    phase(control, 5, &request, 2))
		return 1;
	sleep(2);
	if (rebind(control, device, &request) ||
	    command(control, EBPFOS_RESTRICTED_WORK_STATS, &request) ||
	    phase(control, 6, &request, 0))
		return 1;
	bpf_object__close(source);
	bpf_object__close(fault);
	close(control);
	puts("M3_STATS_PASS");
	return 0;
}
