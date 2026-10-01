// SPDX-License-Identifier: GPL-2.0
/* Activate the existing test policy before admitted component load probes. */
#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <unistd.h>

int main(void)
{
    struct ebpfos_ioc_policy_activate activation = {};
    int control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
    int policy = open("/policy.bin", O_RDONLY | O_CLOEXEC);
    ssize_t size;

    if (control < 0 || policy < 0) {
        perror("open policy");
        return 1;
    }
    size = read(policy, &activation.record, sizeof(activation.record));
    close(policy);
    if (size != sizeof(activation.record)) {
        fprintf(stderr, "POLICY_READ_FAIL got=%zd expected=%zu\n",
                size, sizeof(activation.record));
        return 1;
    }
    if (ioctl(control, EBPFOS_IOC_POLICY_ACTIVATE, &activation)) {
        fprintf(stderr, "POLICY_ACTIVATE_FAIL errno=%d\n", errno);
        return 1;
    }
    puts("POLICY_ACTIVATE_PASS");
    close(control);
    return 0;
}
