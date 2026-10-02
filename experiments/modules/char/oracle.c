// SPDX-License-Identifier: MIT
/* A live-open-FD native route oracle for the three memory character devices. */
#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos_fops_route.h>
#include <pthread.h>
#include <sched.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/uio.h>
#include <unistd.h>
#ifdef EBPFOS_STRUCTOPS_BENCH
#include "bench.h"
#endif
#ifdef M3_SOURCE_PROVIDER
#include "ebpfos-elf.h"
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_root.h>
#endif

#ifdef M3_SOURCE_PROVIDER
static char verifier_log[256 * 1024];
#if defined(M3_GENERATED_PACKAGE) || defined(M3_PACKAGE_EFFECT_NAMES)
#include "effect-names.h"
#else
static const char *const effect_names[] = {
    "bpf_ebpfos_effect_current_handle",
    "bpf_ebpfos_effect_iter_advance",
    "bpf_ebpfos_effect_iter_zero",
    "bpf_ebpfos_effect_clear_user",
    "bpf_ebpfos_effect_signal_pending",
    "bpf_ebpfos_effect_task_flags",
    "bpf_ebpfos_effect_cond_resched",
};
#endif
#define EFFECT_COUNT (sizeof(effect_names) / sizeof(effect_names[0]))

static int read_exact(const char *path, void *buffer, size_t size)
{
    int fd = open(path, O_RDONLY | O_CLOEXEC);
    ssize_t got = fd < 0 ? -1 : read(fd, buffer, size);
    if (fd >= 0) close(fd);
    return got == (ssize_t)size ? 0 : -1;
}

static int load_and_publish(int control, uint64_t handle, uint64_t role)
{
    uint32_t ids[EFFECT_COUNT];
    struct ebpfos_kfunc_relocation effects[EFFECT_COUNT] = {};
    struct ebpfos_ioc_admission_seal seal = {
        .map_fd = -1, .admission_fd = -1,
    };
    struct ebpfos_verifier_diagnostic diagnostic = {
        .log = verifier_log, .log_capacity = sizeof(verifier_log),
    };
    struct ebpfos_program_load_opts options = {
        .prog_type = BPF_PROG_TYPE_SYSCALL,
        .prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
        .map_fd = -1, .diagnostic = &diagnostic,
        .kfuncs = effects, .kfunc_count = EFFECT_COUNT,
    };
    struct ebpfos_ioc_root_publish publish = {
        .version = 1, .object_id = handle,
        .target_epoch = 1, .role_count = 1,
        .roles = {{.role_type = role}},
    };

    if (read_exact("/opt/m3/effect-ids.bin", ids, sizeof(ids)))
        return -1;
    for (size_t i = 0; i < EFFECT_COUNT; i++) {
        effects[i].symbol = effect_names[i];
        effects[i].btf_id = ids[i];
    }
    seal.prog_fd = ebpfos_load_program("/opt/m3/char-provider.bpf.o",
        "syscall/ebpfos_component_call", &options);
    if (seal.prog_fd < 0) {
        printf("M3_STOCK_VERIFIER_FAIL size=%zu errno=%d\n%s\n",
               diagnostic.log_size, errno, verifier_log);
        return -1;
    }
    printf("M3_STOCK_VERIFIER_PASS provider_fd=%d\n", seal.prog_fd);
    if (read_exact("/opt/m3/provider.descriptor.bin", &seal.descriptor,
                   sizeof(seal.descriptor)) ||
        ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &seal))
        return -1;
    publish.roles[0].admission_fd = seal.admission_fd;
    if (ioctl(control, EBPFOS_IOC_ROOT_PUBLISH, &publish))
        return -1;
    printf("M3_PUBLISHED handle=%llu role=%llu\n",
           (unsigned long long)publish.object_id,
           (unsigned long long)publish.roles[0].role_type);
    return 0;
}
#endif

