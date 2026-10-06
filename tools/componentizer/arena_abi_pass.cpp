// SPDX-License-Identifier: GPL-2.0
// Generic IR lowering for BPF's five-argument ABI and bounded stack.
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/DataLayout.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/MathExtras.h"
#include "llvm/Support/ModRef.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/Local.h"
#include "component_link/parameter_debug.h"
#include "variadic_abi.h"

#include <algorithm>
#include <cstdlib>
#include <iterator>
#include <string>
#include <vector>

using namespace llvm;

namespace {
struct SpecializeVariadic : PassInfoMixin<SpecializeVariadic> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    return ebpfos::specializeVariadic(module) ? PreservedAnalyses::none()
                                            : PreservedAnalyses::all();
  }
};
// BPF cannot select llvm.memcpy or llvm.memset with a runtime length. Keep
// the exact length and byte operations in a counted loop.
class LowerDynamicMemory : public PassInfoMixin<LowerDynamicMemory> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    SmallVector<MemIntrinsic *, 16> operations;
    for (Function &function : module)
      for (Instruction &instruction : instructions(function))
        if (auto *memory = dyn_cast<MemIntrinsic>(&instruction))
          if ((isa<MemCpyInst>(memory) || isa<MemSetInst>(memory)) &&
              !isa<ConstantInt>(memory->getLength()))
            operations.push_back(memory);

    for (MemIntrinsic *memory : operations) {
      BasicBlock *before = memory->getParent();
      Function *function = before->getParent();
      Value *length = memory->getLength();
      auto *copy = dyn_cast<MemCpyInst>(memory);
      Value *source = copy ? copy->getSource() : nullptr;
      Value *target = copy ? copy->getDest() : cast<MemSetInst>(memory)->getDest();
      Value *fill = copy ? nullptr : cast<MemSetInst>(memory)->getValue();
      bool isVolatile = memory->isVolatile();
      BasicBlock *after = before->splitBasicBlock(memory, "memory.done");
      before->getTerminator()->eraseFromParent();
      BasicBlock *body = BasicBlock::Create(module.getContext(), "memory.byte",
                                           function, after);
      IRBuilder<> entry(before);
      entry.SetCurrentDebugLocation(memory->getDebugLoc());
      entry.CreateCondBr(entry.CreateIsNull(length), after, body);

      IRBuilder<> loop(body);
      loop.SetCurrentDebugLocation(memory->getDebugLoc());
      PHINode *index = loop.CreatePHI(length->getType(), 2, "memory.index");
      index->addIncoming(ConstantInt::get(length->getType(), 0), before);
      const DataLayout &layout = module.getDataLayout();
      Value *targetIndex = loop.CreateZExtOrTrunc(
          index, layout.getIndexType(target->getType()));
      Value *to = loop.CreateGEP(loop.getInt8Ty(), target, targetIndex);
      Value *byte = fill;
      if (copy) {
        Value *sourceIndex = loop.CreateZExtOrTrunc(
            index, layout.getIndexType(source->getType()));
        Value *from = loop.CreateGEP(loop.getInt8Ty(), source, sourceIndex);
        LoadInst *load = loop.CreateLoad(loop.getInt8Ty(), from);
        load->setVolatile(isVolatile);
        byte = load;
      }
      StoreInst *write = loop.CreateStore(byte, to);
      write->setVolatile(isVolatile);
      Value *next = loop.CreateAdd(index, ConstantInt::get(length->getType(), 1));
      loop.CreateCondBr(loop.CreateICmpEQ(next, length), after, body);
      index->addIncoming(next, body);
      memory->eraseFromParent();
    }
    errs() << "EBPFOS_DYNAMIC_MEMORY lowered=" << operations.size() << '\n';
    return operations.empty() ? PreservedAnalyses::all() : PreservedAnalyses::none();
  }
};

// Keep the address of an immutable identity marker without importing callback
// definitions from fields that no instruction can read. Also materialize
// small, private lookup tables as scalar selections.
class LowerConstantTables : public PassInfoMixin<LowerConstantTables> {
  static bool hasFunctionPointer(const Constant *value,
                                 SmallPtrSetImpl<const Constant *> &seen) {
    if (!seen.insert(value).second) return false;
    for (const Use &operand : value->operands()) {
      const Value *member = operand.get()->stripPointerCasts();
      if (isa<Function>(member)) return true;
      if (auto *constant = dyn_cast<Constant>(member))
        if (hasFunctionPointer(constant, seen)) return true;
    }
    return false;
  }

public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    bool changed = false;
    for (GlobalVariable &global : module.globals()) {
      if (!global.isConstant() || !global.hasInitializer() ||
          (!global.hasLocalLinkage() && !global.hasHiddenVisibility()) ||
          global.use_empty()) continue;
      SmallPtrSet<const Constant *, 16> seen;
      if (!hasFunctionPointer(global.getInitializer(), seen)) continue;
      bool identityOnly = all_of(global.users(), [](const User *user) {
        auto *compare = dyn_cast<ICmpInst>(user);
        return compare && compare->isEquality() &&
               compare->getOperand(0)->getType()->isPointerTy();
      });
      if (!identityOnly) continue;
      global.setInitializer(Constant::getNullValue(global.getValueType()));
      changed = true;
    }
    SmallVector<LoadInst *, 16> loads;
    for (Function &function : module)
      for (Instruction &instruction : instructions(function)) {
        auto *load = dyn_cast<LoadInst>(&instruction);
        auto *gep = load ? dyn_cast<GetElementPtrInst>(load->getPointerOperand()) : nullptr;
        if (!gep || load->isVolatile() || load->isAtomic() ||
            gep->getNumIndices() != 2) continue;
        auto *global = dyn_cast<GlobalVariable>(gep->getPointerOperand());
        auto *array = global && global->hasInitializer() ?
            dyn_cast<ConstantDataArray>(global->getInitializer()) : nullptr;
        auto *first = dyn_cast<ConstantInt>(gep->getOperand(1));
        if (!array || (!global->hasLocalLinkage() &&
                       !global->hasHiddenVisibility()) || !global->isConstant() ||
            !first || !first->isZero() ||
            array->getNumElements() > 32 ||
            array->getNumElements() < 2 ||
            !load->getType()->isIntegerTy() ||
            array->getElementType() != load->getType() ||
            !gep->getOperand(2)->getType()->isIntegerTy()) continue;
        loads.push_back(load);
      }
    for (LoadInst *load : loads) {
      auto *gep = cast<GetElementPtrInst>(load->getPointerOperand());
      auto *global = cast<GlobalVariable>(gep->getPointerOperand());
      auto *array = cast<ConstantDataArray>(global->getInitializer());
      Value *index = gep->getOperand(2);
      IRBuilder<> builder(load);
      builder.SetCurrentDebugLocation(load->getDebugLoc());
      Value *value = ConstantInt::get(load->getType(), 0);
      for (unsigned i = 0; i < array->getNumElements(); ++i)
        value = builder.CreateSelect(
            builder.CreateICmpEQ(index, ConstantInt::get(index->getType(), i)),
            array->getElementAsConstant(i), value);
      load->replaceAllUsesWith(value);
      load->eraseFromParent();
    }
    // LLVM keeps some now-unused declarations in the symbol table. Their
    // dead constant users can leave stale BTF imports or data-map entries.
    for (auto it = module.begin(); it != module.end();) {
      Function &function = *it++;
      if (!function.isDeclaration() || function.isIntrinsic()) continue;
      function.removeDeadConstantUsers();
      if (!function.use_empty()) continue;
      function.eraseFromParent();
      changed = true;
    }
    return loads.empty() && !changed ? PreservedAnalyses::all()
                                     : PreservedAnalyses::none();
  }
};

