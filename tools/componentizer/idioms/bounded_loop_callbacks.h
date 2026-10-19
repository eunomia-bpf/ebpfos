// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "returning_loop_steps.h"
#include "returning_step_debug.h"
#include "buffer_size_contracts.h"
#include "scalar_packet_layout.h"
#include "periodic_read_loops.h"
#include "numeric_address_uses.h"
#include "checked_read_body.h"
#include "checked_pointer_reads.h"
#include "read_loads.h"
#include "writer_argument_contracts.h"
#include "finite_memory_loop_iterators.h"
#include "readonly_argument_contracts.h"
#include "../whole_kernel/btf_function_names.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/ScalarEvolutionExpressions.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/PassManager.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <optional>

namespace ebpfos {
// A synchronous helper invocation completes the ordinary source call. The
// count is a proved source bound, never a compiler allowance for partial work.
struct BoundedLoopCallbacks : llvm::PassInfoMixin<BoundedLoopCallbacks> {
  // A reconstructed read address carries bits only. It can cross an
  // independently checked step when every use ends at an existing reader
  // whose untrusted argument and actual body remain verifier-checked.
  static bool checkedAddressReads(llvm::Value &root) {
    using namespace llvm;
    SmallVector<Value *,16> pending{&root};SmallPtrSet<Value *,32> seen;
    while(!pending.empty()) {
      auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
      if(!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace())return false;
      for(Use &use:value->uses()) {
        auto *user=use.getUser();
        if(isa<DbgVariableIntrinsic>(user) || isa<ICmpInst>(user))continue;
        if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
          if(&use!=&gep->getOperandUse(0))return false;
          pending.push_back(gep);continue;
        }
        if(isa<BitCastInst>(user) || isa<FreezeInst>(user) ||
            isa<PHINode>(user) || isa<SelectInst>(user)) {
          pending.push_back(cast<Instruction>(user));continue;
        }
        auto *call=dyn_cast<CallInst>(user);
        if(!call || !call->isArgOperand(&use) || call->getArgOperandNo(&use)!=0 ||
            call->hasOperandBundles() || call->isMustTailCall() ||
            !call->getCalledFunction() ||
            call->getFunctionType()!=call->getCalledFunction()->getFunctionType() ||
            !checkedReadBody(*call->getCalledFunction()))return false;
      }
    }
    return true;
  }
  // Integer offsets remain numeric in a function that also carries address
  // words. Close each value's origins instead of excluding the whole body;
  // memory loads, opaque calls and pointer/address arguments grant no codec.
  static bool numericInteger(llvm::Value &root) {
    using namespace llvm;
    SmallVector<Value *,16> pending{&root};SmallPtrSet<Value *,32> seen;
    while(!pending.empty()) {
      auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
      if(!value->getType()->isIntegerTy())return false;
      if(isa<ConstantInt>(value))continue;
      if(auto *argument=dyn_cast<Argument>(value)) {
        for(StringRef role:{"ebpfos.address.word","ebpfos.address.value","ebpfos.read.graph"})
          if(argument->getParent()->getAttributes().hasParamAttr(argument->getArgNo(),role))return false;
        continue;
      }
      auto *instruction=dyn_cast<Instruction>(value);
      if(!instruction || !numericAddressOperation(*instruction))return false;
      if(auto *call=dyn_cast<IntrinsicInst>(instruction))append_range(pending,call->args());
      else append_range(pending,instruction->operand_values());
    }
    return true;
  }
  static bool branching(llvm::Loop &loop) {
    unsigned choices = 0;
    for (llvm::BasicBlock *block : loop.blocks())
      for (llvm::Instruction &instruction : *block) {
        if (auto *branch = llvm::dyn_cast<llvm::BranchInst>(&instruction))
          choices += branch->isConditional();
        else if (auto *select = llvm::dyn_cast<llvm::SelectInst>(&instruction))
          choices += !llvm::isa<llvm::Constant>(select->getCondition());
        else if (auto *branch = llvm::dyn_cast<llvm::SwitchInst>(&instruction))
          choices += branch->getNumCases();
        if (choices >= 3) return true;
      }
    return false;
  }
  static std::optional<uint64_t> chunkedCountdown(llvm::Loop &loop) {
    using namespace llvm;
    auto *latch = loop.getLoopLatch();
    if (!latch) return std::nullopt;
    auto *branch = dyn_cast<BranchInst>(latch->getTerminator());
    if (!branch || !branch->isConditional()) return std::nullopt;
    unsigned continuing = branch->getSuccessor(0) == loop.getHeader() ? 0 : 1;
    if (branch->getSuccessor(continuing) != loop.getHeader() ||
        loop.contains(branch->getSuccessor(1 - continuing))) return std::nullopt;
    auto *test = dyn_cast<ICmpInst>(branch->getCondition());
    if (!test || (continuing == 0 ? test->getPredicate() != ICmpInst::ICMP_NE :
                                  test->getPredicate() != ICmpInst::ICMP_EQ)) return std::nullopt;
    auto *zero = dyn_cast<ConstantInt>(test->getOperand(1));
    auto *subtract = dyn_cast<BinaryOperator>(test->getOperand(0));
    if (!zero || !zero->isZero() || !subtract || subtract->getOpcode() != Instruction::Sub)
      return std::nullopt;
    auto *remaining = dyn_cast<PHINode>(subtract->getOperand(0));
    auto *chunk = dyn_cast<IntrinsicInst>(subtract->getOperand(1));
    if (!remaining || remaining->getParent() != loop.getHeader() ||
        remaining->getNumIncomingValues() != 2 ||
        remaining->getIncomingValueForBlock(latch) != subtract ||
        !chunk || chunk->getIntrinsicID() != Intrinsic::umin) return std::nullopt;
    ConstantInt *size = nullptr;
    if (chunk->getArgOperand(0) == remaining) size = dyn_cast<ConstantInt>(chunk->getArgOperand(1));
    else if (chunk->getArgOperand(1) == remaining) size = dyn_cast<ConstantInt>(chunk->getArgOperand(0));
    unsigned bits = remaining->getType()->getIntegerBitWidth();
    if (!size || size->isZero() || bits > 64) return std::nullopt;
    // x - min(x,C) never underflows. Every continuing traversal subtracts C;
    // the final traversal subtracts the remaining x. This also terminates an
    // entered zero in one traversal. ceil((2^w-1)/C) traversals suffice.
    uint64_t largest = llvm::APInt::getMaxValue(bits).getZExtValue();
    uint64_t divisor = size->getZExtValue();
    return largest / divisor + (largest % divisor != 0) - 1;
  }

