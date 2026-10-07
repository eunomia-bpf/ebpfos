// SPDX-License-Identifier: GPL-2.0-only
// Differential-oracle support only. Apply the original object's resolved
// Linux records with the saved configured feature bits. These pilots select
// empty replacements; do not claim unimplemented relocation/call semantics.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <sys/mman.h>
#include <unistd.h>
#include "machine_features.h"
struct __attribute__((packed)) Alternative {
  int32_t original,replacement;
  uint32_t features;
  uint8_t originalLength,replacementLength;
};
extern "C" Alternative asm_alternatives_start[],asm_alternatives_end[];
static uint8_t *original(Alternative *record) {
  return reinterpret_cast<uint8_t *>(&record->original)+record->original;
}
__attribute__((constructor)) static void applyConfiguredAlternatives() {
  for (auto *record=asm_alternatives_start;record<asm_alternatives_end;) {
    uint8_t *site=original(record);unsigned span=0;Alternative *selected=nullptr;
    do {
      unsigned bit=record->features&0xffff,flags=record->features>>16;
      if (bit>=sizeof(asm_machine_features) || asm_machine_features[bit]>1 || flags&~3U) {
        std::fputs("oracle alternative has an unresolved feature/flag\n",stderr);std::abort();
      }
      if (span<record->originalLength) span=record->originalLength;
      if (bool(asm_machine_features[bit])!=bool(flags&1U)) selected=record;
      ++record;
    } while (record<asm_alternatives_end && original(record)==site);
    if (!selected) continue;
    if (selected->replacementLength || (selected->features>>16)&2U) {
      std::fputs("oracle pilot requires an empty alternative replacement\n",stderr);std::abort();
    }
    size_t page=static_cast<size_t>(sysconf(_SC_PAGESIZE));
    auto low=reinterpret_cast<uintptr_t>(site)&~(page-1);
    auto high=(reinterpret_cast<uintptr_t>(site)+span+page-1)&~(page-1);
    if (mprotect(reinterpret_cast<void *>(low),high-low,PROT_READ|PROT_WRITE|PROT_EXEC)) {perror("oracle text patch");std::abort();}
    for (unsigned i=0;i<span;++i) site[i]=0x90;
    if (mprotect(reinterpret_cast<void *>(low),high-low,PROT_READ|PROT_EXEC)) {perror("oracle text protection");std::abort();}
    std::printf("ASM_ALTERNATIVE feature=%u span=%u replacement=0\n",selected->features&0xffff,span);
  }
}
