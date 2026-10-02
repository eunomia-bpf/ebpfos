// SPDX-License-Identifier: MIT
/* Keep a SCSI disk open across event-queue hotplug cutover and rollback. */
#define _GNU_SOURCE
#include <bpf/libbpf.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos_restricted_vq_drain.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <unistd.h>

static struct bpf_object *load(const char *path)
{
	struct bpf_object *object = bpf_object__open_file(path, NULL);

	if (libbpf_get_error(object) || bpf_object__load(object)) {
		printf("M3_SCSI_EVENT_LOAD_FAIL path=%s\n", path);
		return NULL;
	}
	return object;
}

static int command(int control, unsigned long code,
		   struct ebpfos_restricted_vq_drain_request *request)
{
	int result = ioctl(control, code, request);

	if (result)
		printf("M3_SCSI_EVENT_IOCTL code=%lu result=%d errno=%d\n",
		       code, result, errno);
	return result;
}

static int phase(int control, int disk, int number,
		 struct ebpfos_restricted_vq_drain_request *request,
		 unsigned long long before, int metric)
{
	unsigned char buffer[4096];
	char device[] = "/dev/sdb";
	unsigned int checksum = 0;
	int observed = 0;

	printf("M3_SCSI_EVENT_TRIGGER phase=%d\n", number);
	for (int i = 0; i < 500; i++) {
		if (command(control, EBPFOS_RESTRICTED_VQ_DRAIN_STATS, request))
			return 1;
		observed = metric == 0 ? request->native_entries > before :
			metric == 1 ? request->faults > before :
			request->component_entries > before;
		if (observed)
			break;
		usleep(20000);
	}
	if (!observed) {
		printf("M3_SCSI_EVENT_TIMEOUT phase=%d native=%llu component=%llu faults=%llu\n",
		       number, request->native_entries, request->component_entries,
		       request->faults);
		return 1;
	}
	device[7] += number;
	for (int i = 0; i < 500 && access(device, F_OK); i++)
		usleep(20000);
	if (access(device, F_OK)) {
		printf("M3_SCSI_EVENT_DEVICE_MISSING phase=%d path=%s\n",
		       number, device);
		return 1;
	}
	if (pread(disk, buffer, sizeof(buffer), 0) != sizeof(buffer))
		return 1;
	for (size_t i = 0; i < sizeof(buffer); i++)
		checksum += buffer[i];
	printf("M3_SCSI_EVENT_PHASE phase=%d device=%s checksum=%u native=%llu component=%llu hardirq=%llu faults=%llu active=%u\n",
	       number, device, checksum, request->native_entries,
	       request->component_entries, request->hardirq_entries,
	       request->faults, request->active);
	return 0;
}

int main(void)
{
	struct ebpfos_restricted_vq_drain_request request = {.prog_fd = -1};
	struct bpf_object *fault, *source;
	struct bpf_program *program;
	unsigned long long native_before, component_before, faults_before;
	int disk, control;

	setvbuf(stdout, NULL, _IONBF, 0);
	disk = open("/dev/sda", O_RDONLY | O_CLOEXEC);
	control = open("/dev/ebpfos-restricted-vq-drain", O_RDWR | O_CLOEXEC);
	printf("M3_SCSI_EVENT_OPEN disk=%d control=%d\n", disk, control);
	if (disk < 0 || control < 0 ||
	    command(control, EBPFOS_RESTRICTED_VQ_DRAIN_NEXT, &request) ||
	    command(control, EBPFOS_RESTRICTED_VQ_DRAIN_NEXT, &request))
		return 1;
	printf("M3_SCSI_EVENT_ROUTE id=%llu\n", request.id);
	if (command(control, EBPFOS_RESTRICTED_VQ_DRAIN_STATS, &request))
		return 1;
	native_before = request.native_entries;
	if (phase(control, disk, 0, &request, native_before, 0))
		return 1;
	fault = load("/fault.bpf.o");
	source = load("/source.bpf.o");
	if (!fault || !source)
		return 1;
	program = bpf_object__find_program_by_name(fault, "fault_irq");
	if (!program)
		return 1;
	request.prog_fd = bpf_program__fd(program);
	if (command(control, EBPFOS_RESTRICTED_VQ_DRAIN_ATTACH, &request))
		return 1;
	faults_before = request.faults;
	request.active = 1;
	if (command(control, EBPFOS_RESTRICTED_VQ_DRAIN_SWITCH, &request) ||
	    phase(control, disk, 1, &request, faults_before, 1) ||
	    request.active ||
	    command(control, EBPFOS_RESTRICTED_VQ_DRAIN_DETACH, &request))
		return 1;
	faults_before = request.faults;
	program = bpf_object__find_program_by_name(
		source, "ebpfos_vq_event_drain_provider");
	if (!program)
		return 1;
	request.prog_fd = bpf_program__fd(program);
	if (command(control, EBPFOS_RESTRICTED_VQ_DRAIN_ATTACH, &request) ||
	    command(control, EBPFOS_RESTRICTED_VQ_DRAIN_STATS, &request))
		return 1;
	native_before = request.native_entries;
	component_before = request.component_entries;
	request.active = 1;
	if (command(control, EBPFOS_RESTRICTED_VQ_DRAIN_SWITCH, &request) ||
	    phase(control, disk, 2, &request, component_before, 2) ||
	    request.native_entries != native_before ||
	    !request.hardirq_entries || request.faults != faults_before)
		return 1;
	request.active = 0;
	if (command(control, EBPFOS_RESTRICTED_VQ_DRAIN_SWITCH, &request) ||
	    phase(control, disk, 3, &request, native_before, 0) ||
	    request.component_entries <= component_before ||
	    command(control, EBPFOS_RESTRICTED_VQ_DRAIN_DETACH, &request))
		return 1;
	bpf_object__close(source);
	bpf_object__close(fault);
	close(control);
	close(disk);
	puts("M3_SCSI_EVENT_PASS");
	return 0;
}