// Follow whole-value parameter descriptions when optimization has removed
// arguments without renumbering the source signature. Do not infer a type
// from a fragment, conversion, unrelated local or conflicting description.
static SmallVector<DIType *, 8> argumentDebugTypes(Function &function) {
  DISubprogram *source = function.getSubprogram();
  auto signature = source->getType()->getTypeArray();
  SmallVector<DIType *, 8> types;
  for (Argument &argument : function.args()) {
    DIType *type = nullptr;
    bool conflict = false;
    for (Instruction &instruction : instructions(function)) {
      auto *value = dyn_cast<DbgValueInst>(&instruction);
      if (!value || value->getExpression()->getNumElements() ||
          value->getNumVariableLocationOps() != 1 || value->getValue() != &argument)
        continue;
      auto *variable = value->getVariable();
      if (!variable->getArg() || variable->getScope() != source) continue;
      if (type && type != variable->getType()) conflict = true;
      type = variable->getType();
    }
    if (!type && signature.size() == function.arg_size() + 1)
      type = signature[argument.getArgNo() + 1];
    types.push_back(conflict ? nullptr : type);
  }
  return types;
}

// BPF subprograms receive at most five register arguments. Keep the source
// body and direct-call graph, but pass larger signatures through a typed
// caller-owned frame. Address-taken functions retain their native signature.
class PackDefinedABI : public PassInfoMixin<PackDefinedABI> {
  // Packing changes the function ABI, not the types of the values stored in
  // its frame. Keep the source types at the actual LLVM field offsets for
  // BTF consumers. Optimization can delete source parameters, so first use
  // surviving whole-value parameter descriptions instead of their old index.
  // Incomplete or width-coerced source signatures stay unspecified.
  static DIType *frameDebugType(Module &module, DISubprogram *source,
                               Function &original, StructType *frame,
                               StringRef name) {
    auto types = argumentDebugTypes(original);
    const DataLayout &layout = module.getDataLayout();
    for (unsigned i = 0; i < frame->getNumElements(); ++i) {
      DIType *type = types[i];
      while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
        unsigned tag = derived->getTag();
        if (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
            tag != dwarf::DW_TAG_volatile_type && tag != dwarf::DW_TAG_restrict_type)
          break;
        type = derived->getBaseType();
      }
      Type *field = frame->getElementType(i);
      if (!type || type->getSizeInBits() != layout.getTypeSizeInBits(field) ||
          (field->isPointerTy() != (type->getTag() == dwarf::DW_TAG_pointer_type)))
        return nullptr;
    }
    DIBuilder debug(module, true);
    const StructLayout *offsets = layout.getStructLayout(frame);
    SmallVector<Metadata *, 8> members;
    for (unsigned i = 0; i < frame->getNumElements(); ++i) {
      Type *field = frame->getElementType(i);
      members.push_back(debug.createMemberType(
          source->getScope(), (Twine("arg") + Twine(i)).str(),
          source->getFile(), source->getLine(), layout.getTypeSizeInBits(field),
          layout.getABITypeAlign(field).value() * 8,
          offsets->getElementOffsetInBits(i), DINode::FlagZero, types[i]));
    }
    auto *result = debug.createStructType(
        source->getScope(), (Twine("__ebpfos_args_") + name).str(),
        source->getFile(), source->getLine(), offsets->getSizeInBits(),
        layout.getABITypeAlign(frame).value() * 8, DINode::FlagZero, nullptr,
        debug.getOrCreateArray(members));
    debug.finalize();
    return result;
  }

