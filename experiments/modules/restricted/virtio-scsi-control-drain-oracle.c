// SPDX-License-Identifier: MIT
/* Keep a SCSI generic fd open across control-queue cutover and rollback. */
#define _GNU_SOURCE
#include <bpf/libbpf.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos_restricted_vq_drain.h>
#include <scsi/sg.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <unistd.h>

static struct bpf_object *load(const char *path)
{
	struct bpf_object *object = bpf_object__open_file(path, NULL);

	if (libbpf_get_error(object) || bpf_object__load(object)) {
		printf("M3_SCSI_LOAD_FAIL path=%s\n", path);
		return NULL;
	}
	return object;
}

static int command(int control, unsigned long code,
		   struct ebpfos_restricted_vq_drain_request *request)
{
	int result = ioctl(control, code, request);

	if (result)
		printf("M3_SCSI_IOCTL code=%lu result=%d errno=%d\n",
		       code, result, errno);
	return result;
}

static int workload(int sg, int disk, const char *phase, int repeats)
{
	unsigned char buffer[4096];
	unsigned int checksum = 0;
	int reset = SG_SCSI_RESET_DEVICE;
	for (int i = 0; i < repeats; i++) {
		int result = ioctl(sg, SG_SCSI_RESET, &reset);
		int error = result ? errno : 0;
		ssize_t bytes = pread(disk, buffer, sizeof(buffer), 0);

		if (bytes == sizeof(buffer))
			for (size_t j = 0; j < sizeof(buffer); j++)
				checksum += buffer[j];
		if (result || bytes != sizeof(buffer)) {
			printf("M3_SCSI_WORK_FAIL phase=%s step=%d reset=%d errno=%d bytes=%zd\n",
			       phase, i, result, error, bytes);
			return 1;
		}
	}
	printf("M3_SCSI_WORK phase=%s resets=%d checksum=%u\n",
	       phase, repeats, checksum);
	return 0;
}

int main(void)
{
	struct ebpfos_restricted_vq_drain_request request = {.prog_fd = -1};
	struct bpf_object *fault, *source;
	struct bpf_program *program;
	unsigned long long native_before, component_before, faults_before;
	int sg, disk, control;

	setvbuf(stdout, NULL, _IONBF, 0);
	sg = open("/dev/sg0", O_RDWR | O_CLOEXEC);
	disk = open("/dev/sda", O_RDONLY | O_CLOEXEC);
	control = open("/dev/ebpfos-restricted-vq-drain", O_RDWR | O_CLOEXEC);
	printf("M3_SCSI_OPEN sg=%d disk=%d control=%d\n", sg, disk, control);
	if (sg < 0 || disk < 0 || control < 0 ||
	    workload(sg, disk, "native", 2))
		return 1;
	if (command(control, EBPFOS_RESTRICTED_VQ_DRAIN_NEXT, &request))
		return 1;
	printf("M3_SCSI_ROUTE id=%llu\n", request.id);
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
	    workload(sg, disk, "fault", 1) ||
	    command(control, EBPFOS_RESTRICTED_VQ_DRAIN_STATS, &request))
		return 1;
	printf("M3_SCSI_FAULT faults=%llu active=%u native=%llu component=%llu\n",
	       request.faults, request.active, request.native_entries,
	       request.component_entries);
	if (request.faults <= faults_before || request.active ||
	    command(control, EBPFOS_RESTRICTED_VQ_DRAIN_DETACH, &request))
		return 1;
	faults_before = request.faults;
	program = bpf_object__find_program_by_name(source, "ebpfos_vq_drain_provider");
	if (!program)
		return 1;
	request.prog_fd = bpf_program__fd(program);
	request.active = 0;
	if (command(control, EBPFOS_RESTRICTED_VQ_DRAIN_ATTACH, &request) ||
	    workload(sg, disk, "attached_native", 2) ||
	    command(control, EBPFOS_RESTRICTED_VQ_DRAIN_STATS, &request))
		return 1;
	native_before = request.native_entries;
	component_before = request.component_entries;
	request.active = 1;
	if (command(control, EBPFOS_RESTRICTED_VQ_DRAIN_SWITCH, &request) ||
	    workload(sg, disk, "component", 8) ||
	    command(control, EBPFOS_RESTRICTED_VQ_DRAIN_STATS, &request))
		return 1;
	printf("M3_SCSI_TAKEOVER native=%llu component=%llu hardirq=%llu faults=%llu\n",
	       request.native_entries, request.component_entries,
	       request.hardirq_entries, request.faults);
	if (request.native_entries != native_before ||
	    request.component_entries <= component_before ||
	    !request.hardirq_entries || request.faults != faults_before)
		return 1;
	request.active = 0;
	if (command(control, EBPFOS_RESTRICTED_VQ_DRAIN_SWITCH, &request) ||
	    workload(sg, disk, "return_native", 4) ||
	    command(control, EBPFOS_RESTRICTED_VQ_DRAIN_STATS, &request))
		return 1;
	printf("M3_SCSI_RETURN native=%llu component=%llu\n",
	       request.native_entries, request.component_entries);
	if (request.native_entries <= native_before ||
	    command(control, EBPFOS_RESTRICTED_VQ_DRAIN_DETACH, &request))
		return 1;
	bpf_object__close(source);
	bpf_object__close(fault);
	close(control);
	close(disk);
	close(sg);
	puts("M3_SCSI_PASS");
	return 0;
}
