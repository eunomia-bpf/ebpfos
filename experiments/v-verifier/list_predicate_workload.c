// SPDX-License-Identifier: GPL-2.0-only
// Userspace VMA split/merge workload; both arms execute this same program.
#define _GNU_SOURCE
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

int main(void)
{
    long page = sysconf(_SC_PAGESIZE);
    if (page <= 0) return 1;
    size_t bytes = (size_t)page * 8;
    for (unsigned round = 0; round < 64; ++round) {
        unsigned char *map = mmap(NULL, bytes, PROT_READ | PROT_WRITE,
                                 MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
        if (map == MAP_FAILED) { perror("mmap"); return 1; }
        for (unsigned i = 0; i < 8; ++i) map[i * page] = (unsigned char)i;
        pid_t child = fork();
        if (child < 0) { perror("fork"); return 1; }
        if (!child) {
            // Split a fork-shared anon_vma chain, then attempt both merges.
            int error = mprotect(map + 2 * page, 3 * page, PROT_READ) ||
                        mprotect(map + 2 * page, 3 * page, PROT_READ | PROT_WRITE);
            _exit(error ? 1 : 0);
        }
        int status;
        if (waitpid(child, &status, 0) != child || !WIFEXITED(status) || WEXITSTATUS(status)) return 1;
        if (mprotect(map + 2 * page, 3 * page, PROT_READ) ||
            mprotect(map + 2 * page, 3 * page, PROT_READ | PROT_WRITE)) {
            perror("mprotect"); return 1;
        }
        // Replace a middle page to exercise anon_vma compatibility checks.
        void *middle = mmap(map + 3 * page, page, PROT_READ | PROT_WRITE,
                            MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED, -1, 0);
        if (middle == MAP_FAILED) { perror("mmap middle"); return 1; }
        *(volatile unsigned char *)middle = 7;
        if (munmap(map, bytes)) { perror("munmap"); return 1; }
    }
    puts("vma splits, merges and faults: 64 rounds");
    return 0;
}