public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    LLVMContext &context = module.getContext();
    SmallVector<Function *, 16> candidates;
    for (Function &function : module) {
      if (function.isDeclaration() || function.isVarArg() ||
          function.arg_size() <= 5 || function.hasAddressTaken() ||
          function.getMetadata("ebpfos.route.entry"))
        continue;
      bool plainArgs = true;
      unsigned parameter = 0;
      for (Argument &arg : function.args()) {
        const AttributeList &attrs = function.getAttributes();
        if ((!arg.getType()->isIntegerTy() && !arg.getType()->isPointerTy()) ||
            attrs.hasParamAttr(parameter, Attribute::ByVal) ||
            attrs.hasParamAttr(parameter, Attribute::ByRef) ||
            attrs.hasParamAttr(parameter, Attribute::InAlloca) ||
            attrs.hasParamAttr(parameter, Attribute::Preallocated) ||
            attrs.hasParamAttr(parameter, Attribute::StructRet) ||
            attrs.hasParamAttr(parameter, Attribute::InReg) ||
            attrs.hasParamAttr(parameter, Attribute::Nest) ||
            attrs.hasParamAttr(parameter, Attribute::SwiftSelf) ||
            attrs.hasParamAttr(parameter, Attribute::SwiftError))
          plainArgs = false;
        ++parameter;
      }
      if (!plainArgs) continue;
      bool directOnly = true;
      for (User *user : function.users()) {
        auto *call = dyn_cast<CallInst>(user);
        if (!call || call->getCalledFunction() != &function ||
            call->isMustTailCall()) {
          directOnly = false;
          break;
        }
      }
      if (directOnly) candidates.push_back(&function);
    }

    for (Function *old : candidates) {
      SmallVector<Type *, 8> fields;
      for (Argument &arg : old->args()) fields.push_back(arg.getType());
      StructType *frameType = StructType::get(context, fields);
      std::string name = old->getName().str();
      old->setName(name + ".ebpfos.old");
      Function *packed = Function::Create(
          FunctionType::get(old->getReturnType(),
                            {PointerType::get(context, 0)}, false),
          old->getLinkage(), name, &module);
      packed->setCallingConv(old->getCallingConv());
      packed->setSection(old->getSection());
      packed->setDSOLocal(old->isDSOLocal());
      BasicBlock *prologue = BasicBlock::Create(context, "ebpfos.args", packed);
      IRBuilder<> builder(prologue);
      ValueToValueMapTy values;
      unsigned index = 0;
      for (Argument &arg : old->args()) {
        Value *slot = builder.CreateStructGEP(frameType, packed->getArg(0), index);
        values[&arg] = builder.CreateLoad(arg.getType(), slot);
        ++index;
      }
      SmallVector<ReturnInst *, 8> returns;
      CloneFunctionInto(packed, old, values,
                        CloneFunctionChangeType::LocalChangesOnly, returns);
      // allocsize indexes the old scalar arguments. They are now loads from
      // a frame, so the indexed optimizer fact has no expression in this ABI.
      packed->removeFnAttr(Attribute::AllocSize);
      // Adding the argument prologue must not turn the original entry's
      // fixed allocations into dynamic frames. They already execute once
      // per invocation, and their constant sizes need no decoded arguments.
      for (Instruction &instruction : old->getEntryBlock())
        if (auto *allocation = dyn_cast<AllocaInst>(&instruction))
          if (allocation->isStaticAlloca())
            cast<AllocaInst>(values[allocation])->moveBefore(
                &*prologue->getFirstInsertionPt());
      // The source may be memory(none); its packed ABI reads the frame.
      packed->setMemoryEffects(old->getMemoryEffects() |
                              MemoryEffects::argMemOnly(ModRefInfo::Ref));
      builder.CreateBr(&*std::next(packed->begin()));
      if (DISubprogram *source = packed->getSubprogram()) {
        DIType *result = source->getType()->getTypeArray()[0];
        DIType *frame = frameDebugType(module, source, *old, frameType, name);
        DIType *pointer = DIDerivedType::get(
            context, dwarf::DW_TAG_pointer_type, "", source->getFile(), 0,
            source->getScope(), frame, 64, 64, 0, std::nullopt,
            DINode::FlagZero);
        auto *signature = DISubroutineType::get(
            context, DINode::FlagZero, 0,
            MDTuple::get(context, {result, pointer}));
        source->replaceType(signature);
        errs() << "EBPFOS_ARGUMENT_FRAME_TYPES\t" << name << '\t'
               << (frame ? frameType->getNumElements() : 0) << '\n';
      }

      SmallVector<CallInst *, 16> calls;
      for (User *user : old->users())
        if (auto *call = dyn_cast<CallInst>(user)) calls.push_back(call);
      for (CallInst *call : calls) {
        IRBuilder<> entry(&*call->getFunction()->getEntryBlock().getFirstInsertionPt());
        AllocaInst *frame = entry.CreateAlloca(frameType, nullptr, "ebpfos.args");
        IRBuilder<> at(call);
        // The private callee decodes this frame into SSA arguments on entry;
        // it never exposes the frame address to the source body. Its storage
        // is live only across this call, so LLVM may color sequential and
        // mutually exclusive dispatch frames onto the same stack bytes.
        auto *bytes = at.getInt64(module.getDataLayout().getTypeAllocSize(frameType));
        at.CreateLifetimeStart(frame, bytes);
        for (unsigned i = 0; i < call->arg_size(); ++i) {
          Value *slot = at.CreateStructGEP(frameType, frame, i);
          at.CreateStore(call->getArgOperand(i), slot);
        }
        CallInst *replacement = at.CreateCall(packed, {frame});
        replacement->setCallingConv(call->getCallingConv());
        replacement->setDebugLoc(call->getDebugLoc());
        at.CreateLifetimeEnd(frame, bytes);
        call->replaceAllUsesWith(replacement);
        call->eraseFromParent();
      }
      old->eraseFromParent();
    }
    return candidates.empty() ? PreservedAnalyses::all()
                              : PreservedAnalyses::none();
  }
};

