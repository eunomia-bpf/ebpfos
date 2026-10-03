// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

struct sample { uint64_t seed, result, elapsed_ns; };
static char verifier_log[4 * 1024 * 1024];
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
    for (unsigned i = 0; i < 23; i++) {
        FILE *output = tmpfile();
        if (!output) { perror("tmpfile"); return 1; }
        uint64_t start = now();
        pid_t child = fork();
        if (child == 0) {
            if (dup2(fileno(output), STDOUT_FILENO) < 0) _exit(127);
            execl("/bin/busybox", "busybox", "sh", "-c",
                  "echo EBPFOS | cat; cat /hello", NULL);
            _exit(127);
        }
        if (child < 0) { perror("fork"); fclose(output); return 1; }
        int status;
        while (waitpid(child, &status, 0) < 0) {
            if (errno != EINTR) { perror("waitpid"); fclose(output); return 1; }
        }
        uint64_t elapsed = now() - start;
        rewind(output);
        char bytes[128] = {};
        size_t length = fread(bytes, 1, sizeof(bytes) - 1, output);
        fclose(output);
        const char *wanted = "EBPFOS\nhello from the initramfs\n";
        if (!WIFEXITED(status) || WEXITSTATUS(status) || length != strlen(wanted) || strcmp(bytes, wanted)) {
            fprintf(stderr, "BUSYBOX_FAIL status=%d output=%s\n", status, bytes);
            return 1;
        }
        printf("S_BUSYBOX mode=%s sample=%u wall_ns=%llu output_ok=1\n", label, i,
               (unsigned long long)elapsed);
    }
    return 0;
}
int main(int argc, char **argv)
{
    setbuf(stdout, NULL);
    printf("S_CPUS %ld\n", sysconf(_SC_NPROCESSORS_ONLN));
    if (sysconf(_SC_NPROCESSORS_ONLN) != 4) return 1;
    if (argc == 3 && !strcmp(argv[1], "--busybox"))
        return busybox_samples(argv[2]);
    if (argc != 3) return fprintf(stderr, "usage: %s direct.o inline.o | --busybox label\n", argv[0]), 2;
    if (bpf_samples(argv[1], "compiled_direct") || bpf_samples(argv[2], "inline_control")) return 1;
    return busybox_samples("native");
}
