// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
#include <llvm/BinaryFormat/Dwarf.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/DebugInfoMetadata.h>
#include <llvm/IR/Module.h>
#include <llvm/TargetParser/Triple.h>

namespace ebpfos::native_set {
inline unsigned nativeEntryLandingPadBytes(const llvm::Function &function) {
  auto *branch=llvm::mdconst::dyn_extract_or_null<llvm::ConstantInt>(
    function.getParent()->getModuleFlag("cf-protection-branch"));
  return branch&&!branch->isZero()&&!function.hasFnAttribute(llvm::Attribute::NoCfCheck)?4:0;
}
// On Linux x86-64 a zero-argument fastcc integer/void function uses the same
// return register and stack call/return convention as C. There are no argument
// registers to remap. Retain fastcc on the body and all its native callers;
// the normal entry importer still checks the complete actual image prototype.
// Physical arity alone is insufficient: optimization may have dropped source
// parameters, so require the retained complete source signature too.
inline bool nativeEntryRegisterConvention(const llvm::Function &function) {
  using namespace llvm;
  if(function.getCallingConv()==CallingConv::C)return true;
  auto *scope=function.getSubprogram();
  auto *type=function.getReturnType();
  return function.getCallingConv()==CallingConv::Fast &&
    Triple(function.getParent()->getTargetTriple()).getArch()==Triple::x86_64 &&
    Triple(function.getParent()->getTargetTriple()).isOSLinux() &&
    function.arg_empty() && !function.isVarArg() && scope && scope->getType() &&
    scope->getType()->getTypeArray().size()==1 &&
    (type->isVoidTy() || (type->isIntegerTy() && type->getIntegerBitWidth()<=64));
}
// Rewrite a closed native definition and all its calls together. This is an
// ABI change in the native compilation, not permission to call fastcc as C.
// Keeping its source address observable prevents IPO from specializing the
// public entry again.
struct NativeEntryConvention {
  llvm::Function *function = nullptr;
  llvm::SmallVector<llvm::CallBase *, 8> calls;

  static llvm::DIType *unqualifiedSource(llvm::DIType *source) {
    using namespace llvm;
    for (unsigned depth = 0; source && depth < 32; ++depth) {
      auto *derived = dyn_cast<DIDerivedType>(source);
      if (!derived || !(derived->getTag() == dwarf::DW_TAG_typedef ||
          derived->getTag() == dwarf::DW_TAG_const_type ||
          derived->getTag() == dwarf::DW_TAG_volatile_type ||
          derived->getTag() == dwarf::DW_TAG_restrict_type)) break;
      source = derived->getBaseType();
    }
    return source;
  }

  static bool sourceRegister(llvm::Type *physical, llvm::DIType *source) {
    using namespace llvm;
    source = unqualifiedSource(source);
    if (physical->isVoidTy()) return !source;
    if (!source) return false;
    if (physical->isPointerTy()) {
      auto *pointer = dyn_cast<DIDerivedType>(source);
      return physical->getPointerAddressSpace() == 0 && pointer &&
          pointer->getTag() == dwarf::DW_TAG_pointer_type &&
          pointer->getSizeInBits() == 64 &&
          pointer->getAnnotations().empty() &&
          (!pointer->getDWARFAddressSpace() || !*pointer->getDWARFAddressSpace());
    }
    if (!physical->isIntegerTy() || physical->getIntegerBitWidth() > 64)
      return false;
    if (auto *basic = dyn_cast<DIBasicType>(source)) {
      unsigned encoding = basic->getEncoding();
      bool integer = encoding == dwarf::DW_ATE_signed ||
          encoding == dwarf::DW_ATE_unsigned ||
          encoding == dwarf::DW_ATE_signed_char ||
          encoding == dwarf::DW_ATE_unsigned_char ||
          encoding == dwarf::DW_ATE_boolean;
      return integer && (source->getSizeInBits() == physical->getIntegerBitWidth() ||
          (encoding == dwarf::DW_ATE_boolean && physical->isIntegerTy(1)));
    }
    auto *enumeration = dyn_cast<DICompositeType>(source);
    return enumeration && enumeration->getTag() == dwarf::DW_TAG_enumeration_type &&
        enumeration->getSizeInBits() == physical->getIntegerBitWidth();
  }

  static bool sourceBinding(llvm::Argument &argument, llvm::DIType *source,
                            llvm::DIExpression *expression) {
    using namespace llvm;
    if (expression->getNumElements() == 0) return true;
    // Clang describes C _Bool's byte representation by zero-extending the
    // existing i1 formal. This is a debug expression, not an argument shuffle
    // or executable conversion. Require the exact source type and C ABI.
    auto *boolean = dyn_cast_or_null<DIBasicType>(unqualifiedSource(source));
    const uint64_t representation[] = {dwarf::DW_OP_LLVM_convert, 1,
      dwarf::DW_ATE_unsigned, dwarf::DW_OP_LLVM_convert, 8,
      dwarf::DW_ATE_unsigned, dwarf::DW_OP_stack_value};
    return argument.getType()->isIntegerTy(1) &&
        argument.hasAttribute(Attribute::ZExt) && boolean &&
        boolean->getEncoding() == dwarf::DW_ATE_boolean &&
        boolean->getSizeInBits() == 8 &&
        expression->getElements() == ArrayRef<uint64_t>(representation);
  }

