// SPDX-License-Identifier: GPL-2.0-only
// Generated input maps cannot exempt an original Linux allocation.
#include "../native_set/typed_kernel_globals.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Module.h"
#include <cassert>
using namespace llvm;
int main() {
  LLVMContext context;Module module("storage",context);
  auto *word=Type::getInt64Ty(context);
  auto make=[&](StringRef name) {
    return new GlobalVariable(module,word,false,GlobalValue::InternalLinkage,
        ConstantInt::get(word,0),name);
  };
  auto *input=make("arbitrary_generated_name");
  assert(!ebpfos::isProgramStorage(*input));
  ebpfos::describeProgramStorage(*input);assert(ebpfos::isProgramStorage(*input));
  input->setName("renamed_input");assert(ebpfos::isProgramStorage(*input));
  input->setLinkage(GlobalValue::ExternalLinkage);assert(!ebpfos::isProgramStorage(*input));
  input->setLinkage(GlobalValue::InternalLinkage);input->setInitializer(nullptr);
  assert(!ebpfos::isProgramStorage(*input));
  auto *thread=make("thread");thread->setThreadLocal(true);
  ebpfos::describeProgramStorage(*thread);assert(!ebpfos::isProgramStorage(*thread));
  auto *address=new GlobalVariable(module,word,false,GlobalValue::InternalLinkage,
      ConstantInt::get(word,0),"address",nullptr,GlobalValue::NotThreadLocal,1);
  ebpfos::describeProgramStorage(*address);assert(!ebpfos::isProgramStorage(*address));
  auto *malformed=make("malformed");
  malformed->setMetadata("ebpfos.program.storage",MDNode::get(context,MDString::get(context,"unproved")));
  assert(!ebpfos::isProgramStorage(*malformed));
  auto *source=make("linux_object");ebpfos::describeProgramStorage(*source);
  DIBuilder debug(module);auto *file=debug.createFile("source.c","/");
  auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C,file,"test",false,"",0);
  auto *type=debug.createBasicType("word",64,dwarf::DW_ATE_unsigned);
  auto *description=debug.createGlobalVariableExpression(unit,"linux_object","linux_object",
      file,1,type,true,true);
  source->addDebugInfo(description);debug.finalize();
  assert(!ebpfos::isProgramStorage(*source));
  source->eraseMetadata(LLVMContext::MD_dbg);
  source->setMetadata("ebpfos.source.global.debug",MDNode::get(context,description));
  assert(!ebpfos::isProgramStorage(*source));
  // Exercise the actual publication guard: a marker on a source-backed
  // allocation is still refused; generated names have no special meaning.
  auto *function=Function::Create(FunctionType::get(word,false),
      GlobalValue::ExternalLinkage,"read",module);
  IRBuilder<> builder(BasicBlock::Create(context,"entry",function));
  input->setInitializer(ConstantInt::get(word,0));
  auto *a=builder.CreateLoad(word,input),*b=builder.CreateLoad(word,source);
  builder.CreateRet(builder.CreateAdd(a,b));
  auto failures=ebpfos::native_set::unboundKernelStorage(module);
  assert(failures.size()==1);
  auto *failure=failures.front().getAsObject();
  assert(failure && failure->getString("symbol")=="linux_object");
}
