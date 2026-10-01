// SPDX-License-Identifier: MIT
/* Drive a live NBD queue through native, fault, component and native phases. */
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos_restricted_block.h>
#include <linux/nbd.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <unistd.h>

#define CAPACITY (4 * 1024 * 1024)

static int transfer(int fd, void *buffer, size_t length, int write_data)
{
    size_t done = 0;
    while (done < length) {
        ssize_t n = write_data ? write(fd, (char *)buffer + done, length - done) :
                                 read(fd, (char *)buffer + done, length - done);
        if (n <= 0)
            return -1;
        done += n;
    }
    return 0;
}

static int server(int socket)
{
    unsigned char *storage = calloc(1, CAPACITY);
    struct nbd_request request;
    struct nbd_reply reply;
    if (!storage)
        return 1;
    while (!transfer(socket, &request, sizeof(request), 0)) {
        uint32_t type = ntohl(request.type) & 0xffff;
        uint64_t offset = be64toh(request.from);
        uint32_t length = ntohl(request.len);
        if (ntohl(request.magic) != NBD_REQUEST_MAGIC ||
            offset > CAPACITY || length > CAPACITY - offset)
            return 2;
        if (type == NBD_CMD_DISC)
            return 0;
        if (type == NBD_CMD_WRITE &&
            transfer(socket, storage + offset, length, 0))
            return 3;
        reply.magic = htonl(NBD_REPLY_MAGIC);
        reply.error = htonl(0);
        reply.cookie = request.cookie;
        if (transfer(socket, &reply, sizeof(reply), 1) ||
            (type == NBD_CMD_READ &&
             transfer(socket, storage + offset, length, 1)))
            return 4;
        if (type != NBD_CMD_READ && type != NBD_CMD_WRITE &&
            type != NBD_CMD_FLUSH)
            return 5;
    }
    return 0;
}

static int io(int fd, const char *phase)
{
    unsigned char *page;
    unsigned char expected[4096];
    int result;
    if (posix_memalign((void **)&page, 4096, 4096))
        return -1;
    memset(page, 0x5a, 4096);
    memset(expected, 0x5a, sizeof(expected));
    result = pwrite(fd, page, 4096, 512 * 1024) != 4096;
    memset(page, 0, 4096);
    result |= pread(fd, page, 4096, 512 * 1024) != 4096;
    result |= memcmp(page, expected, 4096) != 0;
    free(page);
    result |= system("/bin/busybox dd if=/dev/zero of=/dev/nbd0 bs=4096 count=8 >/dev/null 2>&1") != 0;
    printf("M3_NBD_IO phase=%s result=%d\n", phase, result);
    return result;
}

static int command(int control, unsigned long code,
                   struct ebpfos_restricted_block_request *request)
{
    int result = ioctl(control, code, request);
    if (result)
        printf("M3_NBD_ROUTE_IOCTL code=%lu errno=%d\n", code, errno);
    return result;
}

int main(int argc, char **argv)
{
    struct ebpfos_restricted_block_request request = {
        .softirq_prog_fd = -1, .timer_prog_fd = -1,
    };
    struct bpf_object *object;
    struct bpf_program *program;
    uint64_t native_before;
    int pair[2], device, control, result;
    pid_t server_pid, worker_pid;

    setvbuf(stdout, NULL, _IONBF, 0);
    if (argc != 2 || socketpair(AF_UNIX, SOCK_STREAM, 0, pair))
        return 1;
    device = open("/dev/nbd0", O_RDWR | O_DIRECT | O_CLOEXEC);
    control = open("/dev/ebpfos-restricted-block", O_RDWR | O_CLOEXEC);
    if (device < 0 || control < 0) {
        perror("M3_NBD_OPEN");
        return 1;
    }
    server_pid = fork();
    if (!server_pid) {
        close(pair[0]);
        _exit(server(pair[1]));
    }
    close(pair[1]);
    if (ioctl(device, NBD_SET_SIZE, CAPACITY) ||
        ioctl(device, NBD_SET_SOCK, pair[0])) {
        perror("M3_NBD_CONFIG");
        return 1;
    }
    worker_pid = fork();
    if (!worker_pid) {
        result = ioctl(device, NBD_DO_IT);
        printf("M3_NBD_DO_IT result=%d errno=%d\n", result, errno);
        _exit(result != 0);
    }
    close(pair[0]);
    sleep(1);
    request.fd = device;
    request.status_offset = atoi(argv[1]);
    if (io(device, "native"))
        return 1;

    object = bpf_object__open_file("/fault.bpf.o", NULL);
    if (libbpf_get_error(object) || bpf_object__load(object))
        return 1;
    program = bpf_object__find_program_by_name(object, "fault_softirq");
    if (!program)
        return 1;
    request.softirq_prog_fd = bpf_program__fd(program);
    if (command(control, EBPFOS_RESTRICTED_BLOCK_ATTACH, &request))
        return 1;
    request.active = 1;
    if (command(control, EBPFOS_RESTRICTED_BLOCK_SWITCH, &request) ||
        io(device, "fault") ||
        command(control, EBPFOS_RESTRICTED_BLOCK_STATS, &request))
        return 1;
    printf("M3_NBD_FAULT faults=%llu active=%u native=%llu component=%llu\n",
           request.faults, request.active, request.native_entries,
           request.softirq_entries);
    if (request.faults != 1 || request.active || !request.native_entries ||
        request.softirq_entries ||
        command(control, EBPFOS_RESTRICTED_BLOCK_DETACH, &request))
        return 1;
    bpf_object__close(object);

    object = bpf_object__open_file("/restricted.bpf.o", NULL);
    if (libbpf_get_error(object) || bpf_object__load(object))
        return 1;
    program = bpf_object__find_program_by_name(object, "ebpfos_softirq_provider");
    if (!program)
        return 1;
    request.softirq_prog_fd = bpf_program__fd(program);
    request.active = 0;
    if (command(control, EBPFOS_RESTRICTED_BLOCK_ATTACH, &request) ||
        io(device, "attached_native") ||
        command(control, EBPFOS_RESTRICTED_BLOCK_STATS, &request))
        return 1;
    native_before = request.native_entries;
    request.active = 1;
    if (command(control, EBPFOS_RESTRICTED_BLOCK_SWITCH, &request) ||
        io(device, "component") ||
        command(control, EBPFOS_RESTRICTED_BLOCK_STATS, &request))
        return 1;
    printf("M3_NBD_TAKEOVER native=%llu component=%llu softirq_context=%llu faults=%llu\n",
           request.native_entries, request.softirq_entries,
           request.softirq_context_entries, request.faults);
    if (request.native_entries != native_before || !request.softirq_entries ||
        !request.softirq_context_entries || request.faults)
        return 1;
    request.active = 0;
    if (command(control, EBPFOS_RESTRICTED_BLOCK_SWITCH, &request) ||
        io(device, "return_native") ||
        command(control, EBPFOS_RESTRICTED_BLOCK_STATS, &request))
        return 1;
    printf("M3_NBD_RETURN native=%llu\n", request.native_entries);
    if (request.native_entries <= native_before ||
        command(control, EBPFOS_RESTRICTED_BLOCK_DETACH, &request))
        return 1;
    bpf_object__close(object);
    ioctl(device, NBD_DISCONNECT);
    waitpid(worker_pid, NULL, 0);
    waitpid(server_pid, NULL, 0);
    if (write(STDOUT_FILENO, "M3_NBD_PASS\n",
              sizeof("M3_NBD_PASS\n") - 1) !=
        (ssize_t)(sizeof("M3_NBD_PASS\n") - 1))
        return 1;
    return 0;
}
