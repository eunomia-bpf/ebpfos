// SPDX-License-Identifier: GPL-2.0-only
// Structural controls for the actual scheduler unit; never a loader.
#include "tools/componentizer/plan/koperation_result.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include <set>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc==5) {
  LLVMContext c;SMDiagnostic d;auto input=parseIRFile(argv[2],d,c);if(!input)return 30;
  auto *function=input->getFunction("account_system_index_time");if(!function)return 31;
  if(StringRef(argv[1])=="--private-root")input->getGlobalVariable("__percpu_area")->setSection(".bss");
  else {
   for(auto &i:instructions(function))if(ebpfos::existingKoperationMetadata(i,"ebpfos.koperation.percpu-rmw")) {
    auto *call=cast<CallInst>(&i);
    if(StringRef(argv[1])=="--wide-index")
     cast<BinaryOperator>(cast<GetElementPtrInst>(call->getArgOperand(0))->getOperand(1))->setOperand(0,function->getArg(1));
    else if(StringRef(argv[1])=="--tied-output")ExtractValueInst::Create(call,{1},"tied.output",call->getNextNode());
    else return 32;
   }
  }
  std::error_code error;raw_fd_ostream output(argv[3],error,sys::fs::OF_None);if(error)return 33;
  WriteBitcodeToFile(*input,output);return 0;
 }
 if(argc!=6)return 2;
 LLVMContext context;SMDiagnostic diagnostic;
 auto before=parseIRFile(argv[1],diagnostic,context);if(!before)return 3;
 auto *original=before->getFunction(argv[5]);if(!original)return 4;
 CallInst *source=nullptr;
 for(auto &i:instructions(original))if(ebpfos::existingKoperationMetadata(i,"ebpfos.koperation.percpu-rmw")) {
  if(source)return 5;source=cast<CallInst>(&i);
 }
 if(!source)return 6;
 auto *assembly=cast<InlineAsm>(source->getCalledOperand());
 unsigned descriptor=ebpfos::koperationFunction(*source);
 uint64_t payload=*ebpfos::koperationPayload(*source);
 json::Array results;
 for(unsigned mode=0;mode<3;++mode) {
  auto candidate=parseIRFile(argv[mode+2],diagnostic,context);if(!candidate)return 7;
  auto *function=candidate->getFunction(argv[5]);if(!function)return 8;
  std::set<uint64_t> offsets,cases;unsigned operations=0,stores=0,guards=0;
  for(auto &i:instructions(function)) {
   if(auto *store=dyn_cast<StoreInst>(&i)) {
    ++stores;if(!store->getValueOperand()->getType()->isIntegerTy(64))return 9;
   }
   if(auto *test=dyn_cast<ICmpInst>(&i);mode==0&&test&&test->getPredicate()==CmpInst::ICMP_UGE)
    if(auto *limit=dyn_cast<ConstantInt>(test->getOperand(1));limit&&limit->equalsInt(10))++guards;
   if(auto *branch=dyn_cast<SwitchInst>(&i))for(auto arm:branch->cases())cases.insert(arm.getCaseValue()->getZExtValue());
   if(!ebpfos::existingKoperationMetadata(i,"ebpfos.koperation.percpu-rmw"))continue;
   auto *call=cast<CallInst>(&i);auto *native=cast<InlineAsm>(call->getCalledOperand());++operations;
   if(ebpfos::koperationFunction(i)!=descriptor||call->getFunctionType()!=source->getFunctionType()||
      assembly->getConstraintString()!=native->getConstraintString()||
      assembly->hasSideEffects()!=native->hasSideEffects())return 10;
   auto *amount=dyn_cast<Argument>(call->getArgOperand(1));if(!amount||amount->getArgNo()!=1)return 11;
   auto encoded=ebpfos::koperationPayload(*call);
   if(!encoded||(*encoded&~uint64_t(0xffffff))!=(payload&~uint64_t(0xffffff)))return 12;
   auto *metadata=ebpfos::existingKoperationMetadata(i,"ebpfos.koperation.percpu-rmw");
   auto *width=mdconst::dyn_extract<ConstantInt>(metadata->getOperand(0));
   auto *offset=mdconst::dyn_extract<ConstantInt>(metadata->getOperand(1));
   if(!width||!width->equalsInt(64)||!offset||offset->getZExtValue()!=(*encoded&0xffffff))return 13;
   if(mode==2) {
    auto *root=dyn_cast<GlobalVariable>(call->getArgOperand(0));
    if(!root||root->getName()!="__percpu_area")return 14;
    offsets.insert(*encoded-payload);
   } else {
    auto *gep=dyn_cast<GetElementPtrInst>(call->getArgOperand(0));if(!gep)return 15;
    if(*encoded!=payload)return 16;
    if(mode==1) {
     auto *offset=dyn_cast<ConstantInt>(gep->getOperand(1));if(!offset)return 17;
     offsets.insert(offset->getZExtValue());
    }
   }
  }
  if(stores!=1||operations!=(mode?10:1)||(mode==0&&guards!=1))return 18;
  if(mode)for(unsigned n=0;n<10;++n)if(!offsets.count(n*8)||!cases.count(n))return 19;
  if(mode&&(offsets.size()!=10||cases.size()!=10))return 20;
  results.push_back(json::Object{{"form",mode==0?"range":mode==1?"select":"payload"},
     {"original_instruction_preserved",true},{"source_task_stores",stores},
     {"percpu_operations",operations},{"constant_offsets",int64_t(offsets.size())},
     {"finite_cases",int64_t(cases.size())}});
 }
 outs()<<json::Value(std::move(results))<<'\n';
}