// BPF subprograms cannot return aggregates. Move a direct-only definition's
// result into caller-owned storage while keeping its body and call graph.
class PackDefinedReturn : public PassInfoMixin<PackDefinedReturn> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    LLVMContext &context = module.getContext();
    SmallVector<Function *, 16> candidates;
    for (Function &function : module) {
      if (function.isDeclaration() || function.isVarArg() ||
          !function.getReturnType()->isAggregateType() ||
          function.hasAddressTaken() || function.getMetadata("ebpfos.route.entry"))
        continue;
      bool directOnly = true;
      for (User *user : function.users()) {
        auto *call = dyn_cast<CallInst>(user);
        if (!call || call->getCalledFunction() != &function ||
            call->isMustTailCall()) {
          directOnly = false;
          break;
        }
      }
      if (directOnly) candidates.push_back(&function);
    }

    for (Function *old : candidates) {
      Type *resultType = old->getReturnType();
      // DAE may already have removed source inputs before this ABI pass.
      // Renumber proven private formals before adding the output parameter.
      component_link::normalizePrivateParameters(*old);
      SmallVector<Type *, 8> parameters;
      for (Argument &argument : old->args())
        parameters.push_back(argument.getType());
      parameters.push_back(PointerType::get(context, 0));
      std::string name = old->getName().str();
      old->setName(name + ".ebpfos.old");
      Function *packed = Function::Create(
          FunctionType::get(Type::getVoidTy(context), parameters, false),
          old->getLinkage(), name, &module);
      packed->setCallingConv(old->getCallingConv());
      packed->setSection(old->getSection());
      packed->setDSOLocal(old->isDSOLocal());
      ValueToValueMapTy values;
      unsigned index = 0;
      for (Argument &argument : old->args())
        values[&argument] = packed->getArg(index++);
      SmallVector<ReturnInst *, 8> returns;
      CloneFunctionInto(packed, old, values,
                        CloneFunctionChangeType::LocalChangesOnly, returns);
      // Returning through caller storage adds a write even for pure sources.
      packed->setMemoryEffects(old->getMemoryEffects() |
                              MemoryEffects::argMemOnly(ModRefInfo::Mod));
      for (ReturnInst *ret : returns) {
        IRBuilder<> at(ret);
        at.CreateStore(ret->getReturnValue(), packed->getArg(index));
        at.CreateRetVoid();
        ret->eraseFromParent();
      }
      if (DISubprogram *source = packed->getSubprogram()) {
        auto types = source->getType()->getTypeArray();
        DIType *result = dyn_cast_or_null<DIType>(types[0]);
        DIType *pointer = DIDerivedType::get(
            context, dwarf::DW_TAG_pointer_type, "", source->getFile(), 0,
            source->getScope(), result, 64, 64, 0, std::nullopt,
            DINode::FlagZero);
        SmallVector<Metadata *, 8> signature = {nullptr};
        auto arguments = argumentDebugTypes(*old);
        if (all_of(arguments, [](DIType *type) { return type != nullptr; }))
          for (DIType *type : arguments) signature.push_back(type);
        else
          for (unsigned i = 1; i < types.size(); ++i) signature.push_back(types[i]);
        signature.push_back(pointer);
        source->replaceType(DISubroutineType::get(
            context, DINode::FlagZero, 0, MDTuple::get(context, signature)));
        // Keep the generated result parameter tied to its actual SSA argument.
        // Later dead-argument elimination may remove preceding source inputs;
        // retained parameter numbers alone then describe the old signature.
        DIBuilder debug(module, true);
        auto *parameter = debug.createParameterVariable(source, "ebpfos_result",
            index + 1, source->getFile(), source->getLine(), pointer, false);
        SmallVector<Metadata *, 8> retained(source->getRetainedNodes().begin(),
                                           source->getRetainedNodes().end());
        retained.push_back(parameter);
        source->replaceRetainedNodes(MDTuple::get(context, retained));
        debug.insertDbgValueIntrinsic(packed->getArg(index), parameter,
            debug.createExpression(), DILocation::get(context, 0, 0, source),
            &*packed->getEntryBlock().getFirstInsertionPt());
        debug.finalize();
      }

      SmallVector<CallInst *, 16> calls;
      for (User *user : old->users())
        if (auto *call = dyn_cast<CallInst>(user)) calls.push_back(call);
      for (CallInst *call : calls) {
        IRBuilder<> entry(&*call->getFunction()->getEntryBlock().getFirstInsertionPt());
        AllocaInst *slot = entry.CreateAlloca(resultType, nullptr, "ebpfos.result");
        IRBuilder<> at(call);
        auto *bytes = at.getInt64(module.getDataLayout().getTypeAllocSize(resultType));
        at.CreateLifetimeStart(slot, bytes);
        SmallVector<Value *, 8> arguments;
        for (Value *argument : call->args()) arguments.push_back(argument);
        arguments.push_back(slot);
        CallInst *replacement = at.CreateCall(packed, arguments);
        replacement->setCallingConv(call->getCallingConv());
        replacement->setDebugLoc(call->getDebugLoc());
        if (!call->use_empty()) {
          Value *value = at.CreateLoad(resultType, slot);
          call->replaceAllUsesWith(value);
        }
        // The aggregate has been loaded into SSA. No source operation can
        // retain a pointer to this compiler-created result slot.
        at.CreateLifetimeEnd(slot, bytes);
        call->eraseFromParent();
      }
      old->eraseFromParent();
    }
    return candidates.empty() ? PreservedAnalyses::all()
                              : PreservedAnalyses::none();
  }
};