  static bool lower(llvm::Function &source, const llvm::APInt &backedges,
                    llvm::ScalarEvolution &evolution) {
    using namespace llvm;
    if (returning_steps::sourceFrameDependent(source)) return false;
    auto &context = source.getContext();
    Module &module = *source.getParent();
    if (source.isVarArg() || source.arg_size() > 32 ||
        (!source.getReturnType()->isVoidTy() &&
         (!source.getReturnType()->isIntegerTy() ||
          source.getReturnType()->getIntegerBitWidth() > 64))) return false;
    for (Argument &argument : source.args()) {
      if ((!argument.getType()->isPointerTy() &&
           (!argument.getType()->isIntegerTy() ||
            argument.getType()->getIntegerBitWidth() > 64)) ||
          argument.hasByValAttr() || argument.hasInAllocaAttr() ||
          argument.hasAttribute(Attribute::Preallocated)) return false;
    }
    if (source.arg_size() > 4) {
      // Use the existing packet layout for the extra state pointer too.
      // Typed pointers and every pointer/count relation need actual registers;
      // scalar packet fields cannot supply those caller-checked relations.
      SmallVector<Type *, 8> parameters;
      for (Argument &argument : source.args()) parameters.push_back(argument.getType());
      parameters.push_back(PointerType::getUnqual(context));
      auto *type = FunctionType::get(Type::getInt64Ty(context), parameters, false);
      if (!scalar_packets::eligible(type, source.getAttributes())) return false;
      auto layout = scalar_packets::shape(type, source.getAttributes());
      for (auto pair : bufferSizeArguments(source))
        if (pair.first >= source.arg_size() || pair.second >= source.arg_size() ||
            !source.getArg(pair.first)->getType()->isPointerTy() ||
            !source.getArg(pair.second)->getType()->isIntegerTy(64) ||
            !is_contained(layout.registers, pair.first) ||
            !is_contained(layout.registers, pair.second)) return false;
    }
    // Moving an address-observed source local into repeated callback stacks
    // needs its own identity/lifetime proof. Keep such functions unchanged.
    for (Instruction &inst : instructions(source))
      if (auto *allocation=dyn_cast<AllocaInst>(&inst);
          allocation && !returning_steps::stepLocalPacket(*allocation) &&
          !returning_steps::stepLocalScalar(*allocation)) return false;
    // The wrapper saves arguments instead of accessing their original output
    // buffers. Preserve the source's checked writable extent while those
    // accesses are still visible; the step and wrapper keep the same contract.
    describeByteWriterParameters(source, true);
    // Keep the existing probe-only input interface before its direct loads
    // move behind compiler-owned context storage. Callers and the generated
    // callback still undergo the ordinary verifier's checks.
    readonly_arguments::memoryPointeeABI(source,
        [](unsigned,llvm::DIType *) {return true;},true);
    auto *old = source.getSubprogram();
    SmallVector<Metadata *, 8> retained;
    if (old) for (DINode *node : old->getRetainedNodes()) retained.push_back(node);
    SmallVector<DILocalVariable *, 8> sourceVariables(source.arg_size(), nullptr);
    for (Instruction &inst : instructions(source))
      if (auto *value = dyn_cast<DbgVariableIntrinsic>(&inst)) {
        auto *variable = value->getVariable();
        if (variable->getScope() == old && variable->getArg() &&
            variable->getArg() <= source.arg_size())
          sourceVariables[variable->getArg() - 1] = variable;
      }
    // Physical ABI formals can be retained without a debug intrinsic. Reuse
    // those descriptions before synthesizing a second variable for the same
    // argument; both would otherwise remain attached to the source scope.
    if (old) for (DINode *node : old->getRetainedNodes())
      if (auto *variable = dyn_cast<DILocalVariable>(node))
        if (variable->getScope() == old && variable->getArg() &&
            variable->getArg() <= source.arg_size() &&
            !sourceVariables[variable->getArg() - 1])
          sourceVariables[variable->getArg() - 1] = variable;
    SmallVector<Type *, 8> parameters;
    for (Argument &argument : source.args()) parameters.push_back(argument.getType());
    parameters.push_back(PointerType::getUnqual(context));
    auto *step = Function::Create(FunctionType::get(Type::getInt64Ty(context), parameters, false),
        GlobalValue::InternalLinkage, source.getName() + ".bounded.step", module);
    ValueToValueMapTy values;
    for (unsigned i = 0; i < source.arg_size(); ++i) values[source.getArg(i)] = step->getArg(i);
    SmallVector<ReturnInst *, 8> returns;
    CloneFunctionInto(step, &source, values, CloneFunctionChangeType::LocalChangesOnly, returns);
    step->setAttributes(AttributeList()); step->setCallingConv(CallingConv::C);
    for (ReturnInst *ret : returns) {
      IRBuilder<> builder(ret);
      Value *result = ret->getReturnValue() ?
          builder.CreateZExtOrTrunc(ret->getReturnValue(), builder.getInt64Ty()) : builder.getInt64(0);
      builder.CreateRet(result); ret->eraseFromParent();
    }
    DenseMap<Value *,returning_steps::IntegerCodec> integerCodecs;
    for (Instruction &inst:instructions(source)) {
      if(!inst.getType()->isIntegerTy() || inst.getType()->getIntegerBitWidth()>64 ||
          !numericInteger(inst))continue;
      auto range=evolution.getUnsignedRange(evolution.getSCEV(&inst));
      if (range.isEmptySet() || range.isFullSet() || range.isWrappedSet())continue;
      APInt low=range.getUnsignedMin(),size=range.getUnsignedMax()-low+1;
      // Every legal v-low fits the bit interval. Decode spare physical codes
      // with an unsigned minimum when the source interval is not a power of
      // two; every actual source value round-trips exactly. This arithmetic
      // covers all incoming codes without asserting a range or capping work.
      // Keep full-width/wrapping envelopes out.
      unsigned bits=size.ceilLogBase2();
      unsigned width=inst.getType()->getIntegerBitWidth();
      if (!bits || bits>=width || APInt::getLowBitsSet(width,bits).ugt(
          APInt::getMaxValue(width)-low))continue;
      APInt maximum=size.isPowerOf2() ? APInt(width,0) : size-1;
      integerCodecs[values.lookup(&inst)]={bits,low,maximum};
      errs()<<"loop_integer_storage "<<source.getName()<<" bits="<<bits<<" base="<<low
            <<" maximum="<<maximum<<'\n';
    }
    SmallPtrSet<Value *,32> readAddresses;
    for(Instruction &inst:instructions(source))
      if(inst.getType()->isPointerTy() && loadedReadAddress(inst) && checkedAddressReads(inst))
        readAddresses.insert(values.lookup(&inst));
    auto plan = returning_steps::cut(*step, *step->getArg(source.arg_size()),2,0,1,
        &integerCodecs,&readAddresses);
    // Leave room for the wrapper and caller's stack. This is a selection
    // heuristic; the stock verifier still checks the actual combined stack.
    unsigned slots = plan.slots + source.arg_size();
    if (!plan || slots > 32) { step->eraseFromParent(); return false; }
    auto *callback = Function::Create(FunctionType::get(Type::getInt64Ty(context),
        {Type::getInt32Ty(context), PointerType::getUnqual(context)}, false),
        GlobalValue::InternalLinkage, source.getName() + ".bounded.callback", module);
    // Inlining into a caller without a debug scope discards the callee's
    // locations. Describe the actual callback before importing source calls;
    // otherwise adding its scope later leaves those calls without locations.
    DIBuilder debug(module, true);
    auto *file = old ? old->getFile() : debug.createFile("bounded_loop_callbacks", ".");
    auto *unit = old ? old->getUnit() : debug.createCompileUnit(dwarf::DW_LANG_C,
        file, "LLVM bounded loop callbacks", false, "", 0);
    auto *word = debug.createBasicType("unsigned long long", 64, dwarf::DW_ATE_unsigned);
    auto *index = debug.createBasicType("unsigned int", 32, dwarf::DW_ATE_unsigned);
    auto describeCallback = [&](Function &fn) {
      std::string name = wk::btfFunctionName(fn.getName());
      auto *scope = debug.createFunction(file, name, name, file, 1,
          debug.createSubroutineType(debug.getOrCreateTypeArray({word, index,
              debug.createPointerType(nullptr, 64)})), 1, DINode::FlagPrototyped,
          DISubprogram::SPFlagDefinition | DISubprogram::SPFlagLocalToUnit);
      scope->replaceUnit(unit); fn.setSubprogram(scope);
      return scope;
    };
    auto *callbackScope = describeCallback(*callback);
    IRBuilder<> body(BasicBlock::Create(context, "entry", callback));
    body.SetCurrentDebugLocation(DILocation::get(context, 1, 0, callbackScope));
    Value *record = callback->getArg(1);
    SmallVector<Value *, 8> arguments;
    for (unsigned i = 0; i < source.arg_size(); ++i) {
      Value *cell = body.CreateConstGEP1_64(body.getInt64Ty(), record, plan.slots + i);
      arguments.push_back(body.CreateLoad(source.getArg(i)->getType(), cell));
    }
    arguments.push_back(record);
    auto *call = body.CreateCall(step, arguments);
    body.CreateRet(body.CreateZExt(body.CreateICmpNE(call, body.getInt64(0)), body.getInt64Ty()));
    // A scalar-only state can be checked as bounded memory in an independent
    // global body. The original arguments remain separate, with their source
    // types and checked contracts. Never load pointers from an untyped global
    // memory record: pointer-containing states stay in the caller's context.
    bool scalarState = llvm::all_of(plan.fields, [](Type *type) {
      return type->isIntegerTy() && type->getIntegerBitWidth() <= 64;
    });
    // Real pointer observations retain the caller's typed context. A full
    // width reconstruction used only by existing checked readers remains
    // non-dereferenceable bits; it grants no pointer cell or pointee authority.
    for (Instruction &inst : instructions(source))
      if (isa<PtrToIntInst>(inst)) scalarState=false;
      else if(auto *pointer=dyn_cast<IntToPtrInst>(&inst))
        if(!pointer->getOperand(0)->getType()->isIntegerTy(64) ||
            !checkedAddressReads(*pointer))scalarState=false;
    for (Argument &argument : source.args())
      if (argument.getType()->isIntegerTy() &&
          (source.getAttributes().hasParamAttr(argument.getArgNo(), "ebpfos.address.value") ||
           source.getAttributes().hasParamAttr(argument.getArgNo(), "ebpfos.read.graph"))) scalarState = false;
    if (scalarState) {
      step->setLinkage(GlobalValue::ExternalLinkage);
      step->addFnAttr(Attribute::NoInline);
      for (unsigned i = 0; i < source.arg_size(); ++i) {
        step->addParamAttrs(i, AttrBuilder(context, source.getAttributes().getParamAttrs(i)));
        step->removeParamAttr(i, Attribute::NoCapture);
      }
      returning_steps::describe(*step, source, plan);
    } else {
      InlineFunctionInfo info;
      if (!InlineFunction(*call, info).isSuccess()) {
        callback->eraseFromParent(); step->eraseFromParent(); debug.finalize(); return false;
      }
      step->eraseFromParent();
    }
    // A static helper callback has its own BTF prototype and is checked in
    // the caller's context. No new global argument or field contract is added.
    // A source bound can exceed one helper invocation's 2^23 limit. Each
    // additional synchronous callback level groups that many inner calls.
    // Ceiling division covers the complete bound; the saved source return
    // stops every containing level before any extra source traversal.
    constexpr uint64_t helperLimit = uint64_t(1) << 23;
    auto *helperType = FunctionType::get(body.getInt64Ty(),
        {body.getInt32Ty(), body.getPtrTy(), body.getPtrTy(), body.getInt64Ty()}, false);
    Value *helper = ConstantExpr::getIntToPtr(body.getInt64(181), body.getPtrTy());
    SmallVector<Function *, 3> callbacks{callback};
    APInt count = backedges + 1;
    while (count.ugt(helperLimit)) {
      auto *outer = Function::Create(callback->getFunctionType(),
          GlobalValue::InternalLinkage, source.getName() + ".bounded.group" +
          Twine(callbacks.size()), module);
      IRBuilder<> group(BasicBlock::Create(context, "entry", outer));
      group.CreateCall(helperType, helper,
          {group.getInt32(helperLimit), callbacks.back(), outer->getArg(1), group.getInt64(0)});
      auto *phase = group.CreateLoad(group.getInt64Ty(), outer->getArg(1));
      group.CreateRet(group.CreateZExt(group.CreateICmpEQ(phase,
          group.getInt64(plan.loops + 1)), group.getInt64Ty()));
      callbacks.push_back(outer);
      count = count.udiv(helperLimit) + (count.urem(helperLimit) != 0);
    }
    for (Function *fn : callbacks) if (wk::btfFunctionName(fn->getName()).size() >= 128) {
      for (Function *generated : callbacks) generated->dropAllReferences();
      for (Function *generated : callbacks) generated->eraseFromParent();
      if (scalarState) step->eraseFromParent();
      debug.finalize();
      return false;
    }
    SmallVector<std::pair<DISubprogram *, MDTuple *>, 3> callbackParameters;
    for (Function *fn : callbacks) {
      auto *scope = fn->getSubprogram() ? fn->getSubprogram() : describeCallback(*fn);
      auto *location = DILocation::get(context, 1, 0, scope);
      SmallVector<Metadata *, 2> callbackVariables;
      for (unsigned i = 0; i < 2; ++i) {
        auto *variable = debug.createParameterVariable(scope, i ? "context" : "index",
            i + 1, file, 1, i ? static_cast<DIType *>(debug.createPointerType(nullptr, 64)) : index);
        callbackVariables.push_back(variable);
        debug.insertDbgValueIntrinsic(fn->getArg(i), variable, debug.createExpression(),
            location, &*fn->getEntryBlock().getFirstInsertionPt());
      }
      callbackParameters.emplace_back(scope, MDNode::get(context, callbackVariables));
      fn->addFnAttr(Attribute::NoInline);
    }
    // deleteBody() clears source linkage/debug information; remove blocks
    // directly so existing callers, source BTF and the original ABI survive.
    for (BasicBlock &block : source) block.dropAllReferences();
    while (!source.empty()) source.begin()->eraseFromParent();
    for (auto attr : {Attribute::Memory, Attribute::NoSync, Attribute::NoFree,
                     Attribute::NoReturn, Attribute::WillReturn, Attribute::MustProgress})
      source.removeFnAttr(attr);
    IRBuilder<> entry(BasicBlock::Create(context, "entry", &source));
    auto *storage = entry.CreateAlloca(ArrayType::get(entry.getInt64Ty(), slots), nullptr, "loop.context");
    storage->setAlignment(Align(8));
    for (unsigned i = 0; i < plan.slots; ++i)
      entry.CreateStore(entry.getInt64(0), entry.CreateConstGEP1_64(entry.getInt64Ty(), storage, i));
    for (unsigned i = 0; i < source.arg_size(); ++i)
      entry.CreateStore(source.getArg(i), entry.CreateConstGEP1_64(entry.getInt64Ty(), storage, plan.slots + i));
    // One callback per traversed cut, plus one for the original return. Wide
    // compiler arithmetic retains full-width and aggregate source counts.
    entry.CreateCall(helperType, helper, {entry.getInt32(count.getZExtValue()), callbacks.back(), storage, entry.getInt64(0)});
    if (source.getReturnType()->isVoidTy()) entry.CreateRetVoid();
    else entry.CreateRet(entry.CreateTruncOrBitCast(entry.CreateLoad(entry.getInt64Ty(),
        entry.CreateConstGEP1_64(entry.getInt64Ty(), storage, 1)), source.getReturnType()));
    if (old && old->getType()) for (unsigned i = 0; i < source.arg_size(); ++i) {
      auto *variable = sourceVariables[i];
      auto types = old->getType()->getTypeArray();
      if (!variable && types.size() == source.arg_size() + 1)
        variable = debug.createParameterVariable(old, ("argument" + Twine(i)).str(), i + 1,
            file, old->getLine(), cast<DIType>(types[i + 1]));
      // Preserve any existing checked BTF annotations on the source variable.
      if (variable) {
        if (!llvm::is_contained(retained, variable)) retained.push_back(variable);
        debug.insertDbgValueIntrinsic(source.getArg(i), variable,
            debug.createExpression(), DILocation::get(context, old->getLine(), 0, old),
            &*source.getEntryBlock().getFirstInsertionPt());
      }
    }
    debug.finalize();
    // With an existing compile unit, finalization does not retain the new
    // callback parameters. BTF needs retained parameter names, including an
    // otherwise unused index. Install them after finalization, preserving the
    // original source annotations independently of the generated callback.
    for (auto [scope, variables] : callbackParameters) scope->replaceRetainedNodes(variables);
    if (scalarState)
      call->setDebugLoc(DILocation::get(context, 1, 0, callbacks.front()->getSubprogram()));
    if (old) old->replaceRetainedNodes(MDNode::get(context, retained));
    errs() << "bounded_loop_callback " << source.getName() << " backedges=" << backedges
           << " callbacks=" << backedges + 1 << " stack_bytes=" << slots * 8
           << " levels=" << callbacks.size() << " independent_state=" << scalarState << '\n';
    return true;
  }

