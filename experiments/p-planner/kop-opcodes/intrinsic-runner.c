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
  uint64_t first, serial, last, seed, cr0, cr2, cr3, cr4, flags, asm_seed, cr3_after_reload;
  uint32_t aux, completed, seed_valid, asm_seed_valid;
  uint32_t cpuid[4][4];
  uint64_t asm_tsc_low, asm_tsc_high, asm_serial_low, asm_serial_high;
  uint32_t asm_aux, asm_tsc32_low, asm_tsc32_high, asm_serial32_low, asm_serial32_high;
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
  const char *keys[] = {"RDTSC", "RDTSCP", "COMPILER_BARRIER",
                         "CLFLUSH", "CLFLUSHOPT", "CLWB", "RDSEED64",
                         "READ_CR0", "READ_CR2", "READ_CR3", "READ_CR4", "INVLPG", "PUSHF64", "RELOAD_CR3", "CPUID"};
  const char *names[] = {"bpf_ebpfos_kop_rdtsc", "bpf_ebpfos_kop_rdtscp",
                         "bpf_ebpfos_kop_compiler_barrier", "bpf_ebpfos_kop_clflush",
                         "bpf_ebpfos_kop_clflushopt", "bpf_ebpfos_kop_clwb",
                         "bpf_ebpfos_kop_rdseed64", "bpf_ebpfos_kop_read_cr0",
                         "bpf_ebpfos_kop_read_cr2", "bpf_ebpfos_kop_read_cr3",
                         "bpf_ebpfos_kop_read_cr4", "bpf_ebpfos_kop_invlpg",
                         "bpf_ebpfos_kop_pushf64", "bpf_ebpfos_kop_reload_cr3", "bpf_ebpfos_kop_cpuid"};
  if (!btf || libbpf_get_error(btf)) return 1;
  for (unsigned i = 0; i < sizeof(keys)/sizeof(keys[0]); ++i) {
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
                         EBPFOS_KOP_OPCODE_RDTSCP, EBPFOS_KOP_OPCODE_CLFLUSH,
                         EBPFOS_KOP_OPCODE_CLFLUSHOPT, EBPFOS_KOP_OPCODE_CLWB,
                         EBPFOS_KOP_OPCODE_RDSEED64, EBPFOS_KOP_OPCODE_READ_CR0,
                         EBPFOS_KOP_OPCODE_READ_CR2, EBPFOS_KOP_OPCODE_MOV64rc,
                         EBPFOS_KOP_OPCODE_READ_CR4, EBPFOS_KOP_OPCODE_INVLPG,
                         EBPFOS_KOP_OPCODE_PUSHF64, EBPFOS_KOP_OPCODE_RELOAD_CR3,
                         EBPFOS_KOP_OPCODE_CPUID};
  const char *labels[] = {"PAUSE", "RDTSC", "RDTSCP", "CLFLUSH", "CLFLUSHOPT",
                          "CLWB", "RDSEED64", "READ_CR0", "READ_CR2", "READ_CR3", "READ_CR4", "INVLPG", "PUSHF64", "RELOAD_CR3", "CPUID"};
  unsigned count = sizeof(indices)/sizeof(indices[0]);
  unsigned hits[sizeof(indices)/sizeof(indices[0])] = {};
  // Prefer the complete longer recipe and consume its bytes. CLFLUSHOPT's
  // encoding contains the CLFLUSH sequence after its operand-size prefix.
  for (unsigned i = 0; i < length;) {
    int best = -1;
    for (unsigned n = 0; n < count; ++n) {
      const struct ebpfos_kop_opcode_spec *spec = &ebpfos_kop_opcode_specs[indices[n]];
      if (i + spec->native_len <= length &&
          !memcmp(code+i, spec->native, spec->native_len) &&
          (best < 0 || spec->native_len > ebpfos_kop_opcode_specs[indices[best]].native_len))
        best = n;
    }
    if (best < 0) ++i;
    else { ++hits[best]; i += ebpfos_kop_opcode_specs[indices[best]].native_len; }
  }
  int failed = 0;
  for (unsigned n = 0; n < count; ++n) {
    printf("INTRINSIC_JIT_%s_HITS=%u\n", labels[n], hits[n]);
    unsigned expected = indices[n] == EBPFOS_KOP_OPCODE_CPUID ||
                        indices[n] == EBPFOS_KOP_OPCODE_RDTSC ? 4 :
                        indices[n] == EBPFOS_KOP_OPCODE_RDTSCP ? 3 :
                        indices[n] == EBPFOS_KOP_OPCODE_RDSEED64 ||
                        indices[n] == EBPFOS_KOP_OPCODE_MOV64rc ? 2 : 1;
    if (hits[n] != expected) failed = 1;
  }
  free(code);
  return failed;
}

