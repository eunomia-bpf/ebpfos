// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "checked_source_abi.h"
#include "checked_null_formals.h"
namespace ebpfos {
// Wide calls keep every pointer in an ordinary typed argument register. Only
// integer bits and the function address enter the initialized scalar buffer.
// The usual kfunc checker checks the buffer through an adjacent __sz, or
// through its complete scalar-only record size when four pointers use r1-r4.
struct CheckedDispatchABI {
  FunctionType *source;
  unsigned nullMask=0;
  bool packed,status,fixed=false,valid=true;
  SmallVector<unsigned,8> pointers,scalars;
  explicit CheckedDispatchABI(FunctionType *source,bool status=false,unsigned nullMask=0):source(source),nullMask(nullMask),packed(status || source->getNumParams()>4 || nullMask),status(status) {
    if(nullMask && (source->getNumParams()>16 || (nullMask>>source->getNumParams()) || !status))valid=false;
    for(unsigned i=0;i<source->getNumParams();++i) {
      auto *type=source->getParamType(i);
      if(type->isPointerTy() && !type->getPointerAddressSpace()) {
        if(!(nullMask && i<16 && (nullMask&(1u<<i))))pointers.push_back(i);
      }
      else if(type->isIntegerTy() && type->getIntegerBitWidth()<=64)scalars.push_back(i);
      else valid=false;
      if(nullMask && i<16 && (nullMask&(1u<<i)) && !type->isPointerTy())valid=false;
    }
    fixed=status && pointers.size()==4;
    valid &= !source->isVarArg() && (!packed || pointers.size()+1+unsigned(!fixed)<=5);
  }
  unsigned bytes() const {return (scalars.size()+1+unsigned(status))*8;}
  FunctionType *nativeType() const {
    auto &c=source->getContext();SmallVector<Type *> args;
    if(packed) {
      for(unsigned i:pointers)args.push_back(source->getParamType(i));
      args.push_back(PointerType::getUnqual(c));if(!fixed)args.push_back(Type::getInt32Ty(c));
    } else {args.append(source->param_begin(),source->param_end());args.push_back(Type::getInt64Ty(c));}
    return FunctionType::get(source->getReturnType(),args,false);
  }
  DISubroutineType *signature(DISubroutineType *original,DIBuilder &debug) const {
    auto types=original->getTypeArray();SmallVector<Metadata *> args{checkedRegisterDescription(llvm::dyn_cast_or_null<llvm::DIType>(types[0]),source->getReturnType(),debug)};
    auto *word=debug.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
    if(packed) {
      for(unsigned i:pointers)args.push_back(types[i+1]);
      if(fixed) {
        // Separate scalar members make the ordinary fixed-memory kfunc
        // argument check cover every initialized word, including status.
        auto *record=debug.createStructType(nullptr,
          "__ebpfos_checked_scalar_packet_"+std::to_string(bytes()/8),nullptr,0,
          uint64_t(bytes())*8,64,DINode::FlagZero,nullptr,debug.getOrCreateArray({}));
        SmallVector<Metadata *,8> members;
        for(unsigned i=0;i<bytes()/8;++i)members.push_back(debug.createMemberType(record,
          "word"+std::to_string(i),nullptr,0,64,64,uint64_t(i)*64,DINode::FlagZero,word));
        debug.replaceArrays(record,debug.getOrCreateArray(members));
        args.push_back(debug.createPointerType(record,64));
      } else {
        args.push_back(debug.createPointerType(status ? static_cast<DIType *>(word) : debug.createQualifiedType(dwarf::DW_TAG_const_type,word),64));
        args.push_back(debug.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned));
      }
    } else {for(unsigned i=1;i<types.size();++i)args.push_back(checkedRegisterDescription(llvm::dyn_cast_or_null<llvm::DIType>(types[i]),source->getParamType(i-1),debug));args.push_back(word);}
    return debug.createSubroutineType(debug.getOrCreateTypeArray(args));
  }
};
} // namespace ebpfos
