// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/filter.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
typedef uint8_t u8;
#define SHA256_DIGEST_SIZE 32
#include "koperation_opcode.generated.h"

struct intrinsic_result {
  uint64_t first, serial, last;
  uint32_t aux, completed;
};

static uint64_t ordered_tsc(void)
{
  uint32_t low, high;
  asm volatile("lfence; rdtsc" : "=a"(low), "=d"(high) :: "memory");
  return (uint64_t)high << 32 | low;
}

static uint32_t native_aux(void)
{
  uint32_t low, high, aux;
  asm volatile("rdtscp; lfence" : "=a"(low), "=d"(high), "=c"(aux) :: "memory");
  return aux;
}

static int emit_ids(const char *path)
{
  struct btf *btf = btf__parse(path, NULL);
  const char *keys[] = {"RDTSC", "RDTSCP", "COMPILER_BARRIER"};
  const char *names[] = {"bpf_ebpfos_kop_rdtsc", "bpf_ebpfos_kop_rdtscp",
                         "bpf_ebpfos_kop_compiler_barrier"};
  if (libbpf_get_error(btf)) return 1;
  for (unsigned i = 0; i < 3; ++i) {
    int id = btf__find_by_name_kind(btf, names[i], BTF_KIND_FUNC);
    if (id <= 0) { btf__free(btf); return 1; }
    printf("export P_X86_KOP_%s_BTF_ID=%d\n", keys[i], id);
  }
  btf__free(btf);
  return 0;
}

static int check_jit(int fd)
{
  struct bpf_prog_info info = {};
  uint32_t size = sizeof(info);
  if (bpf_obj_get_info_by_fd(fd, &info, &size) || !info.jited_prog_len) return 1;
  uint32_t length = info.jited_prog_len;
  uint8_t *code = calloc(length, 1);
  if (!code) return 1;
  memset(&info, 0, sizeof(info));
  info.jited_prog_len = length;
  info.jited_prog_insns = (uintptr_t)code;
  if (bpf_obj_get_info_by_fd(fd, &info, &size)) { free(code); return 1; }
  unsigned indices[] = {EBPFOS_KOP_OPCODE_PAUSE, EBPFOS_KOP_OPCODE_RDTSC,
                         EBPFOS_KOP_OPCODE_RDTSCP};
  int failed = 0;
  for (unsigned n = 0; n < 3; ++n) {
    const struct ebpfos_kop_opcode_spec *spec = &ebpfos_kop_opcode_specs[indices[n]];
    unsigned hits = 0;
    for (unsigned i = 0; i + spec->native_len <= length; ++i)
      if (!memcmp(code+i, spec->native, spec->native_len)) ++hits;
    printf("INTRINSIC_JIT_%s_HITS=%u\n", spec->opcode, hits);
    if (hits != (indices[n] == EBPFOS_KOP_OPCODE_RDTSC ? 2 : 1)) failed = 1;
  }
  free(code);
  return failed;
}

int main(int argc, char **argv)
{
  if (argc == 3 && !strcmp(argv[1], "--ids")) return emit_ids(argv[2]);
  if (argc != 2) return 2;
  char *log = calloc(1, 1 << 20);
  if (!log) return 1;
  LIBBPF_OPTS(bpf_object_open_opts, options,
              .kernel_log_buf = log, .kernel_log_size = 1 << 20, .kernel_log_level = 2);
  struct bpf_object *object = bpf_object__open_file(argv[1], &options);
  if (libbpf_get_error(object)) return 1;
  struct bpf_program *program = bpf_object__find_program_by_name(object, "intrinsic_fixture");
  if (!program) return 1;
  bpf_program__set_type(program, BPF_PROG_TYPE_SYSCALL);
  bpf_program__set_flags(program, BPF_F_SLEEPABLE);
  int loaded = bpf_object__load(object);
  printf("INTRINSIC_LOAD_RC=%d\nVERIFIER_BEGIN\n%s\nVERIFIER_END\n", loaded, log);
  if (loaded) return 1;
  int fd = bpf_program__fd(program);
  int map = bpf_object__find_map_fd_by_name(object, "observations");
  if (map < 0 || check_jit(fd)) return 1;
  for (unsigned cpu = 0; cpu < 4; ++cpu) {
    cpu_set_t affinity;
    CPU_ZERO(&affinity); CPU_SET(cpu, &affinity);
    if (sched_setaffinity(0, sizeof(affinity), &affinity)) return 1;
    for (unsigned round = 0; round < 16; ++round) {
      uint32_t key = 0;
      struct intrinsic_result observed = {};
      if (bpf_map_update_elem(map, &key, &observed, 0)) return 1;
      uint32_t aux = native_aux();
      uint64_t before = ordered_tsc();
      LIBBPF_OPTS(bpf_test_run_opts, run);
      int rc = bpf_prog_test_run_opts(fd, &run);
      uint64_t after = ordered_tsc();
      if (rc || run.retval || bpf_map_lookup_elem(map, &key, &observed) ||
          observed.completed != 1 || observed.aux != aux ||
          observed.first < before || observed.first > observed.serial ||
          observed.serial > observed.last || observed.last > after) {
        printf("INTRINSIC_FAIL cpu=%u round=%u rc=%d retval=%u before=%llu "
               "first=%llu serial=%llu last=%llu after=%llu aux=%u expected=%u\n",
               cpu, round, rc, run.retval, (unsigned long long)before,
               (unsigned long long)observed.first, (unsigned long long)observed.serial,
               (unsigned long long)observed.last, (unsigned long long)after,
               observed.aux, aux);
        return 1;
      }
    }
    printf("INTRINSIC_CPU_PASS=%u rounds=16\n", cpu);
  }
  printf("INTRINSIC_PASS executions=64\n");
  bpf_object__close(object);
  free(log);
  return 0;
}
