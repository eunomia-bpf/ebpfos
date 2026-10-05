// SPDX-License-Identifier: GPL-2.0-only
#ifndef EBPFOS_ROUTE_CONTRACTS_H
#define EBPFOS_ROUTE_CONTRACTS_H
#include "route_btf.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include <optional>

namespace ebpfos {
struct Output { unsigned index, size; std::string mode; int64_t bound=0; };
struct Field { unsigned index, offset, size; llvm::Value *destination; };
struct Contracts {
  Signature signature;
  std::optional<Output> output;
  std::optional<unsigned> identity;
  std::optional<Field> field;
  std::map<unsigned,std::string> refinements;
};
inline bool debug(const llvm::User *user) {return llvm::isa<llvm::DbgInfoIntrinsic>(user);}
inline bool integer(const llvm::Type *type, unsigned width) { return type->isIntegerTy(width); }
inline std::optional<uint64_t> constant(const llvm::Value *value) {
  if(auto *c=llvm::dyn_cast<llvm::ConstantInt>(value))return c->getValue().getLimitedValue();
  return {};
}
inline bool scalarPointer(llvm::StringRef type, unsigned &width) {
  if(type.size()<5 || !(type.front()=='u' || type.front()=='s') || !type.ends_with(" *"))return false;
  auto digits=type.drop_front().drop_back(2);
  if(digits.getAsInteger(10,width))return false;
  return width==8 || width==16 || width==32 || width==64;
}
inline llvm::StructType *directStructGEP(llvm::GetElementPtrInst *gep, llvm::Value *base,
                                       bool inbounds=true) {
  if(gep->getPointerOperand()!=base || (inbounds && !gep->isInBounds()) || gep->getNumIndices()!=2)return nullptr;
  auto first=gep->idx_begin(); auto zero=constant(first->get());
  if(!zero || *zero)return nullptr;
  auto index=constant((++first)->get()); if(!index)return nullptr;
  return llvm::dyn_cast<llvm::StructType>(gep->getSourceElementType());
}
inline bool ordinaryUse(llvm::User *user, llvm::Value *root) {
  if(debug(user))return true;
  if(auto *load=llvm::dyn_cast<llvm::LoadInst>(user))return load->getPointerOperand()==root && !load->isAtomic();
  return false;
}
inline std::optional<Output> writeOnly(llvm::Function &fn, BTF &btf, const Signature &sig) {
  if(pointer(sig.result) || fn.arg_size()!=sig.args.size())return {};
  std::vector<unsigned> pointers;
  for(unsigned i=0;i<sig.args.size();i++)if(pointer(sig.args[i]))pointers.push_back(i);
  if(pointers.size()!=1)return {};
  unsigned i=pointers.front(); auto *arg=fn.getArg(i);
  if(!arg->hasAttribute(llvm::Attribute::NoCapture) || !arg->hasAttribute(llvm::Attribute::WriteOnly))return {};
  unsigned size=8; std::string structure;
  if(sig.args[i]!="u64 *" && sig.args[i]!="s64 *") {
    llvm::StringRef s=sig.args[i];
    if(!s.consume_front("struct ") || !s.consume_back(" *") || !identifier(s))return {};
    structure=s.str(); auto ids=btf.find(BTF_KIND_STRUCT,s);
    if(ids.size()!=1)return {}; size=btf.type(ids[0])->size;
  }
  if(size<8 || size>32 || size%8)return {};
  llvm::ReturnInst *ret=nullptr;
  for(auto &bb:fn)for(auto &inst:bb)if(auto *r=llvm::dyn_cast<llvm::ReturnInst>(&inst)){
    if(ret)return {};ret=r;
  }
  if(!ret)return {};
  std::map<llvm::Value*,unsigned> offsets{{arg,0}};
  for(auto &inst:*ret->getParent())if(auto *gep=llvm::dyn_cast<llvm::GetElementPtrInst>(&inst)) {
    auto *st=directStructGEP(gep,arg);
    if(!st || st->getName()!="struct."+structure)continue;
    unsigned index=*constant(gep->getOperand(2)); auto ids=btf.find(BTF_KIND_STRUCT,structure);
    auto *type=btf.type(ids[0]); if(index>=btf_vlen(type) || btf_member_bit_offset(type,index)%8)return {};
    offsets[gep]=btf_member_bit_offset(type,index)/8;
  }
  std::set<unsigned> stores,expected;
  for(auto &inst:*ret->getParent())if(auto *store=llvm::dyn_cast<llvm::StoreInst>(&inst))
    if(integer(store->getValueOperand()->getType(),64) && offsets.count(store->getPointerOperand()))
      stores.insert(offsets[store->getPointerOperand()]);
  for(unsigned offset=0;offset<size;offset+=8)expected.insert(offset);
  if(stores!=expected) {
    if(!structure.empty() || size!=8)return {};
    for(auto &bb:fn)for(auto &inst:bb)
      if(llvm::isa<llvm::SwitchInst,llvm::IndirectBrInst,llvm::InvokeInst,llvm::CallBrInst>(inst))return {};
    auto *block=ret->getParent(); bool found=false;
    for(auto *pred:llvm::predecessors(block)) {
      found=true; auto *br=llvm::dyn_cast<llvm::BranchInst>(pred->getTerminator());
      if(!br || !br->isUnconditional() || br->getSuccessor(0)!=block)return {};
      bool written=false;
      for(auto &inst:*pred)if(auto *s=llvm::dyn_cast<llvm::StoreInst>(&inst))
        written|=s->getPointerOperand()==arg && integer(s->getValueOperand()->getType(),64);
      if(!written)return {};
    }
    if(!found)return {};
  }
  Output result{i,size,""}; std::set<int64_t> increments;
  for(auto &bb:fn)for(auto &inst:bb)if(inst.getOpcode()==llvm::Instruction::Add && integer(inst.getType(),64))
    if(auto *c=llvm::dyn_cast<llvm::ConstantInt>(inst.getOperand(1)))increments.insert(c->getSExtValue());
  for(auto value:increments)if(value>=1000 && increments.count(-value)) {result.bound=4*value;break;}
  return result;
}
inline std::optional<Output> scalarInOut(llvm::Function &fn, const Signature &sig) {
  if(pointer(sig.result) || fn.arg_size()!=sig.args.size())return {};
  unsigned stores=0;
  for(auto &bb:fn)for(auto &inst:bb) {
    if(debug(&inst))continue;
    if(llvm::isa<llvm::CallBase,llvm::AtomicRMWInst,llvm::AtomicCmpXchgInst>(inst))return {};
    stores+=llvm::isa<llvm::StoreInst>(inst);
  }
  if(stores!=1)return {};
  for(unsigned i=0;i<sig.args.size();i++) {
    unsigned width;auto *arg=fn.getArg(i);
    if(!scalarPointer(sig.args[i],width) || !arg->hasAttribute(llvm::Attribute::NoCapture))continue;
    unsigned reads=0,writes=0;bool valid=true;
    for(auto *user:arg->users()) {
      if(debug(user))continue;
      if(auto *load=llvm::dyn_cast<llvm::LoadInst>(user)) {
        valid &= load->getPointerOperand()==arg && integer(load->getType(),width);reads++;
      } else if(auto *store=llvm::dyn_cast<llvm::StoreInst>(user)) {
        valid &= store->getPointerOperand()==arg && integer(store->getValueOperand()->getType(),width);writes++;
      } else valid=false;
    }
    if(valid && reads && writes==1)return Output{i,width/8,"copyin"};
  }
  return {};
}
inline std::optional<Output> wordInOut(llvm::Function &fn,const Signature &sig) {
  if(pointer(sig.result) || fn.arg_size()!=sig.args.size())return {};
  for(auto &bb:fn)for(auto &inst:bb) {
    if(debug(&inst))continue;
    if(llvm::isa<llvm::InvokeInst,llvm::CallBrInst,llvm::AtomicRMWInst,llvm::AtomicCmpXchgInst,llvm::FenceInst>(inst))return {};
    if(auto *call=llvm::dyn_cast<llvm::CallBase>(&inst)) {
      auto *callee=call->getCalledFunction();
      if(!callee || (callee->getIntrinsicID()!=llvm::Intrinsic::fshl && callee->getIntrinsicID()!=llvm::Intrinsic::fshr))return {};
    }
  }
  for(unsigned i=0;i<sig.args.size();i++) {
    auto *arg=fn.getArg(i);
    if((sig.args[i]!="u64 *" && sig.args[i]!="s64 *") || !arg->hasAttribute(llvm::Attribute::NoCapture))continue;
    bool other=false;for(unsigned j=0;j<sig.args.size();j++)if(i!=j)other|=pointer(sig.args[j]);
    if(other)continue;
    std::map<llvm::Value*,unsigned> offsets{{arg,0}};
    for(auto &bb:fn)for(auto &inst:bb)if(auto *g=llvm::dyn_cast<llvm::GetElementPtrInst>(&inst))
      if(g->getPointerOperand()==arg && integer(g->getSourceElementType(),64) && g->getNumIndices()==1)
        if(auto index=constant(g->getOperand(1));index && *index<4)offsets[g]=*index;
    std::set<unsigned> reads,writes,expected;bool valid=true;unsigned size=0;
    for(auto entry:offsets) {
      size=std::max(size,entry.second+1);
      for(auto *user:entry.first->users()) {
        if(debug(user))continue;
        if(auto *load=llvm::dyn_cast<llvm::LoadInst>(user)) {
          if(load->getPointerOperand()==entry.first && integer(load->getType(),64))reads.insert(entry.second);else valid=false;
        } else if(auto *store=llvm::dyn_cast<llvm::StoreInst>(user)) {
          if(store->getPointerOperand()==entry.first && integer(store->getValueOperand()->getType(),64))writes.insert(entry.second);else valid=false;
        } else if(auto *g=llvm::dyn_cast<llvm::GetElementPtrInst>(user)) {
          auto index=g->getNumIndices()==1 ? constant(g->getOperand(1)) : std::nullopt;
          if(g->getPointerOperand()!=entry.first || !integer(g->getSourceElementType(),64) || !index || *index>3)valid=false;
        } else valid=false;
      }
    }
    for(auto &bb:fn)for(auto &inst:bb)if(auto *store=llvm::dyn_cast<llvm::StoreInst>(&inst))
      valid &= integer(store->getValueOperand()->getType(),64) && offsets.count(store->getPointerOperand());
    for(unsigned j=0;j<size;j++)expected.insert(j);
    if(valid && size>=2 && size<=4 && reads==expected && writes==expected)return Output{i,size*8,"copyin_words"};
  }
  return {};
}
inline std::optional<Field> fieldContract(llvm::Function &fn,BTF &btf,const Signature &sig) {
  if(pointer(sig.result) || fn.arg_size()!=sig.args.size())return {};
  std::vector<llvm::StoreInst*> stores;
  for(auto &bb:fn)for(auto &inst:bb) {
    if(debug(&inst))continue;
    if(llvm::isa<llvm::AtomicRMWInst,llvm::AtomicCmpXchgInst,llvm::FenceInst,llvm::InvokeInst,llvm::CallBrInst>(inst))return {};
    if(auto *call=llvm::dyn_cast<llvm::CallBase>(&inst)) {
      if(auto *as=llvm::dyn_cast<llvm::InlineAsm>(call->getCalledOperand())) {
        if(as->getAsmString().empty() && as->hasSideEffects() &&
           llvm::StringRef(as->getConstraintString()).starts_with("~{memory}") && call->arg_empty())continue;
        return {};
      }
      auto *callee=call->getCalledFunction();
      if(!callee)return {};
      auto id=callee->getIntrinsicID();
      if(id!=llvm::Intrinsic::umin && id!=llvm::Intrinsic::umax && id!=llvm::Intrinsic::smin && id!=llvm::Intrinsic::smax)return {};
    }
    if(auto *store=llvm::dyn_cast<llvm::StoreInst>(&inst))stores.push_back(store);
  }
  if(stores.empty())return {};
  auto *dest=stores[0]->getPointerOperand();auto *valueType=stores[0]->getValueOperand()->getType();
  if(!valueType->isIntegerTy())return {};unsigned width=valueType->getIntegerBitWidth();
  if(width!=8 && width!=16 && width!=32 && width!=64)return {};
  for(auto *s:stores)if(s->getPointerOperand()!=dest || s->getValueOperand()->getType()!=valueType)return {};
  auto *gep=llvm::dyn_cast<llvm::GetElementPtrInst>(dest);if(!gep)return {};
  for(unsigned i=0;i<sig.args.size();i++) {
    llvm::StringRef name=sig.args[i];
    if(!name.consume_front("struct ") || !name.consume_back(" *") || !identifier(name))continue;
    auto *arg=fn.getArg(i);auto *st=directStructGEP(gep,arg);
    if(!st || st->getName()!=("struct."+name).str())continue;
    auto ids=btf.find(BTF_KIND_STRUCT,name);if(ids.empty())continue;
    unsigned field=*constant(gep->getOperand(2));std::set<std::tuple<std::string,unsigned,int>> layouts;
    for(auto id:ids) {
      auto *type=btf.type(id);if(field>=btf_vlen(type))return {};
      auto *member=&btf_members(type)[field];
      layouts.emplace(btf__name_by_offset(btf.data,member->name_off),btf_member_bit_offset(type,field),btf.scalarSize(member->type));
    }
    if(layouts.size()!=1)continue;
    auto [member,bits,size]=*layouts.begin();if(bits%8 || size!=int(width/8))continue;
    bool valid=true;
    for(auto *user:arg->users()) {
      if(debug(user) || ordinaryUse(user,arg))continue;
      if(auto *g=llvm::dyn_cast<llvm::GetElementPtrInst>(user)) {if(g->isInBounds())continue;}
      if(auto *cmp=llvm::dyn_cast<llvm::ICmpInst>(user)) {if(cmp->isEquality())continue;}
      valid=false;
    }
    bool seen=false;
    for(auto &bb:fn)for(auto &inst:bb) {
      if(debug(&inst))continue;
      if(auto *load=llvm::dyn_cast<llvm::LoadInst>(&inst))if(load->getPointerOperand()==dest) {
        if(seen || load->getType()!=valueType)valid=false;
      }
      if(auto *s=llvm::dyn_cast<llvm::StoreInst>(&inst))if(s->getPointerOperand()==dest)seen=true;
    }
    for(auto *user:dest->users()) {
      if(debug(user))continue;
      if(auto *l=llvm::dyn_cast<llvm::LoadInst>(user)) {if(l->getPointerOperand()==dest && l->getType()==valueType)continue;}
      if(auto *s=llvm::dyn_cast<llvm::StoreInst>(user)) {if(s->getPointerOperand()==dest && s->getValueOperand()->getType()==valueType)continue;}
      valid=false;
    }
    if(valid)return Field{i,bits/8,unsigned(size),dest};
  }
  return {};
}
inline Contracts analyze(llvm::Function &fn,BTF &btf) {
  Contracts result;result.signature=btf.signature(fn.getName());auto &sig=result.signature;
  if(!sig || fn.isDeclaration() || fn.arg_size()!=sig.args.size())return result;
  result.output=writeOnly(fn,btf,sig);
  if(!result.output)result.output=scalarInOut(fn,sig);
  if(!result.output)result.output=wordInOut(fn,sig);
  if(!result.output)result.field=fieldContract(fn,btf,sig);
  if(pointer(sig.result)) {
    llvm::ReturnInst *ret=nullptr;bool multiple=false;
    for(auto &bb:fn)for(auto &inst:bb)if(auto *r=llvm::dyn_cast<llvm::ReturnInst>(&inst)) {if(ret)multiple=true;ret=r;}
    if(!multiple && ret)for(unsigned i=0;i<sig.args.size();i++) {
      auto *arg=fn.getArg(i);
      if(sig.args[i]=="void *" && arg->hasAttribute(llvm::Attribute::Returned) &&
         arg->hasAttribute(llvm::Attribute::ReadNone) && ret->getReturnValue()==arg)result.identity=i;
    }
  }
  for(unsigned i=0;i<sig.args.size();i++) {
    auto *arg=fn.getArg(i);if(sig.args[i]!="void *" || sig.tagged.count(i) || !arg->hasAttribute(llvm::Attribute::ReadOnly))continue;
    std::string name;bool valid=true;std::vector<llvm::GetElementPtrInst*> fields;
    for(auto *user:arg->users()) {
      if(debug(user) || ordinaryUse(user,arg))continue;
      if(auto *g=llvm::dyn_cast<llvm::GetElementPtrInst>(user)) {
        auto *s=llvm::dyn_cast<llvm::StructType>(g->getSourceElementType());
        if(s && s->hasName() && s->getName().starts_with("struct.")) {
          auto n=s->getName().drop_front(7).str();if(!name.empty() && name!=n)valid=false;
          name=n;fields.push_back(g);continue;
        }
      }
      valid=false;
    }
    for(auto *g:fields)for(auto *user:g->users())if(!ordinaryUse(user,g) && !debug(user))valid=false;
    if(valid && identifier(name) && btf.find(BTF_KIND_STRUCT,name).size()==1)result.refinements[i]="struct "+name+" *";
  }
  return result;
}
inline llvm::json::Object json(const Contracts &c) {
  llvm::json::Object result;
  if(!c.signature){result["error"]=c.signature.error;return result;}
  llvm::json::Array args,tagged;
  for(auto &arg:c.signature.args)args.push_back(arg);
  for(auto index:c.signature.tagged)tagged.push_back(index);
  result["signature"]=llvm::json::Array{c.signature.result,std::move(args)};
  result["tagged"]=std::move(tagged);
  result["output"]=nullptr;
  if(c.output) {
    llvm::json::Array output{c.output->index,c.output->size};
    if(c.output->bound)output.push_back(c.output->bound);
    else if(!c.output->mode.empty())output.push_back(c.output->mode);
    result["output"]=std::move(output);
  }
  result["identity"]=c.identity ? llvm::json::Value(*c.identity) : llvm::json::Value(nullptr);
  result["field"]=c.field ? llvm::json::Value(llvm::json::Array{c.field->index,c.field->offset,c.field->size}) : llvm::json::Value(nullptr);
  llvm::json::Object refinements;
  for(auto &r:c.refinements)refinements[std::to_string(r.first)]=r.second;
  result["refinements"]=std::move(refinements);return result;
}
}
#endif
