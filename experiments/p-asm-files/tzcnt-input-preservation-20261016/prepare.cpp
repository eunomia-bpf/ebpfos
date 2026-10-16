// SPDX-License-Identifier: GPL-2.0-only
// Scoped diagnostic: recover the intrinsic at already-lowered TZCNT sites so
// the actual before/after product passes can consume identical original IR.
#include "tools/componentizer/plan/koperation_binding.h"
#include "tools/componentizer/plan/koperation_result.h"
#include "tools/componentizer/btf_image.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext context;SMDiagnostic error;
 auto module=parseIRFile(argv[1],error,context);if(!module)return 3;
 bool family=StringRef(argv[4])=="family";
 unsigned id=koperation_data::descriptorId(*module,"tzcnt64");
 if(family) {
  ebpfos::BTF image(argv[3]);if(!image.data)return 4;
  auto ids=image.find(BTF_KIND_FUNC,"bpf_ebpfos_kop_tzcnt64");if(ids.size()!=1)return 5;id=ids[0];
  auto *table=module->getOrInsertNamedMetadata("ebpfos.koperation.bindings");table->clearOperands();
  table->addOperand(MDNode::get(context,{MDString::get(context,"tzcnt64"),ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),id))}));
 }
 if(!id)return 6;SmallVector<CallInst *,8> sites;
 for(auto &f:*module)for(auto &i:instructions(f))if(auto *call=dyn_cast<CallInst>(&i))
  if(family ? call->getCalledFunction() && call->getCalledFunction()->getName()=="count" : ebpfos::koperationFunction(*call)==id)sites.push_back(call);
 for(auto *call:sites) {
  if(call->arg_size()!=1 || !call->getArgOperand(0)->getType()->isIntegerTy(64))return 7;
  SmallVector<ExtractValueInst *,4> extracts;
  if(!family) {
   if(ebpfos::koperationPayload(*call)!=id)return 8;
   for(auto *use:call->users()) {
    auto *extract=dyn_cast<ExtractValueInst>(use);
    if(!extract || extract->getNumIndices()!=1 || *extract->idx_begin()!=0)return 9;
    extracts.push_back(extract);
   }
  }
  IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
  auto *value=builder.CreateIntrinsic(Intrinsic::cttz,{builder.getInt64Ty()},{call->getArgOperand(0),builder.getFalse()});
  if(family)call->replaceAllUsesWith(value);
  else for(auto *extract:extracts){extract->replaceAllUsesWith(value);extract->eraseFromParent();}
  call->eraseFromParent();
 }
 if(verifyModule(*module,&errs()))return 10;std::error_code ec;raw_fd_ostream out(argv[2],ec);if(ec)return 11;
 WriteBitcodeToFile(*module,out);outs()<<"tzcnt_sites="<<sites.size()<<" descriptor="<<id<<'\n';
}
