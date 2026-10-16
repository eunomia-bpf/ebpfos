// SPDX-License-Identifier: GPL-2.0-only
// Mutate the real native guard unit/aggregate, never replacement kernel bodies.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=4)return 2;LLVMContext c;SMDiagnostic error;
 auto m=parseIRFile(argv[1],error,c);if(!m)return 3;
 StringRef mode=argv[2];auto *f=m->getFunction("ebpfos_checked_function");
 auto *index=m->getGlobalVariable("checked_index",true);
 if(!f || !index)return 4;
 if(mode=="initializer")index->setInitializer(ConstantExpr::getIntToPtr(ConstantInt::get(Type::getInt64Ty(c),1),cast<PointerType>(index->getValueType())));
 else if(mode=="readonly")index->setConstant(true);
 else if(mode=="public-initializer")m->getNamedGlobal("ebpfos_checked_native_functions")->setLinkage(GlobalValue::ExternalLinkage);
 else if(mode=="calling-convention")f->setCallingConv(CallingConv::Fast);
 else if(mode=="result-extension") {f->removeRetAttr(Attribute::ZExt);f->addRetAttr(Attribute::SExt);}
 else if(mode=="missing-description")f->getSubprogram()->replaceType(nullptr);
 else if(mode=="source-type") {
  auto *sp=f->getSubprogram();SmallVector<Metadata *> types;
  for(auto *type:sp->getType()->getTypeArray())types.push_back(type);
  DIBuilder debug(*m,true);types[1]=debug.createBasicType("signed long long",64,dwarf::DW_ATE_signed);
  sp->replaceType(debug.createSubroutineType(debug.getOrCreateTypeArray(types)));debug.finalize();
 } else if(mode=="pointer-external") {
  auto *callee=Function::Create(FunctionType::get(Type::getVoidTy(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"unproved_pointer_external",*m);
  IRBuilder<> b(&*f->getEntryBlock().getFirstInsertionPt());b.SetCurrentDebugLocation(DILocation::get(c,1,0,f->getSubprogram()));
  b.CreateCall(callee,{ConstantPointerNull::get(PointerType::getUnqual(c))});
 } else if(mode=="new-state") {
  auto *g=new GlobalVariable(*m,Type::getInt32Ty(c),false,GlobalValue::InternalLinkage,ConstantInt::get(Type::getInt32Ty(c),0),"unproved_new_state");
  IRBuilder<> b(&*f->getEntryBlock().getFirstInsertionPt());b.CreateLoad(Type::getInt32Ty(c),g);
 } else if(mode=="outside-reader") {
  auto *reader=Function::Create(FunctionType::get(Type::getVoidTy(c),false),GlobalValue::ExternalLinkage,"unrefreshed_state_reader",*m);
  IRBuilder<> b(BasicBlock::Create(c,"entry",reader));b.CreateLoad(index->getValueType(),index);b.CreateRetVoid();
 } else if(mode=="storage-escape")new GlobalVariable(*m,index->getType(),true,GlobalValue::PrivateLinkage,index,"unrefreshed_state_address");
 else if(mode=="assembly-escape")m->appendModuleInlineAsm(".pushsection .rodata\n.quad checked_index\n.popsection\n");
 else if(mode=="layout")m->setDataLayout("e-p:32:32");
 else if(mode=="triple")m->setTargetTriple("aarch64-unknown-linux-gnu");
 else return 5;
 if(verifyModule(*m,&errs()))return 6;
 std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 7;WriteBitcodeToFile(*m,out);return 0;
}