// A signed 64x64 product fits in 128 bits, but BPF has no __multi3 runtime.
// Compare its two 64-bit words directly when the only use is a comparison
// against a sign-extended 64-bit value. All partial products are unsigned;
// the final high-word corrections restore the signed product exactly.
class LowerWideMulCompare : public PassInfoMixin<LowerWideMulCompare> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    SmallVector<ICmpInst *, 8> comparisons;
    for (Function &function : module)
      for (BasicBlock &block : function)
        for (Instruction &instruction : block)
          if (auto *compare = dyn_cast<ICmpInst>(&instruction))
            comparisons.push_back(compare);

    unsigned lowered = 0;
    for (ICmpInst *compare : comparisons) {
      auto predicate = compare->getPredicate();
      if (predicate != ICmpInst::ICMP_SLT && predicate != ICmpInst::ICMP_SLE &&
          predicate != ICmpInst::ICMP_SGT && predicate != ICmpInst::ICMP_SGE)
        continue;
      auto *multiply = dyn_cast<BinaryOperator>(compare->getOperand(0));
      auto *limit = dyn_cast<SExtInst>(compare->getOperand(1));
      if (!multiply || multiply->getOpcode() != Instruction::Mul ||
          !multiply->hasOneUse() || !limit ||
          !limit->getType()->isIntegerTy(128) ||
          !limit->getOperand(0)->getType()->isIntegerTy(64))
        continue;
      auto *left = dyn_cast<SExtInst>(multiply->getOperand(0));
      auto *right = dyn_cast<SExtInst>(multiply->getOperand(1));
      if (!left || !right || !left->getOperand(0)->getType()->isIntegerTy(64) ||
          !right->getOperand(0)->getType()->isIntegerTy(64) ||
          !multiply->getType()->isIntegerTy(128))
        continue;

      IRBuilder<> builder(compare);
      builder.SetCurrentDebugLocation(compare->getDebugLoc());
      Value *a = left->getOperand(0), *b = right->getOperand(0);
      Value *c = limit->getOperand(0);
      auto *mask = ConstantInt::get(a->getType(), 0xffffffffULL);
      auto part = [&](Value *value, bool upper) -> Value * {
        return upper ? builder.CreateLShr(value, 32) : builder.CreateAnd(value, mask);
      };
      Value *a0 = part(a, false), *a1 = part(a, true);
      Value *b0 = part(b, false), *b1 = part(b, true);
      Value *p0 = builder.CreateMul(a0, b0);
      Value *p1 = builder.CreateMul(a1, b0);
      Value *p2 = builder.CreateMul(a0, b1);
      Value *p3 = builder.CreateMul(a1, b1);
      Value *middle = builder.CreateAdd(
          builder.CreateAdd(builder.CreateLShr(p0, 32), builder.CreateAnd(p1, mask)),
          builder.CreateAnd(p2, mask));
      Value *low = builder.CreateOr(builder.CreateShl(middle, 32),
                                    builder.CreateAnd(p0, mask));
      Value *high = builder.CreateAdd(
          builder.CreateAdd(p3, builder.CreateLShr(p1, 32)),
          builder.CreateAdd(builder.CreateLShr(p2, 32),
                            builder.CreateLShr(middle, 32)));
      Value *zero = ConstantInt::get(a->getType(), 0);
      Value *aNegative = builder.CreateICmpSLT(a, zero);
      Value *bNegative = builder.CreateICmpSLT(b, zero);
      high = builder.CreateSub(high, builder.CreateSelect(aNegative, b, zero));
      high = builder.CreateSub(high, builder.CreateSelect(bNegative, a, zero));
      Value *limitHigh = builder.CreateAShr(c, 63);
      bool less = predicate == ICmpInst::ICMP_SLT || predicate == ICmpInst::ICMP_SLE;
      bool inclusive = predicate == ICmpInst::ICMP_SLE || predicate == ICmpInst::ICMP_SGE;
      Value *different = less ? builder.CreateICmpSLT(high, limitHigh)
                              : builder.CreateICmpSGT(high, limitHigh);
      Value *equal = builder.CreateICmpEQ(high, limitHigh);
      Value *same = less ? (inclusive ? builder.CreateICmpULE(low, c)
                                      : builder.CreateICmpULT(low, c))
                         : (inclusive ? builder.CreateICmpUGE(low, c)
                                      : builder.CreateICmpUGT(low, c));
      compare->replaceAllUsesWith(
          builder.CreateOr(different, builder.CreateAnd(equal, same)));
      compare->eraseFromParent();
      multiply->eraseFromParent();
      lowered++;
    }
    errs() << "EBPFOS_WIDE_MUL_COMPARE lowered=" << lowered << '\n';
    return lowered ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};

// Lower unsigned wide products whose shifted result fits in 64 bits.
// Keep both product words: a wrapping 64-bit multiply alone loses the carry
// that a right shift can move back into the result.
class LowerWideMulShift : public PassInfoMixin<LowerWideMulShift> {
  static Value *operand64(Value *wide) {
    auto *extend = dyn_cast<ZExtInst>(wide);
    if (!extend || !extend->getType()->isIntegerTy(128) ||
        !extend->getOperand(0)->getType()->isIntegerTy() ||
        extend->getOperand(0)->getType()->getIntegerBitWidth() > 64)
      return nullptr;
    return extend->getOperand(0);
  }

public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    SmallVector<TruncInst *, 16> truncations;
    for (Function &function : module)
      for (BasicBlock &block : function)
        for (Instruction &instruction : block)
          if (auto *truncation = dyn_cast<TruncInst>(&instruction))
            truncations.push_back(truncation);

