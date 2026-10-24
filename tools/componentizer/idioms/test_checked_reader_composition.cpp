// SPDX-License-Identifier: GPL-2.0-only
#include READ_HEADER
#include REQUIREMENT_HEADER
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;

int main(int argc, char **argv) {
  if (argc < 2) return 2;
  LLVMContext context;
  SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) return 3;
  for (Function &function : *module) {
    if (function.isDeclaration()) continue;
    if (argc == 3) {
      auto *argument = function.getArg(0);
      outs() << function.getName() << '\t'
             << function.getAttributes().hasParamAttr(0, ebpfos::RequiredMemoryAttribute)
             << '\t' << ebpfos::requiresIncomingMemoryObject(*argument, 16) << '\n';
      continue;
    }
    if (function.getName().starts_with("read_")) continue;
    unsigned pointerReads = 0, origins = 0, representations = 0;
    for (Instruction &instruction : instructions(function)) {
      if (auto *load = dyn_cast<LoadInst>(&instruction);
          load && load->getType()->isPointerTy())
        pointerReads += ebpfos::checkedPointerRead(*load);
      if (isa<IntToPtrInst>(instruction)) {
        origins += ebpfos::loadedReadAddress(instruction);
        representations += ebpfos::checkedReadAddressRepresentation(instruction);
      }
    }
    outs() << function.getName() << '\t' << pointerReads << '\t' << origins
           << '\t' << representations << '\n';
  }
}
