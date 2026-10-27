// SPDX-License-Identifier: GPL-2.0-only
/* The entry-link API uses the normal BPF command and object namespace. */
#include <linux/bpf.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <string.h>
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
