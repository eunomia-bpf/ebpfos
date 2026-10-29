// SPDX-License-Identifier: GPL-2.0-only
/* Exercise trusted CFG structure with raw instructions, before compiler DCE. */
#include <errno.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

#define I(op, dst, src, offset, value) \
  { .code = (op), .dst_reg = (dst), .src_reg = (src), \
    .off = (offset), .imm = (value) }
#define MOV(value) I(BPF_ALU64 | BPF_MOV | BPF_K, 0, 0, 0, value)
#define EXIT I(BPF_JMP | BPF_EXIT, 0, 0, 0, 0)
#define WIDE I(BPF_LD | BPF_DW | BPF_IMM, 0, 0, 0, 9), I(0, 0, 0, 0, 0)

static const struct bpf_insn simple[] = { MOV(7), EXIT };
static const struct bpf_insn dead[] = { MOV(7), EXIT, MOV(9), EXIT };
static const struct bpf_insn wide[] = { MOV(7), EXIT, WIDE, EXIT };
static const struct bpf_insn outside[] = {
  MOV(7), EXIT, I(BPF_JMP | BPF_JA, 0, 0, 9, 0), MOV(9), EXIT
};
static const struct bpf_insn middle[] = {
  MOV(7), EXIT, I(BPF_JMP | BPF_JA, 0, 0, 1, 0), WIDE, EXIT
};

int main(int argc, char **argv)
{
  const struct {
    const char *name;
    const struct bpf_insn *code;
    unsigned count;
    int valid, reachable;
  } cases[] = {
#define CASE(name, valid, reachable) \
    { #name, name, sizeof(name)/sizeof(name[0]), valid, reachable }
    CASE(simple, 1, 1), CASE(dead, 1, 0), CASE(wide, 1, 0),
    CASE(outside, 0, 0), CASE(middle, 0, 0)
  };
  int repaired = argc == 2 && !strcmp(argv[1], "--repaired");
  int failed = 0;

  puts("case,tier,load_error,run_error,retval,expected_load,passed");
  for (unsigned i = 0; i < sizeof(cases)/sizeof(cases[0]); i++)
    for (unsigned trusted = 0; trusted < 2; trusted++) {
      char log[65536] = {};
      uint32_t stack_size = 0;
      union bpf_attr attr = {
        .prog_type = BPF_PROG_TYPE_SYSCALL,
        .insn_cnt = cases[i].count,
        .insns = (uintptr_t)cases[i].code,
        .license = (uintptr_t)"GPL",
        .prog_flags = BPF_F_SLEEPABLE | BPF_F_EBPFOS_COMPONENT |
                      (trusted ? BPF_F_TRUSTED_KERNEL : 0),
        .trusted_stack_sizes = trusted ? (uintptr_t)&stack_size : 0,
        .trusted_stack_size_cnt = trusted ? 1 : 0,
        .log_buf = (uintptr_t)log, .log_size = sizeof(log), .log_level = 1
      };
      int fd = syscall(__NR_bpf, BPF_PROG_LOAD, &attr, sizeof(attr));
      int error = fd < 0 ? -errno : 0, run_error = 0;
      unsigned retval = 0;
      int expected = cases[i].valid && (cases[i].reachable || (trusted && repaired));
      if (fd >= 0) {
        union bpf_attr run = { .test.prog_fd = fd };
        if (syscall(__NR_bpf, BPF_PROG_TEST_RUN, &run, sizeof(run))) run_error = -errno;
        retval = run.test.retval;
        close(fd);
      }
      int passed = (fd >= 0) == expected && (fd < 0 || (!run_error && retval == 7));
      printf("%s,%s,%d,%d,%u,%d,%d\n", cases[i].name,
             trusted ? "trusted" : "normal", error, run_error, retval, expected, passed);
      fprintf(stderr, "%s %s: %s\n", cases[i].name,
              trusted ? "trusted" : "normal", log);
      failed |= !passed;
    }
  return failed;
}
