// Observe upstream sched_ext attachment and retirement from user space.
#include <cerrno>
#include <csignal>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static uint64_t now() {
    timespec t{};
    if (clock_gettime(CLOCK_MONOTONIC, &t)) std::exit(2);
    return uint64_t(t.tv_sec) * 1000000000 + t.tv_nsec;
}
static bool state(const char *expected) {
    char value[32]{};
    int fd = open("/sys/kernel/sched_ext/state", O_RDONLY | O_CLOEXEC);
    if (fd < 0) std::exit(2);
    int n = read(fd, value, sizeof(value) - 1);
    close(fd);
    return n > 0 && !std::strcmp(value, expected);
}
static unsigned observe(const char *expected, uint64_t begin, pid_t child) {
    unsigned reads = 0;
    do {
        ++reads;
        if (state(expected)) return reads;
        usleep(1000);
    } while (now() - begin < 10000000000ULL);
    kill(child, SIGKILL);
    waitpid(child, nullptr, 0);
    std::fprintf(stderr, "state did not become %s", expected);
    std::exit(2);
}
int main(int argc, char **argv) {
    if (argc != 2) return 2;
    int cycles = std::atoi(argv[1]);
    if (cycles < 1 || cycles > 100) return 2;
    std::puts("cycle,metric,value,unit");
    for (int cycle = 0; cycle < cycles; ++cycle) {
        if (!state("disabled\n")) return 2;
        uint64_t begin = now();
        pid_t child = fork();
        if (child < 0) return 2;
        if (!child) {
            char path[128];
            std::snprintf(path, sizeof(path), "/output/policy-%02d.log", cycle);
            int fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0600);
            if (fd < 0 || dup2(fd, 1) < 0 || dup2(fd, 2) < 0) _exit(127);
            close(fd);
            execl("/scx_simple", "scx_simple", nullptr);
            _exit(127);
        }
        unsigned attach_reads = observe("enabled\n", begin, child);
        uint64_t attached = now();
        // Let this attachment run before requesting its retirement.
        usleep(20000);
        uint64_t stop = now();
        if (kill(child, SIGTERM)) return 2;
        uint64_t signalled = now();
        unsigned detach_reads = observe("disabled\n", stop, child);
        uint64_t detached = now();
        int status = 0;
        if (waitpid(child, &status, 0) != child) return 2;
        uint64_t exited = now();
        if (!WIFEXITED(status) || WEXITSTATUS(status)) return 2;
        auto emit = [&](const char *metric, uint64_t value, const char *unit) {
            std::printf("%d,%s,%llu,%s\n", cycle, metric, (unsigned long long)value, unit);
        };
        emit("attach_observed", attached - begin, "ns");
        emit("signal_syscall", signalled - stop, "ns");
        emit("detach_observed", detached - stop, "ns");
        emit("loader_exit", exited - stop, "ns");
        emit("attach_reads", attach_reads, "count");
        emit("detach_reads", detach_reads, "count");
        emit("loader_wait_status", status, "status");
        std::fflush(stdout);
    }
    return state("disabled\n") ? 0 : 2;
}