static int reject_scalar_pointer(const char *path, char *log)
{
  memset(log, 0, 1 << 20);
  LIBBPF_OPTS(bpf_object_open_opts, options,
              .kernel_log_buf = log, .kernel_log_size = 1 << 20, .kernel_log_level = 2);
  struct bpf_object *object = bpf_object__open_file(path, &options);
  if (!object || libbpf_get_error(object)) return 1;
  struct bpf_program *program;
  bpf_object__for_each_program(program, object) {
    bpf_program__set_autoload(program, !strcmp(bpf_program__name(program), "cache_bad_pointer"));
    bpf_program__set_type(program, BPF_PROG_TYPE_SYSCALL);
    bpf_program__set_flags(program, BPF_F_SLEEPABLE);
  }
  int rc = bpf_object__load(object);
  printf("CACHE_SCALAR_LOAD_RC=%d\nSCALAR_VERIFIER_BEGIN\n%s\nSCALAR_VERIFIER_END\n", rc, log);
  bpf_object__close(object);
  return rc >= 0 || !strstr(log, "expected=");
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
  if (!object || libbpf_get_error(object)) return 1;
  struct bpf_program *negative = bpf_object__find_program_by_name(object, "cache_bad_pointer");
  if (!negative) return 1;
  bpf_program__set_autoload(negative, false);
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
  unsigned seed_successes = 0, asm_seed_successes = 0;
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
          observed.completed != 1 || observed.aux != aux || observed.seed_valid > 1 ||
          observed.asm_seed_valid > 1 ||
          !(observed.flags & (1ULL << 1)) ||
          (observed.cr0 & 0x80000001ULL) != 0x80000001ULL ||
          !observed.cr3 || !(observed.cr4 & (1ULL << 5)) ||
          observed.cr3_after_reload != observed.cr3 ||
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
      seed_successes += observed.seed_valid;
      asm_seed_successes += observed.asm_seed_valid;
      uint64_t asm_first = observed.asm_tsc_high << 32 | observed.asm_tsc_low;
      uint64_t asm_serial = observed.asm_serial_high << 32 | observed.asm_serial_low;
      uint64_t asm_next = (uint64_t)observed.asm_tsc32_high << 32 | observed.asm_tsc32_low;
      uint64_t asm_last = (uint64_t)observed.asm_serial32_high << 32 | observed.asm_serial32_low;
      if (observed.asm_tsc_low > UINT32_MAX || observed.asm_tsc_high > UINT32_MAX ||
          observed.asm_serial_low > UINT32_MAX || observed.asm_serial_high > UINT32_MAX ||
          observed.last > asm_first || asm_first > asm_serial ||
          asm_serial > asm_next || asm_next > asm_last || asm_last > after ||
          observed.asm_aux != aux) {
        printf("ASM_TSC_FAIL cpu=%u round=%u aux=%u expected=%u\n",
               cpu, round, observed.asm_aux, aux);
        return 1;
      }
      for (unsigned i = 0; i < 4; ++i) {
        uint32_t expected[4];
        uint32_t leaf = i == 0 ? 0 : i == 1 ? 1 : 7;
        uint32_t subleaf = i == 3 ? 1 : 0;
        asm volatile("cpuid" : "=a"(expected[0]), "=b"(expected[1]),
                     "=c"(expected[2]), "=d"(expected[3]) : "0"(leaf), "2"(subleaf));
        for (unsigned word = 0; word < 4; ++word)
          if (observed.cpuid[i][word] != expected[word]) {
            printf("CPUID_FAIL cpu=%u round=%u leaf=%u subleaf=%u word=%u "
                   "observed=%08x expected=%08x\n", cpu, round, leaf,
                   subleaf, word, observed.cpuid[i][word], expected[word]);
            return 1;
          }
      }
    }
    printf("INTRINSIC_CPU_PASS=%u rounds=16\n", cpu);
  }
  printf("INTRINSIC_RDSEED_SUCCESSES=%u/64\n", seed_successes);
  printf("ASM_RDSEED_SUCCESSES=%u/64\n", asm_seed_successes);
  printf("CPUID_PASS queries=256 words=1024\n");
  printf("ASM_TSC_PASS executions=64 width32=2 width64=2\n");
  if (reject_scalar_pointer(argv[1], log)) return 1;
  printf("INTRINSIC_PASS executions=64\n");
  bpf_object__close(object);
  free(log);
  return 0;
}
