// SPDX-License-Identifier: GPL-2.0-only
// Isolate original one-object kernel computations for word/record differential
// execution. This private bounded fixture supplies no nominal entry evidence.
#include "../idioms/image_nonnull_arguments.h"
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/DIBuilder.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
using namespace llvm;
int main(int argc,char **argv) {
 bool record=argc==6 && StringRef(argv[5])=="--record";
 if(argc!=5 && !record)return 2;
 LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);
 if(!m){error.print(argv[0],errs());return 3;}
 auto *f=m->getFunction(argv[2]);
 if(!f || f->isDeclaration() || f->arg_size()!=1 || !f->getArg(0)->getType()->isPointerTy() ||
     !f->getReturnType()->isVoidTy() || !f->getSubprogram())return 4;
 auto *source=dyn_cast<DIDerivedType>(f->getSubprogram()->getType()->getTypeArray()[1]);
 uint64_t extent=source && source->getBaseType() ? source->getBaseType()->getSizeInBits()/8:0;
 if(!extent || (record && extent>64))return 5;
 int64_t offset=-1;
 if(!record)for(Instruction &i:instructions(f))if(auto *load=dyn_cast<LoadInst>(&i)) {
  if(!load->getType()->isIntegerTy(64))return 6;
  int64_t next=0;
  if(GetPointerBaseWithConstantOffset(load->getPointerOperand(),next,m->getDataLayout())!=f->getArg(0) ||
      next<0 || uint64_t(next)+8>extent || (offset>=0 && next!=offset))return 7;
  offset=next;
 }
 if(!record && offset<0)return 8;
 auto *word=Type::getInt64Ty(c);auto *ptr=PointerType::get(c,0);
 auto *bytes=ArrayType::get(Type::getInt8Ty(c),64);auto *state=StructType::get(c,{word,bytes,word});
 auto *io=new GlobalVariable(*m,state,false,GlobalValue::ExternalLinkage,Constant::getNullValue(state),"io");io->setSection(".bss.wkio");io->setAlignment(Align(8));
 auto *objectType=ArrayType::get(Type::getInt8Ty(c),extent);
 auto *object=new GlobalVariable(*m,objectType,false,GlobalValue::InternalLinkage,Constant::getNullValue(objectType),"fixture_object");object->setAlignment(Align(8));
 auto *packet=Function::Create(FunctionType::get(Type::getInt32Ty(c),{ptr},false),GlobalValue::ExternalLinkage,"packet",*m);
 packet->setSection("socket");DIBuilder debug(*m,true);auto *file=debug.createFile("original-object-fixture",".");auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C,file,"original object fixture",false,"",0);
 auto *scope=debug.createFunction(file,"packet","packet",file,1,debug.createSubroutineType(debug.getOrCreateTypeArray({debug.createBasicType("int",32,dwarf::DW_ATE_signed),debug.createPointerType(nullptr,64)})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);scope->replaceUnit(unit);packet->setSubprogram(scope);
 IRBuilder<> b(BasicBlock::Create(c,"entry",packet));b.SetCurrentDebugLocation(DILocation::get(c,1,0,scope));
 auto *input=b.CreateLoad(word,b.CreateStructGEP(state,io,0));auto *output=b.CreateStructGEP(state,io,1);b.CreateMemSet(output,b.getInt8(0),64,Align(8));
 if(record) {
  // The same complete source allocation and byte inputs feed both targets.
  // Initialization tests need arbitrary representations, not valid pointees.
  for(uint64_t i=0;i<extent;++i) {
   auto *bits=b.CreateXor(b.CreateLShr(input,b.getInt64((i%8)*8)),b.getInt64(i*37+11));
   b.CreateStore(b.CreateTrunc(bits,Type::getInt8Ty(c)),b.CreateInBoundsGEP(Type::getInt8Ty(c),object,b.getInt64(i)));
  }
  b.CreateCall(f,{object});b.CreateMemCpy(output,Align(8),object,Align(8),extent);
  b.CreateStore(b.getInt64(extent),b.CreateStructGEP(state,io,2));
 } else {
  auto *field=b.CreateInBoundsGEP(Type::getInt8Ty(c),object,b.getInt64(offset));b.CreateAlignedStore(input,field,Align(8));
  b.CreateCall(f,{object});auto *result=b.CreateAlignedLoad(word,field,Align(8));b.CreateAlignedStore(input,output,Align(8));b.CreateAlignedStore(result,b.CreateInBoundsGEP(Type::getInt8Ty(c),output,b.getInt64(8)),Align(8));b.CreateStore(result,b.CreateStructGEP(state,io,2));
 }
 b.CreateRet(b.getInt32(0));debug.finalize();
 auto write=[&](const char *path){std::error_code ec;raw_fd_ostream out(path,ec);if(ec)return false;if(verifyModule(*m,&errs()))return false;WriteBitcodeToFile(*m,out);return true;};
 if(!write(argv[3]))return 9;
 m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 if(!write(argv[4]))return 10;
 outs()<<"source_object_bytes="<<extent<<" word_offset="<<offset<<'\n';
}
