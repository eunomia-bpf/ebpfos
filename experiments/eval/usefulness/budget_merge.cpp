// SPDX-License-Identifier: GPL-2.0-only
// Insert a C-compiled policy condition in the retained original function.
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Linker/Linker.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/SourceMgr.h>
#include "../../../tools/componentizer/idioms/checked_pointer_reads.h"
#include "../../../tools/componentizer/idioms/read_loads.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=4)return 2;LLVMContext context;SMDiagnostic error;
 auto module=parseIRFile(argv[1],error,context),policy=parseIRFile(argv[2],error,context);
 if(!module||!policy){error.print(argv[0],errs());return 3;}
 if(Linker::linkModules(*module,std::move(policy)))return 4;
 auto *function=module->getFunction("is_mergeable_anon_vma");
 auto *guard=module->getFunction("ev_merge_budget_ok");
 if(!function||!guard||guard->arg_size()!=1)return 5;
 SmallVector<LoadInst*,8> reads;
 if(!ebpfos::readGraphSourceArgument(*guard->getArg(0))||
    !ebpfos::chainReads(*guard->getArg(0),*guard,reads,false,true))return 6;
 SmallPtrSet<LoadInst*,8> selected;
 selected.insert(reads.begin(),reads.end());
 outs()<<"source_pointer_reads,"<<reads.size()<<'\n';
 ebpfos::outlineReadLoads(*module,selected);
 SmallVector<ICmpInst*,4> matches;
 for(auto &block:*function)for(auto &instruction:block)
  if(auto *cmp=dyn_cast<ICmpInst>(&instruction))
   if(cmp->getPredicate()==CmpInst::ICMP_EQ&&isa<IntToPtrInst>(cmp->getOperand(0))&&isa<IntToPtrInst>(cmp->getOperand(1))&&
      cast<Instruction>(cmp->getOperand(0))->getParent()==cast<Instruction>(cmp->getOperand(1))->getParent())matches.push_back(cmp);
 if(matches.size()!=1)return 7;
 auto *comparison=matches.front();auto *left=cast<Instruction>(comparison->getOperand(0));
 auto *right=cast<Instruction>(comparison->getOperand(1));auto *block=left->getParent();
 // The source vmg pointer may have moved into a scalar transport packet.
 // Recover its actual typed GEP base rather than assuming native argument 0.
 Value *vmg=nullptr;
 for(auto &bb:*function)for(auto &instruction:bb)
  if(auto *gep=dyn_cast<GetElementPtrInst>(&instruction))
   if(auto *type=dyn_cast<StructType>(gep->getSourceElementType()))
    if(type->hasName()&&type->getName()=="struct.vma_merge_struct"){
     if(vmg&&vmg!=gep->getPointerOperand())return 10;
     vmg=gep->getPointerOperand();
    }
 if(!vmg||!vmg->getType()->isPointerTy())return 11;
 auto *original=block->splitBasicBlock(block->getTerminator(),"merge.original");
 block->getTerminator()->eraseFromParent();
 auto *budget=BasicBlock::Create(context,"merge.budget",function,original);
 auto *defer=BasicBlock::Create(context,"merge.defer",function,original);
 IRBuilder<> result(defer);result.CreateRet(result.getFalse());
 IRBuilder<> condition(block);condition.SetCurrentDebugLocation(comparison->getDebugLoc());
 auto *equal=condition.CreateICmpEQ(left,right);
 condition.CreateCondBr(condition.CreateAnd(equal,condition.CreateIsNotNull(left)),budget,original);
 IRBuilder<> check(budget);check.SetCurrentDebugLocation(comparison->getDebugLoc());
 auto *allowed=check.CreateCall(guard,{vmg});
 check.CreateCondBr(check.CreateICmpNE(allowed,check.getInt32(0)),defer,original);
 if(verifyModule(*module,&errs()))return 8;
 std::error_code ec;raw_fd_ostream output(argv[3],ec,sys::fs::OF_None);
 if(ec)return 9;WriteBitcodeToFile(*module,output);return 0;
}
