// SPDX-License-Identifier: GPL-2.0-only
#include "native_entry_convention.h"
#include "native_entry_padding.h"
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/Verifier.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Transforms/Utils/Cloning.h>
#include <cassert>
using namespace llvm;
int main(int argc, char **argv) {
  if (argc != 4) return 2;
  LLVMContext context; SMDiagnostic diagnostic;
  auto module = parseIRFile(argv[1], diagnostic, context);
  if (!module) { diagnostic.print(argv[0], errs()); return 2; }
  SmallVector<Function *, 8> selected;
  for (Function &function : *module)
    if (function.getName().starts_with("fixture_")) selected.push_back(&function);
  assert(selected.size() == 3);
  for (auto *function : selected) {
    function->setCallingConv(CallingConv::Fast);
    for (Use &use : function->uses()) {
      auto *call = dyn_cast<CallBase>(use.getUser()); assert(call && call->getCalledFunction() == function);
      call->setCallingConv(CallingConv::Fast);
    }
  }
  assert(!verifyModule(*module, &errs()));
  auto write = [&](StringRef path) {
    std::error_code error; raw_fd_ostream out(path, error); assert(!error);
    WriteBitcodeToFile(*module, out);
  };
  write(argv[2]);
  unsigned controls = 0;
  auto rendered = [](const Module &m) { std::string text; raw_string_ostream out(text); m.print(out, nullptr); return text; };
  for (unsigned kind = 0; kind < 17; ++kind) {
    auto trial = CloneModule(*module);
    auto *function = trial->getFunction("fixture_pointers"); assert(function);
    auto *scope = function->getSubprogram();
    auto *call = cast<CallInst>(function->user_back());
    switch (kind) {
    case 0: function->setLinkage(GlobalValue::ExternalLinkage); break;
    case 1: function->setCallingConv(CallingConv::C); break;
    case 2: function->setSubprogram(nullptr); break;
    case 3: scope->replaceType(DISubroutineType::get(context, DINode::FlagZero, 0,
                 MDTuple::get(context, {scope->getType()->getTypeArray()[0]}))); break;
    case 4: trial->setTargetTriple("aarch64-unknown-linux-gnu"); break;
    case 5: trial->setTargetTriple("x86_64-pc-windows-msvc"); break;
    case 6: trial->setDataLayout("e-p:32:32"); break;
    case 7: function->addParamAttr(0, Attribute::InReg); break;
    case 8: call->setCallingConv(CallingConv::C); break;
    case 9: call->setTailCallKind(CallInst::TCK_MustTail); break;
    case 10: new GlobalVariable(*trial, function->getType(), true, GlobalValue::ExternalLinkage,
                              function, "escaped_entry"); break;
    case 11: {
      SmallVector<OperandBundleDef, 1> bundles;
      bundles.emplace_back("deopt", ArrayRef<Value *>({function}));
      auto *replacement = CallInst::Create(call, bundles, call);
      call->replaceAllUsesWith(replacement); call->eraseFromParent(); break;
    }
    case 12: function->addParamAttr(0, Attribute::SwiftSelf); break;
    case 13: function->addParamAttr(0, Attribute::SwiftError); break;
    case 14: function->addParamAttr(0, Attribute::Nest); break;
    case 15: {
      // Same-width registers cannot justify a permutation of source formals.
      for (Instruction &instruction : function->getEntryBlock())
        if (auto *value = dyn_cast<DbgValueInst>(&instruction);
            value && value->getVariable()->getArg() == 1)
          value->replaceVariableLocationOp(0u, function->getArg(1));
      break;
    }
    case 16: {
      auto *type = scope->getType(); SmallVector<Metadata *, 4> types;
      for (auto item : type->getTypeArray()) types.push_back(item);
      std::swap(types[0], types[1]);
      scope->replaceType(DISubroutineType::get(context, type->getFlags(), type->getCC(),
                                             MDTuple::get(context, types))); break;
    }
    }
    auto before = rendered(*trial);
    ebpfos::native_set::NativeEntryConvention plan;
    assert(!plan.plan(*function)); assert(before == rendered(*trial)); ++controls;
  }
  unsigned calls = 0;
  for (auto *function : selected) {
    auto attrs = function->getAttributes(); auto *scope = function->getSubprogram();
    unsigned instructions = function->getInstructionCount();
    ebpfos::native_set::NativeEntryConvention plan; assert(plan.plan(*function));
    calls += plan.calls.size(); plan.apply();
    assert(function->getCallingConv() == CallingConv::C);
    for (auto *call : plan.calls) assert(call->getCallingConv() == CallingConv::C);
    assert(function->getAttributes() == attrs && function->getSubprogram() == scope &&
           function->getInstructionCount() == instructions);
    assert(!plan.plan(*function)); ++controls;
    assert(ebpfos::native_set::reserveNativeEntryPadding(*function).empty());
  }
  assert(ebpfos::native_set::publishNativeEntryReservations(*module, selected));
  assert(!verifyModule(*module, &errs())); write(argv[3]);
  outs() << json::Value(json::Object{{"controls", controls}, {"definitions", selected.size()},
      {"calls", calls}, {"instructions_added", 0}, {"kernel_execution", false}}) << '\n';
}
