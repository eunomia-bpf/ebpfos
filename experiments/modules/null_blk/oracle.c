// SPDX-License-Identifier: MIT
/* Keep one null_blk FD open while dd exercises the routed request queue. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos_mqops_route.h>
#include <pthread.h>
#include <stdint.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/wait.h>
#include <unistd.h>
#ifdef M3_SOURCE_PROVIDER
#include "ebpfos-elf.h"
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_root.h>
#endif

#ifdef M3_SOURCE_PROVIDER
static char verifier_log[256 * 1024];

static int read_exact(const char *path, void *buffer, size_t size)
{
    int fd = open(path, O_RDONLY | O_CLOEXEC);
    ssize_t got = fd < 0 ? -1 : read(fd, buffer, size);
    if (fd >= 0) close(fd);
    return got == (ssize_t)size ? 0 : -1;
}

static int load_and_publish(int control, uint64_t handle, uint64_t role)
{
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
    };
    struct ebpfos_ioc_root_publish publish = {
        .version = 1, .object_id = handle,
        .target_epoch = 1, .role_count = 1,
        .roles = {{.role_type = role}},
    };

    seal.prog_fd = ebpfos_load_program("/opt/m3/null-provider.bpf.o",
        "syscall/ebpfos_component_call", &options);
    if (seal.prog_fd < 0) {
        printf("M3_NULL_STOCK_VERIFIER_FAIL size=%zu errno=%d\n%s\n",
               diagnostic.log_size, errno, verifier_log);
        return -1;
    }
    printf("M3_NULL_STOCK_VERIFIER_PASS provider_fd=%d\n", seal.prog_fd);
    if (read_exact("/opt/m3/provider.descriptor.bin", &seal.descriptor,
                   sizeof(seal.descriptor)) ||
        ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &seal)) {
        perror("M3_NULL_ADMISSION");
        return -1;
    }
    publish.roles[0].admission_fd = seal.admission_fd;
    if (ioctl(control, EBPFOS_IOC_ROOT_PUBLISH, &publish)) {
        perror("M3_NULL_PUBLISH");
        return -1;
    }
    printf("M3_NULL_PUBLISHED handle=%llu role=%llu\n",
           (unsigned long long)handle, (unsigned long long)role);
    return 0;
}
#endif

static int dd(const char *source, const char *target)
{
    pid_t child = fork();
    int status;

    if (child == 0) {
        char in[128], out[128];
        snprintf(in, sizeof(in), "if=%s", source);
        snprintf(out, sizeof(out), "of=%s", target);
        if (!strcmp(target, "/dev/null"))
            execl("/bin/busybox", "busybox", "dd", in, out, "bs=4096",
                  "count=256", (char *)0);
        else
            execl("/bin/busybox", "busybox", "dd", in, out, "bs=4096",
                  "count=256", "conv=fsync", (char *)0);
        _exit(127);
    }
    if (child < 0 || waitpid(child, &status, 0) != child ||
        !WIFEXITED(status) || WEXITSTATUS(status))
        return -1;
    return 0;
}

static int workload(const char *phase)
{
    if (dd("/dev/zero", "/dev/nullb0") ||
        dd("/dev/nullb0", "/dev/null")) {
        printf("M3_NULL_DD_FAIL phase=%s errno=%d\n", phase, errno);
        return -1;
    }
    printf("M3_NULL_DD_PASS phase=%s bytes=1048576_each_direction\n", phase);
    return 0;
}

static int live_fd_io(int fd, const char *phase)
{
    void *page;
    ssize_t written, received;

    if (posix_memalign(&page, 4096, 4096)) return -1;
    memset(page, 0x5a, 4096);
    written = pwrite(fd, page, 4096, 0);
    received = pread(fd, page, 4096, 0);
    free(page);
    printf("M3_NULL_LIVE_FD phase=%s write=%zd read=%zd\n",
           phase, written, received);
    return written == 4096 && received == 4096 ? 0 : -1;
}

struct parallel_io {
    int fd, id, failed;
};

static void *parallel_io_worker(void *arg)
{
    struct parallel_io *worker = arg;
    void *page;

    if (posix_memalign(&page, 4096, 4096)) {
        worker->failed = 1;
        return NULL;
    }
    memset(page, 0x5a, 4096);
    for (int i = 0; i < 16; i++) {
        off_t offset = (off_t)(worker->id * 16 + i) * 4096;

        if (pwrite(worker->fd, page, 4096, offset) != 4096 ||
            pread(worker->fd, page, 4096, offset) != 4096) {
            worker->failed = 1;
            break;
        }
    }
    free(page);
    return NULL;
}

static int concurrent_workload(int fd, const char *phase)
{
    struct parallel_io workers[2] = {{.fd = fd, .id = 0},
                                     {.fd = fd, .id = 1}};
    pthread_t threads[2];
    int started = 0, failed = 0;

    for (int i = 0; i < 2; i++) {
        if (pthread_create(&threads[i], NULL, parallel_io_worker,
                           &workers[i])) {
            failed = 1;
            break;
        }
        started++;
    }
    for (int i = 0; i < started; i++)
        if (pthread_join(threads[i], NULL)) failed = 1;
    for (int i = 0; i < 2; i++)
        if (workers[i].failed) failed = 1;
    printf("M3_NULL_CONCURRENT phase=%s threads=%d operations=%d pass=%d\n",
           phase, started, started * 32, !failed);
    return failed ? -1 : 0;
}

static int route_call(int route, unsigned long command,
                      struct ebpfos_mqops_route_request *request)
{
    if (ioctl(route, command, request)) {
        printf("M3_MQ_ROUTE_FAIL command=%lu errno=%d\n", command, errno);
        return -1;
    }
    return 0;
}

static int switch_route(int route, struct ebpfos_mqops_route_request *request,
                        uint32_t flags)
{
    int switched, resumed;

    if (route_call(route, EBPFOS_MQOPS_ROUTE_IOC_QUIESCE, request))
        return -1;
    request->flags = flags;
    switched = route_call(route, EBPFOS_MQOPS_ROUTE_IOC_SWITCH, request);
    resumed = route_call(route, EBPFOS_MQOPS_ROUTE_IOC_RESUME, request);
    return switched || resumed ? -1 : 0;
}

#if defined(M3_SOURCE_PROVIDER) && !defined(M3_FAULT_PROVIDER)
struct live_io {
    int fd;
    atomic_ulong pairs;
    atomic_int stop, failed;
};

static void *live_io_worker(void *arg)
{
    struct live_io *load = arg;
    void *page;

    if (posix_memalign(&page, 4096, 4096)) {
        atomic_store(&load->failed, 1);
        return NULL;
    }
    memset(page, 0x5a, 4096);
    while (!atomic_load(&load->stop)) {
        if (pwrite(load->fd, page, 4096, 0) != 4096 ||
            pread(load->fd, page, 4096, 0) != 4096) {
            atomic_store(&load->failed, 1);
            break;
        }
        atomic_fetch_add(&load->pairs, 1);
        usleep(1000);
    }
    free(page);
    return NULL;
}

static int wait_live_pairs(struct live_io *load, unsigned long target)
{
    for (int i = 0; i < 2000; i++) {
        if (atomic_load(&load->failed)) return -1;
        if (atomic_load(&load->pairs) >= target) return 0;
        usleep(1000);
    }
    return -1;
}

static int live_switch_workload(int fd, int route,
                                struct ebpfos_mqops_route_request *request)
{
    struct live_io load = {.fd = fd};
    pthread_t thread;
    unsigned long target;
    uint64_t native_at_component, component_at_switch, native_at_return;
    uint64_t component_added = 0, native_added = 0;
    int failed = 0;

    if (pthread_create(&thread, NULL, live_io_worker, &load)) return -1;
    if (wait_live_pairs(&load, 32) ||
        switch_route(route, request, EBPFOS_MQOPS_ROUTE_F_COMPONENT) ||
        route_call(route, EBPFOS_MQOPS_ROUTE_IOC_STATS, request)) {
        failed = 1;
        goto out;
    }
    native_at_component = request->linux_entries;
    component_at_switch = request->component_entries;
    target = atomic_load(&load.pairs) + 32;
    if (wait_live_pairs(&load, target) ||
        route_call(route, EBPFOS_MQOPS_ROUTE_IOC_STATS, request) ||
        request->linux_entries != native_at_component ||
        request->component_entries <= component_at_switch) {
        failed = 1;
        goto out;
    }
    component_added = request->component_entries - component_at_switch;
    if (switch_route(route, request, 0) ||
        route_call(route, EBPFOS_MQOPS_ROUTE_IOC_STATS, request)) {
        failed = 1;
        goto out;
    }
    native_at_return = request->linux_entries;
    target = atomic_load(&load.pairs) + 32;
    if (wait_live_pairs(&load, target) ||
        route_call(route, EBPFOS_MQOPS_ROUTE_IOC_STATS, request) ||
        request->linux_entries <= native_at_return)
        failed = 1;
    else
        native_added = request->linux_entries - native_at_return;
out:
    atomic_store(&load.stop, 1);
    if (pthread_join(thread, NULL) || atomic_load(&load.failed)) failed = 1;
    printf("M3_NULL_LIVE_SWITCH pairs=%lu component_added=%llu native_added=%llu pass=%d\n",
           atomic_load(&load.pairs), (unsigned long long)component_added,
           (unsigned long long)native_added, !failed);
    return failed ? -1 : 0;
}
#endif

int main(void)
{
    struct ebpfos_mqops_route_request request = {
        .handle = UINT64_C(0xe4000201), .role = UINT64_C(0xe4000202),
    };
    int fd = open("/dev/nullb0", O_RDWR | O_DIRECT | O_CLOEXEC);
    int route = open("/dev/ebpfos-mq-route", O_RDWR | O_CLOEXEC);
    uint64_t native_before;
#ifdef M3_SOURCE_PROVIDER
    int control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
#endif

    if (fd < 0 || route < 0) {
        perror("M3_NULL_OPEN");
        return 1;
    }
    request.fd = fd;
    if (route_call(route, EBPFOS_MQOPS_ROUTE_IOC_ATTACH, &request) ||
        live_fd_io(fd, "native") || concurrent_workload(fd, "native") ||
        workload("native") ||
        route_call(route, EBPFOS_MQOPS_ROUTE_IOC_STATS, &request) ||
        !request.linux_entries)
        return 1;
    printf("M3_MQ_NATIVE_ROUTE linux_entries=%llu\n",
           (unsigned long long)request.linux_entries);
    native_before = request.linux_entries;
    if (switch_route(route, &request, EBPFOS_MQOPS_ROUTE_F_COMPONENT) ||
        live_fd_io(fd, "fault_fallback") ||
        concurrent_workload(fd, "fault_fallback") ||
        workload("fault_fallback") ||
        route_call(route, EBPFOS_MQOPS_ROUTE_IOC_STATS, &request) ||
        !request.faults || request.linux_entries <= native_before ||
        request.component_entries)
        return 1;
    printf("M3_MQ_FAULT_FALLBACK_PASS faults=%llu linux_entries=%llu\n",
           (unsigned long long)request.faults,
           (unsigned long long)request.linux_entries);
#ifdef M3_SOURCE_PROVIDER
    native_before = request.linux_entries;
    if (control < 0 || load_and_publish(control, request.handle,
                                        request.role) ||
        switch_route(route, &request, EBPFOS_MQOPS_ROUTE_F_COMPONENT))
        return 1;
#ifdef M3_FAULT_PROVIDER
    {
        void *page;
        ssize_t result;
        int saved_errno;
        uint64_t faults_before = request.faults;

        if (posix_memalign(&page, 4096, 4096)) return 1;
        memset(page, 0x5a, 4096);
        errno = 0;
        result = pwrite(fd, page, 4096, 0);
        saved_errno = errno;
        free(page);
        if (route_call(route, EBPFOS_MQOPS_ROUTE_IOC_STATS, &request))
            return 1;
        printf("M3_MQ_POSTENTRY_FAULT result=%zd errno=%d faults_added=%llu native_added=%llu component_entries=%llu\n",
               result, saved_errno,
               (unsigned long long)(request.faults - faults_before),
               (unsigned long long)(request.linux_entries - native_before),
               (unsigned long long)request.component_entries);
        if (result != -1 || saved_errno != EIO ||
            request.faults != faults_before + 1 ||
            request.linux_entries != native_before ||
            request.component_entries ||
            live_fd_io(fd, "native_after_postentry_fault"))
            return 1;
    }
#else
    if (live_fd_io(fd, "source_component") ||
        concurrent_workload(fd, "source_component") ||
        workload("source_component") ||
        route_call(route, EBPFOS_MQOPS_ROUTE_IOC_STATS, &request) ||
        !request.component_entries || request.linux_entries != native_before)
        return 1;
    printf("M3_NULL_SOURCE_TAKEOVER_PASS component_entries=%llu linux_entries=%llu\n",
           (unsigned long long)request.component_entries,
           (unsigned long long)request.linux_entries);
#endif
#endif
    if (switch_route(route, &request, 0) ||
        live_fd_io(fd, "return_native") ||
        concurrent_workload(fd, "return_native") ||
        workload("return_native"))
        return 1;
#ifdef M3_SOURCE_PROVIDER
#ifndef M3_FAULT_PROVIDER
    if (live_switch_workload(fd, route, &request)) return 1;
#endif
#endif
    if (route_call(route, EBPFOS_MQOPS_ROUTE_IOC_DETACH, &request) ||
        live_fd_io(fd, "detached") ||
        concurrent_workload(fd, "detached") ||
        workload("detached"))
        return 1;
    close(route);
    close(fd);
#ifdef M3_SOURCE_PROVIDER
    close(control);
#endif
    puts("M3_NULL_ROUTE_NATIVE_PASS");
    return 0;
}
