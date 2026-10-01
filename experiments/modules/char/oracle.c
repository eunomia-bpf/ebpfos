// SPDX-License-Identifier: MIT
/* A live-open-FD native route oracle for the three memory character devices. */
#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos_fops_route.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

static int route_call(int route, int fd, unsigned long command, uint32_t flags,
                      struct ebpfos_fops_route_request *request)
{
    request->fd = fd;
    request->flags = flags;
    return ioctl(route, command, request);
}

static int exercise(const char *name, int fd)
{
    char bytes[64];
    ssize_t n;
    int error;

    memset(bytes, 0x5a, sizeof(bytes));
    errno = 0;
    n = read(fd, bytes, sizeof(bytes));
    error = errno;
    printf("M3_READ name=%s count=%zd errno=%d\n", name, n, error);
    if (strcmp(name, "null")) {
        if (n != sizeof(bytes)) return -1;
        for (size_t i = 0; i < sizeof(bytes); i++)
            if (bytes[i]) return -1;
    } else if (n) {
        return -1;
    }
    errno = 0;
    n = write(fd, bytes, sizeof(bytes));
    error = errno;
    printf("M3_WRITE name=%s count=%zd errno=%d\n", name, n, error);
    if (!strcmp(name, "full") ? n != -1 || error != ENOSPC :
        n != sizeof(bytes)) return -1;
    errno = 0;
    off_t pos = lseek(fd, 123, SEEK_SET);
    error = errno;
    printf("M3_LLSEEK name=%s pos=%lld errno=%d\n", name,
           (long long)pos, error);
    return pos == 0 ? 0 : -1;
}

int main(void)
{
    static const char *const names[] = {"null", "zero", "full"};
    struct ebpfos_fops_route_request request = {};
    int route = open("/dev/ebpfos-route", O_RDWR | O_CLOEXEC);

    if (route < 0) {
        perror("M3_ROUTE_OPEN");
        return 1;
    }
    for (int i = 0; i < 3; i++) {
        char path[32];
        int fd;
        snprintf(path, sizeof(path), "/dev/%s", names[i]);
        fd = open(path, O_RDWR | O_CLOEXEC);
        request.handle = UINT64_C(0xe4000001) + i;
        request.role = UINT64_C(0xe4000101) + i;
        if (fd < 0 || route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_ATTACH,
                                 EBPFOS_FOPS_ROUTE_F_EXTENDED, &request)) {
            perror("M3_ROUTE_ATTACH");
            return 1;
        }
        printf("M3_LIVE_FD name=%s fd=%d inode_route=attached\n",
               names[i], fd);
        if (exercise(names[i], fd) ||
            route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_STATS, 0, &request))
            return 1;
        printf("M3_NATIVE_ROUTE name=%s linux_entries=%llu\n", names[i],
               (unsigned long long)request.linux_entries);
        if (!request.linux_entries ||
            route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_DETACH, 0, &request) ||
            exercise(names[i], fd))
            return 1;
        close(fd);
    }
    puts("M3_CHAR_NATIVE_PASS");
    return 0;
}