  llvm::PreservedAnalyses run(llvm::Module &module, llvm::ModuleAnalysisManager &analyses) {
    using namespace llvm;
    auto iterators=FiniteMemoryLoopIterators().run(module,analyses);
    auto &functions = analyses.getResult<FunctionAnalysisManagerModuleProxy>(module).getManager();
    SmallVector<std::pair<Function *, APInt>, 16> plans;
    for (Function &function : module) {
      if (function.isDeclaration()) continue;
      auto &loops = functions.getResult<LoopAnalysis>(function);
      auto all = loops.getLoopsInPreorder();
      if (all.empty()) continue;
      auto &evolution = functions.getResult<ScalarEvolutionAnalysis>(function);
      DenseMap<Loop *, APInt> entries;
      APInt maximum(128, 0);
      bool proved = true;
      bool branchingLoop = false;
      // Preorder visits containing loops first. Each loop enters at most once
      // per containing traversal. Its own maximum B is per entry. Sum each
      // B times the containing entry counts: every cut consumes one callback.
      for (Loop *loop : all) {
        auto *count = dyn_cast<SCEVConstant>(evolution.getConstantMaxBackedgeTakenCount(loop));
        std::optional<uint64_t> bound;
        if (count && count->getAPInt().getActiveBits() <= 64)
          bound = count->getAPInt().getZExtValue();
        else {
          bound = chunkedCountdown(*loop);
          if (!bound) bound = periodicReadLoopBound(*loop);
        }
        if (!bound) { proved = false; break; }
        // Even a short finite loop can multiply verifier paths when it makes
        // several choices per traversal. This is an outlining selection
        // heuristic; the helper count still covers the entire source bound.
        branchingLoop |= *bound >= 8 && branching(*loop);
        APInt activations(128, 1);
        if (Loop *parent = loop->getParentLoop()) activations = entries.lookup(parent);
        bool overflow = false;
        APInt cuts = activations.umul_ov(APInt(128, *bound), overflow);
        if (overflow) { proved = false; break; }
        maximum = maximum.uadd_ov(cuts, overflow);
        if (overflow) { proved = false; break; }
        entries[loop] = activations.umul_ov(APInt(128, *bound) + 1, overflow);
        if (overflow) { proved = false; break; }
      }
      // Retain three helper levels and the existing call-depth policy. This
      // selects functions; it never caps an operation's source work.
      APInt helperCapacity = APInt(128, 1).shl(69);
      if (!proved || (maximum.ult(8192) && !branchingLoop) ||
          maximum.uge(helperCapacity)) continue;
      plans.emplace_back(&function, maximum);
    }
    bool changed = !iterators.areAllPreserved();
    for (auto [function, maximum] : plans) {
      // The early address ABI can expose the original read graph before the
      // later type pass outlines it. Reuse that same graph proof and ordinary
      // checked readers before deciding whether private state is scalar.
      SmallPtrSet<LoadInst *,32> selectedReads;
      for(Instruction &inst:instructions(*function))
        if(auto *pointer=dyn_cast<IntToPtrInst>(&inst);pointer &&
            pointer->getOperand(0)->getType()->isIntegerTy(64) &&
            !pointer->getAddressSpace()) {
          SmallVector<LoadInst *,8> reads;
          if(chainReads(*pointer,*function,reads,true))
            selectedReads.insert(reads.begin(),reads.end());
        }
      if(outlineReadLoads(module,selectedReads)) {
        changed=true;functions.invalidate(*function,PreservedAnalyses::none());
      }
      changed |= lower(*function, maximum, functions.getResult<ScalarEvolutionAnalysis>(*function));
      functions.invalidate(*function, PreservedAnalyses::none());
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace ebpfos
