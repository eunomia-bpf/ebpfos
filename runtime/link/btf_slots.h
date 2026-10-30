/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_BTF_SLOTS_H
#define RT_BTF_SLOTS_H
#include <bpf/btf.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>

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
 const char *path, uint32_t *offset)
{
 long long size = btf__resolve_size(btf, root);
 uint64_t at = 0;
 int id = root;
 if (size < 0) return size;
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
   if (index >= array->nelems) return -ERANGE;
   long long stride = btf__resolve_size(btf, array->type);
   if (stride < 0) return stride;
   if (stride && index > ((uint64_t)size - at) / stride) return -ERANGE;
   at += (uint64_t)index * stride;id = array->type;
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
     if (index != btf_vlen(type)) return -ENOTUNIQ;
     index = i;
    }
   }
   if (index >= btf_vlen(type)) return -ENOENT;
   if (btf_member_bitfield_size(type, index) || btf_member_bit_offset(type, index) % 8)
    return -EINVAL;
   at += btf_member_bit_offset(type, index) / 8;
   id = btf_members(type)[index].type;path += length;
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
 *offset = at;return 0;
}
#endif
