// SPDX-License-Identifier: GPL-2.0-only
#include "tools/componentizer/plan/koperation_result.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include <set>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=3)return 2;LLVMContext c;SMDiagnostic error;
 auto module=parseIRFile(argv[1],error,c),source=parseIRFile(argv[2],error,c);if(!module||!source)return 3;
 CallInst *original=nullptr;
 for(auto &i:instructions(source->getFunction("account_system_index_time")))
  if(ebpfos::existingKoperationMetadata(i,"ebpfos.koperation.percpu-rmw"))original=cast<CallInst>(&i);
 if(!original)return 4;auto *assembly=cast<InlineAsm>(original->getCalledOperand());json::Array rows;
 for(StringRef name:{"counter_before","counter_after","counter_guard"}) {
  auto *f=module->getFunction(name);if(!f)continue;
  unsigned operations=0,cases=0,guards=0,errors=0,stores=0;std::set<unsigned> offsets;
  for(auto &i:instructions(f)) {
   stores+=isa<StoreInst>(i);
   if(auto *branch=dyn_cast<SwitchInst>(&i))cases+=branch->getNumCases();
   if(auto *test=dyn_cast<ICmpInst>(&i);test&&test->getPredicate()==CmpInst::ICMP_UGE)++guards;
   if(auto *ret=dyn_cast<ReturnInst>(&i))if(auto *value=dyn_cast<ConstantInt>(ret->getReturnValue());value&&value->getSExtValue()==-34)++errors;
   if(!ebpfos::existingKoperationMetadata(i,"ebpfos.koperation.percpu-rmw"))continue;
   ++operations;auto *call=cast<CallInst>(&i);auto *root=dyn_cast<GlobalVariable>(call->getArgOperand(0));
   auto *amount=dyn_cast<Argument>(call->getArgOperand(1));auto encoded=ebpfos::koperationPayload(*call);
   auto *record=ebpfos::existingKoperationMetadata(i,"ebpfos.koperation.percpu-rmw");
   auto *width=mdconst::dyn_extract<ConstantInt>(record->getOperand(0));auto *offset=mdconst::dyn_extract<ConstantInt>(record->getOperand(1));
   if(!root||root->getName()!="__percpu_area"||root->getSection()!=".ksyms"||!amount||amount->getArgNo()!=1||
      !encoded||(*encoded&~uint64_t(0xffffff))!=(*ebpfos::koperationPayload(*original)&~uint64_t(0xffffff))||
      ebpfos::koperationFunction(i)!=ebpfos::koperationFunction(*original)||
      cast<InlineAsm>(call->getCalledOperand())->getConstraintString()!=assembly->getConstraintString()||
      !width||!width->equalsInt(64)||!offset||offset->getZExtValue()!=(*encoded&0xffffff))return 5;
   offsets.insert(offset->getZExtValue());
  }
  if(operations!=10||stores||offsets.size()!=10)return 6;
  for(unsigned n=0;n<10;++n)if(!offsets.count(149408+8*n))return 7;
  bool proof=name=="counter_before",guard=name=="counter_guard";
  if(cases!=(proof||guard?9u:10u)||errors!=(proof?0u:1u)||guards!=(guard?1u:0u))return 8;
  rows.push_back(json::Object{{"function",name},{"instructions",operations},{"fixed_offsets",10},
      {"switch_cases",cases},{"range_branches",guards},{"error_returns",errors},
      {"ordinary_stores",stores},{"original_operation_operands_preserved",true}});
 }
 outs()<<json::Value(std::move(rows))<<'\n';
}
