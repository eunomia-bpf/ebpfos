// SPDX-License-Identifier: MIT
/* Check target BTF types and attempt to load both generated registrations. */
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

static int probe(const struct btf *btf, const char *type, const char *member,
                 const char *path)
{
    char wrapper[128];
    char verifier_log[8192] = {};
    const struct btf_member *members;
    const struct btf_type *record;
    struct bpf_object *object;
    struct bpf_insn insns[2] = {
        { .code = BPF_ALU64 | BPF_MOV | BPF_K, .dst_reg = BPF_REG_0 },
        { .code = BPF_JMP | BPF_EXIT },
    };
    union bpf_attr attr = {
        .prog_type = BPF_PROG_TYPE_STRUCT_OPS,
        .insn_cnt = 2,
        .insns = (unsigned long)insns,
        .license = (unsigned long)"GPL",
        .log_level = 1,
        .log_size = sizeof(verifier_log),
        .log_buf = (unsigned long)verifier_log,
    };
    int type_id, wrapper_id, error, fd, index = -1;

    snprintf(wrapper, sizeof(wrapper), "bpf_struct_ops_%s", type);
    type_id = btf__find_by_name_kind(btf, type, BTF_KIND_STRUCT);
    wrapper_id = btf__find_by_name_kind(btf, wrapper, BTF_KIND_STRUCT);
    record = type_id > 0 ? btf__type_by_id(btf, type_id) : NULL;
    if (!record) return 1;
    members = btf_members(record);
    for (unsigned int i = 0; i < btf_vlen(record); i++)
        if (!strcmp(btf__name_by_offset(btf, members[i].name_off), member))
            index = (int)i;
    if (index < 0) return 1;
    printf("STRUCTOPS_BTF type=%s id=%d members=%u wrapper_id=%d\n",
           type, type_id, btf_vlen(record), wrapper_id);
    object = bpf_object__open_file(path, NULL);
    error = (int)libbpf_get_error(object);
    if (!error) error = bpf_object__load(object);
    printf("STRUCTOPS_LOAD type=%s rc=%d errno=%d\n", type, error, errno);
    if (!libbpf_get_error(object)) bpf_object__close(object);
    attr.attach_btf_id = type_id;
    attr.expected_attach_type = index;
    fd = syscall(__NR_bpf, BPF_PROG_LOAD, &attr, sizeof(attr));
    printf("STRUCTOPS_PROG type=%s member=%s index=%d fd=%d errno=%d log=%s\n",
           type, member, index, fd, fd < 0 ? errno : 0, verifier_log);
    if (fd >= 0) close(fd);
    return !error || fd >= 0;
}

int main(void)
{
    struct btf *btf = btf__parse("/sys/kernel/btf/vmlinux", NULL);
    int failed = 0;

    if (libbpf_get_error(btf)) {
        fprintf(stderr, "STRUCTOPS_BTF_PARSE_FAIL error=%ld\n", libbpf_get_error(btf));
        return 1;
    }
    failed |= probe(btf, "file_operations", "read",
                    "/opt/structops/file_operations.bpf.o");
    failed |= probe(btf, "net_device_ops", "ndo_start_xmit",
                    "/opt/structops/net_device_ops.bpf.o");
    btf__free(btf);
    if (!failed) puts("STRUCTOPS_UNREGISTERED_PASS targets=2");
    return failed;
}
