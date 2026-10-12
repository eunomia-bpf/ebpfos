// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_object_assembler.h"

namespace koperation_data {
inline void emitIrqRestoreData(StringRef directory) {
  // Resolve the local branch through MC's object layout. The instruction-only
  // encoder cannot resolve labels and must not discard a pending fixup.
  auto assembled=asm_lifter::assembleTemplate(
      ".text\nmovq (%rdi),%rax\ntestq $512,%rax\njz 1f\nsti\n1:\n");
  if (!assembled)
    report_fatal_error(Twine("IRQ restore recipe: ")+toString(assembled.takeError()));
  SmallVector<uint8_t> bytes;
  for (auto section:assembled->getBinary()->sections()) {
    if (cantFail(section.getName())!=".text") continue;
    auto contents=section.getContents();
    if (!contents) report_fatal_error(Twine(toString(contents.takeError())));
    bytes.append(reinterpret_cast<const uint8_t *>(contents->data()),
                 reinterpret_cast<const uint8_t *>(contents->data()+contents->size()));
  }
  if (bytes.empty()) report_fatal_error("IRQ restore recipe has no text");
  std::string semantics="irq-restore-if-v1:void(unsigned-long*);same-stock-initialized-IRQ-stack-token;";
  semantics+="read-exact-saved-RFLAGS-word;test-IF-bit-512;single-STI-only-if-saved-IF=1;";
  semantics+="saved-IF=0-keeps-disabled-state;consume-token-on-both-paths;no-POPF;";
  semantics+="current-other-control-flags-unchanged;arithmetic-flags-caller-clobbered;";
  semantics+="STI-is-last-emitted-instruction;shadow-extends-to-next-compiled-instruction";
  write(directory,"koperation_irq_restore_if.generated.h",banner()+
      "#define EBPFOS_IRQ_RESTORE_IF_NATIVE { "+cBytes(bytes)+" }\n"+
      "#define EBPFOS_IRQ_RESTORE_IF_SHA256 { "+cBytes(digest(semantics))+" }\n");
}
} // namespace koperation_data
