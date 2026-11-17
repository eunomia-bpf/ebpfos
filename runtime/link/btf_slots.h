/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_BTF_SLOTS_H
#define RT_BTF_SLOTS_H
#include "entry_bpf.h"
#include <bpf/btf.h>
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <stdlib.h>
#include <unistd.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>
#include "../../kernel/kernel/ebpfos/function_layout.h"

/* Off-path execution observations. No admission/publication decision consumes
 * this metadata; an unavailable observation must not change a loaded program. */
struct rt_bpf_jit_location {
 uint32_t id, length;
 uint64_t address;
 const char *identity;
};
static inline int rt_bpf_jit_metadata(int fd, const char *source,
 struct rt_bpf_jit_location *out)
{
 struct bpf_prog_info info = {};uint32_t bytes = sizeof(info);
 *out = (struct rt_bpf_jit_location){};
 if (bpf_prog_get_info_by_fd(fd, &info, &bytes)) return -errno;
 if (!info.nr_jited_ksyms) return -ENODATA;
 uint32_t nk = info.nr_jited_ksyms, nl = info.nr_jited_func_lens, nf = info.nr_func_info;
 uint64_t *addresses = (uint64_t *)calloc(nk, sizeof(*addresses));
 uint32_t *lengths = (uint32_t *)calloc(nl ? nl : 1, sizeof(*lengths));
 struct bpf_func_info *functions = (struct bpf_func_info *)calloc(nf ? nf : 1, sizeof(*functions));
 int error = -ENOMEM;
 if (addresses && lengths && functions) {
  struct bpf_prog_info detail = {.nr_jited_ksyms=nk, .jited_ksyms=(uintptr_t)addresses,
   .nr_jited_func_lens=nl, .jited_func_lens=(uintptr_t)lengths,
   .nr_func_info=nf, .func_info_rec_size=sizeof(*functions), .func_info=(uintptr_t)functions};
  bytes = sizeof(detail);
  error = bpf_prog_get_info_by_fd(fd, &detail, &bytes) ? -errno : 0;
  if (!error) {
   unsigned index = 0;const char *identity = "program_name";
   struct btf *types = info.btf_id ? btf__load_from_kernel_by_id(info.btf_id) : NULL;
   if (libbpf_get_error(types)) types = NULL;
   if (types) for (unsigned i=0; i<nf && i<nk; ++i) {
    const struct btf_type *type = btf__type_by_id(types, functions[i].type_id);
    const char *name = type ? btf__name_by_offset(types, type->name_off) : NULL;
    if (name && !strcmp(name, source)) {index=i;identity="btf_function";break;}
   }
   *out = (struct rt_bpf_jit_location){.id=info.id, .length=index<nl ? lengths[index] : info.jited_prog_len,
    .address=addresses[index], .identity=identity};
   btf__free(types);
  }
 }
 free(addresses);free(lengths);free(functions);return error;
}

/* Keep the actual BTF object identity, including after programs are pinned.
 * The caller owns the returned FD/types and keeps base alive until they free. */
static inline int rt_btf_source_load(uint32_t id, struct btf *base, struct btf **out)
{
 *out = NULL;
 int fd = bpf_btf_get_fd_by_id(id);if (fd < 0) return fd;
 char name[256] = {};uint32_t size = sizeof(struct bpf_btf_info);
 struct bpf_btf_info info = {.name=(uintptr_t)name,.name_len=sizeof(name)};
 int error = bpf_btf_get_info_by_fd(fd,&info,&size);
 if (error) {close(fd);return error;}
 /* Classify the opened object; never find a replacement module by name. */
 if (info.kernel_btf && !strcmp(name,"vmlinux")) {close(fd);return 0;}
 *out = btf__load_from_kernel_by_id_split(id,base);
 error = libbpf_get_error(*out);
 if (error) {*out = NULL;close(fd);return error;}
 return fd;
}

