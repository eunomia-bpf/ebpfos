// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <optional>
#include "../debug_linkage.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include "llvm/TargetParser/Triple.h"

namespace ebpfos {
// This storage belongs to the compiler's call, not a kernel object. Preserve
// the complete physical register aggregate and the logical source signature.
// Only integer payloads are supported: transporting a pointer as bytes would
// need the separate memory model. Indirect and exceptional calls stay intact.
inline bool integerResultSource(llvm::DIType *type,
                                llvm::SmallPtrSetImpl<llvm::DIType *> &active) {
  using namespace llvm;
  if (!type || !active.insert(type).second) return false;
  bool supported = false;
  if (auto *alias = dyn_cast<DIDerivedType>(type)) {
    auto tag = alias->getTag();
    supported = alias->getAnnotations().empty() &&
        (tag == dwarf::DW_TAG_typedef || tag == dwarf::DW_TAG_const_type ||
         tag == dwarf::DW_TAG_volatile_type || tag == dwarf::DW_TAG_restrict_type) &&
        integerResultSource(alias->getBaseType(), active);
  } else if (auto *basic = dyn_cast<DIBasicType>(type)) {
    auto encoding = basic->getEncoding();
    supported = basic->getSizeInBits() && basic->getSizeInBits() <= 64 &&
        (encoding == dwarf::DW_ATE_boolean || encoding == dwarf::DW_ATE_signed ||
         encoding == dwarf::DW_ATE_unsigned || encoding == dwarf::DW_ATE_signed_char ||
         encoding == dwarf::DW_ATE_unsigned_char);
  } else if (auto *record = dyn_cast<DICompositeType>(type)) {
    auto tag = record->getTag();
    if (!record->isForwardDecl() && record->getAnnotations().empty() &&
        !record->isTypePassByReference() && record->getSizeInBits() &&
        record->getSizeInBits() <= 2048) {
      if (tag == dwarf::DW_TAG_enumeration_type) supported = true;
      else if (tag == dwarf::DW_TAG_array_type)
        supported = integerResultSource(record->getBaseType(), active);
      else if (tag == dwarf::DW_TAG_structure_type || tag == dwarf::DW_TAG_union_type ||
               tag == dwarf::DW_TAG_class_type) {
        supported = !record->getElements().empty();
        SmallVector<std::pair<uint64_t, uint64_t>, 8> spans;
        for (DINode *node : record->getElements()) {
          auto *member = dyn_cast<DIDerivedType>(node);
          if (!member || member->getTag() != dwarf::DW_TAG_member || member->isStaticMember() ||
              !member->getAnnotations().empty() || !integerResultSource(member->getBaseType(), active)) {
            supported = false; break;
          }
          uint64_t offset = member->getOffsetInBits(), bits = member->getSizeInBits();
          if (!bits || offset > record->getSizeInBits() || bits > record->getSizeInBits() - offset) {
            supported = false; break;
          }
          DIType *base = member->getBaseType();
          while (auto *alias = dyn_cast<DIDerivedType>(base)) base = alias->getBaseType();
          if (!base || (member->isBitField() ? bits > base->getSizeInBits() : bits != base->getSizeInBits())) {
            supported = false; break;
          }
          if (tag != dwarf::DW_TAG_union_type)
            for (auto [first, last] : spans)
              if (offset < last && first < offset + bits) supported = false;
          spans.emplace_back(offset, offset + bits);
        }
      }
    }
  }
  active.erase(type);
  return supported;
}
inline bool integerResultStorage(llvm::Type *type) {
  using namespace llvm;
  if (auto *integer = dyn_cast<IntegerType>(type)) return integer->getBitWidth() <= 64;
  if (auto *array = dyn_cast<ArrayType>(type))
    return array->getNumElements() && integerResultStorage(array->getElementType());
  auto *record = dyn_cast<StructType>(type);
  return record && !record->isOpaque() && record->getNumElements() &&
      llvm::all_of(record->elements(), integerResultStorage);
}
inline void integerResultLayout(llvm::Type *type, llvm::raw_ostream &out) {
  using namespace llvm;
  if (auto *integer = dyn_cast<IntegerType>(type)) out << 'i' << integer->getBitWidth();
  else if (auto *array = dyn_cast<ArrayType>(type)) {
    out << '[' << array->getNumElements() << ':';
    integerResultLayout(array->getElementType(), out); out << ']';
  } else {
    auto *record = cast<StructType>(type);
    out << (record->isPacked() ? "p{" : "{");
    for (Type *field : record->elements()) { integerResultLayout(field, out); out << ';'; }
    out << '}';
  }
}
inline uint64_t integerResultPayloadBits(llvm::Type *type,
                                         const llvm::DataLayout &layout) {
  using namespace llvm;
  if (auto *integer = dyn_cast<IntegerType>(type)) return integer->getBitWidth();
  if (auto *array = dyn_cast<ArrayType>(type))
    return (array->getNumElements() - 1) * layout.getTypeAllocSizeInBits(array->getElementType()).getFixedValue() +
        integerResultPayloadBits(array->getElementType(), layout);
  auto *record = cast<StructType>(type);
  const auto *storage = layout.getStructLayout(record);
  uint64_t end = 0;
  for (unsigned i = 0; i < record->getNumElements(); ++i)
    end = std::max(end, storage->getElementOffsetInBits(i) +
        integerResultPayloadBits(record->getElementType(i), layout));
  return end;
}
inline std::optional<uint64_t> integerResultBytes(llvm::Function &function) {
  using namespace llvm;
  Type *result = function.getReturnType();
  auto *scope = function.getSubprogram();
  if (!result->isAggregateType() || !result->isSized() || !integerResultStorage(result) ||
      !scope || !scope->getType() || !scope->getType()->getTypeArray().size()) return std::nullopt;
  auto size = function.getParent()->getDataLayout().getTypeAllocSize(result);
  if (size.isScalable() || !size.getFixedValue() || size.getFixedValue() > 256) return std::nullopt;
  auto *source = dyn_cast_or_null<DIType>(scope->getType()->getTypeArray()[0]);
  SmallPtrSet<DIType *, 16> active;
  if (!integerResultSource(source, active)) return std::nullopt;
  while (auto *alias = dyn_cast<DIDerivedType>(source)) source = alias->getBaseType();
  // Native register coercions can have more trailing allocation padding than
  // the source object: {i64,i16} carries all ten bytes in a sixteen-byte slot.
  // Require the exact payload end, not just an arbitrary smaller source size.
  uint64_t sourceBits = source->getSizeInBits();
  bool complete = sourceBits == size.getFixedValue() * 8 ||
      (sourceBits < size.getFixedValue() * 8 && sourceBits % 8 == 0 &&
       sourceBits == integerResultPayloadBits(result, function.getParent()->getDataLayout()));
  return complete ?
      std::optional<uint64_t>(size.getFixedValue()) : std::nullopt;
}
// Native C returns larger integer records through an LLVM sret argument.
// It is already caller-owned result storage, not a kernel object argument.
inline std::optional<uint64_t> integerSRetBytes(llvm::Function &function) {
  using namespace llvm;
  auto *scope = function.getSubprogram();
  if (!function.getReturnType()->isVoidTy() || function.arg_empty() ||
      !function.getArg(0)->hasStructRetAttr() || !scope || !scope->getType()) return std::nullopt;
  auto signature = scope->getType()->getTypeArray();
  // The source signature has a C result and omits the leading hidden pointer.
  if (signature.size() != function.arg_size()) return std::nullopt;
  auto *argument = function.getArg(0);
  Type *storage = argument->getParamStructRetType();
  if (!argument->getType()->isPointerTy() || argument->getType()->getPointerAddressSpace() ||
      !argument->hasNoCaptureAttr() || !argument->hasAttribute(Attribute::WriteOnly) ||
      argument->hasByValAttr() || argument->hasInAllocaAttr() || argument->hasPreallocatedAttr() ||
      !storage || !storage->isAggregateType() || !storage->isSized() || !integerResultStorage(storage))
    return std::nullopt;
  auto size = function.getParent()->getDataLayout().getTypeAllocSize(storage);
  if (size.isScalable() || !size.getFixedValue() || size.getFixedValue() > 256) return std::nullopt;
  auto *source = dyn_cast_or_null<DIType>(signature[0]);
  SmallPtrSet<DIType *, 16> active;
  if (!integerResultSource(source, active)) return std::nullopt;
  while (auto *alias = dyn_cast<DIDerivedType>(source)) source = alias->getBaseType();
  return source->getSizeInBits() == size.getFixedValue() * 8 ?
      std::optional<uint64_t>(size.getFixedValue()) : std::nullopt;
}
// LTO may remove sret from a private, explicit result pointer without updating
// the C debug signature. Recover that physical slot from the actual source
// result binding and shifted whole-argument bindings, never from an LLVM
// record spelling. Only closed integer result storage is supported.
inline std::optional<uint64_t> implicitIntegerSRetBytes(llvm::Function &function) {
  using namespace llvm;
  auto *scope=function.getSubprogram();
  if(function.isDeclaration() || !function.getReturnType()->isVoidTy() ||
      function.arg_empty() || !scope || !scope->getType())return {};
  auto signature=scope->getType()->getTypeArray();
  auto *output=function.getArg(0);
  if(signature.size()!=function.arg_size() || output->hasStructRetAttr() ||
      !output->getType()->isPointerTy() || output->getType()->getPointerAddressSpace() ||
      !output->hasNoCaptureAttr() || !output->hasNonNullAttr() ||
      !output->hasAttribute(Attribute::NoAlias) || !output->hasAttribute(Attribute::WriteOnly) ||
      output->hasByValAttr() || output->hasInAllocaAttr() || output->hasPreallocatedAttr())return {};
  auto *source=dyn_cast_or_null<DIType>(signature[0]);
  SmallPtrSet<DIType *,16> active;
  if(!integerResultSource(source,active))return {};
  auto strip=[](DIType *type) {
    while(auto *alias=dyn_cast_or_null<DIDerivedType>(type)) {
      auto tag=alias->getTag();
      if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
          tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
      type=alias->getBaseType();
    }
    return type;
  };
  auto *record=dyn_cast_or_null<DICompositeType>(strip(source));
  if(!record || (record->getTag()!=dwarf::DW_TAG_structure_type &&
      record->getTag()!=dwarf::DW_TAG_class_type && record->getTag()!=dwarf::DW_TAG_union_type) ||
      record->getSizeInBits()%8)return {};
  uint64_t bytes=record->getSizeInBits()/8;
  SmallVector<bool,8> bound(function.arg_size(),false);
  bool resultBinding=false,conflict=false;
  auto observe=[&](DILocalVariable *variable,DIExpression *expression,Value *value,bool address) {
    if(expression->getNumElements())return;
    if(address && value==output && strip(variable->getType())==record)resultBinding=true;
    auto *argument=dyn_cast_or_null<Argument>(value);
    if(address || !argument || argument->getParent()!=&function || argument==output ||
        variable->getScope()!=scope || !variable->getArg())return;
    unsigned index=argument->getArgNo();
    auto *type=dyn_cast_or_null<DIType>(signature[index]);
    auto *physical=strip(type);
    bool matches=variable->getArg()==index && variable->getType()==type && physical &&
        (argument->getType()->isIntegerTy() || argument->getType()->isPointerTy()) &&
        (argument->getType()->isPointerTy()==(physical->getTag()==dwarf::DW_TAG_pointer_type)) &&
        physical->getSizeInBits()==function.getParent()->getDataLayout().getTypeSizeInBits(argument->getType());
    conflict|=!matches;bound[index]=matches;
  };
  for(Instruction &instruction:instructions(function)) {
    if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))
      if(value->getNumVariableLocationOps()==1)
        observe(value->getVariable(),value->getExpression(),value->getVariableLocationOp(0),
            isa<DbgDeclareInst>(value));
    for(DPValue &value:instruction.getDbgValueRange())
      if(value.getNumVariableLocationOps()==1)
        observe(value.getVariable(),value.getExpression(),value.getVariableLocationOp(0),value.isDbgDeclare());
  }
  if(!resultBinding) {
    // Optimization may leave only fragments of the returned value in the
    // callee. Its actual callers still bind the complete C result object.
    // Require every retained use to pass that exact, caller-owned source
    // record at offset zero; an equal LLVM layout alone establishes nothing.
    bool called=false,closed=true;
    for(Use &use:function.uses()) {
      auto *call=dyn_cast<CallInst>(use.getUser());
      if(!call || !call->isCallee(&use) || call->getCalledFunction()!=&function ||
          call->getFunctionType()!=function.getFunctionType() ||
          call->getCallingConv()!=function.getCallingConv() || call->isMustTailCall() ||
          call->hasOperandBundles()) {closed=false;break;}
      int64_t offset=0;
      auto *allocation=dyn_cast<AllocaInst>(GetPointerBaseWithConstantOffset(
          call->getArgOperand(0),offset,function.getParent()->getDataLayout()));
      auto *count=allocation ? dyn_cast<ConstantInt>(allocation->getArraySize()) : nullptr;
      if(!allocation || offset || !count || !count->isOne() ||
          allocation->getAddressSpace() || !allocation->getAllocatedType()->isSized() ||
          !integerResultStorage(allocation->getAllocatedType()) ||
          function.getParent()->getDataLayout().getTypeAllocSize(allocation->getAllocatedType())!=bytes) {
        closed=false;break;
      }
      bool described=false,bad=false;
      auto binding=[&](DILocalVariable *variable,DIExpression *expression,Value *address) {
        if(address!=allocation || expression->getNumElements())return;
        described=true;
        bad|=!variable->getAnnotations().empty() || strip(variable->getType())!=record;
      };
      for(Instruction &instruction:instructions(call->getFunction())) {
        if(auto *value=dyn_cast<DbgDeclareInst>(&instruction))
          binding(value->getVariable(),value->getExpression(),value->getAddress());
        else if(auto *value=dyn_cast<DbgAssignIntrinsic>(&instruction))
          if(!value->getExpression()->getNumElements())
            binding(value->getVariable(),value->getAddressExpression(),value->getAddress());
        for(DPValue &value:instruction.getDbgValueRange())
          if(value.isDbgDeclare() && value.getNumVariableLocationOps()==1)
            binding(value.getVariable(),value.getExpression(),value.getVariableLocationOp(0));
          else if(value.isDbgAssign() && !value.getExpression()->getNumElements())
            binding(value.getVariable(),value.getAddressExpression(),value.getAddress());
      }
      if(!described || bad) {closed=false;break;}
      called=true;
    }
    resultBinding=called && closed;
  }
  if(!resultBinding || conflict || llvm::any_of(ArrayRef<bool>(bound).drop_front(),[](bool value){return !value;}))return {};
  const auto &layout=function.getParent()->getDataLayout();
  SmallVector<std::pair<Value *,int64_t>,16> pending{{output,0}};
  DenseMap<Value *,int64_t> seen;bool written=false;
  while(!pending.empty()) {
    auto [value,offset]=pending.pop_back_val();
    auto [found,inserted]=seen.try_emplace(value,offset);
    if(!inserted){if(found->second!=offset)return {};continue;}
    for(User *user:value->users()) {
      if(isa<DbgVariableIntrinsic>(user))continue;
      if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
        APInt next(layout.getIndexSizeInBits(0),offset,true);
        if(gep->getPointerOperand()!=value || gep->getPointerAddressSpace() ||
            !gep->accumulateConstantOffset(layout,next) || !next.isSignedIntN(64))return {};
        pending.push_back({gep,next.getSExtValue()});continue;
      }
      if(auto *cast=dyn_cast<BitCastInst>(user)) {
        if(!cast->getType()->isPointerTy() || cast->getType()->getPointerAddressSpace())return {};
        pending.push_back({cast,offset});continue;
      }
      auto *store=dyn_cast<StoreInst>(user);
      if(!store || store->getPointerOperand()!=value || !store->getValueOperand()->getType()->isIntegerTy() ||
          store->getValueOperand()->getType()->getIntegerBitWidth()>64 || offset<0 ||
          uint64_t(offset)>=bytes || layout.getTypeStoreSize(store->getValueOperand()->getType())>bytes-uint64_t(offset))return {};
      written=true;
    }
  }
  return written ? std::optional<uint64_t>(bytes) : std::nullopt;
}
inline unsigned lowerIntegerSRetABI(llvm::Module &module, bool implicitOnly=false) {
  using namespace llvm;
  const auto &layout = module.getDataLayout();
  if ((!implicitOnly && !Triple(module.getTargetTriple()).isBPF()) || layout.getPointerSizeInBits(0) != 64 ||
      layout.isNonIntegralAddressSpace(0)) return 0;
  unsigned changed = 0;
  for (Function &function : module) {
    auto size = implicitOnly ? std::optional<uint64_t>() : integerSRetBytes(function);
    bool implicit=!size;
    if(implicit)size=implicitIntegerSRetBytes(function);
    if (!size || function.isVarArg() || function.isInterposable() ||
        function.hasFnAttribute(Attribute::Naked)) continue;
    bool closed = !llvm::any_of(instructions(function), [](Instruction &instruction) {
      auto *call = dyn_cast<CallBase>(&instruction);
      return call && call->isMustTailCall();
    });
    SmallVector<CallInst *, 8> calls;
    Type *storage = function.getArg(0)->getParamStructRetType();
    for (Use &use : function.uses()) {
      auto *call = dyn_cast<CallInst>(use.getUser());
      if (!call || !call->isCallee(&use) || call->getCalledFunction() != &function ||
          call->getFunctionType() != function.getFunctionType() || call->isMustTailCall() ||
          call->hasOperandBundles() || call->getParamStructRetType(0) != storage) {
        closed = false; break;
      }
      calls.push_back(call);
    }
    if (!closed) continue;
    auto *scope = function.getSubprogram();
    auto signature = scope->getType()->getTypeArray();
    if (!function.getMetadata("ebpfos.source.value-abi"))
      function.setMetadata("ebpfos.source.value-abi", MDNode::get(module.getContext(), {scope->getType()}));
    std::string physical;
    raw_string_ostream description(physical); description << "sret:";
    if(implicit)description << "bytes" << *size;
    else integerResultLayout(storage, description);
    function.addFnAttr("ebpfos.integer.result", description.str());
    DIBuilder debug(module, true);
    auto *byte = debug.createBasicType("unsigned char", 8, dwarf::DW_ATE_unsigned_char);
    auto *array = debug.createArrayType(*size * 8, 8, byte,
        debug.getOrCreateArray({debug.getOrCreateSubrange(0, *size)}));
    auto *pointer = debug.createPointerType(array, 64);
    SmallVector<Metadata *, 8> types{nullptr, pointer};
    for (unsigned index = 1; index < signature.size(); ++index) types.push_back(signature[index]);
    auto *type = debug.createSubroutineType(debug.getOrCreateTypeArray(types));
    if (function.isDeclaration()) {
      function.setSubprogram(DISubprogram::get(module.getContext(), scope->getScope(), scope->getName(),
          scope->getLinkageName(), scope->getFile(), scope->getLine(), type, scope->getScopeLine(),
          scope->getContainingType(), scope->getVirtualIndex(), scope->getThisAdjustment(), scope->getFlags(),
          scope->getSPFlags(), scope->getUnit(), scope->getTemplateParams(), scope->getDeclaration(), nullptr,
          scope->getThrownTypes(), scope->getAnnotations(), scope->getTargetFuncName()));
    } else {
      auto *revised = MDNode::replaceWithDistinct(scope->clone());
      rebaseDebugSubprogram(function, revised); scope = revised;
      DenseMap<DILocalVariable *, DILocalVariable *> locals;
      auto local = [&](DILocalVariable *variable) {
        if (variable->getScope() != scope || !variable->getArg()) return variable;
        auto [found, inserted] = locals.try_emplace(variable, nullptr);
        if (inserted) found->second = DILocalVariable::get(module.getContext(), scope,
            variable->getName(), variable->getFile(), variable->getLine(), variable->getType(),
            variable->getArg() + 1, variable->getFlags(), variable->getAlignInBits(), variable->getAnnotations());
        return found->second;
      };
      SmallVector<Metadata *, 8> retained;
      for (DINode *node : scope->getRetainedNodes())
        retained.push_back(isa<DILocalVariable>(node) ? local(cast<DILocalVariable>(node)) : node);
      for (Instruction &instruction : instructions(function)) {
        if (auto *value = dyn_cast<DbgVariableIntrinsic>(&instruction)) value->setVariable(local(value->getVariable()));
        for (DPValue &value : instruction.getDbgValueRange()) value.setVariable(local(value.getVariable()));
      }
      auto annotations = debug.getOrCreateArray({MDTuple::get(module.getContext(), {
          MDString::get(module.getContext(), "btf_decl_tag"), MDString::get(module.getContext(), "arg:nonnull")})});
      retained.push_back(debug.createParameterVariable(scope, "integer_result", 1,
          scope->getFile(), scope->getLine(), pointer, false, DINode::FlagArtificial, annotations));
      scope->replaceType(type); scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
    }
    debug.finalize();
    function.removeParamAttr(0, Attribute::StructRet);
    for (CallInst *call : calls) call->removeParamAttr(0, Attribute::StructRet);
    errs() << "integer_sret_abi " << function.getName() << " bytes=" << *size << '\n';
    ++changed;
  }
  return changed;
}
inline unsigned lowerIntegerResultABI(llvm::Module &module) {
  using namespace llvm;
  if (!Triple(module.getTargetTriple()).isBPF()) return 0;
  const auto &layout = module.getDataLayout();
  if (layout.getPointerSizeInBits(0) != 64 || layout.isNonIntegralAddressSpace(0)) return 0;
  SmallVector<Function *, 16> functions;
  for (Function &function : module) functions.push_back(&function);
  unsigned changed = 0;
  for (Function *old : functions) {
    Type *result = old->getReturnType();
    auto *scope = old->getSubprogram();
    auto size = integerResultBytes(*old);
    if (!size ||
        old->isVarArg() || old->isInterposable() || old->isUsedByMetadata() ||
        !scope || !scope->getType() || scope->getType()->getTypeArray().size() != old->arg_size() + 1)
      continue;
    // A musttail caller must return immediately with the unchanged ABI.
    if (!old->isDeclaration() && llvm::any_of(instructions(old), [](Instruction &instruction) {
          auto *call = dyn_cast<CallInst>(&instruction);
          return call && call->isMustTailCall();
        })) continue;
    uint64_t bytes = *size;
    auto signature = scope->getType()->getTypeArray();
    SmallVector<CallInst *, 8> calls;
    bool closed = true;
    for (Use &use : old->uses()) {
      auto *call = dyn_cast<CallInst>(use.getUser());
      if (!call || !call->isCallee(&use) || call->getCalledFunction() != old ||
          call->getFunctionType() != old->getFunctionType() || call->isMustTailCall() ||
          call->hasOperandBundles()) { closed = false; break; }
      calls.push_back(call);
    }
    if (!closed) continue;
    SmallVector<Type *, 8> parameters(old->getFunctionType()->params());
    parameters.push_back(PointerType::get(module.getContext(), 0));
    auto *next = Function::Create(FunctionType::get(Type::getVoidTy(module.getContext()), parameters, false),
        old->getLinkage(), old->getAddressSpace(), "", &module);
    next->copyAttributesFrom(old);
    auto attributes = [&](AttributeList original) {
      SmallVector<AttributeSet, 8> args;
      for (unsigned i = 0; i < old->arg_size(); ++i) {
        AttrBuilder argument(module.getContext(), original.getParamAttrs(i));
        argument.removeAttribute(Attribute::Returned);
        args.push_back(AttributeSet::get(module.getContext(), argument));
      }
      AttrBuilder output(module.getContext());
      output.addAttribute(Attribute::NoCapture).addAttribute(Attribute::WriteOnly);
      args.push_back(AttributeSet::get(module.getContext(), output));
      AttrBuilder function(module.getContext(), original.getFnAttrs());
      // A formerly pure function now writes its private ABI result storage.
      function.removeAttribute(Attribute::Memory).removeAttribute(Attribute::Speculatable);
      return AttributeList::get(module.getContext(), AttributeSet::get(module.getContext(), function), {}, args);
    };
    next->setAttributes(attributes(old->getAttributes()));
    SmallVector<std::pair<unsigned, MDNode *>, 8> metadata;
    old->getAllMetadata(metadata);
    for (auto [kind, node] : metadata) next->setMetadata(kind, node);
    if (!next->getMetadata("ebpfos.source.value-abi"))
      next->setMetadata("ebpfos.source.value-abi", MDNode::get(module.getContext(), {scope->getType()}));
    std::string physical;
    raw_string_ostream description(physical); integerResultLayout(result, description);
    next->addFnAttr("ebpfos.integer.result", description.str());
    next->takeName(old);
    bool definition = !old->isDeclaration();
    if (definition) next->splice(next->begin(), old);
    for (Argument &argument : old->args()) {
      auto *replacement = next->getArg(argument.getArgNo()); replacement->takeName(&argument);
      argument.replaceAllUsesWith(replacement);
    }
    auto *output = next->getArg(next->arg_size() - 1); output->setName("integer.result");
    if (definition) {
      SmallVector<ReturnInst *, 8> returns;
      for (Instruction &instruction : instructions(next))
        if (auto *ret = dyn_cast<ReturnInst>(&instruction)) returns.push_back(ret);
      for (ReturnInst *ret : returns) {
        IRBuilder<> builder(ret); builder.SetCurrentDebugLocation(ret->getDebugLoc());
        builder.CreateAlignedStore(ret->getReturnValue(), output, layout.getABITypeAlign(result));
        builder.CreateRetVoid(); ret->eraseFromParent();
      }
    }
    DIBuilder debug(module, true);
    auto *byte = debug.createBasicType("unsigned char", 8, dwarf::DW_ATE_unsigned_char);
    auto *storage = debug.createArrayType(bytes * 8, 8, byte,
        debug.getOrCreateArray({debug.getOrCreateSubrange(0, bytes)}));
    auto *pointer = debug.createPointerType(storage, 64);
    SmallVector<Metadata *, 8> types(signature.begin(), signature.end());
    types[0] = nullptr; types.push_back(pointer);
    auto *type = debug.createSubroutineType(debug.getOrCreateTypeArray(types));
    if (definition) {
      auto *revised = MDNode::replaceWithDistinct(scope->clone());
      rebaseDebugSubprogram(*next, revised); scope = revised; scope->replaceType(type);
      auto annotations = debug.getOrCreateArray({MDTuple::get(module.getContext(), {
          MDString::get(module.getContext(), "btf_decl_tag"), MDString::get(module.getContext(), "arg:nonnull")})});
      auto nodes = scope->getRetainedNodes();
      SmallVector<Metadata *, 8> retained(nodes.begin(), nodes.end());
      retained.push_back(debug.createParameterVariable(scope, "integer_result", next->arg_size(),
          scope->getFile(), scope->getLine(), pointer, false, DINode::FlagArtificial, annotations));
      scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
    } else {
      next->setSubprogram(DISubprogram::get(module.getContext(), scope->getScope(), scope->getName(),
          scope->getLinkageName(), scope->getFile(), scope->getLine(), type, scope->getScopeLine(),
          scope->getContainingType(), scope->getVirtualIndex(), scope->getThisAdjustment(), scope->getFlags(),
          scope->getSPFlags(), scope->getUnit(), scope->getTemplateParams(), scope->getDeclaration(), nullptr,
          scope->getThrownTypes(), scope->getAnnotations(), scope->getTargetFuncName()));
    }
    debug.finalize(); old->setSubprogram(nullptr);
    for (CallInst *call : calls) {
      IRBuilder<> entry(&*call->getFunction()->getEntryBlock().getFirstInsertionPt());
      auto *slot = entry.CreateAlloca(result, nullptr, "integer.result.storage");
      slot->setAlignment(layout.getABITypeAlign(result));
      IRBuilder<> builder(call); builder.SetCurrentDebugLocation(call->getDebugLoc());
      builder.CreateLifetimeStart(slot, builder.getInt64(bytes));
      // Padding also belongs to this private frame. Initialize it explicitly;
      // no source object or field is written by this initialization.
      builder.CreateMemSet(slot, builder.getInt8(0), bytes, slot->getAlign());
      SmallVector<Value *, 8> values(call->args()); values.push_back(slot);
      auto *replacement = builder.CreateCall(next, values);
      replacement->setCallingConv(call->getCallingConv());
      replacement->setAttributes(attributes(call->getAttributes()));
      replacement->setDebugLoc(call->getDebugLoc()); replacement->copyMetadata(*call);
      Value *value = builder.CreateAlignedLoad(result, slot, slot->getAlign(), "integer.result.value");
      builder.CreateLifetimeEnd(slot, builder.getInt64(bytes));
      call->replaceAllUsesWith(value); call->eraseFromParent();
    }
    assert(old->use_empty()); old->eraseFromParent(); ++changed;
    errs() << "INTEGER_RESULT_ABI " << next->getName() << " bytes=" << bytes << '\n';
  }
  return changed;
}
} // namespace ebpfos