    unsigned lowered = 0;
    for (TruncInst *truncation : truncations) {
      if (!truncation->getType()->isIntegerTy() ||
          truncation->getType()->getIntegerBitWidth() > 64 ||
          !truncation->getOperand(0)->getType()->isIntegerTy(128))
        continue;
      auto *shift = dyn_cast<BinaryOperator>(truncation->getOperand(0));
      if (!shift || shift->getOpcode() != Instruction::LShr ||
          !shift->hasOneUse())
        continue;
      auto *plainMultiply = dyn_cast<BinaryOperator>(shift->getOperand(0));
      auto *amount32 = dyn_cast<ConstantInt>(shift->getOperand(1));
      if (plainMultiply && plainMultiply->getOpcode() == Instruction::Mul &&
          plainMultiply->hasOneUse() && amount32 &&
          amount32->equalsInt(32)) {
        Value *wide = operand64(plainMultiply->getOperand(0));
        Value *narrow = operand64(plainMultiply->getOperand(1));
        if (wide && narrow && !narrow->getType()->isIntegerTy(32))
          std::swap(wide, narrow);
        if (wide && narrow && narrow->getType()->isIntegerTy(32)) {
          IRBuilder<> builder(truncation);
          builder.SetCurrentDebugLocation(truncation->getDebugLoc());
          wide = builder.CreateZExtOrTrunc(wide, builder.getInt64Ty());
          narrow = builder.CreateZExt(narrow, builder.getInt64Ty());
          Value *low = builder.CreateAnd(wide,
                                         builder.getInt64(0xffffffffULL));
          Value *high = builder.CreateLShr(wide, 32);
          Value *result = builder.CreateAdd(
              builder.CreateLShr(builder.CreateMul(low, narrow), 32),
              builder.CreateMul(high, narrow));
          result = builder.CreateTruncOrBitCast(result, truncation->getType());
          truncation->replaceAllUsesWith(result);
          truncation->eraseFromParent();
          RecursivelyDeleteTriviallyDeadInstructions(shift);
          ++lowered;
          continue;
        }
      }
      if (plainMultiply && plainMultiply->getOpcode() == Instruction::Mul &&
          plainMultiply->hasOneUse()) {
        Value *wide = operand64(plainMultiply->getOperand(0));
        Value *narrow = operand64(plainMultiply->getOperand(1));
        Value *shiftBy = operand64(shift->getOperand(1));
        if (wide && narrow && !narrow->getType()->isIntegerTy(32))
          std::swap(wide, narrow);
        if (wide && narrow && shiftBy && narrow->getType()->isIntegerTy(32)) {
          IRBuilder<> builder(truncation);
          builder.SetCurrentDebugLocation(truncation->getDebugLoc());
          wide = builder.CreateZExtOrTrunc(wide, builder.getInt64Ty());
          narrow = builder.CreateZExt(narrow, builder.getInt64Ty());
          shiftBy = builder.CreateZExtOrTrunc(shiftBy, builder.getInt64Ty());
          Value *mask = builder.getInt64(0xffffffffULL);
          Value *p0 = builder.CreateMul(builder.CreateAnd(wide, mask), narrow);
          Value *p1 = builder.CreateMul(builder.CreateLShr(wide, 32), narrow);
          Value *middle = builder.CreateAdd(builder.CreateLShr(p0, 32),
                                             builder.CreateAnd(p1, mask));
          Value *low = builder.CreateOr(builder.CreateAnd(p0, mask),
                                        builder.CreateShl(middle, 32));
          Value *high = builder.CreateAdd(builder.CreateLShr(p1, 32),
                                          builder.CreateLShr(middle, 32));
          Value *amount = builder.CreateAnd(shiftBy, builder.getInt64(63));
          Value *small = builder.CreateOr(
              builder.CreateLShr(low, amount),
              builder.CreateShl(high, builder.CreateAnd(
                  builder.CreateSub(builder.getInt64(64), amount),
                  builder.getInt64(63))));
          small = builder.CreateSelect(
              builder.CreateICmpEQ(shiftBy, builder.getInt64(0)), low, small);
          Value *large = builder.CreateLShr(high, amount);
          Value *result = builder.CreateSelect(
              builder.CreateICmpULT(shiftBy, builder.getInt64(64)), small,
              builder.CreateSelect(
                  builder.CreateICmpULT(shiftBy, builder.getInt64(128)),
                  large, builder.getInt64(0)));
          truncation->replaceAllUsesWith(
              builder.CreateTruncOrBitCast(result, truncation->getType()));
          truncation->eraseFromParent();
          RecursivelyDeleteTriviallyDeadInstructions(shift);
          ++lowered;
          continue;
        }
      }
      if (!truncation->getType()->isIntegerTy(64)) continue;
      auto *sum = dyn_cast<BinaryOperator>(shift->getOperand(0));
      if (!sum || sum->getOpcode() != Instruction::Add || !sum->hasOneUse())
        continue;
      auto *multiply = dyn_cast<BinaryOperator>(sum->getOperand(0));
      Value *added = sum->getOperand(1);
      if (!multiply || multiply->getOpcode() != Instruction::Mul) {
        multiply = dyn_cast<BinaryOperator>(sum->getOperand(1));
        added = sum->getOperand(0);
      }
      if (!multiply || multiply->getOpcode() != Instruction::Mul ||
          !multiply->hasOneUse())
        continue;
      IRBuilder<> builder(truncation);
      builder.SetCurrentDebugLocation(truncation->getDebugLoc());
      Value *a = operand64(multiply->getOperand(0));
      Value *b = operand64(multiply->getOperand(1));
      Value *c = operand64(added);
      Value *s = operand64(shift->getOperand(1));
      if (!a || !b || !c || !s) continue;
      a = builder.CreateZExtOrTrunc(a, builder.getInt64Ty());
      b = builder.CreateZExtOrTrunc(b, builder.getInt64Ty());
      c = builder.CreateZExtOrTrunc(c, builder.getInt64Ty());
      s = builder.CreateZExtOrTrunc(s, builder.getInt64Ty());

      Value *mask = builder.getInt64(0xffffffffULL);
      Value *a0 = builder.CreateAnd(a, mask), *a1 = builder.CreateLShr(a, 32);
      Value *b0 = builder.CreateAnd(b, mask), *b1 = builder.CreateLShr(b, 32);
      Value *p0 = builder.CreateMul(a0, b0);
      Value *p1 = builder.CreateMul(a1, b0);
      Value *p2 = builder.CreateMul(a0, b1);
      Value *p3 = builder.CreateMul(a1, b1);
      Value *middle = builder.CreateAdd(
          builder.CreateAdd(builder.CreateLShr(p0, 32), builder.CreateAnd(p1, mask)),
          builder.CreateAnd(p2, mask));
      Value *low = builder.CreateOr(builder.CreateShl(middle, 32),
                                    builder.CreateAnd(p0, mask));
      Value *high = builder.CreateAdd(
          builder.CreateAdd(p3, builder.CreateLShr(p1, 32)),
          builder.CreateAdd(builder.CreateLShr(p2, 32),
                            builder.CreateLShr(middle, 32)));
      Value *sumLow = builder.CreateAdd(low, c);
      Value *carry = builder.CreateZExt(builder.CreateICmpULT(sumLow, low),
                                       builder.getInt64Ty());
      Value *sumHigh = builder.CreateAdd(high, carry);
      Value *amount = builder.CreateAnd(s, builder.getInt64(63));
      Value *small = builder.CreateOr(
          builder.CreateLShr(sumLow, amount),
          builder.CreateShl(sumHigh, builder.CreateAnd(
              builder.CreateSub(builder.getInt64(64), amount),
              builder.getInt64(63))));
      small = builder.CreateSelect(builder.CreateICmpEQ(s, builder.getInt64(0)),
                                   sumLow, small);
      Value *large = builder.CreateLShr(sumHigh, amount);
      Value *result = builder.CreateSelect(
          builder.CreateICmpULT(s, builder.getInt64(64)), small,
          builder.CreateSelect(builder.CreateICmpULT(s, builder.getInt64(128)),
                               large, builder.getInt64(0)));
      truncation->replaceAllUsesWith(result);
      truncation->eraseFromParent();
      RecursivelyDeleteTriviallyDeadInstructions(shift);
      ++lowered;
    }
    errs() << "EBPFOS_WIDE_MUL_SHIFT lowered=" << lowered << '\n';
    return lowered ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};