/* Find a Native image by name for the original load. Later publication can
 * reuse its actual object ID instead of looking up the name again. */
static inline int rt_btf_source_open(const char *module, struct btf *base, struct btf **out)
{
 *out = NULL;if (!module) return 0;
 uint32_t id = 0;
 while (!bpf_btf_get_next_id(id,&id)) {
  struct bpf_btf_info info = {};char name[256] = {};uint32_t size = sizeof(info);
  int fd = bpf_btf_get_fd_by_id(id);if (fd < 0) continue;
  info.name = (uintptr_t)name;info.name_len = sizeof(name);
  int match = !bpf_btf_get_info_by_fd(fd,&info,&size) && info.kernel_btf && !strcmp(name,module);
  if (match) {
   close(fd);return rt_btf_source_load(id,base,out);
  }
  close(fd);
 }
 return -ENOENT;
}

/* A table method has a callable identity even without a native text target.
 * The shared packager retains its actual native names in existing BTF tags.
 * This only chooses the load prototype; kernel ABI/context checks still decide
 * every table publication. Never infer a method by a matching prototype alone. */
static inline int rt_btf_callable_target(const struct btf *native,
 const struct btf *program, const char *source)
{
 int direct = btf__find_by_name_kind(native, source, BTF_KIND_FUNC);
 if (!program) return direct;
 int function = btf__find_by_name_kind(program, source, BTF_KIND_FUNC);
 if (function < 0) return direct;
 unsigned int cursor = 0;
 const char *tag;
 while ((tag = cell_next_decl_tag(program, btf__type_by_id(program, function), -1, &cursor))) {
  const char *name = cell_component_target(tag, strlen(tag));
  if (!name) continue;
  int target = btf__find_by_name_kind(native, name, BTF_KIND_FUNC);
  if (target >= 0) return target;
 }
 return direct;
}

/* A real FUNC record in a module's base belongs to Core. Shared field
 * prototypes alone do not identify a callback's owning image. */
static inline int rt_btf_callable_source(const struct btf *native,int source,uint32_t id)
{
 const struct btf_type *function=btf__type_by_id(native,id);
 const struct btf *base=btf__base_btf(native);
 return function && btf_is_func(function) && base && id<btf__type_cnt(base) ? 0 : source;
}

/* Union views may describe different prototypes at the same byte offset.
 * Prefer the declared field layout of this exact source function for its
 * load-only context. This selects no export and grants no verifier contract;
 * a non-matching layout remains available to the ordinary verifier/JIT.
 */
static inline bool rt_btf_method_matches_source(const struct btf *native,
 uint32_t prototype, const struct btf *program, const char *source)
{
 if (!program) return false;
 int id = btf__find_by_name_kind(program, source, BTF_KIND_FUNC);
 const struct btf_type *function = id > 0 ? btf__type_by_id(program, id) : NULL;
 return function && cell_layout(native, prototype, program, function->type, 0, false);
}

/* Keep the first source-compatible union view, otherwise the first view.
 * Both cold loaders consume this same ordered preference. */
static inline uint32_t rt_btf_prefer_method(const struct btf *native,
 uint32_t current, uint32_t candidate, const struct btf *program, const char *source)
{
 return !current || (rt_btf_method_matches_source(native,candidate,program,source) &&
                    !rt_btf_method_matches_source(native,current,program,source)) ? candidate : current;
}

static inline int rt_btf_path_index(const char *text, size_t length, uint32_t *out)
{
 uint32_t value = 0;
 if (!length) return -EINVAL;
 for (size_t i = 0; i < length; ++i) {
  unsigned digit = (unsigned char)text[i] - '0';
  if (digit > 9 || value > (UINT32_MAX - digit) / 10) return -EINVAL;
  value = value * 10 + digit;
 }
 *out = value;return 0;
}