static int route_call(int route, int fd, unsigned long command, uint32_t flags,
                      struct ebpfos_fops_route_request *request)
{
    request->fd = fd;
    request->flags = flags;
    return ioctl(route, command, request);
}

static int exercise(const char *name, int fd)
{
    char bytes[64];
    ssize_t n;
    int error;

    memset(bytes, 0x5a, sizeof(bytes));
    errno = 0;
    n = read(fd, bytes, sizeof(bytes));
    error = errno;
    printf("M3_READ name=%s count=%zd errno=%d\n", name, n, error);
    if (strcmp(name, "null")) {
        if (n != sizeof(bytes)) return -1;
        for (size_t i = 0; i < sizeof(bytes); i++)
            if (bytes[i]) return -1;
    } else if (n) {
        return -1;
    }
    errno = 0;
    n = write(fd, bytes, sizeof(bytes));
    error = errno;
    printf("M3_WRITE name=%s count=%zd errno=%d\n", name, n, error);
    if (!strcmp(name, "full") ? n != -1 || error != ENOSPC :
        n != sizeof(bytes)) return -1;
    errno = 0;
    off_t pos = lseek(fd, 123, SEEK_SET);
    error = errno;
    printf("M3_LLSEEK name=%s pos=%lld errno=%d\n", name,
           (long long)pos, error);
    return pos == 0 ? 0 : -1;
}

#ifdef M3_SOURCE_PROVIDER
static int vectored_exercise(const char *name, int fd)
{
    char first[32], second[32];
    struct iovec iov[2] = {
        {.iov_base = first, .iov_len = sizeof(first)},
        {.iov_base = second, .iov_len = sizeof(second)},
    };
    memset(first, 0x5a, sizeof(first));
    memset(second, 0x5a, sizeof(second));
    ssize_t received = readv(fd, iov, 2);
    ssize_t sent = writev(fd, iov, 2);
    printf("M3_VECTOR name=%s read=%zd write=%zd\n", name,
           received, sent);
    if ((!strcmp(name, "null") ? received != 0 : received != 64) ||
        sent != 64)
        return -1;
    if (strcmp(name, "null"))
        for (size_t i = 0; i < sizeof(first); i++)
            if (first[i] || second[i]) return -1;
    return 0;
}
#endif

static int large_zero_exercise(int fd, const char *phase)
{
#ifndef M3_LARGE_ZERO_BYTES
#define M3_LARGE_ZERO_BYTES 16384
#endif
    static unsigned char bytes[M3_LARGE_ZERO_BYTES];
    ssize_t received;

    memset(bytes, 0x5a, sizeof(bytes));
    received = read(fd, bytes, sizeof(bytes));
    printf("M3_LARGE_ZERO_READ phase=%s count=%zd\n", phase, received);
    if (received != sizeof(bytes)) return -1;
    for (size_t i = 0; i < sizeof(bytes); i++)
        if (bytes[i]) return -1;
    return 0;
}

static int large_zero_vector_exercise(int fd, const char *phase)
{
    static unsigned char bytes[M3_LARGE_ZERO_BYTES];
    struct iovec iov[2] = {
        {.iov_base = bytes, .iov_len = sizeof(bytes) / 2},
        {.iov_base = bytes + sizeof(bytes) / 2,
         .iov_len = sizeof(bytes) - sizeof(bytes) / 2},
    };
    ssize_t received;

    memset(bytes, 0x5a, sizeof(bytes));
    received = readv(fd, iov, 2);
    printf("M3_LARGE_ZERO_VECTOR phase=%s count=%zd\n", phase, received);
    if (received != sizeof(bytes)) return -1;
    for (size_t i = 0; i < sizeof(bytes); i++)
        if (bytes[i]) return -1;
    return 0;
}

static int large_null_write_exercise(int fd, const char *phase)
{
    static unsigned char bytes[M3_LARGE_ZERO_BYTES];
    ssize_t written = write(fd, bytes, sizeof(bytes));

    printf("M3_LARGE_NULL_WRITE phase=%s count=%zd\n", phase, written);
    return written == sizeof(bytes) ? 0 : -1;
}

