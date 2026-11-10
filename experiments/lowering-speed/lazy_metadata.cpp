// SPDX-License-Identifier: GPL-2.0-only
// Time opening the Native linked IR lazily and materializing the bodies a
// unit's readonly-reader import would materialize, with module-level
// metadata either parsed whole on first materialization (getLazyIRFileModule)
// or loaded per node (import mode).
// usage: lazy_metadata NATIVE.bc UNIT.bc whole|import
#include "llvm/Bitcode/BitcodeReader.h"
#include "llvm/IR/LLVMContext.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <chrono>
using namespace llvm;

static double now() {
  return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
}

int main(int argc, char **argv) {
  if (argc != 4) return 2;
  LLVMContext context;
  SMDiagnostic error;
  auto unit = parseIRFile(argv[2], error, context);
  if (!unit) return 3;
  double start = now();
  std::unique_ptr<Module> native;
  if (StringRef(argv[3]) == "import") {
    auto buffer = MemoryBuffer::getFile(argv[1]);
    if (!buffer) return 4;
    auto parsed = getOwningLazyBitcodeModule(std::move(*buffer), context, true, true);
    if (!parsed) { consumeError(parsed.takeError()); return 5; }
    native = std::move(*parsed);
  } else {
    native = getLazyIRFileModule(argv[1], error, context, true);
  }
  if (!native) return 6;
  double opened = now();
  unsigned materialized = 0;
  for (Function &function : *unit)
    for (Instruction &instruction : instructions(function))
      if (auto *call = dyn_cast<CallInst>(&instruction))
        if (auto *callee = call->getCalledFunction(); callee && callee->isDeclaration() && !callee->isIntrinsic())
          if (auto *body = native->getFunction(callee->getName());
              body && !body->isDeclaration() && body->onlyReadsMemory() && body->isMaterializable()) {
            if (auto failure = body->materialize()) { consumeError(std::move(failure)); return 7; }
            ++materialized;
            outs() << "materialized " << body->getName() << " subprogram=" << (body->getSubprogram() != nullptr) << '\n';
          }
  double done = now();
  outs() << "open " << opened - start << " s, materialize " << done - opened << " s, bodies " << materialized << '\n';
  native.reset();
  unit.reset();
  return 0;
}
