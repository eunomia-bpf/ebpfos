// SPDX-License-Identifier: GPL-2.0-only
// Exercise the ordinary BPF program-load API and its attach-type validation.
// Print normalized syscall results so separate native/compiled windows compare.
#include <linux/bpf.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstring>
int main(int argc, char **argv) {
  const bool context = argc == 2 && !std::strcmp(argv[1], "--context");
  if (argc != 1 && !context) return 2;
  bpf_insn instructions[3] = {};
  const unsigned start = context ? 1 : 0;
  instructions[start].code = BPF_ALU64 | BPF_MOV | BPF_K;
  instructions[start].dst_reg = BPF_REG_0;
  instructions[start + 1].code = BPF_JMP | BPF_EXIT;
  const char license[] = "GPL";
  unsigned accepted = 0, refused = 0;
  for (unsigned type = 1; type <= 32; ++type)
    for (unsigned variant = 0; variant < (context ? 128u : 64u); ++variant) {
      const unsigned widths[] = {BPF_B, BPF_H, BPF_W, BPF_DW};
      const unsigned offset = (variant / 4) * 8;
      if (context) {
        instructions[0].code = BPF_LDX | BPF_MEM | widths[variant % 4];
        instructions[0].dst_reg = BPF_REG_2;
        instructions[0].src_reg = BPF_REG_1;
        instructions[0].off = offset;
      }
      union bpf_attr attributes = {};
      attributes.prog_type = type;
      attributes.expected_attach_type = context ? 0 : variant;
      attributes.insn_cnt = context ? 3 : 2;
      attributes.insns = reinterpret_cast<uint64_t>(instructions);
      attributes.license = reinterpret_cast<uint64_t>(license);
      int fd = syscall(__NR_bpf, BPF_PROG_LOAD, &attributes, sizeof(attributes));
      int result = fd < 0 ? -errno : 0;
      if (fd >= 0) { ++accepted; close(fd); } else ++refused;
      if (context)
        std::printf("prog-load-context,%u,%u,%u,%d\n", type, offset,
                    1u << (variant % 4), result);
      else
        std::printf("prog-load,%u,%u,%d\n", type, variant, result);
    }
  std::printf("prog-load-total,%u,%u\n", accepted, refused);
  return accepted && refused ? 0 : 1;
}
