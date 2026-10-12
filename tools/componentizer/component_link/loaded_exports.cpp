// SPDX-License-Identifier: GPL-2.0-only
#include "loaded_exports.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cerrno>
#include <cstring>
#include <memory>
#include <vector>

namespace component_link {
int loadedExport(bpf_object *object, bpf_program *program, const char *name,
                 LoadedExport &out)
{
 out = {};
 if (!object || !program || !name) return -EINVAL;
 int fd = bpf_program__fd(program);
 if (fd < 0) return -EINVAL;
 bpf_prog_info initial = {};
 std::uint32_t size = sizeof(initial);
 if (bpf_prog_get_info_by_fd(fd, &initial, &size)) return -errno;
 if (!initial.btf_id || !initial.nr_func_info) return -ENOENT;
 std::vector<bpf_func_info> functions(initial.nr_func_info);
 bpf_prog_info info = {};
 info.func_info = (unsigned long)functions.data();
 info.nr_func_info = functions.size();
 info.func_info_rec_size = sizeof(bpf_func_info);
 size = sizeof(info);
 if (bpf_prog_get_info_by_fd(fd, &info, &size)) return -errno;
 // Program info and types come from the same resident program, even if the
 // caller supplied another object's metadata by mistake.
 std::unique_ptr<btf, decltype(&btf__free)> types(btf__load_from_kernel_by_id(initial.btf_id), btf__free);
 int error = libbpf_get_error(types.get());
 if (error) { types.release(); return error; }
 bool found = false;
 for (unsigned i = 0; i < info.nr_func_info; ++i) {
  auto *type = btf__type_by_id(types.get(), functions[i].type_id);
  if (!type || !btf_is_func(type)) return -EINVAL;
  auto *actual = btf__name_by_offset(types.get(), type->name_off);
  if (!actual || strcmp(actual, name)) continue;
  if (!i || btf_vlen(type) != BTF_FUNC_GLOBAL) return -EINVAL;
  if (found) return -EEXIST;
  found = true;
  out = {fd, initial.id, initial.btf_id, functions[i].type_id,
         i, functions[i].insn_off, initial.xlated_prog_len/8,
         initial.jited_prog_len, initial.nr_jited_func_lens};
 }
 return found ? 0 : -ENOENT;
}
}
