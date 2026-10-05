#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Read KOperation BTF IDs from the image that will actually boot in KVM.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
image=${1:?kernel bzImage required}
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
"$root/kernel/scripts/extract-vmlinux" "$image" > "$scratch/vmlinux"
cc -O2 -Wall -Wextra -Werror -I "$root/kernel/tools/lib" \
  -o "$scratch/btf-id" "$root/tools/componentizer/plan/koperation_btf_id.c" \
  -l:libbpf.so.1 -lelf -lz
for operation in xadd64 atomic64 atomic32 bit64 compiler_barrier tzcnt64 \
                 load32 current_task cmp_mask; do
  id=$("$scratch/btf-id" "$scratch/vmlinux" "bpf_ebpfos_kop_$operation")
  printf '%s\t%s\n' "$operation" "$id"
done
# This opcode descriptor is optional on older images; a missing BTF symbol
# leaves its source operation visible to preflight as unmapped.
if id=$("$scratch/btf-id" "$scratch/vmlinux" bpf_ebpfos_kop_pushf64 u64-nullary) &&
   "$scratch/btf-id" "$scratch/vmlinux" bpf_ebpfos_x86_pushf64 u64-nullary >/dev/null; then
  printf 'pushf64\t%s\n' "$id"
fi
# IRQ descriptors are useful only with the stock verifier's matching token
# operations. Keep each opcode absent when its exact ABI is missing.
if "$scratch/btf-id" "$scratch/vmlinux" bpf_local_irq_save void-u64-pointer >/dev/null &&
   "$scratch/btf-id" "$scratch/vmlinux" bpf_local_irq_restore void-u64-pointer >/dev/null; then
  for operation in cli_save popf64_restore sti_restore; do
    if id=$("$scratch/btf-id" "$scratch/vmlinux" "bpf_ebpfos_kop_$operation" void-u64-pointer); then
      printf '%s\t%s\n' "$operation" "$id"
    fi
  done
fi
if id=$("$scratch/btf-id" "$scratch/vmlinux" bpf_ebpfos_kop_invlpg u64-scalar) &&
   "$scratch/btf-id" "$scratch/vmlinux" bpf_ebpfos_x86_invlpg u64-scalar >/dev/null; then
  printf 'invlpg\t%s\n' "$id"
fi
for number in 0 2 3 4; do
  if id=$("$scratch/btf-id" "$scratch/vmlinux" "bpf_ebpfos_kop_read_cr$number" u64-nullary) &&
     "$scratch/btf-id" "$scratch/vmlinux" "bpf_ebpfos_x86_read_cr$number" u64-nullary >/dev/null; then
    printf 'read_cr%s\t%s\n' "$number" "$id"
  fi
done
if id=$("$scratch/btf-id" "$scratch/vmlinux" bpf_ebpfos_kop_reload_cr3 u64-nullary) &&
   "$scratch/btf-id" "$scratch/vmlinux" bpf_ebpfos_x86_reload_cr3 u64-nullary >/dev/null; then
  printf 'reload_cr3\t%s\n' "$id"
fi
if id=$("$scratch/btf-id" "$scratch/vmlinux" bpf_ebpfos_kop_rdseed64 u64-u8-pointer) &&
   "$scratch/btf-id" "$scratch/vmlinux" bpf_ebpfos_x86_rdseed64 u64-u8-pointer >/dev/null; then
  printf 'rdseed64\t%s\n' "$id"
fi
if id=$("$scratch/btf-id" "$scratch/vmlinux" bpf_ebpfos_kop_rdtsc u64-nullary) &&
   "$scratch/btf-id" "$scratch/vmlinux" bpf_ebpfos_x86_rdtsc u64-nullary >/dev/null; then
  printf 'rdtsc\t%s\n' "$id"
fi
if id=$("$scratch/btf-id" "$scratch/vmlinux" bpf_ebpfos_kop_rdtscp u64-u32-pointer) &&
   "$scratch/btf-id" "$scratch/vmlinux" bpf_ebpfos_x86_rdtscp u64-u32-pointer >/dev/null; then
  printf 'rdtscp\t%s\n' "$id"
fi
