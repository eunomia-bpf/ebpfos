// SPDX-License-Identifier: GPL-2.0-only
// Ordinary shared-mm permission changes while another CPU reads the mapping.
#define _GNU_SOURCE
#include <pthread.h>
#include <sched.h>
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

static unsigned char *area;
static atomic_int started, stop, failed;

static int pin(unsigned cpu)
{
    cpu_set_t cpus;
    CPU_ZERO(&cpus);
    CPU_SET(cpu, &cpus);
    return sched_setaffinity(0, sizeof(cpus), &cpus);
}

static void *reader(void *unused)
{
    (void)unused;
    if (pin(1)) atomic_store(&failed, 1);
    atomic_store(&started, 1);
    while (!atomic_load(&stop))
        if (*(volatile unsigned char *)area != 0x5a) atomic_store(&failed, 1);
    return NULL;
}

int main(void)
{
    long page = sysconf(_SC_PAGESIZE);
    if (page <= 0 || pin(0)) return 2;
    area = mmap(NULL, page, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (area == MAP_FAILED) return 3;
    memset(area, 0x5a, page);
    pthread_t thread;
    if (pthread_create(&thread, NULL, reader, NULL)) return 4;
    while (!atomic_load(&started)) sched_yield();
    unsigned complete = 0;
    for (; complete < 256 && !atomic_load(&failed); ++complete)
        if (mprotect(area, page, PROT_READ) ||
            mprotect(area, page, PROT_READ | PROT_WRITE)) break;
    atomic_store(&stop, 1);
    if (pthread_join(thread, NULL) || complete != 256 || atomic_load(&failed)) return 5;
    for (long i = 0; i < page; ++i) if (area[i] != 0x5a) return 6;
    if (munmap(area, page)) return 7;
    puts("shared-mm,256,512,1");
    return 0;
}
