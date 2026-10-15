// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "declarations.h"
#include "scalar_packet_layout.h"
#include "../btf_image_types.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Transforms/Utils/Local.h"
namespace ebpfos::native_set {
// The matching image retains both the original C prototype and its registered
// five-argument wrapper. Only integer tail values enter caller-owned storage;
// pointers stay in directly checked slots, with their actual source types.
template<class Match>
inline unsigned bindScalarPacketCalls(llvm::Module &module,const List &list,
                                     ImageTypes &types,Match match) {
  using namespace llvm;
  unsigned changed=0;
  for(auto &[name,target]:list.sources) {
    auto *source=module.getFunction(name);StringRef bodyName(target);
    if(!source || !bodyName.consume_front("__ebpfos_native_packet_") ||
        source->arg_size()<=5 || source->arg_size()>16 || source->isVarArg() ||
        source->hasAddressTaken())continue;
    auto oldIds=types.image.find(BTF_KIND_FUNC,bodyName),newIds=types.image.find(BTF_KIND_FUNC,target);
    if(oldIds.size()!=1 || newIds.size()!=1){errs()<<"native scalar packet "<<name<<": ambiguous source/export prototypes\n";continue;}
    auto *original=types.image.type(types.image.type(oldIds[0])->type);
    auto *physical=types.image.type(types.image.type(newIds[0])->type);
    unsigned count=source->arg_size(),tail=count-4;
    auto order=scalarPacketOrder(*source);bool reordered=scalarPacketReordered(order);
    if(order.size()!=count)continue;
    if(!btf_is_func_proto(original) || !btf_is_func_proto(physical) || btf_vlen(physical)!=5 ||
        !match(types,*source,original) || !types.equivalent(original->type,physical->type)){
      errs()<<"native scalar packet "<<name<<": original/export signature mismatch original_args="<<btf_vlen(original)
          <<" export_args="<<btf_vlen(physical)<<" source_matches="<<match(types,*source,original)
          <<" result_matches="<<types.equivalent(original->type,physical->type)<<"\n";continue;
    }
    bool valid=true;
    for(unsigned i=0;i<4;++i)valid &= types.equivalent(btf_params(original)[order[i]].type,btf_params(physical)[i].type);
    for(unsigned i=4;i<count;++i) {
      auto *t=types.image.type(types.image.strip(btf_params(original)[order[i]].type));
      StringRef arg=btf__name_by_offset(types.image.data,btf_params(original)[order[i]].name_off);
      valid &= source->getArg(order[i])->getType()->isIntegerTy() &&
          source->getArg(order[i])->getType()->getIntegerBitWidth()<=64 &&
          t && (btf_is_int(t) || btf_is_enum(t) || btf_is_enum64(t)) &&
          !arg.ends_with("__sz") && !arg.ends_with("__szk");
    }
    // ImageTypes already separates resolve_btfids' registration-only marker
    // from source contracts. Only the latter can obstruct argument movement.
    if(types.functionSignatureTags.count(oldIds[0]))
      for(auto [flag,index,tag]:types.image.storageDeclTags[oldIds[0]])
        if(reordered || index>=4)valid=false;
    if(reordered)for(unsigned i=0;i<count;++i) {
      StringRef arg=btf__name_by_offset(types.image.data,btf_params(original)[i].name_off);
      if(arg.ends_with("__sz") || arg.ends_with("__szk"))valid=false;
    }
    if(reordered)for(unsigned i=0;i<4;++i)
      valid &= StringRef(btf__name_by_offset(types.image.data,btf_params(original)[order[i]].name_off))==
          StringRef(btf__name_by_offset(types.image.data,btf_params(physical)[i].name_off));
    auto *pointer=types.image.type(types.image.strip(btf_params(physical)[4].type));
    auto *packet=pointer && btf_is_ptr(pointer)?types.image.type(types.image.strip(pointer->type)):nullptr;
    valid &= packet && btf_is_struct(packet) && packet->size==tail*8 && btf_vlen(packet)==tail;
    if(valid)for(unsigned i=0;i<tail;++i) {
      auto member=btf_members(packet)[i];auto *type=types.image.type(types.image.strip(member.type));
      valid &= btf_member_bit_offset(packet,i)==i*64 && !btf_member_bitfield_size(packet,i) &&
          type && btf_is_int(type) && type->size==8 && btf_int_bits(type)==64 && !btf_int_offset(type) &&
          !(btf_int_encoding(type)&BTF_INT_SIGNED) &&
          types.image.name(member.type)!="" &&
          StringRef(btf__name_by_offset(types.image.data,member.name_off))=="slot"+std::to_string(i);
    }
    SmallVector<CallInst *,8> calls;
    for(User *user:source->users()) {
      auto *call=dyn_cast<CallInst>(user);
      if(!call || call->getCalledFunction()!=source || call->getFunctionType()!=source->getFunctionType() ||
          call->getCallingConv()!=source->getCallingConv() || call->isMustTailCall()) {valid=false;break;}
      calls.push_back(call);
    }
    if(!valid){errs()<<"native scalar packet "<<name<<": argument or scalar-storage mismatch\n";continue;}
    auto &context=module.getContext();auto *word=Type::getInt64Ty(context);
    auto *storage=ArrayType::get(word,tail);
    SmallVector<Type *,5> parameters;
    for(unsigned i=0;i<4;++i)parameters.push_back(source->getArg(order[i])->getType());
    parameters.push_back(PointerType::get(context,0));
    source->setName(name+".unpacked.native");
    auto *entry=Function::Create(FunctionType::get(source->getReturnType(),parameters,false),source->getLinkage(),name,module);
    entry->setCallingConv(CallingConv::C);
    entry->setDSOLocal(source->isDSOLocal());
    SmallVector<AttributeSet,5> attrs;
    for(unsigned i=0;i<4;++i)attrs.push_back(source->getAttributes().getParamAttrs(order[i]));
    AttrBuilder fn(context,source->getAttributes().getFnAttrs());fn.removeAttribute(Attribute::AllocSize);
    AttrBuilder mem(context);mem.addAttribute(Attribute::ReadOnly).addAttribute(Attribute::NoCapture);
    attrs.push_back(AttributeSet::get(context,mem));
    entry->setAttributes(AttributeList::get(context,AttributeSet::get(context,fn),source->getAttributes().getRetAttrs(),attrs));
    // No executable replacement body is made. NativeSet validates and imports
    // this declaration against the actual registered wrapper prototype.
    for(CallInst *call:calls) {
      auto *caller=call->getFunction();IRBuilder<> allocation(&*caller->getEntryBlock().getFirstInsertionPt());
      auto *buffer=allocation.CreateAlloca(storage,nullptr,"native.scalar.tail");buffer->setAlignment(Align(8));
      IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
      auto *bytes=builder.getInt64(tail*8);builder.CreateLifetimeStart(buffer,bytes);
      SmallVector<Value *,5> values;
      for(unsigned i=0;i<4;++i)values.push_back(call->getArgOperand(order[i]));
      for(unsigned i=0;i<tail;++i)builder.CreateStore(builder.CreateZExtOrTrunc(call->getArgOperand(order[i+4]),word),
          builder.CreateInBoundsGEP(storage,buffer,{builder.getInt32(0),builder.getInt32(i)}));
      values.push_back(buffer);auto *replacement=builder.CreateCall(entry,values);
      replacement->setCallingConv(CallingConv::C);replacement->setAttributes(entry->getAttributes());
      builder.CreateLifetimeEnd(buffer,bytes);
      replacement->setDebugLoc(call->getDebugLoc());call->replaceAllUsesWith(replacement);call->eraseFromParent();++changed;
    }
    source->eraseFromParent();
  }
  return changed;
}
}