void describeArenaKfuncs(Module &module, Function *alloc, Function *free) {
  NamedMDNode *units = module.getNamedMetadata("llvm.dbg.cu");
  auto *unit = units && units->getNumOperands() ?
      dyn_cast<DICompileUnit>(units->getOperand(0)) : nullptr;
  if (!unit) report_fatal_error("arena kfuncs require BTF debug metadata");

  DIBuilder debug(module, true);
  DIFile *file = unit->getFile();
  DIType *pointer = debug.createPointerType(nullptr, 64);
  DIType *count = debug.createBasicType("unsigned int", 32, dwarf::DW_ATE_unsigned);
  DIType *node = debug.createBasicType("int", 32, dwarf::DW_ATE_signed);
  DIType *flags = debug.createBasicType("unsigned long long", 64,
                                         dwarf::DW_ATE_unsigned);
  auto describe = [&](Function *function, ArrayRef<Metadata *> types) {
    auto *type = debug.createSubroutineType(debug.getOrCreateTypeArray(types));
    auto *subprogram = debug.createFunction(
        file, function->getName(), function->getName(), file, 0, type, 0,
        DINode::FlagPrototyped, DISubprogram::SPFlagOptimized);
    function->setSubprogram(subprogram);
  };
  describe(alloc, {pointer, pointer, pointer, count, node, flags});
  describe(free, {nullptr, pointer, pointer, count});
  debug.finalize();
}

struct PackedCall {
  CallInst *call;
  StructType *args;
  uint64_t offset;
};

struct MovedLocal {
  AllocaInst *alloca;
  uint64_t offset;
};

