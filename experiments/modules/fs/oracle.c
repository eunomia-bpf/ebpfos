// SPDX-License-Identifier: MIT
/* Mounted ramfs checksum workload across a live native file-ops route. */
#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos_fops_route.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <unistd.h>

#define SIZE 16384

static uint64_t checksum(const unsigned char *data, size_t count)
{
    uint64_t value = UINT64_C(1469598103934665603);
    for (size_t i = 0; i < count; i++)
        value = (value ^ data[i]) * UINT64_C(1099511628211);
    return value;
}

static int workload(int fd, unsigned seed)
{
    unsigned char input[SIZE], output[SIZE];
    for (size_t i = 0; i < SIZE; i++)
        input[i] = (unsigned char)((i * 37 + seed) ^ (i >> 3));
    if (lseek(fd, 0, SEEK_SET) != 0 ||
        write(fd, input, sizeof(input)) != sizeof(input) ||
        lseek(fd, 0, SEEK_SET) != 0 ||
        read(fd, output, sizeof(output)) != sizeof(output))
        return -1;
    uint64_t expected = checksum(input, sizeof(input));
    uint64_t actual = checksum(output, sizeof(output));
    printf("M3_RAMFS_CHECKSUM seed=%u expected=%016llx actual=%016llx\n",
           seed, (unsigned long long)expected, (unsigned long long)actual);
    return expected == actual ? 0 : -1;
}

int main(void)
{
    struct ebpfos_fops_route_request request = {
        .handle = UINT64_C(0xe5000001),
        .role = UINT64_C(0xe5000002),
    };
    int route = open("/dev/ebpfos-route", O_RDWR | O_CLOEXEC);
    int fd = open("/mnt/ramfs/data", O_CREAT | O_RDWR | O_CLOEXEC, 0600);
    struct stat before, after;

    if (route < 0 || fd < 0 || fstat(fd, &before) || workload(fd, 1) ||
        ioctl(route, EBPFOS_FOPS_ROUTE_IOC_ATTACH,
              &(struct ebpfos_fops_route_request){
                  .fd = fd, .handle = request.handle, .role = request.role,
              })) {
        perror("M3_RAMFS_SETUP");
        return 1;
    }
    request.fd = fd;
    if (workload(fd, 2) ||
        ioctl(route, EBPFOS_FOPS_ROUTE_IOC_STATS, &request) ||
        request.linux_entries < 2 ||
        ioctl(route, EBPFOS_FOPS_ROUTE_IOC_DETACH, &request) ||
        workload(fd, 3) || fstat(fd, &after) ||
        before.st_ino != after.st_ino) {
        perror("M3_RAMFS_WORKLOAD");
        return 1;
    }
    printf("M3_RAMFS_NATIVE_PASS inode=%llu linux_entries=%llu\n",
           (unsigned long long)before.st_ino,
           (unsigned long long)request.linux_entries);
    close(fd);
    close(route);
    return 0;
}
