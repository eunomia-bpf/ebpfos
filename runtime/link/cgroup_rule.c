// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include "cgroup_rule.h"
#include <linux/magic.h>
#include <errno.h>
#include <sys/stat.h>
#include <sys/vfs.h>
#include <unistd.h>

int rt_cgroup_rule_program(int cgroup, uint32_t selection, char *log, uint32_t log_size)
{
 struct stat status;
 struct statfs filesystem;
 if (fstat(cgroup, &status) || fstatfs(cgroup, &filesystem)) return -1;
 if (!S_ISDIR(status.st_mode) || filesystem.f_type != CGROUP2_SUPER_MAGIC) {
  errno = EINVAL;return -1;
 }
 return rt_kernel_rule_query_program("bpf_kernel_rule_cgroup_under", status.st_ino,
                                     selection, log, log_size);
}
int rt_cgroup_rule_create(int cgroup, const struct bpf_kernel_rule_version *versions,
 uint32_t count, char *log, uint32_t log_size)
{
 int program = rt_cgroup_rule_program(cgroup, 1, log, log_size), link, error;
 if (program < 0) return -1;
 link = rt_kernel_rule_link(program, versions, count, cgroup);error = errno;
 close(program);errno = error;return link;
}
