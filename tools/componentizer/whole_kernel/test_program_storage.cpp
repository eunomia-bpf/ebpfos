// SPDX-License-Identifier: GPL-2.0-only
// Generated input maps cannot exempt an original Linux allocation.
#include "../native_set/native_symbol_relocations.h"
#include "source_native_storage.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Verifier.h"
#include <cassert>
using namespace llvm;
extern "C" { long storage_control_native_object = 23; }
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
  // A private added field precedes its still-defined native owner. Its
  // source key must follow the owner's final native symbol after binding.
  auto *side=new GlobalVariable(module,word,false,GlobalValue::InternalLinkage,
      ConstantInt::get(word,0),"added",source);
  side->setSection(".data.side.source_key.extra");
  side->setMetadata("ebpfos.side.storage",MDNode::get(context,
      {ValueAsMetadata::get(source),MDString::get(context,"extra"),MDString::get(context,"source_key")}));
  // Exercise production emission: a marker cannot make original Linux
  // storage private. Generated caller inputs and their aliases stay private.
  auto *function=Function::Create(FunctionType::get(word,false),
      GlobalValue::ExternalLinkage,"read",module);
  IRBuilder<> builder(BasicBlock::Create(context,"entry",function));
  input->setInitializer(ConstantInt::get(word,0));
  auto *alias=GlobalAlias::create(word,0,GlobalValue::InternalLinkage,"caller_alias",input,&module);
  auto *a=builder.CreateLoad(word,alias),*b=builder.CreateLoad(word,source);
  auto *sideAlias=GlobalAlias::create(word,0,GlobalValue::InternalLinkage,"side_alias",side,&module);
  auto *extra=builder.CreateLoad(word,sideAlias);
  builder.CreateRet(builder.CreateAdd(builder.CreateAdd(a,b),extra));
  auto rows=ebpfos::native_set::importNativeSymbolRelocations(module,nullptr);
  assert(rows.size()==1);
  assert(rows.front().getAsObject()->getString("symbol")=="linux_object");
  assert(!source->hasInitializer() && source->getSection()==".ksyms");
  assert(input->hasInitializer() && input->hasLocalLinkage());
  assert(module.getNamedAlias("caller_alias")==alias);
  assert(side->hasInitializer() && side->hasLocalLinkage());
  assert(side->getSection()==".data.side.linux_object.extra");
  assert(ebpfos::isSideStorage(*side,true));
  assert(module.getNamedAlias("side_alias")==sideAlias);
  assert(!verifyModule(module,&errs()));

  // C visibility does not turn a new source definition into a Native
  // import. The real executable's symbol inventory distinguishes new
  // definitions, existing allocations and declarations with no initializer.
  Module additions("source-additions",context);
  DIBuilder addedDebug(additions);
  auto *addedFile=addedDebug.createFile("added.c","/");
  auto *addedUnit=addedDebug.createCompileUnit(dwarf::DW_LANG_C,addedFile,"test",false,"",0);
  auto *addedType=addedDebug.createBasicType("word",64,dwarf::DW_ATE_unsigned);
  auto added=[&](StringRef name,bool local,bool definition) {
    auto *value=new GlobalVariable(additions,word,false,
        local?GlobalValue::InternalLinkage:GlobalValue::ExternalLinkage,
        definition?ConstantInt::get(word,13):nullptr,name);
    value->addDebugInfo(addedDebug.createGlobalVariableExpression(addedUnit,name,name,
        addedFile,1,addedType,local,definition));
    return value;
  };
  auto *publicCell=added("new_public_cell",false,true);
  auto *privateCell=added("new_private_cell",true,true);
  auto *existingCell=added("storage_control_native_object",false,true);
  auto *declarationCell=added("missing_declaration",false,false);
  auto *readAdded=Function::Create(FunctionType::get(word,false),
      GlobalValue::ExternalLinkage,"read_added",additions);
  IRBuilder<> addedBuilder(BasicBlock::Create(context,"entry",readAdded));
  Value *sum=ConstantInt::get(word,0);
  for(auto *value:{publicCell,privateCell,existingCell,declarationCell})
    sum=addedBuilder.CreateAdd(sum,addedBuilder.CreateLoad(word,value));
  addedBuilder.CreateRet(sum);addedDebug.finalize();
  ebpfos::native_set::importNativeSymbolRelocations(additions,"/proc/self/exe");
  for(auto *value:{publicCell,privateCell}) {
    assert(value->hasInitializer() && value->getMetadata("ebpfos.version.storage"));
    assert(cast<ConstantInt>(value->getInitializer())->getZExtValue()==13);
  }
  for(auto *value:{existingCell,declarationCell})
    assert(!value->hasInitializer() && value->getSection()==".ksyms");
  assert(!verifyModule(additions,&errs()));
  {
    LLVMContext storageContext;
    Module storage("source-owned-state", storageContext);
    storage.setDataLayout("e-p:64:64-i64:64-n32:64-S128");
    auto *state = new GlobalVariable(storage, Type::getInt64Ty(storageContext),
        false, GlobalValue::InternalLinkage,
        ConstantInt::get(Type::getInt64Ty(storageContext), 7), "module_state");
    state->setMetadata("ebpfos.version.storage", MDNode::get(storageContext, {}));
    assert(ebpfos::emitSourceNativeStorage(storage) == 1);
    assert(state->isDeclaration());
    assert(storage.global_size() > 1);
  }
}
