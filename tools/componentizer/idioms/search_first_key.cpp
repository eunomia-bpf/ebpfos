// SPDX-License-Identifier: GPL-2.0-only
// Explicit agent proposal: probe the first element before a sorted-array search.
// This is opt-in for a named candidate, not an unconditional compiler rewrite.
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/Instructions.h>
#include <llvm/IR/Verifier.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Transforms/Utils/BasicBlockUtils.h>
#include <iostream>

using namespace llvm;

int main(int argc, char **argv) {
  if (argc != 4) { std::cerr << "usage: search-first-key INPUT FUNCTION OUTPUT\n"; return 2; }
  LLVMContext context; SMDiagnostic diagnostic;
  auto module = parseIRFile(argv[1], diagnostic, context);
  if (!module) { diagnostic.print(argv[0], errs()); return 2; }
  auto *function = module->getFunction(argv[2]);
  if (!function || function->arg_size() != 2 ||
      !function->getArg(0)->getType()->isPointerTy() ||
      !function->getArg(1)->getType()->isIntegerTy(32) ||
      !function->getReturnType()->isIntegerTy(32)) return 3;
  CallInst *countRead = nullptr; TruncInst *count = nullptr;
  GetElementPtrInst *element = nullptr;
  for (auto &block : *function) for (auto &instruction : block) {
    auto *call = dyn_cast<CallInst>(&instruction);
    if (call && call->getCalledFunction() &&
        call->getCalledFunction()->getName().starts_with("__ebpfos_read_32_") &&
        call->getType()->isIntegerTy(64)) {
      auto *address = dyn_cast<GetElementPtrInst>(call->getArgOperand(0));
      if (address && address->getPointerOperand() == function->getArg(0) &&
          address->getNumIndices() == 2) {
        if (countRead) return 4;
        countRead = call;
        for (auto *user : call->users()) if (auto *trunc = dyn_cast<TruncInst>(user))
          if (trunc->getType()->isIntegerTy(32)) count = trunc;
      }
    }
    auto *address = dyn_cast<GetElementPtrInst>(&instruction);
    if (address && address->getPointerOperand() == function->getArg(0) &&
        address->getNumIndices() == 3 && !isa<Constant>(address->getOperand(3))) {
      if (element) return 5;
      element = address;
    }
  }
  if (!countRead || !count || !element || count->getParent() != countRead->getParent()) return 6;
  auto *record = dyn_cast<StructType>(element->getSourceElementType());
  auto *countAddress = cast<GetElementPtrInst>(countRead->getArgOperand(0));
  if (!record || countAddress->getSourceElementType() != record) return 7;
  // Reuse the source's checked read, layout, operands and qualifiers. All
  // original search blocks and iterator cleanup paths remain intact.
  auto *before = count->getParent();
  auto *fallback = SplitBlock(before, count->getNextNode());
  auto *probe = BasicBlock::Create(context, "first.key.probe", function, fallback);
  auto *hit = BasicBlock::Create(context, "first.key.hit", function, fallback);
  before->getTerminator()->eraseFromParent();
  IRBuilder<> guard(before); guard.SetCurrentDebugLocation(countRead->getDebugLoc());
  guard.CreateCondBr(guard.CreateICmpNE(count, guard.getInt32(0)), probe, fallback);
  IRBuilder<> body(probe); body.SetCurrentDebugLocation(element->getDebugLoc());
  SmallVector<Value *, 3> indices(element->idx_begin(), element->idx_end());
  indices.back() = ConstantInt::get(indices.back()->getType(), 0);
  auto *address = body.CreateGEP(record, function->getArg(0), indices, "first.key.address");
  SmallVector<Value *, 5> arguments(countRead->args()); arguments[0] = address;
  auto *read = body.CreateCall(countRead->getFunctionType(), countRead->getCalledOperand(), arguments);
  read->setAttributes(countRead->getAttributes());
  read->setCallingConv(countRead->getCallingConv());
  body.CreateCondBr(body.CreateICmpEQ(body.CreateTrunc(read, body.getInt32Ty()), function->getArg(1)), hit, fallback);
  IRBuilder<> found(hit); found.SetCurrentDebugLocation(element->getDebugLoc());
  found.CreateRet(found.getInt32(1));
  if (verifyModule(*module, &errs())) return 8;
  std::error_code error; raw_fd_ostream output(argv[3], error, sys::fs::OF_None);
  if (error) return 9;
  WriteBitcodeToFile(*module, output);
  std::cout << "first-element proposal: one guarded checked read; original fallback retained\n";
}
