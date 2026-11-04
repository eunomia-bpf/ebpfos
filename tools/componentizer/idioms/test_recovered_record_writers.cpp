// SPDX-License-Identifier: GPL-2.0-only
#include "writer_argument_contracts.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include <cstdlib>
using namespace llvm;
static unsigned controls;
static void check(StringRef mode, unsigned expected) {
 LLVMContext context;Module module(mode,context);
 module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
 module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
 auto *ptr=PointerType::get(context,mode=="foreign-ir"?1:0);auto *word=Type::getInt64Ty(context);
 auto *fn=Function::Create(FunctionType::get(word,{ptr,word},false),
     mode=="local" ? GlobalValue::InternalLinkage:GlobalValue::ExternalLinkage,"writer",module);
 auto *entry=BasicBlock::Create(context,"entry",fn);IRBuilder<> ir(entry);
 Value *p=fn->getArg(0),*view=p;
 if(mode=="offset")view=ir.CreateGEP(ir.getInt8Ty(),p,ir.getInt64(8));
 if(mode=="optional" || mode=="null-test") {
  auto *body=BasicBlock::Create(context,"body",fn),*done=BasicBlock::Create(context,"done",fn);
  Value *condition=mode=="optional" ? ir.CreateICmpNE(fn->getArg(1),ir.getInt64(0)):
      ir.CreateICmpNE(p,ConstantPointerNull::get(ptr));
  ir.CreateCondBr(condition,body,done);ir.SetInsertPoint(done);ir.CreateRet(ir.getInt64(0));ir.SetInsertPoint(body);
 }
 Value *slot=ir.CreateGEP(ir.getInt8Ty(),p,ir.getInt64(mode=="out-of-bounds"?16:8));
 if(mode=="read-only")ir.CreateLoad(word,slot);
 else {
  auto *store=ir.CreateStore(fn->getArg(1),slot);
  if(mode=="volatile")store->setVolatile(true);
 }
 if(mode=="self-link")ir.CreateStore(p,p);
 if(mode=="null-slot" || mode=="qualified-member")ir.CreateStore(ConstantPointerNull::get(ptr),p);
 if(mode=="external-pointer") {
  auto *external=new GlobalVariable(module,word,false,GlobalValue::ExternalLinkage,nullptr,"external");
  ir.CreateStore(external,p);
 }
 if(mode=="partial-pointer")ir.CreateStore(ir.getInt32(0),p);
 if(mode=="atomic-pointer") {auto *store=ir.CreateStore(ConstantPointerNull::get(ptr),p);store->setAtomic(AtomicOrdering::Release);}
 if(mode=="pointee-read" || mode=="pointee-write") {auto *next=ir.CreateLoad(ptr,p);if(mode=="pointee-write")ir.CreateStore(ir.getInt64(1),next);else ir.CreateLoad(word,next);}
 if(mode=="escape") {
  auto *out=new GlobalVariable(module,ptr,false,GlobalValue::ExternalLinkage,nullptr,"escape");ir.CreateStore(p,out);
 }
 if(mode=="unknown-call")ir.CreateCall(module.getOrInsertFunction("unknown",ir.getVoidTy(),ptr),{p});
 ir.CreateRet(ir.getInt64(0));
 DIBuilder debug(module);auto *file=debug.createFile("constructor.c",".");
 debug.createCompileUnit(dwarf::DW_LANG_C,file,"test",false,"",0);
 auto *number=debug.createBasicType("word",64,dwarf::DW_ATE_unsigned);
 DIType *voidType=nullptr;
 if(mode=="source-const")voidType=debug.createQualifiedType(dwarf::DW_TAG_const_type,nullptr);
 auto *source=debug.createPointerType(voidType,64,0,mode=="foreign-source"?std::optional<unsigned>(1):std::nullopt);
 auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({number,source,number}));
 auto *scope=debug.createFunction(file,"writer","writer",file,1,signature,1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);fn->setSubprogram(scope);
 SmallVector<Metadata *,1> tags;
 if(mode=="explicit")tags.push_back(MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:nonnull")}));
 auto *parameter=debug.createParameterVariable(scope,"p",1,file,1,source,true,DINode::FlagZero,debug.getOrCreateArray(tags));
 auto *location=DILocation::get(context,1,1,scope);
 debug.insertDbgValueIntrinsic(p,parameter,debug.createExpression(),location,entry->getTerminator());
 auto makeRecord=[&](StringRef name) {
  auto *record=debug.createStructType(file,name,file,1,128,64,DINode::FlagZero,nullptr,debug.getOrCreateArray({}));
  DIType *link=debug.createPointerType(number,64);
  if(mode=="qualified-member")link=debug.createQualifiedType(dwarf::DW_TAG_const_type,link);
  auto *a=debug.createMemberType(record,"next",file,1,64,64,0,DINode::FlagZero,link);
  auto *b=debug.createMemberType(record,"value",file,1,64,64,64,DINode::FlagZero,number);
  record->replaceElements(debug.getOrCreateArray({a,b}));return record;
 };
 auto *record=makeRecord("record");DIType *viewType=record;
 if(mode=="const-view")viewType=debug.createQualifiedType(dwarf::DW_TAG_const_type,record);
 auto *recordPointer=debug.createPointerType(viewType,64,0,mode=="foreign-view"?std::optional<unsigned>(1):std::nullopt);
 if(mode!="missing-view") {
  auto *variable=debug.createAutoVariable(scope,"object",file,1,recordPointer,true);
  debug.insertDbgValueIntrinsic(view,variable,debug.createExpression(),location,entry->getTerminator());
 }
 if(mode=="conflict" || mode=="same-view") {
  auto *other=mode=="conflict"?makeRecord("other"):record;
  auto *variable=debug.createAutoVariable(scope,"other",file,1,debug.createPointerType(other,64),true);
  debug.insertDbgValueIntrinsic(p,variable,debug.createExpression(),location,entry->getTerminator());
 }
 debug.finalize();
 SmallVector<Instruction *,16> before;for(Instruction &i:instructions(fn))before.push_back(&i);
 unsigned changed=ebpfos::describeRecoveredRecordWriterParameters(*fn);
 auto attr=fn->getAttributes().getParamAttr(0,"ebpfos.byte.writer.extent");unsigned extent=0;
 if(attr.isStringAttribute())attr.getValueAsString().getAsInteger(10,extent);
 if(changed!=unsigned(expected!=0) || extent!=expected || verifyModule(module,&errs()) || fn->getArg(0)->hasNonNullAttr()) {
  errs()<<"FAILED "<<mode<<" changed="<<changed<<" extent="<<extent<<'\n';std::exit(1);
 }
 unsigned index=0;for(Instruction &i:instructions(fn))if(index>=before.size() || before[index++]!=&i)std::exit(2);
 if(index!=before.size() || ebpfos::describeRecoveredRecordWriterParameters(*fn))std::exit(3);
 if(changed) {
  auto *logical=fn->getMetadata("ebpfos.source.value-abi");
  if(!logical || logical->getOperand(0)!=signature || !ebpfos::checkedNonnullArgument(*fn->getArg(0)))std::exit(4);
 }
 outs()<<mode<<','<<extent<<",pass\n";++controls;
}
int main() {
 for(StringRef mode:{"scalar","self-link","null-slot","volatile","same-view"})check(mode,16);
 for(StringRef mode:{"pointee-read","optional","null-test","offset","missing-view","const-view","source-const","qualified-member","conflict","out-of-bounds","read-only","external-pointer","partial-pointer","atomic-pointer","pointee-write","escape","unknown-call","explicit","local","foreign-source","foreign-view","foreign-ir"})check(mode,0);
 errs()<<"RECOVERED_RECORD_WRITERS controls="<<controls<<" instructions_unchanged=1 logical_source_unchanged=1 no_llvm_nonnull=1 idempotent=1\n";
}
