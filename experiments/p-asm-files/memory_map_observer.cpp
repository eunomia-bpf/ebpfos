// SPDX-License-Identifier: GPL-2.0-only
// Observe the fixture allocation contract; the assembly body stays compiled.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <unistd.h>
extern "C" int __real_bpf_object__load(bpf_object *object);
extern "C" int __wrap_bpf_object__load(bpf_object *object) {
  int error = __real_bpf_object__load(object);
  if (error) return error;
  bpf_map *map;
  bpf_object__for_each_map(map, object) {
    const char *name = bpf_map__name(map);
    size_t length = strlen(name);
    if (length < 4 || strcmp(name + length - 4, ".bss")) continue;
    bpf_map_info info = {};
    __u32 size = sizeof(info);
    if (bpf_obj_get_info_by_fd(bpf_map__fd(map), &info, &size)) return -errno;
    std::printf("MEMORY_MAP name=%s flags=%u requested_alignment=%u\n",
                name, info.map_flags, MEMORY_REQUIRED_ALIGNMENT);
    // LLVM's aligned globals need an actual allocation guarantee. Static
    // non-mmapable map data was observed at an address ending in 0x58.
    if (MEMORY_REQUIRED_ALIGNMENT > 8 &&
        (!(info.map_flags & BPF_F_MMAPABLE) || sysconf(_SC_PAGESIZE) % MEMORY_REQUIRED_ALIGNMENT))
      return -EINVAL;
  }
  return 0;
}
