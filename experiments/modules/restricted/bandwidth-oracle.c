// SPDX-License-Identifier: MIT
/* Hold a throttled null_blk FD across queue timer replacement phases. */
#define _GNU_SOURCE
#include <bpf/libbpf.h>
#include <fcntl.h>
#include <linux/ebpfos_restricted_block.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

static int workload(int fd, const char *phase)
{
    void *page;
    int result;

    if (posix_memalign(&page, 4096, 4096))
        return -1;
    memset(page, 0, 4096);
    result = pwrite(fd, page, 4096, 0) != 4096;
    result |= pread(fd, page, 4096, 0) != 4096;
    free(page);
    result |= system("/bin/busybox dd if=/dev/zero of=/dev/nullb0 bs=4096 count=4 conv=fsync >/dev/null 2>&1") != 0;
    printf("M3_BW_IO phase=%s result=%d\n", phase, result);
    return result;
}

static int command(int control, unsigned long code,
                   struct ebpfos_restricted_block_request *request)
{
    int result = ioctl(control, code, request);
    if (result)
        printf("M3_BW_IOCTL code=%lu result=%d\n", code, result);
    return result;
}

static struct bpf_object *load(const char *path)
{
    struct bpf_object *object = bpf_object__open_file(path, NULL);
    if (libbpf_get_error(object) || bpf_object__load(object)) {
        printf("M3_BW_LOAD_FAIL path=%s\n", path);
        return NULL;
    }
    return object;
}

int main(void)
{
    struct ebpfos_restricted_block_request request = {
        .softirq_prog_fd = -1, .timer_prog_fd = -1,
        .queue_timer_enabled = 1,
    };
    struct bpf_object *fault, *completion, *bandwidth;
    struct bpf_program *program;
    unsigned long long native_before;
    int fd, control;

    setvbuf(stdout, NULL, _IONBF, 0);
    fd = open("/dev/nullb0", O_RDWR | O_DIRECT | O_CLOEXEC);
    control = open("/dev/ebpfos-restricted-block", O_RDWR | O_CLOEXEC);
    if (fd < 0 || control < 0)
        return 1;
    request.fd = fd;
    request.status_offset = 0;
    if (workload(fd, "native"))
        return 1;
    fault = load("/fault.bpf.o");
    completion = load("/completion.bpf.o");
    bandwidth = load("/bandwidth.bpf.o");
    if (!fault || !completion || !bandwidth)
        return 1;
    program = bpf_object__find_program_by_name(completion, "ebpfos_softirq_provider");
    if (!program)
        return 1;
    request.softirq_prog_fd = bpf_program__fd(program);
    program = bpf_object__find_program_by_name(fault, "fault_timer");
    if (!program)
        return 1;
    request.queue_timer_prog_fd = bpf_program__fd(program);
    if (command(control, EBPFOS_RESTRICTED_BLOCK_ATTACH, &request))
        return 1;
    request.active = 1;
    if (command(control, EBPFOS_RESTRICTED_BLOCK_SWITCH, &request) ||
        workload(fd, "fault") ||
        command(control, EBPFOS_RESTRICTED_BLOCK_STATS, &request))
        return 1;
    printf("M3_BW_FAULT faults=%llu active=%u native=%llu queue_timer=%llu\n",
           request.faults, request.active, request.native_entries,
           request.queue_timer_entries);
    if (request.faults != 1 || request.active || !request.native_entries ||
        request.queue_timer_entries ||
        command(control, EBPFOS_RESTRICTED_BLOCK_DETACH, &request))
        return 1;

    program = bpf_object__find_program_by_name(bandwidth,
                                               "ebpfos_queue_timer_provider");
    if (!program)
        return 1;
    request.queue_timer_prog_fd = bpf_program__fd(program);
    request.active = 0;
    if (command(control, EBPFOS_RESTRICTED_BLOCK_ATTACH, &request) ||
        workload(fd, "attached_native") ||
        command(control, EBPFOS_RESTRICTED_BLOCK_STATS, &request))
        return 1;
    native_before = request.native_entries;
    request.active = 1;
    if (command(control, EBPFOS_RESTRICTED_BLOCK_SWITCH, &request) ||
        workload(fd, "component") ||
        command(control, EBPFOS_RESTRICTED_BLOCK_STATS, &request))
        return 1;
    printf("M3_BW_TAKEOVER native=%llu queue_timer=%llu hardirq=%llu faults=%llu\n",
           request.native_entries, request.queue_timer_entries,
           request.queue_timer_hardirq_entries, request.faults);
    if (request.native_entries != native_before ||
        !request.queue_timer_entries ||
        !request.queue_timer_hardirq_entries || request.faults)
        return 1;
    request.active = 0;
    if (command(control, EBPFOS_RESTRICTED_BLOCK_SWITCH, &request) ||
        workload(fd, "return_native") ||
        command(control, EBPFOS_RESTRICTED_BLOCK_STATS, &request))
        return 1;
    printf("M3_BW_RETURN native=%llu\n", request.native_entries);
    if (request.native_entries <= native_before ||
        command(control, EBPFOS_RESTRICTED_BLOCK_DETACH, &request))
        return 1;
    printf("M3_BW_DETACHED\n");
    bpf_object__close(bandwidth);
    bpf_object__close(completion);
    bpf_object__close(fault);
    close(control);
    close(fd);
    printf("M3_BW_CLOSED\n");
    if (write(STDOUT_FILENO, "M3_BW_PASS\n", sizeof("M3_BW_PASS\n") - 1) !=
        (ssize_t)(sizeof("M3_BW_PASS\n") - 1))
        return 1;
    return 0;
}
