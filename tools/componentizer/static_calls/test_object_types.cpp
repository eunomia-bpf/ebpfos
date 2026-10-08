// SPDX-License-Identifier: GPL-2.0-only
// Source-type controls using the existing indirect-call test image.
#include "pass.cpp"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
  if(argc!=3)return 2;
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[1],diagnostic,context);if(!module)return 2;
  Analysis source(*module,argv[2],false);
  auto *add=module->getNamedGlobal("add_operations"),*other=module->getNamedGlobal("xor_operations");
  auto *unrelated=module->getNamedGlobal("unrelated");
  if(!add || !other || !unrelated)return 2;
  unsigned expected=source.objectType(add);
  if(!expected || expected!=source.objectType(other) || expected==source.objectType(unrelated))return 1;
  auto *function=Function::Create(FunctionType::get(Type::getVoidTy(context),{Type::getInt1Ty(context)},false),
    GlobalValue::InternalLinkage,"object_type_controls",*module);
  auto *entry=BasicBlock::Create(context,"entry",function);
  auto *loop=BasicBlock::Create(context,"loop",function);
  auto *exit=BasicBlock::Create(context,"exit",function);
  IRBuilder<> builder(entry);auto *condition=function->getArg(0);
  auto *same=builder.CreateSelect(condition,add,other);
  auto *different=builder.CreateSelect(condition,add,unrelated);
  auto *erased=builder.CreateSelect(condition,add,UndefValue::get(add->getType()));
  auto *nullable=builder.CreateSelect(condition,add,ConstantPointerNull::get(cast<PointerType>(add->getType())));
  auto *frozen=builder.CreateFreeze(same);
  builder.CreateBr(loop);builder.SetInsertPoint(loop);
  auto *seeded=builder.CreatePHI(add->getType(),2);
  seeded->addIncoming(add,entry);seeded->addIncoming(seeded,loop);
  auto *seedless=builder.CreatePHI(add->getType(),2);
  seedless->addIncoming(UndefValue::get(add->getType()),entry);seedless->addIncoming(seedless,loop);
  builder.CreateCondBr(condition,loop,exit);builder.SetInsertPoint(exit);builder.CreateRetVoid();
  if(verifyModule(*module,&errs()))return 1;
  if(source.objectType(same)!=expected || source.objectType(frozen)!=expected ||
     source.objectType(seeded)!=expected || source.objectType(seedless) ||
     source.objectType(different) || source.objectType(erased) || source.objectType(nullable))return 1;
  // Equal LLVM storage is insufficient to merge nominal source records.
  if(add->getValueType()!=unrelated->getValueType()) {
    const auto &layout=module->getDataLayout();
    if(layout.getTypeAllocSize(add->getValueType())!=layout.getTypeAllocSize(unrelated->getValueType()))return 1;
  }
  outs()<<"Nominal pointer merges, loop seeds, unknown/NULL and distinct-record refusals: pass\n";
}