/* Resolve a storage path from the actual provider BTF. Numeric record tokens
 * retain the older member-index API; arrays accept [index] or dotted indices.
 * Data pointers are never followed into separately owned allocations. */
static inline int rt_btf_method_slot(const struct btf *btf, uint32_t root,
 const char *path, uint32_t *offset, uint32_t *prototype_id)
{
 long long size = btf__resolve_size(btf, root);
 uint64_t at = 0;
 uint32_t allocated = cell_storage_extent(btf, root);
 bool tail = allocated != 0;
 int id = root;
 if (size < 0) return size;
 if (allocated) {
  if (allocated < (uint64_t)size) return -EINVAL;
  size = allocated;
 }
 while (*path) {
  id = btf__resolve_type(btf, id);
  if (id < 0) return id;
  const struct btf_type *type = btf__type_by_id(btf, id);
  if (!type) return -EINVAL;
  size_t length;
  if (btf_is_array(type)) {
   uint32_t index;
   int bracket = *path == '[';
   if (bracket) {
    const char *end = strchr(++path, ']');
    if (!end) return -EINVAL;
    length = end - path;
   } else length = strcspn(path, ".[");
   if (rt_btf_path_index(path, length, &index)) return -EINVAL;
   const struct btf_array *array = btf_array(type);
   long long stride = btf__resolve_size(btf, array->type);
   if (stride < 0) return stride;
   if (!stride) return -ERANGE;
   uint64_t available = ((uint64_t)size-at)/stride;
   uint64_t elements = array->nelems ? array->nelems : tail ? available : 0;
   if (index >= elements || index >= available) return -ERANGE;
   at += (uint64_t)index * stride;id = array->type;
   size = at + stride;tail = false;
   path += length;
   if (bracket) ++path;
  } else if (btf_is_struct(type) || btf_is_union(type)) {
   length = strcspn(path, ".[");
   if (!length) return -EINVAL;
   uint32_t index = btf_vlen(type);
   if (*path == '@' || (*path >= '0' && *path <= '9')) {
    size_t prefix = *path == '@';
    if (rt_btf_path_index(path + prefix, length - prefix, &index)) return -EINVAL;
   } else for (uint32_t i = 0; i < btf_vlen(type); ++i) {
    const char *name = btf__name_by_offset(btf, btf_members(type)[i].name_off);
    if (strlen(name) == length && !memcmp(path, name, length)) {
     index = i;
    }
   }
   if (index >= btf_vlen(type)) return -ENOENT;
   if (btf_member_bitfield_size(type, index) || btf_member_bit_offset(type, index) % 8)
    return -EINVAL;
   at += btf_member_bit_offset(type, index) / 8;
   id = btf_members(type)[index].type;path += length;
   tail = tail && (btf_is_union(type) || index + 1 == btf_vlen(type));
   if (at > (uint64_t)size) return -ERANGE;
   if (!tail) {
    long long member_size = btf__resolve_size(btf, id);
    if (member_size < 0) return member_size;
    if ((uint64_t)member_size > (uint64_t)size-at) return -ERANGE;
    size = at + member_size;
   }
  } else return -EINVAL;
  if (at > (uint64_t)size) return -ERANGE;
  if (*path == '.') {++path;if (!*path) return -EINVAL;}
  else if (*path && *path != '[') return -EINVAL;
 }
 id = btf__resolve_type(btf, id);
 if (id < 0) return id;
 const struct btf_type *pointer = btf__type_by_id(btf, id);
 if (!pointer || !btf_is_ptr(pointer)) return -EINVAL;
 id = btf__resolve_type(btf, pointer->type);
 const struct btf_type *prototype = id >= 0 ? btf__type_by_id(btf, id) : NULL;
 if (!prototype || !btf_is_func_proto(prototype)) return -EINVAL;
 if (at > UINT32_MAX || at > (uint64_t)size || sizeof(uint64_t) > (uint64_t)size - at)
  return -ERANGE;
 *offset = at;
 if (prototype_id) *prototype_id = id;
 return 0;
}
/* Section coordinates distinguish local allocations. A uniquely named global
 * keeps its external identity when final linking grows an earlier section
 * member after the provider's BTF was emitted. */
