// SPDX-License-Identifier: GPL-2.0-only
// Test source: compile x86 intrinsic calls, then lift the same LLVM module.
#include <linux/bpf.h>
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
#define __type(name, type) type *name
static void *(*bpf_map_lookup_elem)(const void *, const void *) =
    (void *)BPF_FUNC_map_lookup_elem;

struct intrinsic_result {
  __u64 first, serial, last, seed, cr0, cr2, cr3, cr4, flags, asm_seed, cr3_after_reload;
  __u32 aux, completed, seed_valid, asm_seed_valid;
  __u32 cpuid[4][4];
  __u64 asm_tsc_low, asm_tsc_high, asm_serial_low, asm_serial_high;
  __u32 asm_aux, asm_tsc32_low, asm_tsc32_high, asm_serial32_low, asm_serial32_high;
};

struct {
  __uint(type, BPF_MAP_TYPE_ARRAY);
  __uint(max_entries, 1);
  __type(key, __u32);
  __type(value, struct intrinsic_result);
} observations SEC(".maps");

SEC("syscall")
int intrinsic_fixture(void *context)
{
  __u32 key = 0, aux = 0;
  struct intrinsic_result *out = bpf_map_lookup_elem(&observations, &key);
  if (!out) return 1;
  __builtin_ia32_pause();
  out->first = __builtin_ia32_rdtsc();
  out->serial = __builtin_ia32_rdtscp(&aux);
  out->aux = aux;
  out->last = __builtin_ia32_rdtsc();
  __asm__ __volatile__("rdtsc" : "=a"(out->asm_tsc_low), "=d"(out->asm_tsc_high));
  __asm__ __volatile__("rdtscp" : "=a"(out->asm_serial_low),
                      "=d"(out->asm_serial_high) :: "ecx");
  __asm__ __volatile__("rdtsc" : "=a"(out->asm_tsc32_low), "=d"(out->asm_tsc32_high));
  __asm__ __volatile__("rdtscp" : "=a"(out->asm_serial32_low),
                      "=d"(out->asm_serial32_high), "=c"(out->asm_aux));
  unsigned long long seed;
  out->seed_valid = __builtin_ia32_rdseed64_step(&seed);
  out->seed = seed;
  unsigned char success;
  __asm__ __volatile__("rdseed %1" : "=@ccc"(success), "=r"(out->asm_seed));
  out->asm_seed_valid = success;
  __asm__ __volatile__("pushfq; popq %0" : "=r"(out->flags) :: "memory");
  __asm__ __volatile__("mov %%cr0,%0" : "=r"(out->cr0));
  __asm__ __volatile__("mov %%cr2,%0" : "=r"(out->cr2));
  __asm__ __volatile__("mov %%cr3,%0" : "=r"(out->cr3));
  __asm__ __volatile__("mov %%cr4,%0" : "=r"(out->cr4));
  unsigned long current_cr3;
  __asm__ __volatile__("mov %%cr3,%0" : "=r"(current_cr3));
  __asm__ __volatile__("mov %0,%%cr3" :: "r"(current_cr3) : "memory");
  __asm__ __volatile__("mov %%cr3,%0" : "=r"(out->cr3_after_reload));
  __asm__ __volatile__("invlpg (%0)" :: "r"(0ULL) : "memory");
  for (unsigned i = 0; i < 4; ++i) {
    unsigned leaf = i == 0 ? 0 : i == 1 ? 1 : 7;
    unsigned subleaf = i == 3 ? 1 : 0;
    __asm__ __volatile__("cpuid" : "=a"(out->cpuid[i][0]),
                        "=b"(out->cpuid[i][1]), "=c"(out->cpuid[i][2]),
                        "=d"(out->cpuid[i][3]) : "0"(leaf), "2"(subleaf));
  }
  __builtin_ia32_clflush(out);
  __builtin_ia32_clflushopt(out);
  __builtin_ia32_clwb(out);
  out->completed = 1;
  return 0;
}

// This source pointer stays a scalar in the verifier; never execute it.
SEC("syscall")
int cache_bad_pointer(void *context)
{
  __builtin_ia32_clflush((void *)0x1234);
  return 0;
}

char fixture_license[] SEC("license") = "GPL";
