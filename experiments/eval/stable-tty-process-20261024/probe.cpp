// Exercise the real serial TTY path; the unchanged/fixed kernel function owns encoding.
#include <asm/termbits.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/resource.h>
#include <sched.h>
#include <sys/types.h>
#include <unistd.h>
#include <fcntl.h>
#include <signal.h>
#include <time.h>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cerrno>

static uint64_t now(clockid_t clock) {
    if (clock == CLOCK_PROCESS_CPUTIME_ID) {
        rusage usage{};
        if (getrusage(RUSAGE_SELF, &usage)) std::exit(2);
        return (uint64_t(usage.ru_utime.tv_sec)+usage.ru_stime.tv_sec)*1000000000
             + (uint64_t(usage.ru_utime.tv_usec)+usage.ru_stime.tv_usec)*1000;
    }
    timespec value{};
    if (clock_gettime(clock, &value)) std::exit(2);
    return uint64_t(value.tv_sec)*1000000000+value.tv_nsec;
}
int main(int argc, char **argv) {
    if (argc != 3) return 2;
    alarm(60);
    const bool old = !std::strcmp(argv[1], "old");
    unsigned repeats = std::strtoul(argv[2], nullptr, 10);
    int tty = open("/dev/ttyS0", O_RDWR|O_NOCTTY|O_CLOEXEC);
    int lock = open("/output/tty.lock", O_CREAT|O_RDWR|O_CLOEXEC, 0600);
    if (lock < 0 || ftruncate(lock, 4096)) return 2;
    auto shared = static_cast<uint32_t *>(mmap(nullptr, 4096, PROT_READ|PROT_WRITE, MAP_SHARED, lock, 0));
    if (shared == MAP_FAILED) return 2;
    auto acquire = [&] { while (__atomic_exchange_n(shared, 1u, __ATOMIC_ACQUIRE)) sched_yield(); };
    auto release = [&] { __atomic_store_n(shared, 0u, __ATOMIC_RELEASE); };
    termios2 saved{};
    if (tty < 0 || lock < 0 || ioctl(tty, TCGETS2, &saved)) {
        std::fprintf(stderr, "TTY setup: %s\n", std::strerror(errno)); return 2;
    }
    (void)now(CLOCK_MONOTONIC);
    (void)now(CLOCK_PROCESS_CPUTIME_ID);
    if (old) {
        const char *text = std::getenv("RT_WORKLOAD_READY_FD");
        if (text) {
            int ready = std::atoi(text); int64_t pid = getpid();
            if (write(ready, &pid, sizeof(pid)) != sizeof(pid) || close(ready)) return 2;
        }
        while (access("/output/start", F_OK)) usleep(1000);
    } else {
        int start = open("/output/start", O_CREAT|O_WRONLY|O_CLOEXEC, 0600);
        if (start < 0 || close(start)) return 2;
    }
    const unsigned requested[] = {B9600, B19200, B38400};
    std::printf("group,pid,pgrp,repeats,requested_output,input_flag,observed_input,observed_ispeed,observed_ospeed,mismatches,syscall_errors,wall_ns,cpu_ns\n");
    for (unsigned code : requested) {
        for (unsigned input : requested) {
            unsigned mismatches = 0, errors = 0, observed = 0, ispeed = 0, ospeed = 0;
            uint64_t wall = 0, cpu = 0;
            for (unsigned i = 0; i < repeats; ++i) {
                acquire();
                termios2 setting = saved, actual{};
                setting.c_cflag = (setting.c_cflag & ~(CBAUD|CIBAUD|CSIZE|PARENB))
                                  | CLOCAL|CREAD|CS8|code|(input<<IBSHIFT);
                setting.c_ispeed = 0; setting.c_ospeed = 0;
                auto w = now(CLOCK_MONOTONIC), c = now(CLOCK_PROCESS_CPUTIME_ID);
                int set = ioctl(tty, TCSETS2, &setting), get = ioctl(tty, TCGETS2, &actual);
                cpu += now(CLOCK_PROCESS_CPUTIME_ID)-c;
                wall += now(CLOCK_MONOTONIC)-w;
                errors += set || get;
                observed = (actual.c_cflag & CIBAUD)>>IBSHIFT;
                ispeed = actual.c_ispeed; ospeed = actual.c_ospeed;
                mismatches += !set && !get && observed != code;
                release();
            }
            std::printf("%s,%d,%d,%u,%u,%u,%u,%u,%u,%u,%u,%llu,%llu\n", argv[1],
                getpid(), getpgrp(), repeats, code, input, observed, ispeed, ospeed,
                mismatches, errors, (unsigned long long)wall, (unsigned long long)cpu);
        }
    }
    acquire();
    int restored = ioctl(tty, TCSETS2, &saved);
    release();
    if (munmap(shared, 4096) || close(lock) || close(tty) || restored) return 2;
    return 0;
}
