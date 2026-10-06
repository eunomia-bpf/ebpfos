// SPDX-License-Identifier: GPL-2.0-only
// Experimental consumer; no admission gain and no product integration.
#ifndef EBPFOS_EXPERIMENTAL_NATIVE_STORAGE_READS_H
#define EBPFOS_EXPERIMENTAL_NATIVE_STORAGE_READS_H
#include "llvm/IR/IRBuilder.h"
namespace {
// A native DATASEC describes actual allocated storage. A type name alone,
// an extern-only VAR, or a per-CPU symbol cannot establish this allocation.
static bool allocatedStorage(ImageTypes &types,GlobalVariable &global) {
  auto ids=types.image.find(BTF_KIND_VAR,global.getName());
  if (ids.size()!=1 || btf_var(types.image.type(ids[0]))->linkage==BTF_VAR_GLOBAL_EXTERN)return false;
  uint64_t bytes=types.layout.getTypeAllocSize(global.getValueType()).getFixedValue();
  unsigned found=0;
  for (unsigned id=1;id<btf__type_cnt(types.image.data);++id) {
    auto *section=types.image.type(id);if (!btf_is_datasec(section))continue;
    for (unsigned i=0;i<btf_vlen(section);++i)if (btf_var_secinfos(section)[i].type==ids[0]) {
      if (StringRef(types.image.name(id)).contains("percpu") ||
          btf_var_secinfos(section)[i].size!=bytes)return false;
      ++found;
    }
  }
  return found==1;
}
struct StorageCell {
  unsigned native;
  StructType *record;
  uint64_t offset;
  SmallVector<Constant *,4> indices;
};
struct StorageAddress {GlobalVariable *global;int64_t offset;};
static std::optional<StorageAddress> storageAddress(ImageTypes &types,Value *value,
    const DenseMap<GlobalVariable *,Address> &roots,SmallPtrSet<Value *,16> seen={}) {
  if (!value || !types.addressValue(value->getType()) || !seen.insert(value).second)return std::nullopt;
  if (auto *global=dyn_cast<GlobalVariable>(value)) {
    if (roots.count(global))return StorageAddress{global,0};
    return std::nullopt;
  }
  auto *operation=dyn_cast<Operator>(value);if (!operation)return std::nullopt;
  auto address=storageAddress(types,operation->getOperand(0),roots,seen);if (!address)return std::nullopt;
  int64_t next;
  if (auto *gep=dyn_cast<GEPOperator>(value)) {
    APInt offset(types.layout.getIndexSizeInBits(gep->getPointerAddressSpace()),0);
    if (!gep->accumulateConstantOffset(types.layout,offset) || !offset.isSignedIntN(64) ||
        __builtin_add_overflow(address->offset,offset.getSExtValue(),&next))return std::nullopt;
    address->offset=next;return address;
  }
  if (operation->getOpcode()==Instruction::BitCast || operation->getOpcode()==Instruction::PtrToInt ||
      operation->getOpcode()==Instruction::IntToPtr)return address;
  if (operation->getOpcode()!=Instruction::Add && operation->getOpcode()!=Instruction::Sub)return std::nullopt;
  auto *constant=dyn_cast<ConstantInt>(operation->getOperand(1));
  if (!constant || !constant->getValue().isSignedIntN(64))return std::nullopt;
  bool overflow=operation->getOpcode()==Instruction::Add ?
      __builtin_add_overflow(address->offset,constant->getSExtValue(),&next) :
      __builtin_sub_overflow(address->offset,constant->getSExtValue(),&next);
  if (overflow)return std::nullopt;address->offset=next;return address;
}
// Select an exact struct element through constant array indices. Never
// turn a pointer to an embedded member into a pointer to its owner.
static std::optional<StorageCell> storageCell(ImageTypes &types,GlobalVariable &global,
                                             unsigned native,uint64_t offset,unsigned bytes) {
  Type *value=global.getValueType();uint64_t start=0;
  SmallVector<Constant *,4> indices{ConstantInt::get(Type::getInt64Ty(global.getContext()),0)};
  while (auto *array=dyn_cast<ArrayType>(value)) {
    auto *type=types.image.type(types.image.strip(native));
    if (!type || !btf_is_array(type))return std::nullopt;
    uint64_t size=types.layout.getTypeAllocSize(array->getElementType()).getFixedValue();
    if (!size || offset/size>=array->getNumElements())return std::nullopt;
    uint64_t index=offset/size;start+=index*size;offset%=size;
    indices.push_back(ConstantInt::get(Type::getInt64Ty(global.getContext()),index));
    value=array->getElementType();native=btf_array(type)->type;
  }
  auto *record=dyn_cast<StructType>(value);
  native=types.image.strip(native);auto *type=types.image.type(native);
  if (!record || !type || !btf_is_struct(type) || offset>=type->size ||
      bytes>type->size-offset)return std::nullopt;
  return StorageCell{native,record,start,std::move(indices)};
}
static bool storageFieldIndices(ImageTypes &types,Type *value,uint64_t offset,unsigned bytes,
                                SmallVectorImpl<Value *> &indices) {
  if (!offset && (value->isPointerTy() || value->isIntegerTy()) &&
      types.layout.getTypeStoreSize(value).getFixedValue()==bytes)return true;
  if (auto *array=dyn_cast<ArrayType>(value)) {
    uint64_t size=types.layout.getTypeAllocSize(array->getElementType()).getFixedValue();
    if (!size || offset/size>=array->getNumElements())return false;
    indices.push_back(ConstantInt::get(Type::getInt64Ty(value->getContext()),offset/size));
    return storageFieldIndices(types,array->getElementType(),offset%size,bytes,indices);
  }
  auto *record=dyn_cast<StructType>(value);if (!record)return false;
  auto *layout=types.layout.getStructLayout(record);
  for (unsigned i=0;i<record->getNumElements();++i) {
    uint64_t start=layout->getElementOffset(i);
    uint64_t size=types.layout.getTypeAllocSize(record->getElementType(i)).getFixedValue();
    if (start>offset || offset-start>=size || bytes>size-(offset-start))continue;
    indices.push_back(ConstantInt::get(Type::getInt32Ty(value->getContext()),i));
    return storageFieldIndices(types,record->getElementType(i),offset-start,bytes,indices);
  }
  return false;
}
struct NativeStorageReads : PassInfoMixin<NativeStorageReads> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    const char *path=std::getenv("EBPFOS_TYPE_BTF");
    if (!path)report_fatal_error("ebpfos-btf-native-storage-reads requires EBPFOS_TYPE_BTF");
    ImageTypes types(path,module.getDataLayout());auto &context=module.getContext();
    DenseMap<GlobalVariable *,Address> roots;nativeStorageRoots(module,types,roots);
    SmallVector<GlobalVariable *,8> unavailable;
    for (auto &root:roots)if (!allocatedStorage(types,*root.first))unavailable.push_back(root.first);
    for (auto *global:unavailable)roots.erase(global);
    auto ids=types.image.find(BTF_KIND_FUNC,"bpf_rdonly_cast");
    const btf_type *proto=ids.size()==1 ? types.image.type(types.image.type(ids[0])->type) : nullptr;
    auto *pointer=PointerType::get(context,0);
    auto *signature=FunctionType::get(pointer,{pointer,Type::getInt32Ty(context)},false);
    auto *callee=module.getFunction("bpf_rdonly_cast");
    bool supported=proto && btf_is_func_proto(proto) && btf_vlen(proto)==2;
    // Standard registration and optional caller-register preservation do
    // not change this helper's C prototype. Use the ordinary call ABI;
    // reject every parameter tag and other function annotation.
    if (supported)for (unsigned id=1;id<btf__type_cnt(types.image.data);++id) {
      auto *tag=types.image.type(id);
      if (!btf_is_decl_tag(tag) || tag->type!=ids[0])continue;
      if (btf_kflag(tag) || btf_decl_tag(tag)->component_idx!=-1 ||
          (types.image.name(id)!="bpf_kfunc" && types.image.name(id)!="bpf_fastcall"))supported=false;
    }
    if (supported) {
      auto voidPointer=[&](unsigned id) {
        auto *type=types.image.type(types.image.strip(id));
        return type && btf_is_ptr(type) && !types.image.strip(type->type);
      };
      auto *integer=types.image.type(types.image.strip(btf_params(proto)[1].type));
      supported=voidPointer(proto->type) && voidPointer(btf_params(proto)[0].type) &&
          integer && btf_is_int(integer) && integer->size==4 &&
          !(btf_int_encoding(integer)&BTF_INT_SIGNED);
    }
    if (callee && (!callee->isDeclaration() || callee->getFunctionType()!=signature ||
                   !callee->hasExternalLinkage() || callee->hasFnAttribute(Attribute::NoReturn) ||
                   callee->getSection()!=".ksyms" || callee->getCallingConv()!=CallingConv::C))supported=false;
    unsigned reads=0,atomic=0;DIBuilder debug(module,true);
    if (supported) {
      SmallVector<LoadInst *,16> loads;
      for (Function &function:module)for (Instruction &instruction:instructions(function))
        if (auto *load=dyn_cast<LoadInst>(&instruction))loads.push_back(load);
      for (LoadInst *load:loads) {
        if (load->isAtomic())++atomic;
        if (load->isAtomic() || load->getPointerAddressSpace()!=0 ||
            !(load->getType()->isIntegerTy() || load->getType()->isPointerTy()))continue;
        auto size=types.layout.getTypeStoreSize(load->getType());
        if (size.isScalable() || !size.getFixedValue() || size.getFixedValue()>8)continue;
        unsigned bytes=size.getFixedValue();
        auto address=storageAddress(types,load->getPointerOperand(),roots);
        if (!address || address->offset<0)continue;
        auto *global=address->global;
        auto root=roots.find(global);
        if (root==roots.end())continue;
        uint64_t position=address->offset;
        if (!types.field(root->second.object,position,bytes))continue;
        auto cell=storageCell(types,*global,root->second.object,position,bytes);if (!cell)continue;
        SmallVector<Value *,8> fields{ConstantInt::get(Type::getInt32Ty(context),0)};
        if (!storageFieldIndices(types,cell->record,position-cell->offset,bytes,fields))continue;
        if (!callee || !callee->getSubprogram()) {
          if (!callee) {
            callee=Function::Create(signature,GlobalValue::ExternalLinkage,"bpf_rdonly_cast",module);
            callee->setSection(".ksyms");callee->addFnAttr(Attribute::NoUnwind);
          }
          auto *file=debug.createFile("matching-image-btf",".");DebugTypes imported(types,debug,file);
          SmallVector<Metadata *,4> args{imported.get(proto->type)};
          for (unsigned i=0;i<2;++i)args.push_back(imported.get(btf_params(proto)[i].type));
          if (!imported.supported)report_fatal_error("unsupported bpf_rdonly_cast prototype");
          callee->setSubprogram(debug.createFunction(file,callee->getName(),callee->getName(),file,0,
              debug.createSubroutineType(debug.getOrCreateTypeArray(args)),0,DINode::FlagPrototyped,DISubprogram::SPFlagOptimized));
        }
        Constant *base=global;
        if (isa<ArrayType>(global->getValueType()))
          base=ConstantExpr::getGetElementPtr(global->getValueType(),global,cell->indices);
        IRBuilder<> at(load);at.SetCurrentDebugLocation(load->getDebugLoc());
        auto *cast=at.CreateCall(callee,{base,ConstantInt::get(Type::getInt32Ty(context),cell->native)},"native.storage");
        load->setOperand(0,at.CreateGEP(cell->record,cast,fields,"native.field"));++reads;
      }
    }
    debug.finalize();
    if (verifyModule(module,&errs()))report_fatal_error("invalid native storage read lowering");
    outs()<<json::Value(json::Object{{"allocated_storage_roots",unsigned(roots.size())},
        {"cast_prototype_supported",supported},{"atomic_loads_skipped",atomic},{"native_storage_reads",reads}})<<'\n';
    return reads ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
#endif