static inline int rt_btf_storage_variable(const struct btf *btf, const char *name,
 const char *section, uint64_t offset)
{
 int found = -ENOENT, global = -ENOENT, local = -ENOENT;
 unsigned local_matches = 0;
 for (uint32_t id = 1; id < btf__type_cnt(btf); ++id) {
  const struct btf_type *type = btf__type_by_id(btf, id);
  if (!type) continue;
  if (!section) {
   if (!btf_is_var(type) || strcmp(name, btf__name_by_offset(btf, type->name_off))) continue;
   found = id;continue;
  }
  if (!btf_is_datasec(type) || strcmp(section, btf__name_by_offset(btf, type->name_off))) continue;
  const struct btf_var_secinfo *vars = btf_var_secinfos(type);
  for (uint32_t i = 0; i < btf_vlen(type); ++i) {
   const struct btf_type *var = btf__type_by_id(btf, vars[i].type);
   if (!var || !btf_is_var(var) || strcmp(name, btf__name_by_offset(btf, var->name_off))) continue;
   if (btf_var(var)->linkage == BTF_VAR_GLOBAL_ALLOCATED) {
    global = vars[i].type;
   } else {
    local = vars[i].type;++local_matches;
   }
   if (vars[i].offset != offset) continue;
   found = vars[i].type;
  }
 }
 if (found > 0 || !section) return found;
 if (global > 0) return global;
 /* Final ELF and provider BTF section offsets can differ after linking.
  * One local allocation in the requested provider section is still nominally
  * unambiguous; duplicate locals retain coordinate resolution. The kernel's
  * existing storage resolver supplies the resident relocation anchor. */
 return local_matches == 1 ? local : global;
}
/* Both component and image owners use the actual provider VAR for map layout. */
static inline int rt_btf_operations_prepare(const struct btf *btf, int source,
 const char *name, const char *section, uint64_t offset,
 struct bpf_map *map, uint32_t *root, uint32_t *size)
{
 int variable = rt_btf_storage_variable(btf, name, section, offset);
 if (variable < 0) return variable;
 const struct btf_type *var = btf__type_by_id(btf, variable);
 int resolved = btf__resolve_type(btf, var->type);
 if (resolved < 0) return resolved;
 long long bytes = btf__resolve_size(btf, resolved);
 if (bytes < 0) return bytes;
 uint32_t allocated = cell_storage_extent(btf, variable);
 if (allocated) {
  if (allocated < (uint64_t)bytes) return -EINVAL;
  bytes = allocated;
 }
 if (!bytes || bytes > UINT32_MAX) return -EINVAL;
 int fd = rt_operations_map_create(source, resolved, variable, bytes, NULL);
 if (fd < 0) return -errno;
 int error = bpf_map__reuse_fd(map, fd);close(fd);
 if (error) return error;
 /* Keep the VAR for field paths: its type alone omits flexible storage. */
 *root = variable;*size = bytes;return 0;
}
struct rt_btf_method {uint32_t offset;int fd;};
static inline int rt_btf_operations_populate(int map, uint32_t size,
 const struct rt_btf_method *methods, size_t count)
{
 void *value = calloc(1, size);uint32_t key = 0;
 if (!value) return -ENOMEM;
 for (size_t i = 0; i < count; ++i) {
  uint64_t fd = methods[i].fd;
  if (methods[i].offset > size || sizeof(fd) > size - methods[i].offset) {
   free(value);return -EINVAL;
  }
  memcpy((char *)value + methods[i].offset, &fd, sizeof(fd));
 }
 int error = bpf_map_update_elem(map, &key, value, BPF_ANY);
 free(value);return error;
}
#endif
