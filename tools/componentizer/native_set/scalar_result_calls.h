// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "declarations.h"
#include "../btf_image_types.h"
#include "../discarded_result_abi.h"
#include "llvm/IR/IRBuilder.h"
namespace ebpfos::native_set {
inline bool scalarResultFields(ImageTypes &types, unsigned id,
                               llvm::SmallVectorImpl<unsigned> &fields) {
  auto *record = types.image.type(types.image.strip(id));
  if (!record || !btf_is_struct(record) || record->size != 16 || btf_vlen(record) != 2)
    return false;
  for (unsigned i = 0; i < 2; ++i) {
    auto member = btf_members(record)[i];
    auto *field = types.image.type(types.image.strip(member.type));
    if (btf_member_bitfield_size(record, i) || btf_member_bit_offset(record, i) != i * 64 ||
        !field || !btf_is_int(field) || field->size != 8 ||
        btf_int_bits(field) != 64 || btf_int_offset(field)) return false;
  }
  fields.push_back(btf_members(record)[0].type);
  fields.push_back(btf_members(record)[1].type);
  return true;
}
template<class Match, class Storage>
inline unsigned bindScalarResultCalls(llvm::Module &module, const List &list,
                                     ImageTypes &types, Match match, Storage storage) {
  using namespace llvm; unsigned changed = 0;
  auto ordinary = [](AttributeList attributes) {
    for (unsigned index : attributes.indexes()) for (Attribute attribute : attributes.getAttributes(index))
      if (attribute.hasAttribute(Attribute::ByVal) || attribute.hasAttribute(Attribute::ByRef) ||
          attribute.hasAttribute(Attribute::InAlloca) || attribute.hasAttribute(Attribute::Preallocated) ||
          attribute.hasAttribute(Attribute::StructRet) || attribute.hasAttribute(Attribute::InReg) ||
          attribute.hasAttribute(Attribute::Nest) || attribute.hasAttribute(Attribute::SwiftSelf) ||
          attribute.hasAttribute(Attribute::SwiftError)) return false;
    return true;
  };
  for (auto &[name, target] : list.sources) {
    auto *source = module.getFunction(name); StringRef originalName(target);
    // Restore only an ignored register C result, with identical arguments.
    // The ordinary import below still checks this native prototype, every
    // argument contract and every callsite. No result value is manufactured.
    auto *signature = source ? ebpfos::discardedRegisterResultPrototype(*source) : nullptr;
    if (signature && !source->isVarArg() && !source->hasAddressTaken() &&
        !source->hasFnAttribute(Attribute::Naked) &&
        !source->getAddressSpace() && source->arg_size() <= 5 &&
        ordinary(source->getAttributes()) &&
        (source->getCallingConv() == CallingConv::C || source->getCallingConv() == CallingConv::Fast)) {
      auto ids = types.image.find(BTF_KIND_FUNC, target);
      auto *proto = ids.size() == 1 ? types.image.type(types.image.type(ids[0])->type) : nullptr;
      auto *result = proto ? types.image.type(types.image.strip(proto->type)) : nullptr;
      bool pointerResult = ebpfos::discardedPointerResultPrototype(*source);
      auto registration = list.entries.find(target);
      // Acquiring a reference and dropping it would leak a verifier-owned
      // resource. An ignored raw pointer never creates such an obligation.
      bool acquires = registration != list.entries.end() &&
          StringRef(registration->second.arguments.back()).contains("KF_ACQUIRE");
      bool resultMatches = result && (pointerResult ? btf_is_ptr(result) && !acquires :
          btf_is_int(result) && !btf_int_offset(result) &&
          (result->size == 1 || result->size == 2 || result->size == 4 || result->size == 8) &&
          btf_int_bits(result) == result->size * 8 &&
          types.describes(proto->type, cast<DIType>(signature->getTypeArray()[0])));
      bool valid = proto && btf_is_func_proto(proto) && btf_vlen(proto) == source->arg_size() &&
          resultMatches;
      for (Argument &arg : source->args())
        valid &= proto && btf_is_func_proto(proto) && arg.getArgNo() < btf_vlen(proto) &&
            match(types, arg.getType(), btf_params(proto)[arg.getArgNo()].type);
      SmallVector<CallInst *, 8> calls;
      for (User *user : source->users()) {
        auto *call = dyn_cast<CallInst>(user);
        if (!call || call->getCalledFunction() != source ||
            call->getFunctionType() != source->getFunctionType() ||
            call->getCallingConv() != source->getCallingConv() ||
            call->isMustTailCall() || call->hasOperandBundles() ||
            !ordinary(call->getAttributes())) { valid = false; break; }
        calls.push_back(call);
      }
      if (valid) {
        SmallVector<Type *, 5> parameters;
        for (Argument &arg : source->args()) parameters.push_back(arg.getType());
        Type *restoredResult = pointerResult ? static_cast<Type *>(PointerType::getUnqual(module.getContext())) :
            IntegerType::get(module.getContext(), btf_int_encoding(result) & BTF_INT_BOOL ? 1 : result->size * 8);
        auto *entry = Function::Create(FunctionType::get(restoredResult, parameters, false),
            source->getLinkage(), "", module);
        entry->copyAttributesFrom(source);
        entry->setCallingConv(source->getCallingConv());
        SmallVector<std::pair<unsigned, MDNode *>, 8> metadata;
        source->getAllMetadata(metadata);
        for (auto [kind, node] : metadata) entry->setMetadata(kind, node);
        entry->setSubprogram(nullptr);
        entry->takeName(source);
        for (CallInst *call : calls) {
          IRBuilder<> builder(call); builder.SetCurrentDebugLocation(call->getDebugLoc());
          SmallVector<Value *, 5> values(call->args());
          auto *replacement = builder.CreateCall(entry, values);
          replacement->setCallingConv(call->getCallingConv());
          replacement->setAttributes(call->getAttributes()); replacement->copyMetadata(*call);
          replacement->setTailCallKind(call->getTailCallKind());
          call->eraseFromParent(); ++changed;
        }
        source->replaceAllUsesWith(entry);
        source->eraseFromParent(); source = entry;
      }
    }
    if (!source || !originalName.consume_front("__ebpfos_native_result_") || source->isVarArg() ||
        source->hasAddressTaken() || source->arg_size() > 4 || !ordinary(source->getAttributes()) ||
        (source->getCallingConv() != CallingConv::C && source->getCallingConv() != CallingConv::Fast)) continue;
    auto oldIds = types.image.find(BTF_KIND_FUNC, originalName), newIds = types.image.find(BTF_KIND_FUNC, target);
    if (oldIds.size() != 1 || newIds.size() != 1) continue;
    auto *original = types.image.type(types.image.type(oldIds[0])->type);
    auto *physical = types.image.type(types.image.type(newIds[0])->type);
    bool discarded = source->getReturnType()->isVoidTy();
    auto *result = discarded ? StructType::get(module.getContext(),
        {Type::getInt64Ty(module.getContext()), Type::getInt64Ty(module.getContext())}) :
        dyn_cast<StructType>(source->getReturnType());
    unsigned count = source->arg_size();
    if (!btf_is_func_proto(original) || !btf_is_func_proto(physical) ||
        btf_vlen(physical) != count + 1 || physical->type || !result || result->isOpaque() ||
        result->isPacked() || result->getNumElements() != 2 ||
        !result->getElementType(0)->isIntegerTy(64) || !result->getElementType(1)->isIntegerTy(64) ||
        !storage(types, result, original->type)) continue;
    auto *record = types.image.type(types.image.strip(original->type));
    auto *pointer = types.image.type(types.image.strip(btf_params(physical)[count].type));
    bool valid = record && btf_is_struct(record) && record->size == 16 && btf_vlen(record) == 2 &&
        pointer && btf_is_ptr(pointer) && types.equivalent(pointer->type, original->type);
    for (unsigned i = 0; valid && i < 2; ++i) {
      auto member = btf_members(record)[i]; auto *type = types.image.type(types.image.strip(member.type));
      valid &= !btf_member_bitfield_size(record, i) && btf_member_bit_offset(record, i) == i * 64 &&
          type && btf_is_int(type) && type->size == 8 && btf_int_bits(type) == 64 && !btf_int_offset(type);
    }
    SmallVector<unsigned, 5> inputs;
    for (unsigned i = 0; i < btf_vlen(original); ++i) {
      unsigned type = btf_params(original)[i].type;
      if (btf_vlen(original) == count || !scalarResultFields(types, type, inputs))
        inputs.push_back(type);
    }
    if (inputs.size() != count) continue;
    SmallVector<Type *, 5> parameters;
    for (Argument &arg : source->args()) {
      unsigned i = arg.getArgNo(); parameters.push_back(arg.getType());
      valid &= match(types, arg.getType(), inputs[i]) &&
          types.equivalent(inputs[i], btf_params(physical)[i].type) &&
          !arg.hasByValAttr() && !arg.hasStructRetAttr() && !arg.hasInAllocaAttr() && !arg.hasPreallocatedAttr() &&
          !arg.hasAttribute(Attribute::ByRef) && !arg.hasAttribute(Attribute::InReg);
    }
    SmallVector<CallInst *, 8> calls;
    for (User *user : source->users()) {
      auto *call = dyn_cast<CallInst>(user);
      if (!call || call->getCalledFunction() != source || call->getFunctionType() != source->getFunctionType() ||
          call->getCallingConv() != source->getCallingConv() || call->isMustTailCall() ||
          !ordinary(call->getAttributes())) { valid = false; break; }
      calls.push_back(call);
    }
    if (!valid) continue;
    parameters.push_back(PointerType::get(module.getContext(), 0));
    source->setName(name + ".scalar.result.native");
    auto *entry = Function::Create(FunctionType::get(Type::getVoidTy(module.getContext()), parameters, false),
        source->getLinkage(), name, module);
    entry->setCallingConv(CallingConv::C); entry->setDSOLocal(source->isDSOLocal());
    AttrBuilder attributes(module.getContext(), source->getAttributes().getFnAttrs());
    attributes.removeAttribute(Attribute::Memory).removeAttribute(Attribute::AllocSize).removeAttribute(Attribute::Speculatable);
    entry->setAttributes(AttributeList::get(module.getContext(), AttributeSet::get(module.getContext(), attributes), {}, {}));
    for (unsigned i = 0; i < count; ++i)
      for (auto attribute : source->getAttributes().getParamAttrs(i)) entry->addParamAttr(i, attribute);
    for (CallInst *call : calls) {
      IRBuilder<> allocation(&*call->getFunction()->getEntryBlock().getFirstInsertionPt());
      auto *buffer = allocation.CreateAlloca(result, nullptr, "native.scalar.result"); buffer->setAlignment(Align(8));
      IRBuilder<> builder(call); builder.SetCurrentDebugLocation(call->getDebugLoc());
      auto *extent = builder.getInt64(16); builder.CreateLifetimeStart(buffer, extent);
      builder.CreateStore(ConstantAggregateZero::get(result), buffer);
      SmallVector<Value *, 5> arguments;
      for (Use &argument : call->args()) arguments.push_back(argument.get());
      arguments.push_back(buffer); auto *replacement = builder.CreateCall(entry, arguments);
      replacement->setCallingConv(CallingConv::C); replacement->setAttributes(entry->getAttributes());
      if (!discarded) call->replaceAllUsesWith(builder.CreateLoad(result, buffer));
      builder.CreateLifetimeEnd(buffer, extent);
      call->eraseFromParent(); ++changed;
    }
    source->eraseFromParent();
  }
  return changed;
}
}
