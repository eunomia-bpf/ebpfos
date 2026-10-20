// SPDX-License-Identifier: GPL-2.0-only
// Call an original record computation on private caller-owned test storage.
#include "../idioms/writable_source_record_arguments.h"
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/DIBuilder.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
using namespace llvm;
int main(int argc,char **argv) {
  bool records=false,addresses=false;unsigned recordArgument=0;
  if(argc<5)return 2;
  for(int i=5;i<argc;++i) {
    StringRef option(argv[i]);
    if(option=="--record-inputs")records=true;
    else if(option=="--address-inputs")addresses=true;
    else if(option.consume_front("--record-argument=")) {
      if(option.getAsInteger(10,recordArgument))return 2;
    } else return 2;
  }
  if(records && (addresses || recordArgument))return 2;
  LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 3;}
  auto *function=module->getFunction(argv[2]);
  if(!function || function->isDeclaration() || function->arg_empty() ||
      function->arg_size()>5 || recordArgument>=function->arg_size() || !function->getSubprogram())return 4;
  auto signature=function->getSubprogram()->getType()->getTypeArray();
  if(signature.size()!=function->arg_size()+1)return 5;
  SmallVector<uint64_t,5> extents(function->arg_size(),0);
  uint64_t extent=0,storage=0;
  if(records && function->arg_size()>4)return 6; // input word4 carries the NULL mask
  for(unsigned i=0;i<function->arg_size();++i) {
    auto *argument=function->getArg(i);
    if(argument->getType()->isPointerTy() && (i==recordArgument || records)) {
      auto *record=i!=recordArgument ? dyn_cast_or_null<DICompositeType>(ebpfos::representationRecord(argument,true)) :
          ebpfos::writableSourceRecordType(*argument,dyn_cast_or_null<DIType>(signature[i+1]));
      uint64_t bytes=record ? record->getSizeInBits()/8 : 0;
      if(!bytes || bytes>1024*1024 || storage>1024*1024-((bytes+7)&~uint64_t(7)))return 6;
      extents[i]=bytes;extent+=bytes;storage+=(bytes+7)&~uint64_t(7);
    } else if(i==recordArgument ||
        (!(argument->getType()->isIntegerTy() && argument->getType()->getIntegerBitWidth()<=64) &&
         !(addresses && ebpfos::argumentPointerRepresentation(*argument))))return 8;
  }
  auto *result=function->getReturnType();
  // Observe the original pointer result only as address bits. This test
  // creates no result pointee capability and never dereferences those bits.
  bool addressResult=result->isPointerTy() && !result->getPointerAddressSpace() &&
      !module->getDataLayout().isNonIntegralPointerType(result) &&
      module->getDataLayout().getPointerSizeInBits(0)==64 &&
      ebpfos::addressRepresentationResult(*function);
  if(!result->isVoidTy() && !addressResult &&
      (!result->isIntegerTy() || result->getIntegerBitWidth()>64))return 7;
  auto *word=Type::getInt64Ty(context);
  auto *bytes=ArrayType::get(Type::getInt8Ty(context),storage);
  auto *state=StructType::get(context,{ArrayType::get(word,5),word,bytes});
  auto *io=new GlobalVariable(*module,state,false,GlobalValue::ExternalLinkage,
      Constant::getNullValue(state),"io");io->setSection(".bss.wkio");io->setAlignment(Align(8));
  auto *packet=Function::Create(FunctionType::get(Type::getInt32Ty(context),
      {PointerType::get(context,0)},false),GlobalValue::ExternalLinkage,"packet",*module);
  packet->setSection("socket");DIBuilder debug(*module,true);
  auto *file=debug.createFile("original-record-writer-fixture",".");
  auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C,file,"original record fixture",false,"",0);
  auto *scope=debug.createFunction(file,"packet","packet",file,1,
      debug.createSubroutineType(debug.getOrCreateTypeArray({
          debug.createBasicType("int",32,dwarf::DW_ATE_signed),debug.createPointerType(nullptr,64)})),
      1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
  scope->replaceUnit(unit);packet->setSubprogram(scope);
  IRBuilder<> builder(BasicBlock::Create(context,"entry",packet));
  builder.SetCurrentDebugLocation(DILocation::get(context,1,0,scope));
  SmallVector<Value *,5> arguments;uint64_t offset=0;
  for(unsigned i=0;i<function->arg_size();++i) {
    if(extents[i]) {
      Value *address=builder.CreateInBoundsGEP(Type::getInt8Ty(context),
          builder.CreateStructGEP(state,io,2),builder.getInt64(offset));
      if(records && i) {
        auto *mask=builder.CreateLoad(word,builder.CreateInBoundsGEP(state,io,
            {builder.getInt32(0),builder.getInt32(0),builder.getInt32(4)}));
        auto *missing=builder.CreateICmpNE(builder.CreateAnd(mask,builder.getInt64(1ULL<<i)),builder.getInt64(0));
        address=builder.CreateSelect(missing,ConstantPointerNull::get(PointerType::get(context,0)),address);
      }
      arguments.push_back(address);offset+=(extents[i]+7)&~uint64_t(7);
    } else {
      auto *address=builder.CreateInBoundsGEP(state,io,{builder.getInt32(0),builder.getInt32(0),builder.getInt32(i)});
      auto *bits=builder.CreateLoad(word,address);
      auto *type=function->getArg(i)->getType();
      arguments.push_back(type->isPointerTy() ? builder.CreateIntToPtr(bits,type) :
          builder.CreateTruncOrBitCast(bits,type));
    }
  }
  auto *call=builder.CreateCall(function,arguments);call->setCallingConv(function->getCallingConv());
  Value *value=result->isVoidTy() ? builder.getInt64(0) :
      addressResult ? builder.CreatePtrToInt(call,word) : builder.CreateZExtOrBitCast(call,word);
  builder.CreateStore(value,builder.CreateStructGEP(state,io,1));builder.CreateRet(builder.getInt32(0));
  debug.finalize();
  auto write=[&](const char *path) {
    std::error_code ec;raw_fd_ostream output(path,ec);
    if(ec || verifyModule(*module,&errs()))return false;
    WriteBitcodeToFile(*module,output);return true;
  };
  if(!write(argv[3]))return 9;
  module->setTargetTriple("bpf");module->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
  if(!write(argv[4]))return 10;
  outs()<<"source_object_bytes="<<extent<<" storage_bytes="<<bytes->getNumElements()<<" object_extents=";
  bool first=true;for(uint64_t bytes:extents)if(bytes){outs()<<(first ? "" : ",")<<bytes;first=false;}
  outs()<<'\n';
}
