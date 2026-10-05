// SPDX-License-Identifier: GPL-2.0
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <errno.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/utsname.h>

/* The regular host libbpf can still load cases without field declarations. */
extern int bpf_program__set_ebpfos_field_accesses(
    struct bpf_program *, const struct bpf_ebpfos_field_access *,
    __u32) __attribute__((weak));

static char verifier_log[4 * 1024 * 1024];
static struct bpf_ebpfos_field_access field_accesses[256];
static unsigned int field_access_count;
/* BPF_MAP_TYPE_ARENA in the pinned kernel; host UAPI headers can lag it. */
static const enum bpf_map_type arena_map_type = (enum bpf_map_type)33;

static int show(enum libbpf_print_level level, const char *fmt, va_list ap)
{
    const char *debug = getenv("E1_LIBBPF_DEBUG");
    if (level == LIBBPF_DEBUG && debug && !strcmp(debug, "0"))
        return 0;
    return vfprintf(stderr, fmt, ap);
}

static int read_field_accesses(void)
{
    const char *path = getenv("E1_FIELD_DECLS");
    char line[128], extra;
    FILE *stream;

    field_access_count = 0;
    if (!path)
        return 0;
    stream = fopen(path, "r");
    if (!stream)
        return -errno;
    while (fgets(line, sizeof(line), stream)) {
        struct bpf_ebpfos_field_access *field;

        if (field_access_count == sizeof(field_accesses) / sizeof(field_accesses[0])) {
            fclose(stream);
            return -E2BIG;
        }
        field = &field_accesses[field_access_count];
        if (sscanf(line, "%u %u %u %c", &field->btf_id, &field->offset,
                   &field->size, &extra) != 3 || !field->btf_id ||
            !field->size) {
            fclose(stream);
            return -EINVAL;
        }
        field_access_count++;
    }
    fclose(stream);
    return 0;
}

static int load_attempt(const char *path, int log_level, int dual, int typed,
                        int *has_fentry)
{
    struct bpf_object_open_opts opts = {};
    struct bpf_object *obj;
    struct bpf_program *prog;
    struct bpf_program *selected_prog = NULL;
    struct bpf_map *map;
    struct bpf_map *arena_map = NULL;
    int err;
    int component = dual ? !typed : !!getenv("E1_COMPONENT");

    memset(verifier_log, 0, sizeof(verifier_log));
    opts.sz = sizeof(opts);
    opts.kernel_log_level = 0;
    obj = bpf_object__open_file(path, &opts);
    err = libbpf_get_error(obj);
    if (err) {
        fprintf(stderr, "OPEN_FAIL %d\n", err);
        return 1;
    }
    bpf_object__for_each_map(map, obj) {
        if (bpf_map__type(map) != arena_map_type)
            continue;
        if (!arena_map)
            arena_map = map;
        if (!bpf_map__map_extra(map)) {
            err = bpf_map__set_map_extra(map, 1ull << 44);
            if (err) {
                fprintf(stderr, "ARENA_BASE_FAIL %d\n", err);
                bpf_object__close(obj);
                return 1;
            }
        }
    }
    bpf_object__for_each_program(prog, obj) {
        if (dual && !typed &&
            !strcmp(bpf_program__name(prog), "f_probe_fent"))
            *has_fentry = 1;
        if (dual) {
            int selected = !strcmp(bpf_program__name(prog),
                                   typed ? "f_probe_fent" : "f_probe_entry");
            err = bpf_program__set_autoload(prog, selected);
            if (err) {
                fprintf(stderr, "AUTOLOAD_FAIL %d\n", err);
                bpf_object__close(obj);
                return 1;
            }
            if (!selected)
                continue;
            if (selected_prog) {
                fprintf(stderr, "ENTRY_DUPLICATE\n");
                bpf_object__close(obj);
                return 1;
            }
            selected_prog = prog;
        }
        bpf_program__set_log_level(prog, log_level);
        bpf_program__set_log_buf(prog, verifier_log, sizeof(verifier_log));
        if (component) {
            err = bpf_program__set_flags(prog,
                    BPF_F_SLEEPABLE | (1U << 10));
            if (err) {
                fprintf(stderr, "COMPONENT_FLAGS_FAIL %d\n", err);
                bpf_object__close(obj);
                return 1;
            }
            if (field_access_count) {
                if (!bpf_program__set_ebpfos_field_accesses) {
                    fprintf(stderr, "FIELD_DECL_UNSUPPORTED\n");
                    bpf_object__close(obj);
                    return 1;
                }
                err = bpf_program__set_ebpfos_field_accesses(
                    prog, field_accesses, field_access_count);
                if (err) {
                    fprintf(stderr, "FIELD_DECL_FAIL %d\n", err);
                    bpf_object__close(obj);
                    return 1;
                }
            }
        }
    }
    if (dual && !selected_prog) {
        fprintf(stderr, "ENTRY_MISSING %s\n", typed ? "fentry" : "syscall");
        bpf_object__close(obj);
        return 1;
    }
    err = bpf_object__load(obj);
    if (dual && !err && bpf_program__fd(selected_prog) < 0)
        err = -ENOENT;
    if (dual)
        printf("ENTRY_ATTEMPT %s\n", typed ? "fentry" : "syscall");
    printf("VERIFIER_LOG_BEGIN\n%s\nVERIFIER_LOG_END\n", verifier_log);
    fflush(stdout);
    bpf_object__for_each_program(prog, obj)
        if (!dual || !strcmp(bpf_program__name(prog),
                             typed ? "f_probe_fent" : "f_probe_entry"))
            printf("PROGRAM %s %s fd=%d\n", bpf_program__name(prog),
                   err ? "FAIL" : "PASS", bpf_program__fd(prog));
    if (dual)
        printf("ATTEMPT_RESULT %d\n", err);
    if (!err && arena_map && component) {
        void *mapping = mmap(NULL, 64 * 4096, PROT_READ,
                             MAP_SHARED, bpf_map__fd(arena_map), 0);
        printf("ARENA_MMAP_AFTER_LEASE %s errno=%d\n",
               mapping == MAP_FAILED ? "DENIED" : "ALLOWED",
               mapping == MAP_FAILED ? errno : 0);
        if (mapping != MAP_FAILED)
            munmap(mapping, 64 * 4096);
    }
    bpf_object__close(obj);
    return err;
}

int main(int argc, char **argv)
{
    struct utsname uts;
    int dual = !!getenv("E1_DUAL_ENTRY");
    int has_fentry = 0;
    int log_level = getenv("E1_LOG_LEVEL") ? atoi(getenv("E1_LOG_LEVEL")) : 2;
    int err;

    if (argc != 2) {
        fprintf(stderr, "usage: %s object.o\n", argv[0]);
        return 2;
    }
    uname(&uts);
    printf("KERNEL %s %s\n", uts.release, uts.version);
    printf("OBJECT %s\n", argv[1]);
    fflush(stdout);
    libbpf_set_print(show);
    err = read_field_accesses();
    if (err) {
        fprintf(stderr, "FIELD_DECL_READ_FAIL %d\n", err);
        return 1;
    }
    err = load_attempt(argv[1], log_level, dual, 0, &has_fentry);
    if (dual && err && has_fentry)
        err = load_attempt(argv[1], log_level, dual, 1, &has_fentry);
    printf("LOAD_RESULT %d\n", err);
    return err ? 1 : 0;
}
