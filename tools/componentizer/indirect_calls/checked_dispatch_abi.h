// SPDX-License-Identifier: GPL-2.0-only
#pragma once
namespace ebpfos {
// Wide calls keep every pointer in an ordinary typed argument register. Only
// integer bits and the function address enter the initialized scalar buffer.
// The buffer's adjacent __sz argument lets the usual kfunc checker check it.
struct CheckedDispatchABI {
  FunctionType *source;
  bool packed,status,valid=true;
  SmallVector<unsigned,8> pointers,scalars;
  explicit CheckedDispatchABI(FunctionType *source,bool status=false):source(source),packed(status || source->getNumParams()>4),status(status) {
    for(unsigned i=0;i<source->getNumParams();++i) {
      auto *type=source->getParamType(i);
      if(type->isPointerTy() && !type->getPointerAddressSpace())pointers.push_back(i);
      else if(type->isIntegerTy() && type->getIntegerBitWidth()<=64)scalars.push_back(i);
      else valid=false;
    }
    valid &= !source->isVarArg() && (!packed || pointers.size()+2<=5);
  }
  unsigned bytes() const {return (scalars.size()+1+unsigned(status))*8;}
  FunctionType *nativeType() const {
    auto &c=source->getContext();SmallVector<Type *> args;
    if(packed) {
      for(unsigned i:pointers)args.push_back(source->getParamType(i));
      args.push_back(PointerType::getUnqual(c));args.push_back(Type::getInt32Ty(c));
    } else {args.append(source->param_begin(),source->param_end());args.push_back(Type::getInt64Ty(c));}
    return FunctionType::get(source->getReturnType(),args,false);
  }
  DISubroutineType *signature(DISubroutineType *original,DIBuilder &debug) const {
    auto types=original->getTypeArray();SmallVector<Metadata *> args{types[0]};
    auto *word=debug.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
    if(packed) {
      for(unsigned i:pointers)args.push_back(types[i+1]);
      args.push_back(debug.createPointerType(status ? static_cast<DIType *>(word) : debug.createQualifiedType(dwarf::DW_TAG_const_type,word),64));
      args.push_back(debug.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned));
    } else {for(unsigned i=1;i<types.size();++i)args.push_back(types[i]);args.push_back(word);}
    return debug.createSubroutineType(debug.getOrCreateTypeArray(args));
  }
};
} // namespace ebpfos
