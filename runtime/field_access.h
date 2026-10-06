// SPDX-License-Identifier: GPL-2.0-only
/* Load-time authority only; leaves the object and source stores unchanged. */
#ifndef EBPFOS_FIELD_ACCESS_H
#define EBPFOS_FIELD_ACCESS_H
#include <linux/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Older recorded libbpf builds can still load objects without declarations. */
extern int bpf_program__set_ebpfos_field_accesses(
    struct bpf_program *, const struct bpf_ebpfos_field_access *, __u32)
    __attribute__((weak));

static int component_object_load(struct bpf_object *object, const char *object_path)
{
    const char *name = strrchr(object_path, '/');
    char path[128], *end;
    unsigned long id = strtoul(name ? name + 1 : object_path, &end, 10);
    struct bpf_ebpfos_field_access *fields = NULL;
    struct bpf_program *program;
    unsigned count = 0;
    int error = 0;
    FILE *input;
    if (strcmp(end, "__unit__closure.o"))
        return bpf_object__load(object);
    snprintf(path, sizeof(path), "/fields/%lu.tsv", id);
    input = fopen(path, "r");
    if (!input)
        return errno == ENOENT ? bpf_object__load(object) : -errno;
    char line[128], extra;
    while (fgets(line, sizeof(line), input)) {
        struct bpf_ebpfos_field_access field = {};
        if (sscanf(line, "%u %u %u %c", &field.btf_id, &field.offset,
                   &field.size, &extra) != 3) { error = -EINVAL; break; }
        void *next = realloc(fields, (count + 1) * sizeof(*fields));
        if (!next) { error = -ENOMEM; break; }
        fields = next;
        fields[count++] = field;
    }
    if (ferror(input)) error = -EIO;
    fclose(input);
    if (!error && count && !bpf_program__set_ebpfos_field_accesses)
        error = -EOPNOTSUPP;
    if (!error && count) bpf_object__for_each_program(program, object) {
        error = bpf_program__set_ebpfos_field_accesses(program, fields, count);
        if (error) break;
    }
    if (!error) error = bpf_object__load(object);
    printf("FIELD_DECLARATIONS count=%u result=%d\n", count, error);
    free(fields); /* libbpf borrows the list through BPF_PROG_LOAD. */
    return error;
}
#endif
