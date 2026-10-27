/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_ENTRY_BPF_H
#define RT_ENTRY_BPF_H
#include <stdint.h>
/* Kernel UAPI from the same source as the running entry-link implementation. */
int rt_native_program_load(int btf_fd, uint32_t function, const char *name);
int rt_entry_link_create(int btf_fd, const uint32_t *targets,
                        const int *programs, uint32_t count);
int rt_entry_link_update(int link, const int *programs,
                        const int *expected, uint32_t count);
int rt_entry_link_create_cgroup(int cgroup_fd, const uint32_t *targets,
                               const int *programs, uint32_t count);
#endif
