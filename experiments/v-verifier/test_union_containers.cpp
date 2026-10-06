// SPDX-License-Identifier: GPL-2.0-only
#include "../../tools/componentizer/btf_container_pass.cpp"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext context,other;SMDiagnostic error;
 auto before=parseIRFile(argv[1],error,context),after=parseIRFile(argv[2],error,other);
 if(!before || !after)return 2;
 ImageTypes left(argv[3],before->getDataLayout()),right(argv[3],after->getDataLayout());
 bool candidate=StringRef(argv[4])=="candidate";unsigned casts=0;
 auto child=left.image.find(BTF_KIND_STRUCT,"child");if(child.size()!=1)return 1;
 for(auto pair:{std::pair<const char *,int64_t>{"parent_union",8},{"parent_nested",8},{"parent_zero",0}}) {
  auto ids=left.image.find(BTF_KIND_STRUCT,pair.first);
  if(ids.size()!=1 || !embedded(left,ids[0],child[0],pair.second) ||
      embedded(left,ids[0],child[0],pair.second+1))return 1;
 }
 for(auto name:{"parent_array","parent_pointer"}) {
  auto ids=left.image.find(BTF_KIND_STRUCT,name);
  if(ids.size()!=1 || embedded(left,ids[0],child[0],8))return 1;
 }
 auto unions=left.image.find(BTF_KIND_UNION,"child_union");if(unions.size()!=1)return 1;
 // Synthetic BTF mutation tests the bitfield edge directly, without changing
 // the BTF given to either compiler arm or to any kernel verifier.
 auto *record=const_cast<btf_type *>(left.image.type(unions[0]));unsigned info=record->info;
 auto *member=const_cast<btf_member *>(btf_members(record));unsigned offset=member[0].offset;
 record->info|=1u<<31;member[0].offset|=1u<<24;
 if(embedded(left,unions[0],child[0],0))return 1;
 record->info=info;member[0].offset=offset;
 for(Function &f:*before) {
  if(f.isDeclaration())continue;auto *next=after->getFunction(f.getName());if(!next)return 1;
  StringRef name=f.getName();bool positive=name=="direct" || name=="nested" || name=="zero" || name=="volatile_read" || name=="stored";
  StringRef parent=name=="nested"?"parent_nested":name=="zero"?"parent_zero":"parent_union";
  SmallVector<LoadInst *,4> loads,lowered;SmallVector<StoreInst *,4> stores,newStores;
  SmallVector<ICmpInst *,4> guards,newGuards;
  for(Instruction &i:instructions(f)) {
   if(auto *p=dyn_cast<LoadInst>(&i))loads.push_back(p);
   if(auto *p=dyn_cast<StoreInst>(&i))stores.push_back(p);
   if(auto *p=dyn_cast<ICmpInst>(&i))guards.push_back(p);
  }
  unsigned seen=0;
  for(Instruction &i:instructions(next)) {
   if(auto *p=dyn_cast<LoadInst>(&i))lowered.push_back(p);
   if(auto *p=dyn_cast<StoreInst>(&i))newStores.push_back(p);
   if(auto *p=dyn_cast<ICmpInst>(&i))newGuards.push_back(p);
  }
  if(loads.size()!=lowered.size() || stores.size()!=newStores.size() || guards.size()!=newGuards.size())return 1;
  for(unsigned n=0;n<guards.size();++n) {
   if(guards[n]->getPredicate()!=newGuards[n]->getPredicate())return 1;
   for(Value *operand:newGuards[n]->operands())if(auto *call=dyn_cast<CallInst>(operand))
    if(call->getCalledFunction() && call->getCalledFunction()->getName()=="bpf_rdonly_cast")return 1;
  }
  for(unsigned n=0;n<stores.size();++n) {
   auto a=rawAddress(left,stores[n]->getPointerOperand()),b=rawAddress(right,newStores[n]->getPointerOperand());
   if(!a || !b || a->offset!=b->offset || cast<Argument>(a->root)->getArgNo()!=cast<Argument>(b->root)->getArgNo() ||
       stores[n]->isVolatile()!=newStores[n]->isVolatile() || stores[n]->getOrdering()!=newStores[n]->getOrdering())return 1;
  }
  for(unsigned n=0;n<loads.size();++n) {
   auto *old=loads[n],*load=lowered[n];
   if(old->isVolatile()!=load->isVolatile() || old->getOrdering()!=load->getOrdering() ||
       old->getAlign()!=load->getAlign() || old->getSyncScopeID()!=load->getSyncScopeID())return 1;
   auto *gep=dyn_cast<GetElementPtrInst>(load->getPointerOperand());auto *call=gep?dyn_cast<CallInst>(gep->getPointerOperand()):nullptr;
   if(!call || !call->getCalledFunction() || call->getCalledFunction()->getName()!="bpf_rdonly_cast")continue;
   if(!candidate || !positive || old->isAtomic())return 1;++casts;++seen;
   auto original=rawAddress(left,old->getPointerOperand()),base=rawAddress(right,call->getArgOperand(0));APInt offset(64,0);
   if(!original || !base || !gep->accumulateConstantOffset(right.layout,offset) ||
       original->offset!=base->offset+offset.getSExtValue() ||
       cast<Argument>(original->root)->getArgNo()!=cast<Argument>(base->root)->getArgNo())return 1;
   auto *id=dyn_cast<ConstantInt>(call->getArgOperand(1));if(!id || right.image.name(id->getZExtValue())!=parent)return 1;
  }
  if(seen!=(candidate && positive?1u:0u))return 1;
 }
 return casts==(candidate?5u:0u)?0:1;
}
