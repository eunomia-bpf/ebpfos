// SPDX-License-Identifier: GPL-2.0-only
#include "image_nonnull_contracts.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include <set>
#include <cstdio>
#include <cstdlib>
using namespace llvm;
static unsigned cases;
static void control(const char *name, std::set<std::string> tags,
                    bool supported, bool add, bool local = false, bool unused = false,
                    bool retainedSource = false) {
  LLVMContext context; Module module(name, context);
  module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
  module.addModuleFlag(Module::Warning, "Debug Info Version", DEBUG_METADATA_VERSION);
  auto *word = Type::getInt64Ty(context);
  auto *function = Function::Create(FunctionType::get(word,
      {PointerType::getUnqual(context)}, false), local ? GlobalValue::InternalLinkage :
      GlobalValue::ExternalLinkage, "callee", module);
  function->getArg(0)->addAttr(Attribute::get(context, retainedSource ?
      ebpfos::ClosedImageNonnullAttribute : ebpfos::InferredNonnullAttribute));
  auto *entry = BasicBlock::Create(context, "entry", function);
  IRBuilder<> values(entry);
  if (unused) values.CreateRet(ConstantInt::get(word, 0));
  else values.CreateRet(values.CreateLoad(word, function->getArg(0)));
  DIBuilder debug(module);
  auto *file = debug.createFile("nonnull.c", ".");
  debug.createCompileUnit(dwarf::DW_LANG_C, file, "test", false, "", 0);
  auto *sourceWord = debug.createBasicType("word", 64, dwarf::DW_ATE_unsigned);
  auto *pointer = debug.createPointerType(sourceWord, 64);
  auto *signature = debug.createSubroutineType(debug.getOrCreateTypeArray({sourceWord, pointer}));
  auto *scope = debug.createFunction(file, "callee", "callee", file, 1, signature, 1,
      DINode::FlagPrototyped, DISubprogram::SPFlagDefinition);
  function->setSubprogram(scope);
  SmallVector<Metadata *, 4> annotations;
  for (const auto &tag : tags) annotations.push_back(MDTuple::get(context, {
      MDString::get(context, "btf_decl_tag"), MDString::get(context, tag)}));
  auto *variable = debug.createParameterVariable(scope, "p", 1, file, 1, pointer,
      true, DINode::FlagZero, debug.getOrCreateArray(annotations));
  debug.insertDbgValueIntrinsic(function->getArg(0), variable, debug.createExpression(),
      DILocation::get(context, 1, 1, scope), entry->getTerminator());
  debug.finalize();
  unsigned before = entry->size();
  unsigned count = ebpfos::describeImageNonnullArguments(module, supported);
  if (count != unsigned(add) || entry->size() != before ||
      function->getArg(0)->hasNonNullAttr() || verifyModule(module, &errs())) std::exit(1);
  if (add) tags.insert("arg:nonnull");
  for (DINode *node : scope->getRetainedNodes()) {
    auto *argument = dyn_cast<DILocalVariable>(node);
    if (!argument) continue;
    std::set<std::string> actual;
    if (auto *array = argument->getAnnotations().get())
      for (const MDOperand &operand : array->operands())
        actual.insert(cast<MDString>(cast<MDNode>(operand.get())->getOperand(1))->getString().str());
    if (actual != tags) std::exit(2);
  }
  if (ebpfos::describeImageNonnullArguments(module, supported)) std::exit(3);
  ++cases;
}
int main() {
  control("fixed", {}, false, true);
  control("untrusted old", {"arg:untrusted"}, false, false);
  control("untrusted checked", {"arg:untrusted"}, true, true);
  control("bounded readonly", {"arg:sz:1", "arg:readonly"}, true, true);
  control("nullable", {"arg:nullable"}, true, false);
  control("trusted", {"arg:trusted"}, true, false);
  control("existing", {"arg:nonnull"}, true, false);
  control("address", {"arg:address"}, true, false);
  control("context", {"arg:ctx"}, true, false);
  control("arena", {"arg:arena"}, true, false);
  control("unknown role", {"arg:other"}, true, false);
  control("private", {}, true, false, true);
  control("unused", {}, true, false, false, true);
  control("retained source", {}, true, true, false, false, true);
  control("retained untrusted", {"arg:untrusted"}, true, true, false, false, true);
  std::printf("IMAGE_NONNULL_CONTRACTS cases=%u instructions_preserved=1 contracts_preserved=1\n", cases);
}
