/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_COMPONENT_VERSION_H
#define RT_COMPONENT_VERSION_H
#include <stddef.h>
#include <stdint.h>
#include <linux/bpf.h>
struct rt_component_version;
/* Cold installation of compiler-built staged native code. Standard module
 * references prevent removal while any program, link or object retains it. */
int rt_component_module_load(const char *path);
int rt_component_module_unload(const char *name);
/* Members and entries come from the compiler catalog, never a per-table C API.
 * Program sections are component/<entry> or
 * component.native/<entry>/<module:function>. Internal BPF members are
 * subprograms; their BTF linkage reports global or static verification.
 * Native descriptors name
 * resident source-built code and remain staged, unverified exceptions.
 * All entries are sorted once,
 * so create, update and expected-program arrays have the same ordering.
 * This cold object API adds nothing to a replaced function's call path.
 */
int rt_component_version_open(const char *object, const char *const *members,
                             size_t count, const char *const *entries, size_t entry_count,
                             struct rt_component_version **out);
int rt_component_version_reopen(const char *directory, const char *const *members,
                               size_t count, const char *const *entries, size_t entry_count,
                               struct rt_component_version **out);
/* NULL target declares a table-only callable entry, with no native text patch. */
int rt_component_version_add_target(struct rt_component_version *,const char *member,const char *target);
/* Reuse only added-field scalar maps before loading the next version.
 * Retained Linux objects are never program maps. The previous version must
 * be loaded or reopened from pins; ordinary program/module references retain storage. */
int rt_component_version_reuse_side_fields(struct rt_component_version *,const struct rt_component_version *);
int rt_component_version_set_policy(struct rt_component_version *, enum bpf_safety_policy);
/* Owned by the version. Empty or NULL when no call boundary was refused. */
const char *rt_component_version_boundary_report(const struct rt_component_version *);
/* Read the compiler's named field requests before safe load. */
int rt_component_version_request_fields(struct rt_component_version *, const char *path);
int rt_component_version_load(struct rt_component_version *version, const char *log_directory, const char *module);
int rt_component_version_pin(struct rt_component_version *version, const char *directory);
int rt_component_version_unpin(struct rt_component_version *version, const char *directory);
void rt_component_version_close(struct rt_component_version *version);
size_t rt_component_version_count(const struct rt_component_version *version);
const char *rt_component_version_member(const struct rt_component_version *version, size_t index);
int rt_component_version_program(const struct rt_component_version *version, size_t index);
int rt_component_version_member_kind(const struct rt_component_version *, size_t index);
int rt_component_version_member_entry(const struct rt_component_version *, size_t index);
int rt_component_version_link(struct rt_component_version *version, const char *module);
int rt_component_version_link_epoch(struct rt_component_version *version, const char *module);
int rt_component_version_bind_process(struct rt_component_version *, uint64_t process);
int rt_component_version_bind_cgroup(struct rt_component_version *version, const char *directory);
int rt_component_version_add_table(struct rt_component_version *, const char *name,
                                   const uint32_t *slots, const char *const *members, size_t count);
int rt_component_version_add_table_fields(struct rt_component_version *, const char *name,
 const char *const *fields, const char *const *members, size_t count);
int rt_component_version_add_table_storage(struct rt_component_version *, const char *marker,
 const char *name, const char *section, uint64_t offset,
 const char *const *fields, const char *const *members, size_t count);
int rt_component_version_bind_objects(struct rt_component_version *, const char *cgroup);
size_t rt_component_version_table_count(const struct rt_component_version *);
const char *rt_component_version_table_name(const struct rt_component_version *, size_t index);
int rt_component_version_table_fd(const struct rt_component_version *, size_t index);
int rt_component_map_info(int fd, uint32_t *id, uint32_t *source, uint32_t *type, uint32_t *variable);
int rt_component_link_tables(int fd, uint32_t *ids, uint32_t *count);
int rt_component_version_update(struct rt_component_version *version, int link,
                                const struct rt_component_version *expected);
int rt_component_version_update_epoch(struct rt_component_version *, int link,
 const struct rt_component_version *expected, int migration, int reverse);
/* Distinct component objects share one global module-local epoch journal.
 * Entry targets must be unique; update follows the existing journal's BTF order. */
int rt_component_versions_link_epoch(struct rt_component_version *const *,size_t,const char *module);
int rt_component_versions_update_epoch(struct rt_component_version *const *,size_t,int link,
 struct rt_component_version *const *,size_t,int migration,int reverse);
int rt_component_link_epoch_info(int link, uint32_t *flags, uint32_t *migration, uint32_t *reverse);
int rt_component_link_open(const char *pin);
int rt_component_link_pin(int link, const char *pin);
int rt_component_link_detach(int link);
/* Rule links update verified policy programs; their prepared versions remain
 * unbound and immutable for the lifetime of this link. */
int rt_component_rule_update(int link, int program, int expected);
int rt_component_rule_info(int link, uint64_t *epoch, uint32_t *versions,
                           uint32_t *detached, uint32_t *program);
int rt_component_link_info(int link, uint32_t *targets, uint32_t *programs,
                           uint32_t *count, uint64_t *revision, uint32_t *detached,
                           uint32_t *btf_object_id, uint64_t *cgroup_id);
int rt_component_program_info(int fd, uint32_t *id, uint32_t *type);
/* A kernel that returns a shorter record leaves the tier unknown (UINT32_MAX). */
int rt_component_program_info_with_tier(int fd, uint32_t *id, uint32_t *type, uint32_t *tier);
const char *rt_component_program_type(uint32_t type);
const char *rt_component_libbpf_version(void);
#endif
