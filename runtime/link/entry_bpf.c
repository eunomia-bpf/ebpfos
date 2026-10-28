// SPDX-License-Identifier: GPL-2.0-only
/* The entry-link API uses the normal BPF command and object namespace. */
#include <linux/bpf.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <string.h>
#include <errno.h>
#include "entry_bpf.h"
static int command(enum bpf_cmd operation, union bpf_attr *attr)
{ return syscall(__NR_bpf, operation, attr, sizeof(*attr)); }
int rt_native_program_load(int btf_fd, uint32_t function, const char *name)
{
 union bpf_attr attr = {};
 attr.prog_type = BPF_PROG_TYPE_NATIVE;
 attr.expected_attach_type = BPF_TRACE_ENTRY;
 attr.attach_btf_id = function;
 attr.attach_btf_obj_fd = btf_fd;
 if (name) strncpy(attr.prog_name, name, sizeof(attr.prog_name) - 1);
 return command(BPF_PROG_LOAD, &attr);
}
int rt_entry_link_create(int btf_fd, const uint32_t *targets,
                        const int *programs, uint32_t count)
{
 union bpf_attr attr = {};
 attr.link_create.attach_type = BPF_TRACE_ENTRY;
 attr.link_create.target_fd = btf_fd;
 attr.link_create.entry.count = count;
 attr.link_create.entry.target_btf_ids = (uintptr_t)targets;
 attr.link_create.entry.prog_fds = (uintptr_t)programs;
 return command(BPF_LINK_CREATE, &attr);
}
int rt_entry_link_update(int link, const int *programs,
                        const int *expected, uint32_t count)
{
 union bpf_attr attr = {};
 attr.link_update.link_fd = link;
 attr.link_update.flags = expected ? BPF_F_REPLACE : 0;
 attr.link_update.entry.count = count;
 attr.link_update.entry.prog_fds = (uintptr_t)programs;
 attr.link_update.entry.old_prog_fds = (uintptr_t)expected;
 return command(BPF_LINK_UPDATE, &attr);
}

int rt_entry_link_create_cgroup(int cgroup_fd, const uint32_t *targets,
                               const int *programs, uint32_t count)
{
 union bpf_attr attr = {};
 attr.link_create.attach_type = BPF_CGROUP_ENTRY;
 attr.link_create.target_fd = cgroup_fd;
 attr.link_create.entry.count = count;
 attr.link_create.entry.target_btf_ids = (uintptr_t)targets;
 attr.link_create.entry.prog_fds = (uintptr_t)programs;
 return command(BPF_LINK_CREATE, &attr);
}

int rt_operations_map_create(int source_btf_fd, uint32_t type, uint32_t variable,
                             uint32_t size, const char *name)
{
 union bpf_attr attr = {};
 attr.map_type = BPF_MAP_TYPE_OPERATIONS;
 attr.key_size = sizeof(uint32_t);attr.value_size = size;attr.max_entries = 1;
 attr.btf_vmlinux_value_type_id = type;attr.map_extra = variable;
 if (source_btf_fd) {
  attr.map_flags = BPF_F_VTYPE_BTF_OBJ_FD;
  attr.value_type_btf_obj_fd = source_btf_fd;
 }
 if (name) strncpy(attr.map_name, name, sizeof(attr.map_name) - 1);
 return command(BPF_MAP_CREATE, &attr);
}
int rt_entry_objects_link(const struct rt_entry_objects *objects)
{
 union bpf_attr attr = {};
 attr.link_create.attach_type = objects->cgroup ? BPF_CGROUP_ENTRY : BPF_TRACE_ENTRY;
 attr.link_create.target_fd = objects->target_fd;
 attr.link_create.entry.count = objects->count;
 attr.link_create.entry.target_btf_ids = (uintptr_t)objects->targets;
 attr.link_create.entry.prog_fds = (uintptr_t)objects->programs;
 attr.link_create.entry.operations_count = objects->operations_count;
 attr.link_create.entry.operations_fds = (uintptr_t)objects->operations;
 return command(BPF_LINK_CREATE, &attr);
}
int rt_entry_objects_update(int link, const struct rt_entry_objects *objects,
                           const struct rt_entry_objects *expected)
{
 union bpf_attr attr = {};
 if (expected && (objects->count != expected->count ||
                  objects->operations_count != expected->operations_count)) {errno = EINVAL;return -1;}
 attr.link_update.link_fd = link;
 attr.link_update.flags = expected ? BPF_F_REPLACE : 0;
 attr.link_update.entry.count = objects->count;
 attr.link_update.entry.prog_fds = (uintptr_t)objects->programs;
 attr.link_update.entry.operations_count = objects->operations_count;
 attr.link_update.entry.operations_fds = (uintptr_t)objects->operations;
 if (expected) {
  attr.link_update.entry.old_prog_fds = (uintptr_t)expected->programs;
  attr.link_update.entry.old_operations_fds = (uintptr_t)expected->operations;
 }
 return command(BPF_LINK_UPDATE, &attr);
}

int rt_entry_epoch_link(int btf_fd, const uint32_t *targets,
                        const int *programs, uint32_t count)
{
 union bpf_attr attr = {};
 attr.link_create.attach_type = BPF_TRACE_ENTRY;
 attr.link_create.flags = BPF_F_ENTRY_EPOCH;
 attr.link_create.target_fd = btf_fd;
 attr.link_create.entry.count = count;
 attr.link_create.entry.target_btf_ids = (uintptr_t)targets;
 attr.link_create.entry.prog_fds = (uintptr_t)programs;
 return command(BPF_LINK_CREATE, &attr);
}
int rt_entry_epoch_update(int link, const int *programs, const int *expected,
                          uint32_t count, int migration, int reverse)
{
 union bpf_attr attr = {};
 attr.link_update.link_fd = link;
 attr.link_update.flags = expected ? BPF_F_REPLACE : 0;
 attr.link_update.entry.count = count;
 attr.link_update.entry.prog_fds = (uintptr_t)programs;
 attr.link_update.entry.old_prog_fds = (uintptr_t)expected;
 attr.link_update.entry.migration_prog_fd = migration;
 attr.link_update.entry.reverse_prog_fd = reverse;
 return command(BPF_LINK_UPDATE, &attr);
}
