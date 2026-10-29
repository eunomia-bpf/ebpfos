// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "scalar_context.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"

namespace wk {
// This caller makes a source function reachable by the upstream JIT. It is
// never installed at a native entry or executed. Normal loading checks this
// caller and the independently contracted source globals; the entry link
// selects the source subprogram and checks its native invocation interface.
// Do not create verifier test maps or add checks to the source body.
inline llvm::Function *appendTrustedEntry(llvm::Module &module,
                                         llvm::Function &source,
                                         llvm::StringRef section,
                                         llvm::StringRef suffix) {
  using namespace llvm;
  auto &context = module.getContext();
  auto *entry = Function::Create(
      FunctionType::get(Type::getInt32Ty(context), {PointerType::get(context, 0)}, false),
      GlobalValue::ExternalLinkage, "__wk_load_test" + suffix, module);
  entry->setSection(section);
  entry->addFnAttr(Attribute::NoInline);
  entry->addFnAttr(Attribute::OptimizeNone);
  IRBuilder<> builder(BasicBlock::Create(context, "entry", entry));
  SmallVector<Value *, 8> arguments;
  uint64_t offset = 0;
  for (Argument &argument : source.args()) {
    auto *type = argument.getType();
    auto *address = builder.CreateGEP(builder.getInt8Ty(), entry->getArg(0), builder.getInt64(offset));
    // Native tracing contexts use one 64-bit slot for each scalar or pointer
    // argument, including C bool/char/short. Preserve the source register type
    // after reading that slot; reading only a byte is not a valid ctx access.
    if (type->isPointerTy() || (type->isIntegerTy() && type->getIntegerBitWidth() <= 64)) {
      auto *word = builder.CreateLoad(builder.getInt64Ty(), address);
      word->setVolatile(true);word->setAlignment(Align(8));
      arguments.push_back(type->isPointerTy() ? builder.CreateIntToPtr(word,type) :
                          builder.CreateZExtOrTrunc(word,type));
      offset += 8;
    } else {
      auto *value = builder.CreateLoad(type, address);
      value->setVolatile(true);value->setAlignment(Align(1));
      arguments.push_back(value);
      offset += module.getDataLayout().getTypeAllocSize(type).getFixedValue();
    }
  }
  auto *call = builder.CreateCall(&source, arguments);
  call->setCallingConv(source.getCallingConv());
  call->setAttributes(source.getAttributes());
  call->addFnAttr(Attribute::NoBuiltin);
  Value *result = builder.getInt32(0);
  if (source.getReturnType()->isIntegerTy())
    result = builder.CreateZExtOrTrunc(call, builder.getInt32Ty());
  else if (source.getReturnType()->isPointerTy())
    result = builder.CreatePtrToInt(call, builder.getInt32Ty());
  builder.CreateRet(result);
  if (!module.getNamedGlobal("__wk_license")) {
    auto *value = ConstantDataArray::getString(context, "GPL");
    auto *license = new GlobalVariable(module, value->getType(), true,
        GlobalValue::ExternalLinkage, value, "__wk_license");
    license->setSection("license");
  }
  DIBuilder debug(module, true);
  auto *file = debug.createFile("trusted-load-entry", ".");
  auto *unit = debug.createCompileUnit(dwarf::DW_LANG_C, file, "WK trusted loading", true, "", 0);
  auto *integer = debug.createBasicType("int", 32, dwarf::DW_ATE_signed);
  auto *pointer = debug.createPointerType(nullptr, 64);
  auto *signature = debug.createSubroutineType(debug.getOrCreateTypeArray({integer, pointer}));
  auto *scope = debug.createFunction(file, entry->getName(), entry->getName(), file, 1,
      signature, 1, DINode::FlagPrototyped, DISubprogram::SPFlagDefinition,
      nullptr, nullptr, nullptr, ebpfos::scalarContextAssumptions(source,debug,true));
  scope->replaceUnit(unit);entry->setSubprogram(scope);
  debug.createParameterVariable(scope, "ctx", 1, file, 1, pointer, true);
  for (Instruction &instruction : instructions(entry))
    instruction.setDebugLoc(DILocation::get(context, 1, 0, scope));
  debug.finalize();
  return entry;
}
}
