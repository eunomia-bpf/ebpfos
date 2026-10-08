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
  auto *links=module->getNamedGlobal("link_seed"),*changing=module->getNamedGlobal("changing_seed");
  if(!links || !changing)return 2;
  auto *loaded=builder.CreatePHI(links->getType(),2);
  auto *mismatched=builder.CreatePHI(changing->getType(),2);
  auto *next=builder.CreateLoad(links->getType(),builder.CreateStructGEP(links->getValueType(),loaded,0));
  loaded->addIncoming(links,entry);loaded->addIncoming(next,loop);
  auto *changed=builder.CreateLoad(changing->getType(),builder.CreateStructGEP(changing->getValueType(),mismatched,0));
  mismatched->addIncoming(changing,entry);mismatched->addIncoming(changed,loop);
  builder.CreateCondBr(condition,loop,exit);builder.SetInsertPoint(exit);builder.CreateRetVoid();
  if(verifyModule(*module,&errs()))return 1;
  errs()<<"object_types expected="<<expected<<" same="<<source.objectType(same)
        <<" frozen="<<source.objectType(frozen)<<" seeded="<<source.objectType(seeded)
        <<" seedless="<<source.objectType(seedless)<<" different="<<source.objectType(different)
        <<" erased="<<source.objectType(erased)<<" nullable="<<source.objectType(nullable)
        <<" links="<<source.objectType(links)<<" loaded="<<source.objectType(loaded)
        <<" mismatched="<<source.objectType(mismatched)<<'\n';
  if(source.objectType(same)!=expected || source.objectType(frozen)!=expected ||
     source.objectType(seeded)!=expected || source.objectType(seedless) ||
     source.objectType(different) || source.objectType(erased) || source.objectType(nullable))return 1;
  if(!source.objectType(links) || source.objectType(loaded)!=source.objectType(links) ||
     source.objectType(mismatched))return 1;
  auto *reader=module->getFunction("linked_reader");auto *otherView=module->getNamedGlobal("other_linked_pointer");
  if(!reader || !otherView)return 2;
  LoadInst *method=nullptr;
  for(auto &instruction:instructions(reader))if(auto *call=dyn_cast<CallBase>(&instruction))
    if(!call->isInlineAsm() && !::function(call->getCalledOperand()))
      method=dyn_cast<LoadInst>(call->getCalledOperand()->stripPointerCasts());
  if(!method || !source.addressField(method->getPointerOperand()).first)return 1;
  SmallVector<DIGlobalVariableExpression *,2> descriptions;otherView->getDebugInfo(descriptions);
  if(descriptions.size()!=1)return 2;
  auto *scope=reader->getSubprogram();DIBuilder debug(*module);
  auto *variable=debug.createAutoVariable(scope,"conflicting_container",scope->getFile(),0,
    descriptions[0]->getVariable()->getType());
  int64_t offset=0;auto *root=GetPointerBaseWithConstantOffset(method->getPointerOperand(),offset,module->getDataLayout());
  debug.insertDbgValueIntrinsic(root,variable,debug.createExpression({dwarf::DW_OP_constu,16,
    dwarf::DW_OP_minus,dwarf::DW_OP_stack_value}),DILocation::get(context,0,0,scope),method);
  debug.finalize();
  Analysis conflicting(*module,argv[2],false);
  if(conflicting.addressField(method->getPointerOperand()).first)return 1;
  // Equal LLVM storage is insufficient to merge nominal source records.
  if(add->getValueType()!=unrelated->getValueType()) {
    const auto &layout=module->getDataLayout();
    if(layout.getTypeAllocSize(add->getValueType())!=layout.getTypeAllocSize(unrelated->getValueType()))return 1;
  }
  outs()<<"Nominal pointer merges, seeded pointer-load loops, unknown/NULL, changed-record and conflicting-view refusals: pass\n";
}
