// SPDX-License-Identifier: GPL-2.0-only
// Test fixture: exercise the published context entry's caller-scope metadata.
#include "llvm/IR/Module.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;

int main(int argc, char **argv) {
  if (argc != 4) return 2;
  LLVMContext context;
  SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) return 2;
  auto *entry = module->getFunction("ebpfos_function_entry");
  auto *record = entry ? entry->getMetadata("ebpfos.route.entry") : nullptr;
  if (!record || record->getNumOperands() < 3) return 2;
  SmallVector<Metadata *> fields(record->operands());
  if (StringRef(argv[3]) == "wrong")
    fields[2] = MDString::get(context, "another_source");
  else if (StringRef(argv[3]) == "ordinary") {
    auto *name = dyn_cast<MDString>(fields[2]);
    auto *source = name ? module->getFunction(name->getString()) : nullptr;
    if (!source) return 2;
    auto *caller = Function::Create(source->getFunctionType(),
        GlobalValue::InternalLinkage, "ordinary_caller", *module);
    IRBuilder<> builder(BasicBlock::Create(context, "entry", caller));
    SmallVector<Value *> arguments;
    for (Argument &argument : caller->args()) arguments.push_back(&argument);
    auto *call = builder.CreateCall(source, arguments);
    if (source->getReturnType()->isVoidTy()) builder.CreateRetVoid();
    else builder.CreateRet(call);
  } else if (StringRef(argv[3]) != "matching") return 2;
  entry->setMetadata("ebpfos.route.entry", nullptr);
  entry->setMetadata("ebpfos.route.context.entry", MDNode::get(context, fields));
  std::error_code status;
  raw_fd_ostream output(argv[2], status, sys::fs::OF_None);
  if (status) return 2;
  WriteBitcodeToFile(*module, output);
}
