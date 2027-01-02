/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef RT_ENTRY_BPF_H
#define RT_ENTRY_BPF_H
#include <stdint.h>
#include <string.h>
/* The section retains the source member even when its native name changes. */
static inline const char *rt_component_source(const char *section)
{
 if (!section) return NULL;
 if (!strncmp(section,"component/",10)) return section+10;
 if (!strncmp(section,"component.s/",12)) return section+12;
 return NULL;
}
/* Kernel UAPI from the same source as the running entry-link implementation. */
int rt_native_program_load(int btf_fd, uint32_t function, const char *name);
int rt_entry_link_create(int btf_fd, const uint32_t *targets,
                        const int *programs, uint32_t count);
int rt_entry_link_update(int link, const int *programs,
                        const int *expected, uint32_t count);
/* Complete program and operations arrays for one BPF link transaction.
 * target_fd is the source BTF; scope selection uses kernel_rule.h.
 */
struct rt_entry_objects {
 int target_fd;
 const uint32_t *targets;
 const int *programs;
 uint32_t count;
 const int *operations;
 uint32_t operations_count;
 uint32_t flags; /* BPF link-create flags; zero for an ordinary transaction. */
 int migration, reverse; /* Optional update programs; zero keeps the layout. */
};
int rt_entry_objects_link(const struct rt_entry_objects *);
int rt_entry_objects_update(int link, const struct rt_entry_objects *, const struct rt_entry_objects *expected);
int rt_operations_map_create(int source_btf_fd, uint32_t type, uint32_t variable,
                             uint32_t size, const char *name);
int rt_entry_epoch_link(int btf_fd, const uint32_t *targets,
                        const int *programs, uint32_t count);
int rt_entry_epoch_update(int link, const int *programs, const int *expected,
                          uint32_t count, int migration, int reverse);
#endif
