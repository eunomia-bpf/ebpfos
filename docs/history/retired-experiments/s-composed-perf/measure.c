// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
#include "timer-state.h"

struct sample { uint64_t seed, result, elapsed_ns; };
static char verifier_log[4 * 1024 * 1024];
static int pin_bench_cpu(void)
{
    const char *setting = getenv("S_BENCH_CPU");
    long cpu = 1;
    if (setting) {
        char *end;
        errno = 0;
        cpu = strtol(setting, &end, 10);
        if (errno || end == setting || *end || cpu < 0 || cpu >= CPU_SETSIZE) {
            fprintf(stderr, "invalid S_BENCH_CPU: %s\n", setting);
            return 1;
        }
    }
    cpu_set_t cpus;
    CPU_ZERO(&cpus);
    CPU_SET(cpu, &cpus);
    if (sched_setaffinity(0, sizeof(cpus), &cpus)) {
        perror("sched_setaffinity"); return 1;
    }
    return 0;
}
static uint64_t now(void)
{
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) { perror("clock_gettime"); exit(1); }
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}
static uint64_t expected(uint64_t x)
{
    for (unsigned i = 0; i < 1024; i++) {
        x ^= x << 13;
        x ^= x >> 7;
        x ^= x << 17;
    }
    return x;
}
static int bpf_samples(const char *path, const char *label)
{
    struct bpf_object *object = bpf_object__open_file(path, NULL);
    int err = libbpf_get_error(object);
    if (err) return fprintf(stderr, "OPEN %s %d\n", path, err), 1;
    struct bpf_program *program = bpf_object__next_program(object, NULL);
    if (!program) { bpf_object__close(object); return 1; }
    bpf_program__set_log_level(program, 1);
    bpf_program__set_log_buf(program, verifier_log, sizeof(verifier_log));
    err = bpf_object__load(object);
    printf("S_VERIFIER_BEGIN %s\n%s\nS_VERIFIER_END\n", label, verifier_log);
    if (err) {
        fprintf(stderr, "LOAD %s %d\n", path, err);
        bpf_object__close(object);
        return 1;
    }
    struct bpf_prog_info info = {};
    uint32_t size = sizeof(info);
    if (bpf_obj_get_info_by_fd(bpf_program__fd(program), &info, &size) || !info.jited_prog_len) {
        fprintf(stderr, "JIT required for timing\n");
        bpf_object__close(object);
        return 1;
    }
    printf("S_BPF %s jited_bytes=%u xlated_bytes=%u\n", label, info.jited_prog_len, info.xlated_prog_len);
    for (unsigned i = 0; i < 33; i++) {
        struct sample ctx = {.seed = 1234567 + i};
        LIBBPF_OPTS(bpf_test_run_opts, opts, .ctx_in = &ctx, .ctx_size_in = sizeof(ctx));
        uint64_t start = now();
        err = bpf_prog_test_run_opts(bpf_program__fd(program), &opts);
        uint64_t elapsed = now() - start;
        if (err || opts.retval || ctx.result != expected(ctx.seed)) {
            fprintf(stderr, "RUN %s rc=%d retval=%u result=%llu expected=%llu\n", label,
                    err, opts.retval, (unsigned long long)ctx.result,
                    (unsigned long long)expected(ctx.seed));
            bpf_object__close(object);
            return 1;
        }
        printf("S_SAMPLE mode=%s sample=%u calls=1024 body_ns=%llu wall_ns=%llu result=%llu\n",
               label, i, (unsigned long long)ctx.elapsed_ns,
               (unsigned long long)elapsed, (unsigned long long)ctx.result);
    }
    bpf_object__close(object);
    return 0;
}
static int busybox_samples(const char *label)
{
    const char *command = getenv("S_BUSYBOX_COMMAND");
    if (!command) command = "echo EBPFOS | cat; cat /hello";
    char wanted[4096];
    size_t wanted_length;
    const char *expected_file = getenv("S_BUSYBOX_EXPECTED_FILE");
    if (expected_file) {
        FILE *expected_output = fopen(expected_file, "rb");
        if (!expected_output) { perror("expected stdout"); return 1; }
        wanted_length = fread(wanted, 1, sizeof(wanted), expected_output);
        int extra = fgetc(expected_output);
        int error = ferror(expected_output) || extra != EOF;
        fclose(expected_output);
        if (error) { fprintf(stderr, "expected stdout exceeds buffer or cannot be read\n"); return 1; }
    } else {
        const char *default_output = "EBPFOS\nhello from the initramfs\n";
        wanted_length = strlen(default_output);
        memcpy(wanted, default_output, wanted_length);
    }
    for (unsigned i = 0; i < 23; i++) {
        FILE *output = tmpfile();
        if (!output) { perror("tmpfile"); return 1; }
        uint64_t start = now();
        pid_t child = fork();
        if (child == 0) {
            if (dup2(fileno(output), STDOUT_FILENO) < 0) _exit(127);
            execl("/bin/busybox", "busybox", "sh", "-c", command, NULL);
            _exit(127);
        }
        if (child < 0) { perror("fork"); fclose(output); return 1; }
        int status;
        while (waitpid(child, &status, 0) < 0) {
            if (errno != EINTR) { perror("waitpid"); fclose(output); return 1; }
        }
        uint64_t elapsed = now() - start;
        rewind(output);
        char bytes[sizeof(wanted) + 1];
        size_t length = fread(bytes, 1, sizeof(bytes), output);
        int output_error = ferror(output);
        fclose(output);
        if (!WIFEXITED(status) || WEXITSTATUS(status) || output_error ||
            length != wanted_length || memcmp(bytes, wanted, wanted_length)) {
            fprintf(stderr, "BUSYBOX_FAIL status=%d output_bytes=%zu expected_bytes=%zu output=",
                    status, length, wanted_length);
            fwrite(bytes, 1, length, stderr);
            fputc('\n', stderr);
            return 1;
        }
        printf("S_BUSYBOX mode=%s sample=%u wall_ns=%llu output_ok=1\n", label, i,
               (unsigned long long)elapsed);
    }
    return 0;
}
static int source_samples(int argc, char **argv)
{
    if (argc < 4 || argc > 16) return 2;
    unsigned calls = strtoul(argv[3], NULL, 0);
    struct { uint64_t args[12], checksum, elapsed_ns, result; } input = {};
    for (int i = 4; i < argc; i++) input.args[i - 4] = strtoull(argv[i], NULL, 0);
    struct bpf_object *object = bpf_object__open_file(argv[2], NULL);
    if (libbpf_get_error(object)) return 1;
    struct bpf_program *program = bpf_object__next_program(object, NULL);
    if (!program) { bpf_object__close(object); return 1; }
    bpf_program__set_log_level(program, 1);
    bpf_program__set_log_buf(program, verifier_log, sizeof(verifier_log));
    int err = bpf_object__load(object);
    printf("S_VERIFIER_BEGIN source_direct\n%s\nS_VERIFIER_END\n", verifier_log);
    if (err) { bpf_object__close(object); return 1; }
    struct bpf_prog_info info = {};
    uint32_t size = sizeof(info);
    if (bpf_obj_get_info_by_fd(bpf_program__fd(program), &info, &size) || !info.jited_prog_len) {
        bpf_object__close(object); return 1;
    }
    printf("S_BPF source_direct jited_bytes=%u xlated_bytes=%u\n", info.jited_prog_len, info.xlated_prog_len);
    if (pin_bench_cpu()) { bpf_object__close(object); return 1; }
    struct bpf_map *state_map = bpf_object__find_map_by_name(object, "s_timer_state");
    int trigger_fd = -1;
    if (state_map) {
        trigger_fd = bpf_raw_tracepoint_open("sys_enter", bpf_program__fd(program));
        if (trigger_fd < 0) { perror("source timer attach"); bpf_object__close(object); return 1; }
    }
    printf("S_SOURCE_TRIGGER %s\n", state_map ? "raw_tracepoint/sys_enter" : "BPF_PROG_TEST_RUN");
    uint64_t checksum = 0;
    for (unsigned i = 0; i < 33; i++) {
        uint32_t retval = 0;
        if (state_map) {
            unsigned key = 0;
            struct s_timer_state state = {.owner_pid = getpid(),
                .syscall_number = SYS_getpid, .armed = 1};
            memcpy(state.input.args, input.args, sizeof(input.args));
            err = bpf_map_update_elem(bpf_map__fd(state_map), &key, &state, BPF_ANY);
            if (!err) {
                syscall(SYS_getpid);
                err = bpf_map_lookup_elem(bpf_map__fd(state_map), &key, &state);
                if (!err && (state.runs != 1 || state.armed)) err = -EIO;
                memcpy(&input, &state.input, sizeof(input));
            }
        } else {
            LIBBPF_OPTS(bpf_test_run_opts, opts, .ctx_in = &input, .ctx_size_in = sizeof(input));
            err = bpf_prog_test_run_opts(bpf_program__fd(program), &opts);
            retval = opts.retval;
        }
        if (err || retval || (i && input.checksum != checksum)) {
            fprintf(stderr, "SOURCE_RUN rc=%d retval=%u checksum=%llu\n", err, retval,
                    (unsigned long long)input.checksum);
            if (trigger_fd >= 0) close(trigger_fd);
            bpf_object__close(object); return 1;
        }
        checksum = input.checksum;
        printf("S_KERNEL_SAMPLE mode=source_direct sample=%u calls=%u body_ns=%llu checksum=%llu result=%llu cpu=%d target=0\n",
               i, calls, (unsigned long long)input.elapsed_ns, (unsigned long long)input.checksum, (unsigned long long)input.result, sched_getcpu());
    }
    if (trigger_fd >= 0) close(trigger_fd);
    bpf_object__close(object);
    return 0;
}
int main(int argc, char **argv)
{
    setbuf(stdout, NULL);
    printf("S_CPUS %ld\n", sysconf(_SC_NPROCESSORS_ONLN));
    if (sysconf(_SC_NPROCESSORS_ONLN) != 4) return 1;
    if (argc >= 2 && !strcmp(argv[1], "--source-direct"))
        return source_samples(argc, argv);
    if (argc == 3 && !strcmp(argv[1], "--busybox"))
        return busybox_samples(argv[2]);
    if (argc != 3) return fprintf(stderr, "usage: %s direct.o inline.o | --busybox label\n", argv[0]), 2;
    if (bpf_samples(argv[1], "compiled_direct") || bpf_samples(argv[2], "inline_control")) return 1;
    return busybox_samples("native");
}
