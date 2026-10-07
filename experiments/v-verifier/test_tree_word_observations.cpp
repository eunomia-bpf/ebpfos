// SPDX-License-Identifier: GPL-2.0-only
// Read-only regression for equality observations optimized out of a fixture.
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;

int main(int argc, char **argv) {
  if (argc != 2) return 2;
  LLVMContext context;
  SMDiagnostic diagnostic;
  auto module = parseIRFile(argv[1], diagnostic, context);
  if (!module) { diagnostic.print(argv[0], errs()); return 2; }
  const DataLayout &layout = module->getDataLayout();
  SmallPtrSet<AllocaInst *, 8> observed;
  SmallDenseSet<int64_t, 8> outputs;
  for (Function &function : *module)
    for (Instruction &instruction : instructions(function)) {
      auto *load = dyn_cast<LoadInst>(&instruction);
      if (!load || !load->isVolatile() || !load->getType()->isIntegerTy(64)) continue;
      int64_t offset = 0;
      auto *allocation = dyn_cast<AllocaInst>(GetPointerBaseWithConstantOffset(
          load->getPointerOperand(), offset, layout));
      if (!allocation || offset != 0) continue;
      auto *type = dyn_cast<StructType>(allocation->getAllocatedType());
      if (!type || type->getName() != "struct.rb_node" ||
          layout.getTypeAllocSize(type) != 24) continue;
      // Require an actual full-word equality, with its result stored in one
      // of the four request flags. A debug scope or constant flag is not one.
      bool reports = false;
      for (User *user : load->users()) {
        auto *compare = dyn_cast<ICmpInst>(user);
        if (!compare || compare->getPredicate() != ICmpInst::ICMP_EQ) continue;
        for (User *flag : compare->users()) {
          auto *extend = dyn_cast<ZExtInst>(flag);
          if (!extend || !extend->getType()->isIntegerTy(64)) continue;
          for (User *output : extend->users()) {
            auto *store = dyn_cast<StoreInst>(output);
            if (!store || store->getValueOperand() != extend) continue;
            int64_t position = 0;
            auto *argument = dyn_cast<Argument>(GetPointerBaseWithConstantOffset(
                store->getPointerOperand(), position, layout));
            if (argument && position >= 200 && position <= 224 && position % 8 == 0) {
              reports = true;
              outputs.insert(position);
            }
          }
        }
      }
      if (reports) observed.insert(allocation);
    }
  outs() << "volatile_full_parent_words=" << observed.size()
         << " independent_output_flags=" << outputs.size() << '\n';
  return observed.size() == 4 && outputs.size() == 4 ? 0 : 1;
}
