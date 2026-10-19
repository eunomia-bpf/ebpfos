// SPDX-License-Identifier: GPL-2.0-only
// Observation classes only: this neither rewrites code nor grants a contract.
#include "llvm/IR/Constants.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Module.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;

static bool unused(const Argument &argument) {
  for (const User *user : argument.users())
    if (!isa<DbgInfoIntrinsic>(user)) return false;
  return true;
}

static bool memoryOnly(Value *value, SmallPtrSetImpl<Value *> &seen,
                       SmallPtrSetImpl<Argument *> &active);
static bool memoryArgument(Argument &argument, SmallPtrSetImpl<Argument *> &active) {
  if (!active.insert(&argument).second) return false;
  SmallPtrSet<Value *, 32> seen;
  bool result = memoryOnly(&argument, seen, active);
  active.erase(&argument);
  return result;
}
static bool memoryOnly(Value *value, SmallPtrSetImpl<Value *> &seen,
                       SmallPtrSetImpl<Argument *> &active) {
  if (!seen.insert(value).second) return true;
  bool used = false;
  for (Use &use : value->uses()) {
    User *user = use.getUser();
    if (isa<DbgInfoIntrinsic>(user)) continue;
    used = true;
    if (auto *load = dyn_cast<LoadInst>(user)) {
      if (load->getPointerOperand() == value) continue;
    } else if (auto *store = dyn_cast<StoreInst>(user)) {
      if (store->getPointerOperand() == value && store->getValueOperand() != value) continue;
    } else if (auto *atomic = dyn_cast<AtomicRMWInst>(user)) {
      if (atomic->getPointerOperand() == value && atomic->getValOperand() != value) continue;
    } else if (auto *atomic = dyn_cast<AtomicCmpXchgInst>(user)) {
      if (atomic->getPointerOperand() == value && atomic->getCompareOperand() != value &&
          atomic->getNewValOperand() != value) continue;
    } else if (auto *compare = dyn_cast<ICmpInst>(user)) {
      auto *other = dyn_cast<Constant>(compare->getOperand(use.getOperandNo() ^ 1));
      if (compare->isEquality() && other && other->isNullValue()) continue;
    } else if (auto *address = dyn_cast<GetElementPtrInst>(user)) {
      if (address->getPointerOperand() == value && address->hasAllConstantIndices() &&
          memoryOnly(address, seen, active)) continue;
    } else if (auto *cast = dyn_cast<CastInst>(user)) {
      bool transport = isa<BitCastInst>(cast) && cast->getType()->isPointerTy() &&
          value->getType()->isPointerTy();
      if (auto *pointer = dyn_cast<IntToPtrInst>(cast))
        transport = value->getType()->isIntegerTy(64) && !pointer->getAddressSpace();
      if (transport && memoryOnly(cast, seen, active)) continue;
    } else if (auto *freeze = dyn_cast<FreezeInst>(user)) {
      if (memoryOnly(freeze, seen, active)) continue;
    } else if (auto *call = dyn_cast<CallInst>(user)) {
      if (!call->isArgOperand(&use)) return false;
      unsigned index = call->getArgOperandNo(&use);
      if (auto *copy = dyn_cast<MemTransferInst>(call)) {
        if (index < 2) continue;
      } else if (isa<MemSetInst>(call)) {
        if (!index) continue;
      } else if (auto *assembly = dyn_cast<InlineAsm>(call->getCalledOperand())) {
        // The compiler's tied-register address freeze executes no instruction.
        if (call->arg_size() == 1 && assembly->getAsmString().empty() &&
            assembly->getConstraintString() == "=r,0" &&
            call->getType() == value->getType() && memoryOnly(call, seen, active)) continue;
      } else if (Function *callee = call->getCalledFunction()) {
        if (!callee->isDeclaration() && index < callee->arg_size() &&
            memoryArgument(*callee->getArg(index), active)) continue;
      }
    }
    // Numerical uses, identity comparisons, escapes, unknown calls, PHIs and
    // recursive summaries keep the full address word. No guess about them.
    return false;
  }
  return used;
}

int main(int argc, char **argv) {
  if (argc != 4) return 2;
  LLVMContext sourceContext, entryContext; SMDiagnostic error;
  auto source = parseIRFile(argv[1], error, sourceContext);
  auto entry = parseIRFile(argv[2], error, entryContext);
  if (!source || !entry) { error.print(argv[0], errs()); return 2; }
  Function *before = source->getFunction(argv[3]), *after = entry->getFunction(argv[3]);
  if (!before || !after || before->isDeclaration() || after->isDeclaration() ||
      before->arg_size() != after->arg_size() || before->arg_size() > 5) return 3;
  unsigned ignored = 0, memory = 0, numerical = 0;
  for (unsigned i = 0; i < before->arg_size(); ++i) {
    Argument &a = *before->getArg(i), &b = *after->getArg(i);
    if (unused(a) && unused(b)) { ignored |= 1u << i; continue; }
    if (!a.getType()->isPointerTy()) continue;
    SmallPtrSet<Argument *, 8> active;
    if (memoryArgument(a, active) && memoryArgument(b, active)) memory |= 1u << i;
    else numerical |= 1u << i;
  }
  outs() << json::Value(json::Object{{"function", argv[3]}, {"argc", int(before->arg_size())},
      {"unused_mask", int(ignored)}, {"memory_mask", int(memory)},
      {"numerical_mask", int(numerical)}}) << '\n';
}
