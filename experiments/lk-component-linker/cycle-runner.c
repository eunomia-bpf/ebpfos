// SPDX-License-Identifier: MIT
// Execute the synthetic SCC through existing L1 leases; no kernel changes.
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_root.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#define HANDLE_A UINT64_C(0x4c4b4359434c4501)
#define HANDLE_B UINT64_C(0x4c4b4359434c4502)
#define ROLE UINT64_C(0x4c4b4359434c4552)
#define CALL_ABI UINT64_C(0x454243414c4c0001)
struct frame {
    uint32_t version, flags; uint64_t method_id, object_id, epoch;
    uint32_t input_size, output_capacity; uint8_t input[128];
    int32_t status; uint32_t output_size; uint8_t output[128];
};
struct provider {
    struct bpf_object *object; int fd, grant; uint32_t id;
    unsigned global_members, static_members, source_copies;
};
static unsigned loaded;
static char logbuf[4 * 1024 * 1024];
static void fail(const char *what)
{
    fprintf(stderr, "LK_CYCLE_FAIL %s errno=%d %s\n", what, errno, strerror(errno));
    exit(1);
}
static struct provider load(const char *path, int ctl, int component)
{
    struct provider result = {.fd = -1, .grant = -1};
    result.object = bpf_object__open_file(path, NULL);
    if (!result.object || libbpf_get_error(result.object)) fail("open object");
    struct bpf_program *program = bpf_object__next_program(result.object, NULL);
    if (!program || bpf_object__next_program(result.object, program)) fail("one entry per diagnostic component");
    if (bpf_program__set_flags(program, BPF_F_SLEEPABLE | (component ? 1U << 10 : 0))) fail("flags");
    memset(logbuf, 0, sizeof(logbuf));
    bpf_program__set_log_level(program, 6);
    bpf_program__set_log_buf(program, logbuf, sizeof(logbuf));
    int rc = bpf_object__load(result.object);
    printf("LK_CYCLE_LOAD path=%s rc=%d\n%s\nLK_CYCLE_VERIFIER_END\n", path, rc, logbuf);
    bpf_program__set_log_buf(program, NULL, 0);
    if (rc) { errno = -rc; fail("stock verifier load"); }
    result.fd = bpf_program__fd(program);
    loaded++;
    struct bpf_prog_info info = {};
    unsigned size = sizeof(info);
    if (bpf_obj_get_info_by_fd(result.fd, &info, &size)) fail("program info");
    result.id = info.id;
    printf("LK_CYCLE_PROGRAM path=%s id=%u functions=%u type=%u\n", path, info.id, info.nr_func_info, info.type);
    if (!component) return result;
    struct bpf_func_info *functions = calloc(info.nr_func_info, sizeof(*functions));
    if (!functions) fail("function info allocation");
    struct bpf_prog_info detail = {.nr_func_info = info.nr_func_info,
        .func_info_rec_size = sizeof(*functions), .func_info = (uintptr_t)functions};
    if (bpf_obj_get_info_by_fd(result.fd, &detail, &size)) fail("function info");
    struct btf *btf = btf__load_from_kernel_by_id(info.btf_id);
    if (!btf || libbpf_get_error(btf)) fail("loaded BTF");
    for (unsigned i = 0; i < detail.nr_func_info; i++) {
        const struct btf_type *type = btf__type_by_id(btf, functions[i].type_id);
        if (!type || !btf_is_func(type)) fail("function BTF record");
        const char *name = btf__name_by_offset(btf, type->name_off);
        if (strcmp(name, "lk_cycle_a") && strcmp(name, "lk_cycle_b")) continue;
        int global = btf_vlen(type) == BTF_FUNC_GLOBAL;
        printf("LK_CYCLE_MEMBER path=%s symbol=%s global=%d\n", path, name, global);
        result.source_copies++;
        result.global_members += global;
        result.static_members += !global;
    }
    btf__free(btf); free(functions);
    // These scalar fixtures use no maps. Seal exactly the program the stock
    // verifier admitted; publication consumes the fresh admission capability.
    if (info.nr_map_ids) fail("unexpected fixture map");
    struct ebpfos_ioc_admission_seal seal = {.prog_fd = result.fd, .map_fd = -1, .admission_fd = -1};
    memcpy(seal.descriptor.magic, EBPFOS_COMPONENT_DESC_V1_MAGIC, 8);
    seal.descriptor.format_version = 1;
    seal.descriptor.header_size = seal.descriptor.total_size = sizeof(seal.descriptor);
    seal.descriptor.domain = EBPFOS_COMPONENT_DOMAIN_COMPONENT;
    seal.descriptor.abi_id = CALL_ABI;
    seal.descriptor.abi_version = 1;
    seal.descriptor.context_size = sizeof(struct frame);
    seal.descriptor.prog_type = BPF_PROG_TYPE_SYSCALL;
    if (ioctl(ctl, EBPFOS_IOC_ADMISSION_SEAL, &seal)) fail("seal");
    result.grant = seal.admission_fd;
    return result;
}
static int publish(int ctl, struct provider *provider, uint64_t handle, uint64_t expected, uint64_t epoch)
{
    struct ebpfos_ioc_root_publish request = {.version = 1, .object_id = handle,
        .expected_epoch = expected, .target_epoch = epoch, .role_count = 1};
    request.roles[0].role_type = ROLE;
    request.roles[0].admission_fd = provider->grant;
    int rc = ioctl(ctl, EBPFOS_IOC_ROOT_PUBLISH, &request);
    printf("LK_CYCLE_PUBLISH handle=%llu expected=%llu epoch=%llu id=%u rc=%d errno=%d\n",
           (unsigned long long)handle, (unsigned long long)expected,
           (unsigned long long)epoch, provider->id, rc, rc ? errno : 0);
    return rc;
}
static void run(int caller, const char *phase, uint64_t handle, uint64_t input,
                uint64_t hop, int expected_status, uint64_t expected_output,
                uint64_t expected_epoch, uint32_t expected_id)
{
    struct frame frame = {.version = 1, .method_id = 7, .object_id = handle,
                          .input_size = 16, .output_capacity = 8};
    memcpy(frame.input, &input, 8); memcpy(frame.input + 8, &hop, 8);
    // Stock syscall test-run writes back ctx_in; ctx_out/repeat are unsupported.
    LIBBPF_OPTS(bpf_test_run_opts, options, .ctx_in = &frame, .ctx_size_in = sizeof(frame));
    if (bpf_prog_test_run_opts(caller, &options)) fail("ordinary syscall caller test-run");
    uint64_t output = 0, epoch = 0; uint32_t id = 0;
    memcpy(&output, frame.output, 8); memcpy(&epoch, frame.output + 8, 8); memcpy(&id, frame.output + 16, 4);
    printf("LK_CYCLE_CALL phase=%s handle=%llu input=%llu hop=%llu status=%d output=%llu epoch=%llu id=%u\n",
           phase, (unsigned long long)handle, (unsigned long long)input, (unsigned long long)hop,
           (int32_t)options.retval, (unsigned long long)output, (unsigned long long)epoch, id);
    if ((int32_t)options.retval != expected_status) fail("call status");
    if (expected_status) {
        if (frame.output_size || output || epoch || id) fail("failed call published output");
    } else if (frame.status || frame.output_size != 8 || output != expected_output ||
               epoch != expected_epoch || id != expected_id) fail("output and bound provider");
}
int main(void)
{
    printf("LK_CPUS %ld\n", sysconf(_SC_NPROCESSORS_ONLN));
    int ctl = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
    if (ctl < 0) fail("control");
    struct provider a = load("/a.o", ctl, 1), b = load("/b.o", ctl, 1);
    struct provider caller = load("/caller.o", ctl, 0);
    printf("LK_CYCLE_PREBIND components=2 admitted=2 stubs=stable_L1_entry\n");
    run(caller.fd, "unbound", HANDLE_A, 35, 1, -ENOENT, 0, 0, 0);
    if (publish(ctl, &a, HANDLE_A, 0, 1)) fail("bind A");
    run(caller.fd, "peer-unbound", HANDLE_A, 35, 1, -ENOENT, 0, 0, 0);
    if (publish(ctl, &b, HANDLE_B, 0, 1)) fail("bind B");
    run(caller.fd, "bound-A", HANDLE_A, 35, 1, 0, 38, 1, a.id);
    run(caller.fd, "bound-B", HANDLE_B, 100, 1, 0, 103, 1, b.id);
    run(caller.fd, "leaf-A", HANDLE_A, 100, 0, 0, 101, 1, a.id);
    struct provider replacement = load("/b-new.o", ctl, 1);
    if (publish(ctl, &replacement, HANDLE_B, 1, 2)) fail("replace B");
    run(caller.fd, "replaced-importer-A", HANDLE_A, 35, 1, 0, 45, 1, a.id);
    run(caller.fd, "replaced-B", HANDLE_B, 100, 1, 0, 110, 2, replacement.id);
    struct provider stale = load("/b.o", ctl, 1);
    if (publish(ctl, &stale, HANDLE_B, 0, 3) != -1 || errno != ESTALE) fail("stale publication");
    run(caller.fd, "stale-refused", HANDLE_A, 35, 1, 0, 45, 1, a.id);
    struct provider rollback = load("/b.o", ctl, 1);
    if (publish(ctl, &rollback, HANDLE_B, 2, 3)) fail("rollback B");
    run(caller.fd, "rollback-importer-A", HANDLE_A, 35, 1, 0, 38, 1, a.id);
    run(caller.fd, "rollback-B", HANDLE_B, 100, 1, 0, 103, 3, rollback.id);
    printf("LK_CYCLE_PASS scc_components=2 global_members=%u static_members=%u copies=%u duplication=%.3f finite_paths=1 importers_reloaded=0\n",
           a.global_members + b.global_members, a.static_members + b.static_members,
           a.source_copies + b.source_copies, (a.source_copies + b.source_copies) / 2.0);
    printf("LK_DONE programs_loaded=%u fixture_members=2 linux_members=0\n", loaded);
    struct provider *all[] = {&rollback, &stale, &replacement, &caller, &b, &a};
    for (unsigned i = 0; i < sizeof(all) / sizeof(all[0]); i++) {
        if (all[i]->grant >= 0) close(all[i]->grant);
        bpf_object__close(all[i]->object);
    }
    close(ctl);
    return 0;
}
