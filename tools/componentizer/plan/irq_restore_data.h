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





  write(directory,"koperation_irq_restore_if.generated.h",banner()+
      "#define EBPFOS_IRQ_RESTORE_IF_NATIVE { "+cBytes(bytes)+" }\n");
}
} // namespace koperation_data
