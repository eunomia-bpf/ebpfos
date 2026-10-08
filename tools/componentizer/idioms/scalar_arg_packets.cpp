// SPDX-License-Identifier: GPL-2.0-only
// Carry scalar arguments beyond BPF's register ABI in caller-owned storage.
#include "../debug_linkage.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/TargetParser/Triple.h"
using namespace llvm;
namespace {
bool eligible(FunctionType *type) {
  if (type->isVarArg() || type->getNumParams() <= 5) return false;
  auto word = [](Type *t) {
    return (t->isIntegerTy() && t->getIntegerBitWidth() <= 64) ||
           (t->isPointerTy() && t->getPointerAddressSpace() == 0);
  };
  auto *result = type->getReturnType();
  if (!result->isVoidTy() && (!result->isIntegerTy() || result->getIntegerBitWidth() > 64)) return false;
  for (unsigned i = 0; i < type->getNumParams(); ++i) {
    auto *t = type->getParamType(i);
    if (!word(t) || (i >= 4 && !t->isIntegerTy())) return false;
  }
  return true;
}
FunctionType *packedType(FunctionType *old) {
  SmallVector<Type *, 5> parameters;
  for (unsigned i = 0; i < 4; ++i) parameters.push_back(old->getParamType(i));
  parameters.push_back(PointerType::get(old->getContext(), 0));
  return FunctionType::get(old->getReturnType(), parameters, false);
}
std::string tailABI(FunctionType *type, AttributeList attributes) {
  std::string result;
  raw_string_ostream stream(result);
  for (unsigned i = 4; i < type->getNumParams(); ++i) {
    stream << 'i' << type->getParamType(i)->getIntegerBitWidth();
    if (attributes.hasParamAttr(i, Attribute::SExt)) stream << 's';
    if (attributes.hasParamAttr(i, Attribute::ZExt)) stream << 'z';
    if (attributes.hasParamAttr(i, Attribute::InReg)) stream << 'r';
    stream << ';';
  }
  return result;
}
uint64_t sourceWidth(DIType *type) {
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
    if (derived->getTag() != dwarf::DW_TAG_typedef &&
        derived->getTag() != dwarf::DW_TAG_const_type &&
        derived->getTag() != dwarf::DW_TAG_volatile_type &&
        derived->getTag() != dwarf::DW_TAG_restrict_type) return 0;
    type = derived->getBaseType();
  }
  if (auto *basic = dyn_cast_or_null<DIBasicType>(type)) return basic->getSizeInBits();
  if (auto *record = dyn_cast_or_null<DICompositeType>(type))
    if (record->getTag() == dwarf::DW_TAG_enumeration_type) return record->getSizeInBits();
  return 0;
}
AttributeList packedAttributes(LLVMContext &context, AttributeList old) {
  SmallVector<AttributeSet, 5> parameters;
  for (unsigned i = 0; i < 4; ++i) parameters.push_back(old.getParamAttrs(i));
  AttrBuilder packet(context);
  packet.addAttribute(Attribute::ReadOnly).addAttribute(Attribute::NoCapture);
  parameters.push_back(AttributeSet::get(context, packet));
  return AttributeList::get(context, old.getFnAttrs(), old.getRetAttrs(), parameters);
}
void describePacket(Function &function, unsigned count) {
  auto *scope = function.getSubprogram();
  if (!scope || !scope->getType()) return;
  auto signature = scope->getType()->getTypeArray();
  if (signature.size() != count + 5) return;
  DIBuilder debug(*function.getParent(), true);
  SmallVector<Metadata *, 8> members;
  for (unsigned i = 0; i < count; ++i) {
    auto *source = cast<DIType>(signature[i + 5]);
    auto width = sourceWidth(source);
    auto offset = 64 * i + (function.getParent()->getDataLayout().isLittleEndian() ? 0 : 64 - width);
    // The full word is initialized, with the source value in its low bytes.
    // Describe those bytes and their padding accurately, retaining scalar
    // signedness and enum identity for typed component linking.
    members.push_back(debug.createMemberType(scope->getFile(), "slot" + std::to_string(i),
        scope->getFile(), 0, width, width, offset, DINode::FlagZero, source));
  }
  auto *packet = debug.createStructType(scope->getFile(),
      "__ebpfos_scalar_tail_" + std::to_string(count), scope->getFile(), 0,
      count * 64, 64, DINode::FlagZero, nullptr, debug.getOrCreateArray(members));
  auto *pointer = debug.createPointerType(packet, 64);
  SmallVector<Metadata *, 6> types;
  for (unsigned i = 0; i < 5; ++i) types.push_back(signature[i]);
  types.push_back(pointer);
  auto *type = DISubroutineType::get(function.getContext(), scope->getType()->getFlags(),
      scope->getType()->getCC(), debug.getOrCreateTypeArray(types).get());
  if (function.isDeclaration()) {
    // LLVM requires declaration scopes to be uniqued. Rebuild the prototype
    // without attaching source parameter locals to a different declaration.
    function.setSubprogram(DISubprogram::get(function.getContext(),
        scope->getScope(), scope->getName(), scope->getLinkageName(), scope->getFile(),
        scope->getLine(), type, scope->getScopeLine(), scope->getContainingType(),
        scope->getVirtualIndex(), scope->getThisAdjustment(), scope->getFlags(),
        scope->getSPFlags(), scope->getUnit(), scope->getTemplateParams(),
        scope->getDeclaration(), nullptr, scope->getThrownTypes(), scope->getAnnotations(),
        scope->getTargetFuncName()));
    debug.finalize();
    return;
  }
  // Definitions may share source descriptions with another clone. Rebase
  // only this function's scope before changing its physical prototype.
  auto *revised = MDNode::replaceWithDistinct(scope->clone());
  ebpfos::rebaseDebugSubprogram(function, revised);
  scope = revised;
  DenseMap<DILocalVariable *, DILocalVariable *> variables;
  auto remap = [&](DILocalVariable *variable) {
    if (variable->getScope() != scope || variable->getArg() <= 4) return variable;
    auto found = variables.find(variable);
    if (found != variables.end()) return found->second;
    // Tail formals are now source locals loaded from the ABI packet, not
    // parameters of the emitted five-register function prototype.
    auto *local = DILocalVariable::get(function.getContext(), scope,
        variable->getName(), variable->getFile(), variable->getLine(), variable->getType(),
        0, variable->getFlags(), variable->getAlignInBits(), variable->getAnnotations());
    variables[variable] = local;
    return local;
  };
  SmallVector<Metadata *, 8> retained;
  for (DINode *node : scope->getRetainedNodes())
    retained.push_back(isa<DILocalVariable>(node) ? remap(cast<DILocalVariable>(node)) : node);
  retained.push_back(debug.createParameterVariable(scope, "scalar_tail", 5,
      scope->getFile(), scope->getLine(), pointer, false));
  for (Instruction &i : instructions(function)) {
    if (auto *value = dyn_cast<DbgVariableIntrinsic>(&i)) value->setVariable(remap(value->getVariable()));
    for (DPValue &value : i.getDbgValueRange()) value.setVariable(remap(value.getVariable()));
  }
  scope->replaceType(type);
  scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
  debug.finalize();
}
struct ScalarPackets : PassInfoMixin<ScalarPackets> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    if (!Triple(module.getTargetTriple()).isBPF()) return PreservedAnalyses::all();
    SmallVector<Function *, 32> functions;
    SmallVector<CallInst *, 32> calls;
    // Invoke/callbr, musttail and operand bundles need their own ABI rules.
    SmallPtrSet<FunctionType *, 8> excluded;
    for (Function &f : module) {
      auto *scope = f.getSubprogram();
      if (f.hasFnAttribute(Attribute::AllocSize) || f.hasFnAttribute(Attribute::Naked) ||
          (scope && (!scope->getType() || scope->getType()->getTypeArray().size() != f.arg_size() + 1)))
        excluded.insert(f.getFunctionType());
      if (eligible(f.getFunctionType()) && scope && scope->getType() &&
          scope->getType()->getTypeArray().size() == f.arg_size() + 1)
        for (unsigned i = 4; i < f.arg_size(); ++i)
          if (sourceWidth(dyn_cast_or_null<DIType>(scope->getType()->getTypeArray()[i + 1])) !=
              ((f.getArg(i)->getType()->getIntegerBitWidth() + 7) / 8) * 8)
            excluded.insert(f.getFunctionType());
    }
    for (Function &f : module) for (Instruction &i : instructions(f))
      if (auto *call = dyn_cast<CallBase>(&i)) {
        if (!isa<CallInst>(call) || call->isMustTailCall() || call->getNumOperandBundles())
          excluded.insert(call->getFunctionType());
        auto *callee = dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
        if (callee && callee->getFunctionType() != call->getFunctionType()) {
          excluded.insert(callee->getFunctionType());
          excluded.insert(call->getFunctionType());
        }
      }
    for (Function &f : module)
      if (!f.isIntrinsic() && eligible(f.getFunctionType()) && !excluded.contains(f.getFunctionType()))
        functions.push_back(&f);
    for (Function &f : module) for (Instruction &i : instructions(f))
      if (auto *call = dyn_cast<CallInst>(&i))
        if (!call->isInlineAsm() && !isa<IntrinsicInst>(call) && eligible(call->getFunctionType()) &&
            !excluded.contains(call->getFunctionType())) calls.push_back(call);
    for (Function *old : functions) {
      unsigned count = old->arg_size() - 4;
      auto *next = Function::Create(packedType(old->getFunctionType()), old->getLinkage(),
          old->getAddressSpace(), "", &module);
      next->copyAttributesFrom(old);
      next->setAttributes(packedAttributes(module.getContext(), old->getAttributes()));
      next->addFnAttr(Attribute::get(module.getContext(), "ebpfos.scalar-tail",
          tailABI(old->getFunctionType(), old->getAttributes())));
      next->removeFnAttr(Attribute::Speculatable);
      next->removeFnAttr(Attribute::NoReturn);
      next->setCallingConv(old->getCallingConv());
      next->takeName(old);
      // Reading the ABI packet is a real argument-memory effect.
      next->setMemoryEffects(old->getMemoryEffects() | MemoryEffects::argMemOnly(ModRefInfo::Ref));
      if (!old->isDeclaration()) {
        next->splice(next->begin(), old);
        auto *start = BasicBlock::Create(module.getContext(), "scalar.args", next, &next->getEntryBlock());
        auto *read = BasicBlock::Create(module.getContext(), "scalar.args.read", next, start->getNextNode());
        auto *missing = BasicBlock::Create(module.getContext(), "scalar.args.missing", next, read);
        IRBuilder<> b(start);
        auto *packet = next->getArg(4); packet->setName("scalar_tail");
        // Nullable memory is the stock global-argument contract. No nonnull
        // tag is introduced. A null ABI packet has no corresponding C call.
        b.CreateCondBr(b.CreateICmpEQ(packet, ConstantPointerNull::get(cast<PointerType>(packet->getType()))), missing, read);
        b.SetInsertPoint(missing);
        if (next->getReturnType()->isVoidTy()) b.CreateRetVoid();
        else b.CreateRet(Constant::getNullValue(next->getReturnType()));
        b.SetInsertPoint(read);
        auto *storage = ArrayType::get(b.getInt64Ty(), count);
        for (Argument &arg : old->args()) {
          Value *replacement;
          if (arg.getArgNo() < 4) {
            replacement = next->getArg(arg.getArgNo());
            next->getArg(arg.getArgNo())->takeName(&arg);
          } else {
            auto *slot = b.CreateConstInBoundsGEP2_32(storage, packet, 0, arg.getArgNo() - 4);
            replacement = b.CreateTruncOrBitCast(b.CreateAlignedLoad(b.getInt64Ty(), slot, Align(8)), arg.getType());
          }
          arg.replaceAllUsesWith(replacement);
        }
        b.CreateBr(read->getNextNode());
      }
      next->setSubprogram(old->getSubprogram()); old->setSubprogram(nullptr);
      describePacket(*next, count);
      old->replaceAllUsesWith(next);
      old->eraseFromParent();
    }
    for (CallInst *old : calls) {
      IRBuilder<> entry(&*old->getFunction()->getEntryBlock().getFirstInsertionPt());
      unsigned count = old->arg_size() - 4;
      auto *storage = ArrayType::get(entry.getInt64Ty(), count);
      auto *packet = entry.CreateAlloca(storage, nullptr, "scalar.tail"); packet->setAlignment(Align(8));
      IRBuilder<> b(old); b.SetCurrentDebugLocation(old->getDebugLoc());
      SmallVector<Value *, 5> args;
      for (unsigned i = 0; i < 4; ++i) args.push_back(old->getArgOperand(i));
      for (unsigned i = 0; i < count; ++i)
        b.CreateAlignedStore(b.CreateZExtOrTrunc(old->getArgOperand(i + 4), b.getInt64Ty()),
            b.CreateConstInBoundsGEP2_32(storage, packet, 0, i), Align(8));
      args.push_back(packet);
      auto *next = b.CreateCall(packedType(old->getFunctionType()), old->getCalledOperand(), args);
      next->setCallingConv(old->getCallingConv());
      next->setAttributes(packedAttributes(module.getContext(), old->getAttributes()));
      next->addFnAttr(Attribute::get(module.getContext(), "ebpfos.scalar-tail",
          tailABI(old->getFunctionType(), old->getAttributes())));
      next->removeFnAttr(Attribute::Speculatable);
      next->removeFnAttr(Attribute::NoReturn);
      next->setMemoryEffects(old->getMemoryEffects() | MemoryEffects::argMemOnly(ModRefInfo::Ref));
      next->copyMetadata(*old); next->takeName(old);
      old->replaceAllUsesWith(next); old->eraseFromParent();
    }
    if (verifyModule(module, &errs())) report_fatal_error("invalid scalar packet ABI");
    errs() << "SCALAR_ARG_PACKETS functions=" << functions.size() << " calls=" << calls.size() << '\n';
    return functions.empty() && calls.empty() ? PreservedAnalyses::all() : PreservedAnalyses::none();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "scalar-arg-packets", LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineParsingCallback([](StringRef name, ModulePassManager &manager,
          ArrayRef<PassBuilder::PipelineElement>) {
        if (name != "ebpfos-scalar-arg-packets") return false;
        manager.addPass(ScalarPackets()); return true;
      });
    }};
}
