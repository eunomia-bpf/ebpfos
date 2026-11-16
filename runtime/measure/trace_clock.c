/* Bracket actual UART transmission with guest monotonic clock samples. */
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <termios.h>
#include <time.h>
#include <unistd.h>

static int write_all(int fd, const char *text)
{
    size_t size = strlen(text);
    while (size) {
        ssize_t count = write(fd, text, size);
        if (count < 0 && errno == EINTR) continue;
        if (count <= 0) return -1;
        text += count;
        size -= count;
    }
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2) return 2;
    int uart = open("/dev/ttyS0", O_WRONLY | O_NOCTTY);
    int marker = open("/sys/kernel/tracing/trace_marker", O_WRONLY);
    if (uart < 0 || marker < 0) {perror("trace clock open"); return 1;}
    char before[128], after[128], message[128];
    snprintf(before, sizeof(before), "ebpfos_clock_%s_before\n", argv[1]);
    snprintf(after, sizeof(after), "ebpfos_clock_%s_after\n", argv[1]);
    snprintf(message, sizeof(message), "EBPFOS_CLOCK_%s\n", argv[1]);
    int initial = tcdrain(uart);
    int begin = write_all(marker, before);
    struct timespec first = {}, last = {};
    int clock_begin = clock_gettime(CLOCK_MONOTONIC, &first);
    int sent = write_all(uart, message);
    int drained = tcdrain(uart);
    int clock_end = clock_gettime(CLOCK_MONOTONIC, &last);
    int finish = write_all(marker, after);
    printf("initial_drain=%d before=%d write=%d final_drain=%d after=%d\n",
           initial, begin, sent, drained, finish);
    printf("guest_before_ns=%lld guest_after_ns=%lld clock_begin=%d clock_end=%d\n",
           (long long)first.tv_sec * 1000000000 + first.tv_nsec,
           (long long)last.tv_sec * 1000000000 + last.tv_nsec, clock_begin, clock_end);
    close(marker);
    close(uart);
    /* Breaktrace may already have disabled trace_marker. CLOCK_MONOTONIC
     * brackets and synchronous UART transmission remain independently useful;
     * retain optional annotation failures rather than failing that observation.
     */
    return initial || sent || drained || clock_begin || clock_end ? 1 : 0;
}
