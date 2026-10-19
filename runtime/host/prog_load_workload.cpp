// SPDX-License-Identifier: GPL-2.0-only
// Exercise the ordinary BPF program-load API and its attach-type validation.
// Print normalized syscall results so separate native/compiled windows compare.
#include <linux/bpf.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <cerrno>
#include <cstdint>
#include <cstdio>
int main() {
  bpf_insn instructions[2] = {};
  instructions[0].code = BPF_ALU64 | BPF_MOV | BPF_K;
  instructions[0].dst_reg = BPF_REG_0;
  instructions[1].code = BPF_JMP | BPF_EXIT;
  const char license[] = "GPL";
  unsigned accepted = 0, refused = 0;
  for (unsigned type = 1; type <= 32; ++type)
    for (unsigned attach = 0; attach < 64; ++attach) {
      union bpf_attr attributes = {};
      attributes.prog_type = type;
      attributes.expected_attach_type = attach;
      attributes.insn_cnt = 2;
      attributes.insns = reinterpret_cast<uint64_t>(instructions);
      attributes.license = reinterpret_cast<uint64_t>(license);
      int fd = syscall(__NR_bpf, BPF_PROG_LOAD, &attributes, sizeof(attributes));
      int result = fd < 0 ? -errno : 0;
      if (fd >= 0) { ++accepted; close(fd); } else ++refused;
      std::printf("prog-load,%u,%u,%d\n", type, attach, result);
    }
  std::printf("prog-load-total,%u,%u\n", accepted, refused);
  return accepted && refused ? 0 : 1;
}