static int large_discard_vector_exercise(int fd, const char *phase,
                                         const char *name)
{
    static unsigned char bytes[M3_LARGE_ZERO_BYTES];
    struct iovec iov[2] = {
        {.iov_base = bytes, .iov_len = sizeof(bytes) / 2},
        {.iov_base = bytes + sizeof(bytes) / 2,
         .iov_len = sizeof(bytes) - sizeof(bytes) / 2},
    };
    ssize_t written = writev(fd, iov, 2);

    printf("M3_LARGE_DISCARD_VECTOR name=%s phase=%s count=%zd\n",
           name, phase, written);
    return written == sizeof(bytes) ? 0 : -1;
}

static int fault_zero_exercise(int fd, const char *phase, int vectored,
                               size_t good_pages)
{
    long page = sysconf(_SC_PAGESIZE);
    unsigned char *bytes;
    struct iovec iov[2];
    ssize_t partial, first;
    int fault_errno, zeroed = 1;
    size_t good_bytes, mapped_bytes;

    if (page <= 0 || !good_pages) return -1;
    good_bytes = (size_t)page * good_pages;
    mapped_bytes = good_bytes + (size_t)page;
    bytes = mmap(NULL, mapped_bytes, PROT_READ | PROT_WRITE,
                 MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (bytes == MAP_FAILED) return -1;
    memset(bytes, 0x5a, good_bytes);
    iov[0] = (struct iovec){.iov_base = bytes, .iov_len = good_bytes};
    iov[1] = (struct iovec){.iov_base = bytes + good_bytes,
                            .iov_len = (size_t)page};
    if (mprotect(bytes + good_bytes, (size_t)page, PROT_NONE)) goto fail;
    partial = vectored ? readv(fd, iov, 2) : read(fd, bytes, mapped_bytes);
    for (size_t i = 0; i < good_bytes; i++)
        if (bytes[i]) zeroed = 0;
    if (mprotect(bytes, (size_t)page, PROT_NONE)) goto fail;
    errno = 0;
    first = vectored ? readv(fd, iov, 1) : read(fd, bytes, good_bytes);
    fault_errno = errno;
    printf("M3_ZERO_USER_FAULT kind=%s phase=%s good_pages=%zu partial=%zd first=%zd errno=%d zeroed=%d\n",
           vectored ? "vector" : "scalar", phase, good_pages, partial,
           first, fault_errno, zeroed);
    munmap(bytes, mapped_bytes);
    return partial == (ssize_t)good_bytes && zeroed && first == -1 &&
           fault_errno == EFAULT
           ? 0 : -1;
fail:
    munmap(bytes, mapped_bytes);
    return -1;
}

#ifdef M3_SOURCE_PROVIDER
struct null_writer {
    int fd;
    atomic_ulong calls;
    atomic_int stop, failed;
};

static void *write_null_loop(void *arg)
{
    struct null_writer *writer = arg;
    char byte = 0;

    while (!atomic_load(&writer->stop)) {
        if (write(writer->fd, &byte, 1) != 1) {
            atomic_store(&writer->failed, 1);
            break;
        }
        atomic_fetch_add(&writer->calls, 1);
    }
    return NULL;
}

static int wait_null_calls(struct null_writer *writer, unsigned long target)
{
    while (atomic_load(&writer->calls) < target) {
        if (atomic_load(&writer->failed)) return -1;
        sched_yield();
    }
    return 0;
}

static int fault_first_publish(int route, int control, int fd,
                               struct ebpfos_fops_route_request *request,
                               struct null_writer *writer)
{
    struct ebpfos_ioc_root_quiesce gate = {
        .object_id = request->handle, .expected_epoch = 0,
    };
    struct ebpfos_ioc_root_publish fault = {
        .version = 1, .object_id = request->handle,
        .target_epoch = 1, .role_count = 1,
        .roles = {{.admission_fd = -1, .role_type = request->role}},
    };
    unsigned long calls = atomic_load(&writer->calls);
    uint64_t native_before;

    if (route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_QUIESCE, 0, request) ||
        ioctl(control, EBPFOS_IOC_ROOT_QUIESCE, &gate) ||
        route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_STATS, 0, request))
        return -1;
    native_before = request->linux_entries;
    if (ioctl(control, EBPFOS_IOC_ROOT_PUBLISH, &fault) != -1 ||
        ioctl(control, EBPFOS_IOC_ROOT_RESUME) ||
        route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_RESUME, 0, request) ||
        wait_null_calls(writer, calls + 1000) ||
        route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_STATS, 0, request) ||
        request->linux_entries <= native_before)
        return -1;
    printf("M3_FIRST_PUBLISH_ROLLBACK_PASS native_calls=%lu\n",
           atomic_load(&writer->calls));
    return 0;
}
#endif

