// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct copy_context { uint64_t source[2], destination[2]; };
static struct bpf_object *loading_object;

static int prepare(struct bpf_program *program, struct bpf_prog_load_opts *opts,
                   long trusted)
{
  static const uint32_t stack_size = 0;
  (void)program;
  if (trusted == 2) {
    size_t count = bpf_program__insn_cnt(program);
    struct bpf_insn *insns = calloc(count, sizeof(*insns));
    if (!insns) return -ENOMEM;
    memcpy(insns, bpf_program__insns(program), count * sizeof(*insns));
    for (size_t i = 0; i + 1 < count; i++)
      if (insns[i].code == (BPF_LD | BPF_DW | BPF_IMM) &&
          insns[i].src_reg == BPF_PSEUDO_BTF_ID &&
          insns[i + 1].imm == BPF_BTF_SOURCE)
        insns[i + 1].imm = bpf_object__btf_fd(loading_object);
    int rc = bpf_program__set_insns(program, insns, count);
    free(insns);
    return rc;
  }
  if (!trusted) return 0;
  /* Both source entries have no stack objects or BPF callees. */
  if (opts->func_info_cnt != 1) return -EINVAL;
  opts->trusted_stack_sizes = &stack_size;
  opts->trusted_stack_size_cnt = 1;
  return 0;
}

static uint64_t symbol_address(const char *wanted)
{
  FILE *file = fopen("/proc/kallsyms", "r");
  unsigned long long value;
  char kind, name[512];
  if (!file) return 0;
  while (fscanf(file, "%llx %c %511s", &value, &kind, name) == 3)
    if (!strcmp(name, wanted)) { fclose(file); return value; }
  fclose(file);
  return 0;
}

int main(int argc, char **argv)
{
  int repaired = argc == 3 && !strcmp(argv[2], "--repaired");
  const char *names[] = { "copy_case", "address_case", "function_address_case" };
  uint64_t address = symbol_address("init_stack");
  uint64_t function = symbol_address("memcpy_orig");
  int failed = 0;
  if (argc < 2 || !address || !function) return 2;
  puts("case,tier,load_error,executions,passed");
  for (unsigned mode = 0; mode < 3; mode++) {
    int trusted = mode == 1;
    struct libbpf_prog_handler_opts handler = {
      .sz = sizeof(handler), .cookie = mode, .prog_prepare_load_fn = prepare
    };
    int id = libbpf_register_prog_handler("source_extern", BPF_PROG_TYPE_SYSCALL,
                                         0, &handler);
    if (id < 0) return 3;
    for (unsigned which = 0; which < 3; which++) {
      if (mode == 2 && which != 1) continue;
      char log[65536] = {};
      struct bpf_object_open_opts opts = {
        .sz = sizeof(opts), .kernel_log_buf = log,
        .kernel_log_size = sizeof(log), .kernel_log_level = 2
      };
      struct bpf_object *object = bpf_object__open_file(argv[1], &opts);
      int error = libbpf_get_error(object), executed = 0, passed = 1;
      struct bpf_program *program, *selected = NULL;
      if (!error) {
        loading_object = object;
        bpf_object__for_each_program(program, object) {
          int chosen = !strcmp(bpf_program__name(program), names[which]);
          bpf_program__set_autoload(program, chosen);
          bpf_program__set_flags(program, BPF_F_SLEEPABLE | BPF_F_EBPFOS_COMPONENT |
                                (trusted ? BPF_F_TRUSTED_KERNEL : 0));
          if (chosen) selected = program;
        }
        error = selected ? bpf_object__load(object) : -ENOENT;
      }
      passed = (!error) == (trusted && repaired);
      if (mode == 2)
        passed = !repaired || (error && strstr(log, "non-kernel BTF"));
      if (!error) {
        unsigned count = which ? 1 : 256;
        for (unsigned n = 0; n < count; n++) {
          struct copy_context context = {
            .source = { n * UINT64_C(0x9e3779b97f4a7c15), ~(uint64_t)n << 17 }
          }, expected = context;
          memcpy(expected.destination, expected.source, sizeof(expected.source));
          struct bpf_test_run_opts run = {
            .sz = sizeof(run), .ctx_in = &context, .ctx_size_in = sizeof(context)
          };
          int rc = bpf_prog_test_run_opts(bpf_program__fd(selected), &run);
          passed &= !rc && (which ? run.retval == (uint32_t)(which == 1 ? address : function) :
              run.retval == 1 && !memcmp(&context, &expected, sizeof(context)));
          executed++;
        }
      }
      const char *tier = mode == 2 ? "normal-user-btf" : trusted ? "trusted" : "normal";
      printf("%s,%s,%d,%d,%d\n", names[which], tier,
             error, executed, passed);
      fprintf(stderr, "%s %s: %s\n", names[which], tier, log);
      failed |= !passed;
      if (!libbpf_get_error(object)) bpf_object__close(object);
    }
    libbpf_unregister_prog_handler(id);
  }
  return failed;
}
