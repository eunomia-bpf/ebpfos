// SPDX-License-Identifier: GPL-2.0-only
// Inspect an actual retained unit and make nonmatching compiler fixtures.
#include "../plan/koperation_result.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include <set>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=6)return 2;
 LLVMContext context;SMDiagnostic diagnostic;
 auto before=parseIRFile(argv[2],diagnostic,context);if(!before)return 3;
 auto *function=before->getFunction(argv[4]);if(!function)return 4;
 CallInst *source=nullptr;unsigned stores=0;
 for(auto &instruction:instructions(function)) {
  stores+=isa<StoreInst>(instruction);
  if(ebpfos::existingKoperationMetadata(instruction,"ebpfos.koperation.percpu-rmw")) {
   if(source)return 5;source=cast<CallInst>(&instruction);
  }
 }
 if(!source)return 6;
 auto *gep=cast<GetElementPtrInst>(source->getArgOperand(0));
 auto *root=cast<GlobalVariable>(gep->getPointerOperand());
 StringRef mode=argv[1];
 if(mode!="inspect") {
  if(mode=="private")root->setSection(".bss");
  else if(mode=="wide")cast<BinaryOperator>(gep->getOperand(1))->setOperand(0,source->getArgOperand(1));
  else if(mode=="tied")ExtractValueInst::Create(source,{1},"observed.output",source->getNextNode());
  else if(mode=="witness")source->setMetadata("ebpfos.koperation.percpu-source",MDNode::get(context,{
      ValueAsMetadata::get(root),ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(context),0))}));
  else if(mode=="index32")before->setDataLayout("e-m:e-p:64:64:64:32-i64:64-i128:128-n32:64-S128");
  else return 7;
  std::error_code error;raw_fd_ostream output(argv[3],error,sys::fs::OF_None);if(error)return 8;
  WriteBitcodeToFile(*before,output);return 0;
 }
 auto after=parseIRFile(argv[3],diagnostic,context);if(!after)return 9;
 auto *lowered=after->getFunction(argv[4]);if(!lowered)return 10;
 unsigned count=0;if(StringRef(argv[5]).getAsInteger(10,count)||!count)return 11;
 auto *assembly=cast<InlineAsm>(source->getCalledOperand());
 auto payload=*ebpfos::koperationPayload(*source);
 auto *originalAmount=cast<Argument>(source->getArgOperand(1));
 auto *index=cast<CastInst>(cast<BinaryOperator>(gep->getOperand(1))->getOperand(0));
 auto *indexArgument=cast<Argument>(index->getOperand(0));
 std::set<uint64_t> offsets,cases;unsigned operations=0,newStores=0,dispatches=0;
 for(auto &instruction:instructions(lowered)) {
  newStores+=isa<StoreInst>(instruction);
  if(auto *branch=dyn_cast<SwitchInst>(&instruction)) {
   ++dispatches;
   auto *extended=dyn_cast<CastInst>(branch->getCondition());
   auto *argument=extended?dyn_cast<Argument>(extended->getOperand(0)):nullptr;
   if(!argument||extended->getOpcode()!=index->getOpcode()||
      argument->getArgNo()!=indexArgument->getArgNo())return 12;
   for(auto arm:branch->cases())cases.insert(arm.getCaseValue()->getZExtValue());
  }
  if(!ebpfos::existingKoperationMetadata(instruction,"ebpfos.koperation.percpu-rmw"))continue;
  ++operations;auto *call=cast<CallInst>(&instruction);auto *native=cast<InlineAsm>(call->getCalledOperand());
  if(ebpfos::koperationFunction(*call)!=ebpfos::koperationFunction(*source)||
     call->getFunctionType()!=source->getFunctionType()||
     native->getConstraintString()!=assembly->getConstraintString()||
     native->hasSideEffects()!=assembly->hasSideEffects())return 13;
  auto *amount=dyn_cast<Argument>(call->getArgOperand(1));
  auto *templateRoot=dyn_cast<GlobalVariable>(call->getArgOperand(0));
  if(!amount||amount->getArgNo()!=originalAmount->getArgNo()||
     !templateRoot||templateRoot->getName()!=root->getName())return 14;
  auto encoded=ebpfos::koperationPayload(*call);
  if(!encoded||(*encoded&~uint64_t(0xffffff))!=(payload&~uint64_t(0xffffff)))return 15;
  auto *record=ebpfos::existingKoperationMetadata(*call,"ebpfos.koperation.percpu-rmw");
  auto *width=mdconst::dyn_extract<ConstantInt>(record->getOperand(0));
  auto *offset=mdconst::dyn_extract<ConstantInt>(record->getOperand(1));
  if(!width||!width->equalsInt(64)||!offset||offset->getZExtValue()!=(*encoded&0xffffff))return 16;
  offsets.insert(*encoded-payload);
 }
 if(operations!=count||dispatches!=1||cases.size()!=count||offsets.size()!=count||stores!=newStores)return 17;
 for(unsigned n=0;n<count;++n)if(!cases.count(n)||!offsets.count(n*8))return 18;
 outs()<<"original store count, operation, amount, flags, register ABI, template and all cases preserved\n";
 return 0;
}
