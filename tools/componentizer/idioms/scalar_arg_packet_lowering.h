// SPDX-License-Identifier: GPL-2.0-only
// Reusable scalar argument packet lowering for preparation and compiled linking.
#pragma once
#include "../debug_linkage.h"
#include "../component_link/parameter_debug.h"
#include "address_value_arguments.h"
#include "scalar_index_arguments.h"
#include "scalar_source_bits.h"
#include "buffer_size_arguments.h"
#include "image_nonnull_arguments.h"
#include "scalar_packet_layout.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/TargetParser/Triple.h"
#include "llvm/ADT/StringSet.h"
namespace ebpfos::scalar_packets_detail {
using namespace llvm;
using ebpfos::scalar_packets::Shape;
using ebpfos::scalar_packets::shape;
using ebpfos::scalar_packets::eligible;
inline FunctionType *packedType(FunctionType *old, AttributeList attributes) {
  SmallVector<Type *, 5> parameters;
  for (unsigned i : shape(old, attributes).registers) parameters.push_back(old->getParamType(i));
  parameters.push_back(PointerType::get(old->getContext(), 0));
  return FunctionType::get(old->getReturnType(), parameters, false);
}
inline std::string tailABI(FunctionType *type, AttributeList attributes) {
  std::string result;
  raw_string_ostream stream(result);
  auto plan = shape(type, attributes);
  stream << 'r';
  for (unsigned i : plan.registers) stream << i << ',';
  stream << ';';
  for (unsigned i : plan.tail) {
    stream << i << ':';
    stream << 'i' << type->getParamType(i)->getIntegerBitWidth();
    if (attributes.hasParamAttr(i, Attribute::SExt)) stream << 's';
    if (attributes.hasParamAttr(i, Attribute::ZExt)) stream << 'z';
    if (attributes.hasParamAttr(i, Attribute::InReg)) stream << 'r';
    stream << ';';
  }
  return result;
}

inline AttributeList packedAttributes(LLVMContext &context, AttributeList old, FunctionType *type) {
  SmallVector<AttributeSet, 5> parameters;
  for (unsigned i : shape(type, old).registers) parameters.push_back(old.getParamAttrs(i));
  AttrBuilder packet(context);
  packet.addAttribute(Attribute::ReadOnly).addAttribute(Attribute::NoCapture);
  parameters.push_back(AttributeSet::get(context, packet));
  AttrBuilder function(context, old.getFnAttrs());
  if (auto allocation = old.getFnAttr(Attribute::AllocSize); allocation.isValid()) {
    auto [size, count] = allocation.getAllocSizeArgs();
    const auto registers = shape(type, old).registers;
    auto remap = [&](unsigned index) -> std::optional<unsigned> {
      auto position = llvm::find(registers, index);
      if (position == registers.end()) return std::nullopt;
      return unsigned(position - registers.begin());
    };
    auto physicalSize = remap(size);
    auto physicalCount = count ? remap(*count) : std::optional<unsigned>();
    // alloc_size names physical integer parameters. Retain it only when
    // both factors still have register slots; packet fields cannot be named.
    function.removeAttribute(Attribute::AllocSize);
    if (physicalSize && (!count || physicalCount))
      function.addAllocSizeAttr(*physicalSize, physicalCount);
  }
  return AttributeList::get(context, AttributeSet::get(context, function), old.getRetAttrs(), parameters);
}
inline void describePacket(Function &function, FunctionType *original, const Shape &plan) {
  auto *scope = function.getSubprogram();
  if (!scope || !scope->getType()) return;
  auto signature = scope->getType()->getTypeArray();
  unsigned count = plan.tail.size();
  if (signature.size() != original->getNumParams() + 1) return;
  DIBuilder debug(*function.getParent(), true);
  SmallVector<Metadata *, 8> members;
  for (unsigned i = 0; i < count; ++i) {
    auto *source = cast<DIType>(signature[plan.tail[i] + 1]);
    auto width = ebpfos::scalarSourceWidth(source);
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
  types.push_back(signature[0]);
  for (unsigned i : plan.registers) types.push_back(signature[i + 1]);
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
    if (variable->getScope() != scope || !variable->getArg()) return variable;
    auto position = llvm::find(plan.registers, variable->getArg() - 1);
    unsigned argument = position == plan.registers.end() ? 0 : position - plan.registers.begin() + 1;
    SmallVector<Metadata *, 4> annotations;
    bool changed = argument != variable->getArg();
    if (auto *tags = variable->getAnnotations().get())
      for (const MDOperand &operand : tags->operands()) {
        auto *tag = dyn_cast_or_null<MDNode>(operand.get());
        auto *kind = tag && tag->getNumOperands() == 2 ?
            dyn_cast<MDString>(tag->getOperand(0)) : nullptr;
        auto *value = kind ? dyn_cast<MDString>(tag->getOperand(1)) : nullptr;
        unsigned count;
        StringRef text = value ? value->getString() : StringRef();
        if (kind && kind->getString() == "btf_decl_tag" &&
            text.consume_front("arg:sz:") && !text.getAsInteger(10, count)) {
          auto slot = llvm::find(plan.registers, count);
          // Selection already rejects a count stored in the scalar packet.
          if (slot == plan.registers.end())
            report_fatal_error("byte-count contract cannot name scalar packet storage");
          unsigned physical = slot - plan.registers.begin();
          annotations.push_back(MDTuple::get(function.getContext(), {
              kind, MDString::get(function.getContext(), "arg:sz:" + std::to_string(physical))}));
          changed |= physical != count;
        } else annotations.push_back(operand.get());
      }
    if (!changed) return variable;
    auto found = variables.find(variable);
    if (found != variables.end()) return found->second;
    // Tail formals are now source locals loaded from the ABI packet, not
    // parameters of the emitted function prototype.
    auto *local = DILocalVariable::get(function.getContext(), scope,
        variable->getName(), variable->getFile(), variable->getLine(), variable->getType(),
        argument, variable->getFlags(), variable->getAlignInBits(),
        MDTuple::get(function.getContext(), annotations));
    variables[variable] = local;
    return local;
  };
  SmallVector<Metadata *, 8> retained;
  for (DINode *node : scope->getRetainedNodes())
    retained.push_back(isa<DILocalVariable>(node) ? remap(cast<DILocalVariable>(node)) : node);
  retained.push_back(debug.createParameterVariable(scope, "scalar_tail", plan.registers.size() + 1,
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
  bool retainedOnly=false;
  explicit ScalarPackets(bool retained=false):retainedOnly(retained) {}
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    if (!Triple(module.getTargetTriple()).isBPF()) return PreservedAnalyses::all();
    unsigned requiredObjects=0,indexArguments=0,parameters=0,transports=0,addressValues=0;
    StringSet<> retainedFunctions;
    if(retainedOnly) {
      // Preparation can only describe an address ABI while a function has
      // open users. A compiled closure can close those users. Recheck the
      // existing use proof, then carry the value in the same checked scalar
      // packet as ordinary preparation; a cast cannot hide pointer state.
      SmallVector<std::string,16> names;
      for(Function &function:module) {
        if(function.isDeclaration() || function.hasFnAttribute("ebpfos.scalar-tail"))continue;
        for(Argument &argument:function.args()) {
          auto role=function.getAttributes().getParamAttr(argument.getArgNo(),"ebpfos.address.value");
          if(argument.getType()->isPointerTy() && role.isStringAttribute() &&
              (role.getValueAsString()=="i64" || role.getValueAsString()=="unused")) {
            names.push_back(function.getName().str());break;
          }
        }
      }
      for(const std::string &name:names)
        while(Function *function=module.getFunction(name)) {
          unsigned count=ebpfos::lowerAddressValueArguments(module,false,function);
          if(!count)break;
          retainedFunctions.insert(name);addressValues+=count;
        }
      if(!addressValues)return PreservedAnalyses::all();
    } else {
    requiredObjects=ebpfos::retainRequiredMemoryArguments(module);
    indexArguments=ebpfos::markScalarIndexArguments(module);
    component_link::PointerSourceDescriptions pointers(module);
    for (Function &f : module)
      if (!f.isIntrinsic() && !ebpfos::fixedSourceCallable(f) &&
          !(f.isDeclaration() && f.getSection() == ".ksyms") && eligible(f.getFunctionType()))
        parameters += component_link::normalizePrivateParameters(f, &pointers, true);
    // An ordinary provider may keep every value in registers while an import
    // erases some pointer slots. Retain their common pre-erasure transport
    // even when only the other unit will need a packet.
    for(Function &f:module)
      if(!f.isIntrinsic() && !(f.isDeclaration() && f.getSection()==".ksyms") &&
         f.getMetadata("ebpfos.source.value-abi"))
        transports+=component_link::retainArgumentTransport(f);
    while (unsigned count = ebpfos::lowerAddressValueArguments(module)) addressValues += count;
    }
    SmallVector<Function *, 32> functions;
    SmallVector<CallInst *, 32> calls;
    // Invoke/callbr, musttail and operand bundles need their own ABI rules.
    SmallPtrSet<FunctionType *, 8> excluded;
    SmallPtrSet<Function *, 16> badPrototypes;
    SmallPtrSet<FunctionType *, 8> badPrototypeTypes;
    for (Function &f : module) {
      // A native C import has an image-checked prototype and no compiled
      // body to decode a scalar packet. Keep its actual registers intact.
      if (ebpfos::fixedSourceCallable(f) ||
          (f.isDeclaration() && f.getSection() == ".ksyms")) {
        badPrototypes.insert(&f);
        badPrototypeTypes.insert(f.getFunctionType());
        continue;
      }
      auto *scope = f.getSubprogram();
      if (f.hasFnAttribute(Attribute::Naked))
        excluded.insert(f.getFunctionType());
      bool bad = scope && (!scope->getType() ||
          scope->getType()->getTypeArray().size() != f.arg_size() + 1);
      auto sizes = ebpfos::bufferSizeArguments(f);
      if (!sizes.empty()) {
        auto plan = shape(f.getFunctionType(), f.getAttributes());
        // A BTF byte-count relation must name a physical integer formal.
        // Packet fields cannot supply this caller-checked relation. Keep an
        // unsupported source ABI intact instead of rebinding or dropping it.
        bad |= f.isDeclaration();
        for (auto pair : sizes)
          bad |= pair.first >= f.arg_size() || pair.second >= f.arg_size() ||
              !f.getArg(pair.first)->getType()->isPointerTy() ||
              !f.getArg(pair.second)->getType()->isIntegerTy(64) ||
              !is_contained(plan.registers, pair.first) ||
              !is_contained(plan.registers, pair.second);
      }
      if (eligible(f.getFunctionType(), f.getAttributes()) && scope && scope->getType() &&
          scope->getType()->getTypeArray().size() == f.arg_size() + 1) {
        // Register types also reach the emitted BTF prototype. A failed
        // projection must not leave a promoted scalar described as a pointer.
        for (Argument &argument : f.args())
          if (!component_link::parameterTypeMatches(
                  scope->getType()->getTypeArray()[argument.getArgNo() + 1],
                  argument.getType(), module.getDataLayout()))
            bad = true;
        for (unsigned i : shape(f.getFunctionType(), f.getAttributes()).tail)
          if (ebpfos::scalarSourceWidth(dyn_cast_or_null<DIType>(scope->getType()->getTypeArray()[i + 1])) !=
              ((f.getArg(i)->getType()->getIntegerBitWidth() + 7) / 8) * 8)
            bad = true;
      }
      if (bad) {
        badPrototypes.insert(&f);
        badPrototypeTypes.insert(f.getFunctionType());
      }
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
    auto directUsesOnly = [](Function &function) {
      return llvm::all_of(function.users(), [&](User *user) {
        auto *call = dyn_cast<CallInst>(user);
        return call && call->getCalledFunction() == &function &&
            call->getFunctionType() == function.getFunctionType();
      });
    };
    SmallPtrSet<Function *, 32> selected;
    for (Function &f : module)
      if (!f.isIntrinsic() && (!retainedOnly || retainedFunctions.contains(f.getName())) &&
          eligible(f.getFunctionType(), f.getAttributes()) && !excluded.contains(f.getFunctionType()) && !badPrototypes.contains(&f) &&
          (!badPrototypeTypes.contains(f.getFunctionType()) || directUsesOnly(f))) {
        functions.push_back(&f);
        selected.insert(&f);
      }
    for (Function &f : module) for (Instruction &i : instructions(f))
      if (auto *call = dyn_cast<CallInst>(&i))
        if (!call->isInlineAsm() && !isa<IntrinsicInst>(call) && eligible(call->getFunctionType(), call->getAttributes()) &&
            !excluded.contains(call->getFunctionType())) {
          auto *callee = dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
          if(retainedOnly && (!callee || !selected.contains(callee)))continue;
          // A bad source description belongs to that callable, not to every
          // function with the same opaque LLVM shape. Direct-only targets can
          // be packed independently; an indirect group must still agree.
          if (callee ? selected.contains(callee) : !badPrototypeTypes.contains(call->getFunctionType()))
            calls.push_back(call);
        }
    for (Function *old : functions) {
      component_link::retainArgumentTransport(*old);
      auto *original = old->getFunctionType();
      auto plan = shape(original, old->getAttributes());
      unsigned count = plan.tail.size();
      auto *next = Function::Create(packedType(old->getFunctionType(), old->getAttributes()), old->getLinkage(),
          old->getAddressSpace(), "", &module);
      next->copyAttributesFrom(old);
      next->setMetadata("ebpfos.verifier.scope", old->getMetadata("ebpfos.verifier.scope"));
      next->setMetadata("ebpfos.source.transport-abi",old->getMetadata("ebpfos.source.transport-abi"));
      if (auto *source = old->getMetadata("ebpfos.source.value-abi"))
        next->setMetadata("ebpfos.source.value-abi", source);
      else if (auto *scope = old->getSubprogram(); scope && scope->getType())
        next->setMetadata("ebpfos.source.value-abi",
            MDNode::get(module.getContext(), {scope->getType()}));
      next->setAttributes(packedAttributes(module.getContext(), old->getAttributes(), original));
      next->addFnAttr(Attribute::get(module.getContext(), "ebpfos.scalar-tail",
          tailABI(old->getFunctionType(), old->getAttributes())));
      // A source pointer already lowered to address bits must remain a word
      // at a native entry too. Packing must not erase that representation.
      SmallVector<Metadata *, 4> addressWords;
      for (unsigned index : plan.tail)
        if (old->getAttributes().hasParamAttr(index, "ebpfos.address.word"))
          addressWords.push_back(ConstantAsMetadata::get(ConstantInt::get(
              Type::getInt32Ty(module.getContext()), index)));
      if (!addressWords.empty())
        next->setMetadata("ebpfos.scalar-tail.addresses",
                          MDNode::get(module.getContext(), addressWords));
      next->removeFnAttr(Attribute::Speculatable);
      next->removeFnAttr(Attribute::NoReturn);
      next->setCallingConv(old->getCallingConv());
      next->takeName(old);
      // Reading the ABI packet is a real argument-memory effect.
      next->setMemoryEffects(old->getMemoryEffects() | MemoryEffects::argMemOnly(ModRefInfo::Ref));
      if (!old->isDeclaration()) {
        SmallVector<AllocaInst *, 8> staticStorage;
        for (Instruction &instruction : old->getEntryBlock())
          if (auto *allocation = dyn_cast<AllocaInst>(&instruction))
            if (allocation->isStaticAlloca()) staticStorage.push_back(allocation);
        next->splice(next->begin(), old);
        auto *start = BasicBlock::Create(module.getContext(), "scalar.args", next, &next->getEntryBlock());
        auto *read = BasicBlock::Create(module.getContext(), "scalar.args.read", next, start->getNextNode());
        auto *missing = BasicBlock::Create(module.getContext(), "scalar.args.missing", next, read);
        // Adding the nullable-packet entry must not turn existing fixed stack
        // storage into dynamic allocas in a non-entry block.
        for (AllocaInst *allocation : staticStorage)
          allocation->moveBefore(*start, start->end());
        IRBuilder<> b(start);
        auto *packet = next->getArg(plan.registers.size()); packet->setName("scalar_tail");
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
          auto position = llvm::find(plan.registers, arg.getArgNo());
          if (position != plan.registers.end()) {
            unsigned index = position - plan.registers.begin();
            replacement = next->getArg(index);
            next->getArg(index)->takeName(&arg);
          } else {
            unsigned index = llvm::find(plan.tail, arg.getArgNo()) - plan.tail.begin();
            auto *slot = b.CreateConstInBoundsGEP2_32(storage, packet, 0, index);
            if (old->getAttributes().hasParamAttr(arg.getArgNo(), "ebpfos.scalar.index-tail") &&
                (arg.getType()->isIntegerTy(8) || arg.getType()->isIntegerTy(16) ||
                 arg.getType()->isIntegerTy(32))) {
              unsigned bytes=arg.getType()->getIntegerBitWidth()/8;
              unsigned offset=module.getDataLayout().isLittleEndian()?0:8-bytes;
              Value *field=offset?b.CreateConstGEP1_32(b.getInt8Ty(),slot,offset):slot;
              replacement=b.CreateAlignedLoad(arg.getType(),field,commonAlignment(Align(8),offset));
            } else
              replacement = b.CreateTruncOrBitCast(b.CreateAlignedLoad(b.getInt64Ty(), slot, Align(8)), arg.getType());
          }
          arg.replaceAllUsesWith(replacement);
        }
        b.CreateBr(read->getNextNode());
      }
      next->setSubprogram(old->getSubprogram()); old->setSubprogram(nullptr);
      describePacket(*next, original, plan);
      old->replaceAllUsesWith(next);
      old->eraseFromParent();
    }
    for (CallInst *old : calls) {
      auto plan = shape(old->getFunctionType(), old->getAttributes());
      IRBuilder<> entry(&*old->getFunction()->getEntryBlock().getFirstInsertionPt());
      unsigned count = plan.tail.size();
      auto *storage = ArrayType::get(entry.getInt64Ty(), count);
      auto *packet = entry.CreateAlloca(storage, nullptr, "scalar.tail"); packet->setAlignment(Align(8));
      IRBuilder<> b(old); b.SetCurrentDebugLocation(old->getDebugLoc());
      // This compiler-owned packet contains only scalar copies. The packed
      // callee loads them on entry, never captures or writes the packet, and
      // no source expression can name it. Its lifetime ends with this call;
      // retaining every callsite's slot until function exit multiplies stack
      // storage after exact-trip unrolling (33 packets in show_stat).
      auto *packetBytes = b.getInt64(count * 8);
      b.CreateLifetimeStart(packet, packetBytes);
      SmallVector<Value *, 5> args;
      for (unsigned i : plan.registers) args.push_back(old->getArgOperand(i));
      for (unsigned i = 0; i < count; ++i)
        b.CreateAlignedStore(b.CreateZExtOrTrunc(old->getArgOperand(plan.tail[i]), b.getInt64Ty()),
            b.CreateConstInBoundsGEP2_32(storage, packet, 0, i), Align(8));
      args.push_back(packet);
      auto *next = b.CreateCall(packedType(old->getFunctionType(), old->getAttributes()), old->getCalledOperand(), args);
      next->setCallingConv(old->getCallingConv());
      next->setAttributes(packedAttributes(module.getContext(), old->getAttributes(), old->getFunctionType()));
      next->addFnAttr(Attribute::get(module.getContext(), "ebpfos.scalar-tail",
          tailABI(old->getFunctionType(), old->getAttributes())));
      next->removeFnAttr(Attribute::Speculatable);
      next->removeFnAttr(Attribute::NoReturn);
      next->setMemoryEffects(old->getMemoryEffects() | MemoryEffects::argMemOnly(ModRefInfo::Ref));
      next->copyMetadata(*old); next->takeName(old);
      b.CreateLifetimeEnd(packet, packetBytes);
      old->replaceAllUsesWith(next); old->eraseFromParent();
    }
    if(retainedOnly)errs()<<"RETAINED_ADDRESS_PACKETS arguments="<<addressValues
        <<" functions="<<functions.size()<<" calls="<<calls.size()<<'\n';
    if (verifyModule(module, &errs())) report_fatal_error("invalid scalar packet ABI");
    errs() << "SCALAR_ARG_PACKETS functions=" << functions.size() << " calls=" << calls.size()
           << " parameter_projections=" << parameters << " address_values=" << addressValues << '\n';
    if(indexArguments)errs() << "SCALAR_INDEX_ARGUMENTS arguments=" << indexArguments << '\n';
    return functions.empty() && calls.empty() && !parameters && !addressValues && !indexArguments && !requiredObjects && !transports ? PreservedAnalyses::all() : PreservedAnalyses::none();
  }
};
}
