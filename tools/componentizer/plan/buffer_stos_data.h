// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_object_assembler.h"
namespace koperation_data {
inline void emitBufferStosData(StringRef directory) {
  // r1..r5 use the ordinary x86 call ABI: RDI, RSI, RDX, RCX, R8.
  // Check the complete window before making any address or memory access.
  // All branches restore the original flags. DF is local to this operation.
  auto assembled=asm_lifter::assembleTemplate(".text\npushfq\ncmpq %rsi,%rdx\nja 1f\n"
      "subq %rdx,%rsi\ncmpq %rsi,%rcx\nja 1f\n"
      "lfence\nleaq (%rdi,%rdx),%rdi\nmovq %r8,%rax\ncld\nrep stosb\n"
      "popfq\nmovl $0,%eax\njmp 2f\n1: popfq\nmovq $-1,%rax\n2:");
  if (!assembled)
    report_fatal_error(Twine("buffer STOS recipe: ")+toString(assembled.takeError()));
  SmallVector<uint8_t> bytes;
  for (auto section:assembled->getBinary()->sections()) {
    if (cantFail(section.getName())!=".text")continue;
    auto contents=cantFail(section.getContents());
    bytes.append(reinterpret_cast<const uint8_t *>(contents.data()),
                 reinterpret_cast<const uint8_t *>(contents.data()+contents.size()));
  }
  if (bytes.empty())report_fatal_error("buffer STOS recipe has no text");
  const std::string semantic="buffer-stosb-v1:single-REP-STOSB;"
      "destination-readable-and-writable-extent=size;"
      "offset<=size&&count<=size-offset;LFENCE-before-selected-address;invalid-window=no-access,u64=-1;"
      "valid-window=destination+offset,count,low-byte(value),u64=0;"
      "no-pointer-output;original-flags-preserved;internal-DF=0;no-fault-handler";
  write(directory,"koperation_buffer_stos.generated.h",banner()+
      "#define EBPFOS_BUFFER_STOSB_NATIVE { "+cBytes(bytes)+" }\n"+
      "#define EBPFOS_BUFFER_STOSB_SHA256 { "+cBytes(digest(semantic))+" }\n");
}
} // namespace koperation_data
