/* Hold an immutable result archive while QEMU exports its physical pages. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

int main(int argc, char **argv)
{
    if (argc != 3) return 2;
    int fd = open(argv[1], O_RDONLY), pages = open("/proc/self/pagemap", O_RDONLY);
    struct stat st;
    if (fd < 0 || pages < 0 || fstat(fd, &st) || st.st_size <= 0) {
        perror("RAM export open"); return 1;
    }
    size_t size = st.st_size, page = sysconf(_SC_PAGESIZE);
    unsigned char *data = mmap(NULL, size, PROT_READ, MAP_PRIVATE, fd, 0);
    if (data == MAP_FAILED || mlock(data, size)) {
        perror("RAM export lock"); return 1;
    }
    /* Fault every page before reading pagemap. The host verifies the archive
     * hash after stopping the VM, detecting any intervening page movement. */
    volatile unsigned char touch = 0;
    for (size_t at = 0; at < size; at += page) touch ^= data[at];
    (void)touch;
    printf("RT_RAM_BEGIN %zu %s\n", size, argv[2]);
    uint64_t start = 0, length = 0;
    for (size_t at = 0; at < size; at += page) {
        uint64_t entry;
        off_t offset = ((uintptr_t)(data + at) / page) * sizeof(entry);
        if (pread(pages, &entry, sizeof(entry), offset) != sizeof(entry) ||
            !(entry >> 63) || !(entry & ((1ULL << 55) - 1))) {
            fprintf(stderr, "RAM export pagemap unavailable\n"); return 1;
        }
        uint64_t physical = (entry & ((1ULL << 55) - 1)) * page;
        size_t bytes = size - at < page ? size - at : page;
        if (length && physical != start + length) {
            printf("RT_RAM_PAGE %" PRIu64 " %" PRIu64 "\n", start, length);
            length = 0;
        }
        if (!length) start = physical;
        length += bytes;
    }
    if (length) printf("RT_RAM_PAGE %" PRIu64 " %" PRIu64 "\n", start, length);
    puts("RT_RAM_END"); fflush(stdout);
    int console = open("/dev/console", O_RDONLY);
    char reply[128]; size_t used = 0;
    while (console >= 0 && used < sizeof(reply)-1) {
        ssize_t n = read(console, reply+used, 1);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) break;
        if (reply[used++] == '\n') {
            reply[used] = 0;
            if (strstr(reply, "RT_RAM_OK")) return 0;
            used = 0;
        }
    }
    fprintf(stderr, "RAM export acknowledgement unavailable\n");
    return 1;
}
