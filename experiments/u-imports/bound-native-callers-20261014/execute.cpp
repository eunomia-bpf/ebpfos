// SPDX-License-Identifier: GPL-2.0-only
#include <cstdio>
#include <cstdint>
#include <cstddef>
#include <unistd.h>
#include <sys/syscall.h>
#include <linux/futex.h>
#ifdef NATIVE
#include <fcntl.h>
#include <sys/ioctl.h>
#else
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <vector>
#include <fstream>
#include <sys/resource.h>
#include "../../../tools/componentizer/idioms/field_authority.h"
struct Fields { const btf *types; ebpfos_field_authority *authority; };
static int prepare(bpf_program *, bpf_prog_load_opts *opts, long cookie) {
  auto *fields = reinterpret_cast<Fields *>(cookie);
  opts->prog_flags |= BPF_F_SLEEPABLE;
  return ebpfos_field_authority_prepare(fields->types, opts, fields->authority);
}
#endif
struct Node { robust_list link; uint32_t word, guard; };
int main(int argc, char **argv) {
#ifdef NATIVE
  int descriptor = open("/dev/u_futex_oracle", O_RDONLY);
  if (descriptor < 0) return 2;
#else
  if (argc != 3) return 2;
  Fields fields{};
  if (ebpfos_field_authority_open(argv[2], &fields.authority)) return 3;
  LIBBPF_OPTS(libbpf_prog_handler_opts, handler);
  handler.cookie = reinterpret_cast<long>(&fields); handler.prog_prepare_load_fn = prepare;
  int registered = libbpf_register_prog_handler("syscall", BPF_PROG_TYPE_SYSCALL, static_cast<bpf_attach_type>(0), &handler);
  if (registered < 0) return 3;
  rlimit limit{RLIM_INFINITY, RLIM_INFINITY}; setrlimit(RLIMIT_MEMLOCK, &limit);
  std::vector<char> log(8 << 20); bpf_object_open_opts options{}; options.sz = sizeof(options);
  options.kernel_log_buf = log.data(); options.kernel_log_size = log.size(); options.kernel_log_level = 2;
  auto *object = bpf_object__open_file(argv[1], &options);
  if (!object || libbpf_get_error(object)) return 4;
  fields.types = bpf_object__btf(object); bpf_map *map;
  bpf_object__for_each_map(map, object) if (bpf_map__is_internal(map))
    bpf_map__set_map_flags(map, bpf_map__map_flags(map) & ~BPF_F_MMAPABLE);
  int loaded = bpf_object__load(object); std::ofstream("/output/execution.verifier") << log.data();
  if (loaded) return 5;
  auto *program = bpf_object__find_program_by_name(object, "__wk_load_test");
  if (!program) return 6;
#endif
  uint32_t tid = syscall(SYS_gettid);
  for (unsigned i = 0; i < 2048; ++i) {
    unsigned shape = i % 4;
    uint32_t flags = (i & 4) ? FUTEX_WAITERS : 0;
    Node node{}; robust_list_head head{};
    node.guard = 0x9e3779b9U ^ i;
    node.word = (shape == 2 ? tid + 1 : tid) | flags;
    node.link.next = &head.list;
    head.list.next = shape == 1 || shape == 2 ? &node.link : &head.list;
    head.futex_offset = offsetof(Node, word);
    head.list_op_pending = shape == 3 ? &node.link : nullptr;
    if (syscall(SYS_set_robust_list, &head, sizeof(head))) return 7;
#ifdef NATIVE
    if (ioctl(descriptor, 1, 0)) return 8;
#else
    uint64_t context = 0; LIBBPF_OPTS(bpf_test_run_opts, run);
    run.ctx_in = &context; run.ctx_size_in = sizeof(context);
    if (bpf_prog_test_run_opts(bpf_program__fd(program), &run) || run.retval) return 8;
#endif
    robust_list_head *remaining = reinterpret_cast<robust_list_head *>(1); size_t length = 0;
    if (syscall(SYS_get_robust_list, 0, &remaining, &length)) return 9;
    uint32_t owner = node.word & FUTEX_TID_MASK;
    unsigned normalized_owner = owner == 0 ? 0 : owner == tid ? 1 : owner == tid + 1 ? 2 : 3;
    printf("RESULT,%u,%u,%u,%u,%u,%u,%u,%zu\n", i, shape, flags, normalized_owner,
        node.word & ~FUTEX_TID_MASK, node.guard, remaining == nullptr, length);
    if (normalized_owner == 3 || node.guard != (0x9e3779b9U ^ i) || remaining || length != sizeof(head)) return 10;
  }
  puts("COMPLETED,2048");
#ifdef NATIVE
  close(descriptor);
#else
  bpf_object__close(object); ebpfos_field_authority_close(fields.authority);
  libbpf_unregister_prog_handler(registered);
#endif
  return 0;
}
