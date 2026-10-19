#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static uint64_t ns(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) exit(30);
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}

/* Every command runs the unchanged distribution binary and records its PID. */
static int command(FILE *children, const char *phase, unsigned iteration,
                   int signing, const char *payload, const char *signature,
                   const char *output) {
    pid_t child = fork();
    if (child < 0) exit(31);
    if (!child) {
        int fd = open(output ? output : "/dev/null", O_WRONLY | O_CREAT | O_TRUNC, 0600);
        if (fd < 0 || dup2(fd, STDOUT_FILENO) < 0 || dup2(fd, STDERR_FILENO) < 0) _exit(125);
        close(fd);
        if (signing)
            execl("/ld-linux-x86-64.so.2", "ld-linux-x86-64.so.2", "--library-path", "/",
                  "/minisign", "-S", "-W", "-q", "-s", "/secret.key", "-m", payload,
                  "-x", signature, "-t", "WK unchanged packaged signing", (char *)NULL);
        else
            execl("/ld-linux-x86-64.so.2", "ld-linux-x86-64.so.2", "--library-path", "/",
                  "/minisign", "-V", "-o", "-q", "-p", "/public.key", "-m", payload,
                  "-x", signature, (char *)NULL);
        _exit(126);
    }
    int status;
    if (waitpid(child, &status, 0) != child || !WIFEXITED(status)) exit(32);
    int rc = WEXITSTATUS(status);
    fprintf(children, "%s,%u,%ld,%d\n", phase, iteration, (long)child, rc);
    return rc;
}

static int equal(const char *left, const char *right) {
    int a = open(left, O_RDONLY), b = open(right, O_RDONLY);
    if (a < 0 || b < 0) return 0;
    unsigned char x[4096], y[4096];
    int ok = 1;
    for (;;) {
        ssize_t n = read(a, x, sizeof(x)), m = read(b, y, sizeof(y));
        if (n < 0 || m != n || (n && memcmp(x, y, (size_t)n))) { ok = 0; break; }
        if (!n) break;
    }
    close(a); close(b);
    return ok;
}

int main(int argc, char **argv) {
    if (argc != 3) return 2;
    int signing = !strncmp(argv[2], "sign-", 5);
    int large = strstr(argv[2], "large") != NULL;
    if (strcmp(argv[2], "sign-small") && strcmp(argv[2], "sign-large") &&
        strcmp(argv[2], "verify-small") && strcmp(argv[2], "verify-large")) return 2;
    cpu_set_t cpus; CPU_ZERO(&cpus); CPU_SET(1, &cpus);
    if (sched_setaffinity(0, sizeof(cpus), &cpus)) return 3;
    const char *payload = large ? "/payload-large" : "/payload-small";
    const char *fixture = large ? "/large.minisig" : "/small.minisig";
    const char *tampered = large ? "/tampered-large" : "/tampered-small";
    unsigned iterations = large ? 2 : 8;
    char path[512], signature[8][128], verified[128];
    if (snprintf(path, sizeof(path), "%s-children.csv", argv[1]) >= (int)sizeof(path)) return 4;
    FILE *children = fopen(path, "w");
    if (!children) return 4;
    fputs("phase,iteration,pid,rc\n", children);
    snprintf(verified, sizeof(verified), "/tmp/verified-%ld", (long)getpid());
    for (unsigned i = 0; i < iterations; ++i)
        snprintf(signature[i], sizeof(signature[i]), "/tmp/signature-%ld-%u", (long)getpid(), i);
    struct stat st;
    if (stat(payload, &st) || (size_t)st.st_size != (large ? 1048576u : 64u)) return 5;
    int before = sched_getcpu();
    uint64_t begin = ns();
    for (unsigned i = 0; i < iterations; ++i)
        if (command(children, "timed", i, signing, payload, signing ? signature[i] : fixture, NULL)) return 6;
    uint64_t end = ns();
    int after = sched_getcpu();
    if (before != 1 || after != 1) return 7;
    /* Check every generated signature and every emitted verified byte. */
    for (unsigned i = 0; i < iterations; ++i) {
        if (command(children, "readback", i, 0, payload, signing ? signature[i] : fixture, verified) ||
            !equal(payload, verified)) return 8;
    }
    int refused = command(children, "tampered", 0, 0, tampered, signing ? signature[0] : fixture, NULL);
    if (refused != 1) return 9;
    for (unsigned i = 0; i < iterations; ++i) {
        if (signing && unlink(signature[i])) return 10;
        if (signing && access(signature[i], F_OK) == 0) return 10;
    }
    if (unlink(verified) || access(verified, F_OK) == 0) return 10;
    if (fclose(children)) return 11;
    if (snprintf(path, sizeof(path), "%s-application.csv", argv[1]) >= (int)sizeof(path)) return 12;
    FILE *out = fopen(path, "w");
    if (!out) return 12;
    fputs("workload,pid,iterations,payload_bytes,begin_ns,end_ns,duration_ns,cpu_before,cpu_after,signatures_checked,tamper_refusals,cleanup_ok,clock\n", out);
    fprintf(out, "%s,%ld,%u,%ld,%llu,%llu,%llu,%d,%d,%u,1,1,CLOCK_MONOTONIC\n",
            argv[2], (long)getpid(), iterations, (long)st.st_size,
            (unsigned long long)begin, (unsigned long long)end,
            (unsigned long long)(end-begin), before, after, iterations);
    if (fclose(out)) return 13;
    puts("WK_MINISIGN_OK unchanged_binary=1 signatures_checked=1 tamper_refused=1 cleanup=1");
    return 0;
}