int main(void)
{
    static const char *const names[] = {"null", "zero", "full"};
    struct ebpfos_fops_route_request request = {};
    int route = open("/dev/ebpfos-route", O_RDWR | O_CLOEXEC);
#ifdef M3_SOURCE_PROVIDER
    int control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
    if (control < 0) {
        perror("M3_POLICY");
        return 1;
    }
#endif

    if (route < 0) {
        perror("M3_ROUTE_OPEN");
        return 1;
    }
    for (int i = 0; i < 3; i++) {
        char path[32];
        int fd;
        snprintf(path, sizeof(path), "/dev/%s", names[i]);
        fd = open(path, O_RDWR | O_CLOEXEC);
#ifdef EBPFOS_STRUCTOPS_BENCH
        if (i == 0 && (fd < 0 || bench_null_write(fd, "direct-native")))
            return 1;
#endif
        request.handle = UINT64_C(0xe4000001) + i;
        request.role = UINT64_C(0xe4000101) + i;
        if (fd < 0 || route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_ATTACH,
                                 EBPFOS_FOPS_ROUTE_F_EXTENDED, &request)) {
            perror("M3_ROUTE_ATTACH");
            return 1;
        }
        printf("M3_LIVE_FD name=%s fd=%d inode_route=attached\n",
               names[i], fd);
        if (exercise(names[i], fd) ||
            (i == 0 && large_null_write_exercise(fd, "native")) ||
            (i != 2 && large_discard_vector_exercise(fd, "native",
                                                     names[i])) ||
            (i == 1 && (large_zero_exercise(fd, "native") ||
                        large_zero_vector_exercise(fd, "native") ||
                        fault_zero_exercise(fd, "native", 0, 1) ||
                        fault_zero_exercise(fd, "native", 1, 1) ||
                        fault_zero_exercise(fd, "native", 0, 15) ||
                        fault_zero_exercise(fd, "native", 1, 15))) ||
            route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_STATS, 0, &request))
            return 1;
        printf("M3_NATIVE_ROUTE name=%s linux_entries=%llu\n", names[i],
               (unsigned long long)request.linux_entries);
#ifdef EBPFOS_STRUCTOPS_BENCH
        if (i == 0 && bench_null_write(fd, "l1-native")) return 1;