  static bool sourceSignature(llvm::Function &candidate) {
    using namespace llvm;
    Triple target(candidate.getParent()->getTargetTriple());
    auto *scope = candidate.getSubprogram();
    auto *signature = scope ? scope->getType() : nullptr;
    if (target.getArch() != Triple::x86_64 || !target.isOSLinux() ||
        candidate.getParent()->getDataLayout().getPointerSizeInBits() != 64 ||
        candidate.isDeclaration() || candidate.isVarArg() ||
        candidate.getAddressSpace() || candidate.arg_size() > 6 || !signature ||
        (signature->getCC() && signature->getCC() != dwarf::DW_CC_normal) ||
        signature->getTypeArray().size() != candidate.arg_size() + 1)
      return false;
    auto types = signature->getTypeArray();
    if (!sourceRegister(candidate.getReturnType(), dyn_cast_or_null<DIType>(types[0])))
      return false;
    for (Argument &argument : candidate.args()) {
      if (!sourceRegister(argument.getType(),
                          dyn_cast_or_null<DIType>(types[argument.getArgNo()+1])))
        return false;
      for (auto kind : {Attribute::ByVal, Attribute::ByRef, Attribute::StructRet,
          Attribute::InAlloca, Attribute::Preallocated, Attribute::InReg,
          Attribute::Nest, Attribute::SwiftSelf, Attribute::SwiftError,
          Attribute::SwiftAsync})
        if (argument.hasAttribute(kind)) return false;
      // A matching arity does not establish original argument order. Require
      // the frontend's direct entry binding for each original formal too.
      bool bound = false;
      for (Instruction &instruction : candidate.getEntryBlock()) {
        auto inspect = [&](DILocalVariable *variable, DIExpression *expression,
                           Value *value) {
          if (variable->getScope() == scope &&
              variable->getArg() == argument.getArgNo()+1 &&
              sourceBinding(argument, dyn_cast_or_null<DIType>(types[argument.getArgNo()+1]),
                            expression) && value == &argument)
            bound = true;
        };
        if (auto *value = dyn_cast<DbgValueInst>(&instruction);
            value && value->getNumVariableLocationOps() == 1)
          inspect(value->getVariable(), value->getExpression(),
                  value->getVariableLocationOp(0));
        for (DPValue &value : instruction.getDbgValueRange())
          if (value.isDbgValue() && value.getNumVariableLocationOps() == 1)
            inspect(value.getVariable(), value.getExpression(),
                    value.getVariableLocationOp(0));
        // Static allocas precede the frontend formal bindings but cannot
        // change their values or source argument order.
        if (!isa<DbgInfoIntrinsic>(instruction) &&
            !(isa<AllocaInst>(instruction) && cast<AllocaInst>(instruction).isStaticAlloca())) break;
      }
      // Optimization can replace the debug value of a retained, unused C
      // formal with poison. Its register still occupies the source position,
      // but the body cannot observe its value. Arity/types above remain exact;
      // every argument consumed by the body still needs its original binding.
      if (!bound && !argument.use_empty()) return false;
    }
    return true;
  }

  bool plan(llvm::Function &candidate) {
    using namespace llvm;
    function = nullptr; calls.clear();
    if (!candidate.hasLocalLinkage() || candidate.getCallingConv() != CallingConv::Fast ||
        !sourceSignature(candidate)) return false;
    // Inspect uses, rather than just known callers: an address escape, alias,
    // cast, operand bundle or incompatible call leaves the whole ABI intact.
    for (Use &use : candidate.uses()) {
      auto *call = dyn_cast<CallBase>(use.getUser());
      if (!call || &use != &call->getCalledOperandUse() ||
          call->getCalledOperand() != &candidate || call->hasOperandBundles() ||
          call->getFunctionType() != candidate.getFunctionType() ||
          call->getCallingConv() != CallingConv::Fast ||
          (isa<CallInst>(call) && cast<CallInst>(call)->isMustTailCall())) {
        calls.clear(); return false;
      }
      calls.push_back(call);
    }
    function = &candidate; return true;
  }

  void apply() const {
    function->setCallingConv(llvm::CallingConv::C);
    for (auto *call : calls) call->setCallingConv(llvm::CallingConv::C);
  }
  void undo() const {
    function->setCallingConv(llvm::CallingConv::Fast);
    for (auto *call : calls) call->setCallingConv(llvm::CallingConv::Fast);
  }
};
}