class ArenaABI : public PassInfoMixin<ArenaABI> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    LLVMContext &context = module.getContext();
    const DataLayout &layout = module.getDataLayout();
    auto *arena = module.getGlobalVariable("ebpfos_component_arena");
    if (!arena) return PreservedAnalyses::all();

    Type *i8 = Type::getInt8Ty(context);
    Type *i32 = Type::getInt32Ty(context);
    Type *i64 = Type::getInt64Ty(context);
    PointerType *arenaPtr = PointerType::get(context, 1);
    PointerType *kernelPtr = PointerType::get(context, 0);
    FunctionCallee alloc = module.getOrInsertFunction(
        "bpf_arena_alloc_pages", arenaPtr, kernelPtr, arenaPtr, i32, i32, i64);
    FunctionCallee free = module.getOrInsertFunction(
        "bpf_arena_free_pages", Type::getVoidTy(context), kernelPtr,
        arenaPtr, i32);
    cast<Function>(alloc.getCallee())->setSection(".ksyms");
    cast<Function>(free.getCallee())->setSection(".ksyms");
    bool needsArena = false;
    for (Function &function : module) {
      if (function.isDeclaration()) continue;
      std::vector<AllocaInst *> locals;
      std::vector<CallInst *> calls;
      uint64_t stack = 0;
      for (Instruction &instruction : instructions(function)) {
        if (auto *local = dyn_cast<AllocaInst>(&instruction)) {
          if (!local->isStaticAlloca() ||
              layout.getTypeAllocSize(local->getAllocatedType()).isScalable())
            continue;
          uint64_t bytes = layout.getTypeAllocSize(local->getAllocatedType())
                               .getFixedValue();
          stack += bytes;
          locals.push_back(local);
        } else if (auto *call = dyn_cast<CallInst>(&instruction)) {
          Function *target = call->getCalledFunction();
          if (target && target->isDeclaration() && !target->isIntrinsic() &&
              !target->isVarArg() && call->arg_size() > 5)
            calls.push_back(call);
        }
      }
      if (calls.empty() && stack <= 384) continue;

      uint64_t frameSize = 0;
      std::vector<MovedLocal> moved;
      std::sort(locals.begin(), locals.end(), [&](AllocaInst *left,
                                                  AllocaInst *right) {
        return layout.getTypeAllocSize(left->getAllocatedType()).getFixedValue() >
               layout.getTypeAllocSize(right->getAllocatedType()).getFixedValue();
      });
      for (AllocaInst *local : locals) {
        uint64_t bytes = layout.getTypeAllocSize(local->getAllocatedType())
                             .getFixedValue();
        if (stack <= 384) break;
        frameSize = alignTo(frameSize, local->getAlign().value());
        moved.push_back({local, frameSize});
        frameSize += bytes;
        stack -= bytes;
      }
      std::vector<PackedCall> packed;
      for (CallInst *call : calls) {
        SmallVector<Type *, 8> fields;
        for (Value *argument : call->args()) fields.push_back(argument->getType());
        StructType *args = StructType::get(context, fields);
        const StructLayout *shape = layout.getStructLayout(args);
        frameSize = alignTo(frameSize, shape->getAlignment().value());
        packed.push_back({call, args, frameSize});
        frameSize += shape->getSizeInBytes();
      }
      if (!frameSize) continue;
      needsArena = true;
      uint64_t pages = (frameSize + 4095) / 4096;
      if (pages > UINT32_MAX) continue;

      Instruction *bodyStart = &*function.getEntryBlock().getFirstInsertionPt();
      while (isa<AllocaInst>(bodyStart) || bodyStart->isDebugOrPseudoInst())
        bodyStart = bodyStart->getNextNode();
      IRBuilder<> entry(bodyStart);
      Value *frame = entry.CreateCall(alloc,
          {arena, ConstantPointerNull::get(arenaPtr),
           ConstantInt::get(i32, pages), ConstantInt::getSigned(i32, -1),
           ConstantInt::get(i64, 0)}, "ebpfos.frame");
      BasicBlock *body = function.getEntryBlock().splitBasicBlock(
          bodyStart, "ebpfos.arena.body");
      BasicBlock *failure = BasicBlock::Create(context, "ebpfos.arena.nomem",
                                               &function, body);
      function.getEntryBlock().getTerminator()->eraseFromParent();
      IRBuilder<> branch(&function.getEntryBlock());
      branch.CreateCondBr(branch.CreateIsNotNull(frame), body, failure);
      IRBuilder<> fail(failure);
      Type *result = function.getReturnType();
      if (result->isVoidTy())
        fail.CreateRetVoid();
      else if (result->isIntegerTy())
        fail.CreateRet(ConstantInt::getSigned(result, -12));
      else
        fail.CreateRet(Constant::getNullValue(result));
      IRBuilder<> bodyBuilder(&*body->getFirstInsertionPt());
      for (const MovedLocal &local : moved) {
        Value *slot = bodyBuilder.CreateInBoundsGEP(i8, frame,
            ConstantInt::get(i64, local.offset));
        // Arena pointers are 32-bit offsets. Materialize the offset before
        // using the LLVM 18 BPF backend's ordinary kernel pointer address.
        Value *offset = bodyBuilder.CreateTrunc(bodyBuilder.CreatePtrToInt(slot, i64), i32);
        Value *pointer = bodyBuilder.CreateIntToPtr(bodyBuilder.CreateZExt(offset, i64),
                                             kernelPtr);
        local.alloca->replaceAllUsesWith(pointer);
      }
      for (const PackedCall &pack : packed) {
        CallInst *old = pack.call;
        IRBuilder<> builder(old);
        Value *slot = builder.CreateInBoundsGEP(i8, frame,
            ConstantInt::get(i64, pack.offset));
        const StructLayout *shape = layout.getStructLayout(pack.args);
        for (unsigned i = 0; i < old->arg_size(); ++i) {
          Value *field = builder.CreateInBoundsGEP(i8, slot,
              ConstantInt::get(i64, shape->getElementOffset(i)));
          builder.CreateStore(old->getArgOperand(i), field);
        }
        Function *target = old->getCalledFunction();
        FunctionCallee service = module.getOrInsertFunction(
            ("__ebpfos_packed_" + target->getName()).str(),
            FunctionType::get(old->getType(), {arenaPtr}, false));
        cast<Function>(service.getCallee())->setSection(".ksyms");
        CallInst *replacement = builder.CreateCall(service, {slot});
        replacement->setDebugLoc(old->getDebugLoc());
        old->replaceAllUsesWith(replacement);
        old->eraseFromParent();
      }
      for (BasicBlock &block : function)
        if (&block != failure)
        if (auto *ret = dyn_cast<ReturnInst>(block.getTerminator())) {
          IRBuilder<> builder(ret);
          builder.CreateCall(free, {arena, frame, ConstantInt::get(i32, pages)});
        }
      for (const MovedLocal &local : moved)
        local.alloca->eraseFromParent();
    }
    if (needsArena)
      describeArenaKfuncs(module, cast<Function>(alloc.getCallee()),
                          cast<Function>(free.getCallee()));
    return PreservedAnalyses::none();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-arena-abi", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerOptimizerLastEPCallback(
                [](ModulePassManager &passes, OptimizationLevel) {
                  if (std::getenv("EBPFOS_ARENA_ABI")) passes.addPass(ArenaABI());
                });
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name == "ebpfos-pack-defined-abi") {
                    passes.addPass(PackDefinedABI());
                    return true;
                  }
                  if (name == "ebpfos-specialize-variadic") {
                    passes.addPass(SpecializeVariadic());
                    return true;
                  }
                  if (name == "ebpfos-lower-const-tables") {
                    passes.addPass(LowerConstantTables());
                    return true;
                  }
                  if (name == "ebpfos-pack-defined-return") {
                    passes.addPass(PackDefinedReturn());
                    return true;
                  }
                  if (name == "ebpfos-lower-wide-mul-compare") {
                    passes.addPass(LowerWideMulCompare());
                    return true;
                  }
                  if (name == "ebpfos-lower-wide-mul-shift") {
                    passes.addPass(LowerWideMulShift());
                    return true;
                  }
                  if (name != "ebpfos-arena-abi") return false;
                  passes.addPass(LowerWideMulCompare());
                  passes.addPass(LowerWideMulShift());
                  passes.addPass(LowerDynamicMemory());
                  passes.addPass(ArenaABI());
                  return true;
                });
          }};
}
