// SPDX-License-Identifier: GPL-2.0-only
#include "writer_argument_contracts.h"
#include "../plan/koperation_emitter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include <cstdlib>
#include <cstdio>
using namespace llvm;
static unsigned cases;
static void control(StringRef mode,unsigned expected) {
  LLVMContext context;Module module(mode,context);
  module.setDataLayout("e-p:64:64-p1:64:64-i64:64-n8:16:32:64-S128");
  module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
  auto *ptr=PointerType::get(context,mode=="foreign-ir" ? 1:0);
  auto *fn=Function::Create(FunctionType::get(Type::getInt64Ty(context),{ptr,Type::getInt1Ty(context)},false),
      mode=="local" ? GlobalValue::InternalLinkage:GlobalValue::ExternalLinkage,"read",module);
  auto *entry=BasicBlock::Create(context,"entry",fn);
  IRBuilder<> values(entry);Value *address=fn->getArg(0);
  if(mode=="optional" || mode=="null-check") {
    auto *read=BasicBlock::Create(context,"read",fn),*done=BasicBlock::Create(context,"done",fn);
    Value *condition=mode=="optional" ? fn->getArg(1):values.CreateICmpNE(address,ConstantPointerNull::get(ptr));
    values.CreateCondBr(condition,read,done);values.SetInsertPoint(done);values.CreateRet(values.getInt64(0));values.SetInsertPoint(read);
  }
  if(mode=="offset")address=values.CreateGEP(values.getInt8Ty(),address,values.getInt64(16));
  if(mode=="negative")address=values.CreateGEP(values.getInt8Ty(),address,values.getInt64(-1));
  if(mode=="unknown-index")address=values.CreateGEP(values.getInt8Ty(),address,values.CreateZExt(fn->getArg(1),values.getInt64Ty()));
  Value *result;
  if(mode=="ordinary")result=values.CreateLoad(values.getInt64Ty(),address);
  else {
    result=koperation_data::emitKoperation(values,7,7,{address},64,false,8,mode=="write-operation");
    auto *call=cast<CallInst>(cast<ExtractValueInst>(result)->getAggregateOperand());
    if(mode=="missing-function") {call->setMetadata("ebpfos.koperation.func",nullptr);call->removeFnAttr("ebpfos.koperation.func");}
    if(mode=="conflicting-function")call->addFnAttr(Attribute::get(context,"ebpfos.koperation.func","9"));
    if(mode=="missing-footprint")call->setMetadata("ebpfos.koperation.memory",nullptr);
    if(mode=="wrong-slot")ebpfos::describeKoperationMemory(*call,1,8,false);
    if(mode=="wrong-width")ebpfos::describeKoperationMemory(*call,0,3,false);
  }
  if(mode=="pointer-load")values.CreateLoad(PointerType::getUnqual(context),fn->getArg(0));
  if(mode=="store")values.CreateStore(values.getInt64(1),fn->getArg(0));
  if(mode=="numeric-return")result=values.CreatePtrToInt(fn->getArg(0),values.getInt64Ty());
  if(mode=="unknown-call") {
    auto callee=module.getOrInsertFunction("opaque",FunctionType::get(values.getVoidTy(),{ptr},false));values.CreateCall(callee,{fn->getArg(0)});
  }
  if(mode=="tail-read") {
    auto *tail=values.CreateGEP(values.getInt8Ty(),fn->getArg(0),values.getInt64(15));
    result=values.CreateXor(result,values.CreateZExt(values.CreateLoad(values.getInt8Ty(),tail),values.getInt64Ty()));
  }
  values.CreateRet(result);
  DIBuilder debug(module);auto *file=debug.createFile("instruction-reader.c",".");
  debug.createCompileUnit(dwarf::DW_LANG_C,file,"test",false,"",0);
  DIType *byte=debug.createBasicType("unsigned char",8,dwarf::DW_ATE_unsigned_char);
  if(mode=="const")byte=debug.createQualifiedType(dwarf::DW_TAG_const_type,byte);
  if(mode=="pointer-slot")byte=debug.createPointerType(byte,64);
  auto *source=debug.createPointerType(byte,64,0,mode=="foreign-source" ? std::optional<unsigned>(1):std::nullopt);
  auto *word=debug.createBasicType("word",64,dwarf::DW_ATE_unsigned);
  auto *boolean=debug.createBasicType("bool",8,dwarf::DW_ATE_boolean);
  auto *type=debug.createSubroutineType(debug.getOrCreateTypeArray({word,source,boolean}));
  auto *scope=debug.createFunction(file,"read","read",file,1,type,1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
  fn->setSubprogram(scope);
  SmallVector<Metadata *,1> tags;
  if(mode=="annotated")tags.push_back(MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:untrusted")}));
  auto *variable=debug.createParameterVariable(scope,"p",1,file,1,source,true,DINode::FlagZero,debug.getOrCreateArray(tags));
  debug.insertDbgValueIntrinsic(fn->getArg(0),variable,debug.createExpression(),DILocation::get(context,1,1,scope),entry->getTerminator());debug.finalize();
  unsigned before=0;for(Instruction &i:instructions(fn))++before;
  unsigned changed=ebpfos::describeInstructionReaderParameters(*fn);
  auto attr=fn->getAttributes().getParamAttr(0,"ebpfos.instruction.reader.extent");
  unsigned extent=0;if(attr.isStringAttribute())attr.getValueAsString().getAsInteger(10,extent);
  unsigned after=0;for(Instruction &i:instructions(fn))++after;
  if(changed!=unsigned(expected!=0) || extent!=expected || before!=after || fn->getArg(0)->hasNonNullAttr() || verifyModule(module,&errs()) || ebpfos::describeInstructionReaderParameters(*fn)) {
    errs()<<"instruction reader mismatch "<<mode<<" extent="<<extent<<" changed="<<changed<<'\n';std::exit(1);
  }
  ++cases;
}
int main() {
  control("base",8);control("offset",24);control("tail-read",16);
  for(const char *mode:{"ordinary","optional","null-check","negative","unknown-index","pointer-load","store","numeric-return","unknown-call","const","pointer-slot","foreign-ir","foreign-source","annotated","local","write-operation","missing-function","conflicting-function","missing-footprint","wrong-slot","wrong-width"})control(mode,0);
  std::printf("instruction reader controls passed: %u\n",cases);
}
