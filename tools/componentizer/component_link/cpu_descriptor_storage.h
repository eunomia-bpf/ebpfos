// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "storage_relocations.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Instructions.h"

namespace ebpfos::component_link {
// A descriptor can address a field through a loaded per-CPU pointer rather
// than the whole CPU-area template. Its offset belongs to that pointee.
// Matching source/native storage preserves the address expression; it grants
// no pointer, lifetime, NULL, field-write or CPU-index fact to the verifier.
inline bool relativeCpuDescriptor(Relocations &types,llvm::Value *address,
    uint64_t offset,unsigned width,const llvm::DataLayout &layout) {
 using namespace llvm;
 if(!address || !address->getType()->isPointerTy() ||
     address->getType()->getPointerAddressSpace() || layout.getPointerSize(0)!=8)return false;
 int64_t displacement=0;
 auto *load=dyn_cast<LoadInst>(GetPointerBaseWithConstantOffset(address,displacement,layout));
 if(!load || displacement<0 || load->isAtomic() || !load->getType()->isPointerTy() ||
     load->getType()->getPointerAddressSpace() ||
     load->getPointerOperand()->getType()->getPointerAddressSpace())return false;
 int64_t cellOffset=0;
 auto *global=dyn_cast<GlobalVariable>(GetPointerBaseWithConstantOffset(
     load->getPointerOperand(),cellOffset,layout));
 if(!global || cellOffset<0 || global->getAddressSpace() || global->isThreadLocal())return false;
 auto oldVars=types.old.find(BTF_KIND_VAR,global->getName());
 auto newVars=types.next.find(BTF_KIND_VAR,global->getName());
 if(oldVars.size()!=1 || newVars.size()!=1)return false;
 auto *before=types.old.type(oldVars[0]),*after=types.next.type(newVars[0]);
 if(btf_var(before)->linkage==BTF_VAR_GLOBAL_EXTERN ||
     btf_var(before)->linkage!=btf_var(after)->linkage ||
     !types.sameTags(oldVars[0],newVars[0]))return false;
 std::set<std::pair<unsigned,unsigned>> compared;
 if(!types.old.sameGraph(before->type,types.delta+after->type,compared))return false;
 // Callback parameter spellings can encode kfunc contracts too.
 for(auto [a,b]:compared) {
  auto *x=types.old.type(a),*y=types.old.type(b);
  if(!btf_is_func_proto(x))continue;
  for(unsigned i=0;i<btf_vlen(x);++i)
   if(StringRef(btf__name_by_offset(types.old.data,btf_params(x)[i].name_off))!=
       btf__name_by_offset(types.old.data,btf_params(y)[i].name_off))return false;
 }
 // Recover one complete pointer cell, excluding overlapping union views.
 auto field=[&](auto &&self,unsigned id,uint64_t at,unsigned depth)->unsigned {
  if(depth>64)return 0;
  id=types.old.strip(id);auto *type=types.old.type(id);
  if(!type)return 0;
  if(btf_is_ptr(type))return at==0 ? id:0;
  if(btf_is_array(type)) {
   auto *array=btf_array(type);auto bytes=btf__resolve_size(types.old.data,array->type);
   return bytes>0 && at/bytes<array->nelems ? self(self,array->type,at%bytes,depth+1):0;
  }
  if(!btf_is_struct(type) || at>type->size || 8>type->size-at)return 0;
  unsigned result=0;bool covered=false;
  for(unsigned i=0;i<btf_vlen(type);++i) {
   if(btf_member_bitfield_size(type,i) || btf_member_bit_offset(type,i)%8)continue;
   auto member=btf_members(type)[i];uint64_t start=btf_member_bit_offset(type,i)/8;
   auto size=btf__resolve_size(types.old.data,member.type);
   if(size<8 || at<start || at-start>uint64_t(size)-8)continue;
   if(covered)return 0;
   covered=true;
   unsigned found=self(self,member.type,at-start,depth+1);
   result=found;
  }
  return result;
 };
 unsigned pointer=field(field,before->type,cellOffset,0);
 if(!pointer)return false;
 unsigned pointee=types.old.type(pointer)->type;bool perCpu=false;
 std::set<unsigned> seen;
 while(pointee && seen.insert(pointee).second) {
  auto *type=types.old.type(pointee);
  if(!type)return false;
  if(btf_is_type_tag(type))perCpu|=types.old.name(pointee)=="percpu";
  else if(!btf_is_mod(type) && !btf_is_typedef(type))break;
  pointee=type->type;
 }
 auto bytes=btf__resolve_size(types.old.data,pointee);uint64_t end=0;
 return perCpu && bytes>0 && width &&
     !__builtin_add_overflow(offset,uint64_t(displacement),&end) &&
     end<=uint64_t(bytes) && width<=uint64_t(bytes)-end;
}
}