#endif
#ifdef M3_SOURCE_PROVIDER
        {
            uint64_t native_before = request.linux_entries;
            struct null_writer writer = {.fd = fd};
            pthread_t thread;

            if (route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_QUIESCE, 0,
                           &request) ||
                route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_SWITCH,
                           EBPFOS_FOPS_ROUTE_F_COMPONENT, &request) ||
                route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_RESUME, 0,
                           &request) || exercise(names[i], fd) ||
                route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_STATS, 0,
                           &request) ||
                request.linux_entries <= native_before) {
                perror("M3_FAULT_FALLBACK");
                return 1;
            }
            printf("M3_FAULT_FALLBACK_PASS name=%s linux_entries=%llu\n",
                   names[i], (unsigned long long)request.linux_entries);
            if (i == 0 &&
                (pthread_create(&thread, NULL, write_null_loop, &writer) ||
                 wait_null_calls(&writer, 1000) ||
                 fault_first_publish(route, control, fd, &request, &writer))) {
                perror("M3_FIRST_PUBLISH_ROLLBACK");
                return 1;
            }
            {
                struct ebpfos_ioc_root_quiesce root_gate = {
                    .object_id = request.handle, .expected_epoch = 0,
                };

                if (route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_QUIESCE, 0,
                               &request) ||
                    ioctl(control, EBPFOS_IOC_ROOT_QUIESCE, &root_gate) ||
                    route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_STATS, 0,
                               &request)) {
                    perror("M3_HANDOFF_QUIESCE");
                    return 1;
                }
                native_before = request.linux_entries;
                if (load_and_publish(control, request.handle, request.role) ||
                    route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_SWITCH,
                               EBPFOS_FOPS_ROUTE_F_COMPONENT, &request) ||
                    ioctl(control, EBPFOS_IOC_ROOT_RESUME) ||
                    route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_RESUME, 0,
                               &request)) {
                    perror("M3_PUBLISH_OR_SWITCH");
                    return 1;
                }
                if (i == 0) {
                    unsigned long calls = atomic_load(&writer.calls);

                    if (wait_null_calls(&writer, calls + 1000)) return 1;
                    atomic_store(&writer.stop, 1);
                    pthread_join(thread, NULL);
                    if (atomic_load(&writer.failed)) return 1;
                }
                printf("M3_TWO_GATE_HANDOFF_PASS name=%s\n", names[i]);
                if (exercise(names[i], fd) ||
                    (i != 2 && vectored_exercise(names[i], fd)) ||
                    (i == 0 && large_null_write_exercise(fd, "component")) ||
                    (i != 2 && large_discard_vector_exercise(fd, "component",
                                                              names[i])) ||
                    (i == 1 && (large_zero_exercise(fd, "component") ||
                                large_zero_vector_exercise(fd, "component") ||
                                fault_zero_exercise(fd, "component", 0, 1) ||
                                fault_zero_exercise(fd, "component", 1, 1) ||
                                fault_zero_exercise(fd, "component", 0, 15) ||
                                fault_zero_exercise(fd, "component", 1, 15)))) return 1;
#ifdef EBPFOS_STRUCTOPS_BENCH
                if (i == 0 && bench_null_write(fd, "l1-component")) return 1;
#endif
                if (route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_STATS, 0,
                               &request) ||
                    request.linux_entries != native_before +
                        (M3_LARGE_ZERO_BYTES > EBPFOS_FOPS_ROUTE_COMPONENT_IO_MAX
                         ? (i == 0 ? 2 : i == 1 ? 3 : 0) : 0))
                    return 1;
                if (M3_LARGE_ZERO_BYTES > EBPFOS_FOPS_ROUTE_COMPONENT_IO_MAX &&
                    i != 2)
                    printf("M3_LARGE_NATIVE_FALLBACK name=%s entries=%llu\n",
                           names[i], (unsigned long long)
                           (request.linux_entries - native_before));
                if (route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_QUIESCE, 0,
                               &request) ||
                    route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_SWITCH, 0,
                               &request) ||
                    route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_RESUME, 0,
                               &request)) {
                    perror("M3_RETURN_NATIVE");
                    return 1;
                }
                printf("M3_SOURCE_TAKEOVER_PASS name=%s\n", names[i]);
            }
        }
#endif
        if (!request.linux_entries ||
            route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_DETACH, 0, &request) ||
            exercise(names[i], fd))
            return 1;
        close(fd);
    }
    puts("M3_CHAR_NATIVE_PASS");
    return 0;
}
