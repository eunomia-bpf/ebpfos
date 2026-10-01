// SPDX-License-Identifier: MIT
#ifndef EBPFOS_STRUCTOPS_NET_BENCH_H
#define EBPFOS_STRUCTOPS_NET_BENCH_H

#include "bench.h"
#include <arpa/inet.h>
#include <net/ethernet.h>
#include <netpacket/packet.h>
#include <sys/socket.h>

static int bench_dummy_xmit(unsigned int ifindex, const char *phase)
{
    const unsigned int n = 5000;
    struct sockaddr_ll address = {
        .sll_family = AF_PACKET, .sll_protocol = htons(ETH_P_IP),
        .sll_ifindex = (int)ifindex, .sll_halen = ETH_ALEN,
        .sll_addr = {0x02, 0, 0, 0, 0, 1},
    };
    unsigned char frame[64] = {
        0x02, 0, 0, 0, 0, 1, 0x02, 0, 0, 0, 0, 2, 0x08, 0x00,
    };
    uint64_t samples[3];
    unsigned int i, pass;
    int fd = socket(AF_PACKET, SOCK_RAW, htons(ETH_P_IP));

    if (fd < 0) return -1;
    for (i = 0; i < 100; i++)
        if (sendto(fd, frame, sizeof(frame), 0,
                   (struct sockaddr *)&address, sizeof(address)) != (ssize_t)sizeof(frame))
            goto fail;
    for (pass = 0; pass < 3; pass++) {
        uint64_t start = bench_now_ns();
        for (i = 0; i < n; i++)
            if (sendto(fd, frame, sizeof(frame), 0,
                       (struct sockaddr *)&address, sizeof(address)) != (ssize_t)sizeof(frame))
                goto fail;
        samples[pass] = (bench_now_ns() - start) / n;
    }
    bench_report("dummy-xmit", phase, n,
                 samples[0], samples[1], samples[2]);
    close(fd);
    return 0;
fail:
    close(fd);
    return -1;
}

#endif
