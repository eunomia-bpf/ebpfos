// SPDX-License-Identifier: MIT
/* Check target BTF types and attempt to load both generated registrations. */
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <linux/btf.h>
#include <stdio.h>
#include <string.h>

static int probe(const struct btf *btf, const char *type, const char *path)
{
    char wrapper[128];
    const struct btf_type *record;
    struct bpf_object *object;
    int type_id, wrapper_id, error;

    snprintf(wrapper, sizeof(wrapper), "bpf_struct_ops_%s", type);
    type_id = btf__find_by_name_kind(btf, type, BTF_KIND_STRUCT);
    wrapper_id = btf__find_by_name_kind(btf, wrapper, BTF_KIND_STRUCT);
    record = type_id > 0 ? btf__type_by_id(btf, type_id) : NULL;
    if (!record) return 1;
    printf("STRUCTOPS_BTF type=%s id=%d members=%u wrapper_id=%d\n",
           type, type_id, btf_vlen(record), wrapper_id);
    object = bpf_object__open_file(path, NULL);
    error = (int)libbpf_get_error(object);
    if (!error) error = bpf_object__load(object);
    printf("STRUCTOPS_LOAD type=%s rc=%d errno=%d\n", type, error, errno);
    if (!libbpf_get_error(object)) bpf_object__close(object);
    return !error;
}

int main(void)
{
    struct btf *btf = btf__parse("/sys/kernel/btf/vmlinux", NULL);
    int failed = 0;

    if (libbpf_get_error(btf)) {
        fprintf(stderr, "STRUCTOPS_BTF_PARSE_FAIL error=%ld\n", libbpf_get_error(btf));
        return 1;
    }
    failed |= probe(btf, "file_operations", "/opt/structops/file_operations.bpf.o");
    failed |= probe(btf, "net_device_ops", "/opt/structops/net_device_ops.bpf.o");
    btf__free(btf);
    if (!failed) puts("STRUCTOPS_UNREGISTERED_PASS targets=2");
    return failed;
}
