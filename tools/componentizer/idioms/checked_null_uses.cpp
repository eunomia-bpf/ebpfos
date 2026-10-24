// SPDX-License-Identifier: GPL-2.0-only
// An explicit checked failure exit never supplies pointer type or lifetime.
#include "checked_compile_scope.h"
#include "../btf_image_types.h"
#include "../btf_debug_types.h"
#include "image_nonnull_arguments.h"
#include "checked_address_identity.h"
#include "percpu_store_footprint.h"
#include "atomic_memory_footprint.h"
#include "locked_bits_footprint.h"
#include "checked_loop_iterator_state.h"
#include "nonnull_pointer_fields.h"
#include "llvm/Analysis/DomTreeUpdater.h"
#include "llvm/Object/ObjectFile.h"
#include "../plan/koperation_binding.h"
#include "../plan/asm_terminal_trap.h"
#include "../component_link/exception_paths.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/JSON.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include <cstdlib>
using namespace llvm;
namespace {
bool checkedArgument(const Argument &argument) {
  if (ebpfos::checkedNonnullArgument(argument))return true;
  auto *scope=argument.getParent()->getSubprogram();
  if (!scope)return false;
  bool trusted=false,nullable=false;
  for (DINode *node:scope->getRetainedNodes())
    if (auto *variable=dyn_cast<DILocalVariable>(node)) {
      if (variable->getScope()!=scope || variable->getArg()!=argument.getArgNo()+1)continue;
      auto *annotations=variable->getAnnotations().get();
      if (!annotations)continue;
      for (const MDOperand &annotation:annotations->operands()) {
        auto *tuple=dyn_cast_or_null<MDTuple>(annotation.get());
        if (!tuple || tuple->getNumOperands()!=2)continue;
        auto *kind=dyn_cast<MDString>(tuple->getOperand(0));
        auto *value=dyn_cast<MDString>(tuple->getOperand(1));
        if (!kind || !value || kind->getString()!="btf_decl_tag")continue;
        trusted |= value->getString()=="arg:trusted";
        nullable |= value->getString()=="arg:nullable";
      }
    }
  return trusted && !nullable;
}
using ebpfos::addressDependencyInput;
bool sourceNonnull(Value *pointer,Instruction &use,DominatorTree &dominance) {
  pointer=pointer->stripPointerCasts();
  if (Value *input=addressDependencyInput(pointer))return sourceNonnull(input,use,dominance);
  // Every nonzero GEP's base is checked separately before its arithmetic.
  // Its SSA users reuse that check; the verifier still checks every offset.
  if (isa<GetElementPtrInst>(pointer))return true;
  if (isa<AllocaInst>(pointer) || isa<GlobalValue>(pointer))return true;
  if (auto *argument=dyn_cast<Argument>(pointer);argument && checkedArgument(*argument))return true;
  // An exact dominating comparison also checks reconstructed address bits.
  // The source-contract proof below deliberately has stricter origin rules.
  if (ebpfos::image_nonnull_detail::sourceNonnullByBranch(pointer,use,dominance))return true;
  SmallPtrSet<const Argument *,1> inferred;
  ebpfos::ImageNonnullOptions facts;
  facts.checkedNonnull=[](const Argument &argument) {
    return checkedArgument(argument);
  };
  // Reuse grounded source joins and checked whole-image argument contracts.
  // A nominal BTF type alone, LLVM nonnull or a dereference is no proof.
  return ebpfos::sourceNonnullAt(pointer,use,dominance,inferred,facts);
}
bool unreachableByConstantBranch(Instruction &use,DominatorTree &dominance) {
  for (auto *node=dominance.getNode(use.getParent());node;node=node->getIDom()) {
    auto *branch=dyn_cast<BranchInst>(node->getBlock()->getTerminator());
    if (!branch || !branch->isConditional() ||
        branch->getSuccessor(0)==branch->getSuccessor(1))continue;
    auto *condition=dyn_cast<ConstantInt>(branch->getCondition());
    if (condition && dominance.dominates(BasicBlockEdge(node->getBlock(),
          branch->getSuccessor(condition->isZero() ? 0 : 1)),use.getParent()))
      return true;
  }
  return false;
}
// NULL is a source value even when an optimizer carries it through a join.
// A boundary check must not replace that live call/store with an exception.
// Keep the operation for the ordinary contract checker to refuse. This is
// deliberately a witness search, not an inference that other pointers are
// non-NULL; cycles and unknown producers supply no fact.
bool explicitNullArm(Value *pointer,DominatorTree &dominance,
                     SmallPtrSetImpl<Value *> &visited) {
  pointer=pointer->stripPointerCasts();
  if (isa<ConstantPointerNull>(pointer))return true;
  if (!visited.insert(pointer).second)return false;
  if (auto *select=dyn_cast<SelectInst>(pointer)) {
    if (auto *condition=dyn_cast<ConstantInt>(select->getCondition()))
      return explicitNullArm(condition->isZero() ? select->getFalseValue() :
          select->getTrueValue(),dominance,visited);
    return explicitNullArm(select->getTrueValue(),dominance,visited) ||
        explicitNullArm(select->getFalseValue(),dominance,visited);
  }
  if (auto *phi=dyn_cast<PHINode>(pointer))
    for (unsigned i=0;i<phi->getNumIncomingValues();++i) {
      auto *block=phi->getIncomingBlock(i);
      if (dominance.isReachableFromEntry(block) &&
          !unreachableByConstantBranch(*block->getTerminator(),dominance) &&
          explicitNullArm(phi->getIncomingValue(i),dominance,visited))return true;
    }
  return false;
}
bool addressValueCallArgument(CallBase &call,unsigned index,ebpfos::ImageTypes &types) {
  auto *callee=call.getCalledFunction();
  if (!callee || !callee->isDeclaration() || callee->getSection()!=".ksyms" ||
      index>=callee->arg_size() || call.getFunctionType()!=callee->getFunctionType())return false;
  auto ids=types.image.find(BTF_KIND_FUNC,callee->getName());
  if (ids.size()!=1)return false;
  auto *proto=types.image.type(types.image.type(ids.front())->type);
  if (!proto || !btf_is_func_proto(proto) || btf_vlen(proto)!=call.arg_size())return false;
  auto *pointer=types.image.type(types.image.strip(btf_params(proto)[index].type));
  if (!pointer || !btf_is_ptr(pointer))return false;
  for (auto [flag,argument,tag]:types.image.storageDeclTags[ids.front()])
    if (!flag && argument==int(index) && tag=="arg:address")return true;
  return false;
}
// Arithmetic on a user address retains zero as a representation value. Close
// every use before omitting a kernel-pointer guard: actual loads, stores,
// escapes and unknown calls still require the existing checks. The matching
// image's address boundary keeps its checked access and source error result.
bool addressOnlyUses(Value *root,ebpfos::ImageTypes &types) {
  SmallVector<Value *,16> pending{root};SmallPtrSet<Value *,32> seen;
  bool boundary=false;
  while (!pending.empty()) {
    Value *value=pending.pop_back_val();if (!seen.insert(value).second)continue;
    for (Use &use:value->uses()) {
      auto *user=use.getUser();
      if (isa<DbgInfoIntrinsic>(user) || isa<ICmpInst>(user))continue;
      if (auto *gep=dyn_cast<GetElementPtrInst>(user)) {
        if (gep->getPointerOperand()!=value || gep->getPointerAddressSpace())return false;
        pending.push_back(gep);continue;
      }
      if (isa<PHINode>(user) || isa<SelectInst>(user) || isa<BitCastInst>(user)) {
        if (!user->getType()->isPointerTy() || user->getType()->getPointerAddressSpace())return false;
        pending.push_back(user);continue;
      }
      auto *call=dyn_cast<CallBase>(user);
      if (!call)return false;
      if (addressDependencyInput(call)==value) {pending.push_back(call);continue;}
      if (!call->isArgOperand(&use) ||
          !addressValueCallArgument(*call,call->getArgOperandNo(&use),types))return false;
      boundary=true;
    }
  }
  return boundary;
}
bool requiredCallArgument(CallBase &call,unsigned index,ebpfos::ImageTypes &types) {
  // The existing decoders identify the actual memory operand of mandatory
  // atomic instructions. Their compiler NULL check belongs before the proof
  // sequence, just as for an ordinary LLVM atomic; fault-recovering memory
  // operations retain their own source failure path.
  if(index==0 && isa<InlineAsm>(call.getCalledOperand()) &&
      (ebpfos::atomicMemoryFootprint(call,types.image) ||
       ebpfos::lockedBitsFootprint(call,types.image)))return true;
  // Lifted per-CPU stores/arithmetic consume the same non-NULL template as
  // the selector in their verifier proof. Reuse the checked descriptor and
  // footprint decoder; metadata alone grants no pointer or write capability.
  if (index==0 && isa<CallInst>(call) && isa<InlineAsm>(call.getCalledOperand()) &&
      ebpfos::percpuStoreFootprint(call,types.image))return true;
  // Stock CPU selectors require a non-NULL template. A loaded per-CPU
  // pointer retains its nullable type; checking this argument supplies no
  // per-CPU, trust, lifetime or pointee fact.
  if(index==0 && isa<CallInst>(call) && !call.hasOperandBundles() &&
      call.getCallingConv()==CallingConv::C && call.getType()->isPointerTy() &&
      !call.getType()->getPointerAddressSpace()) {
    auto *cast=dyn_cast<ConstantExpr>(call.getCalledOperand());
    auto *id=cast && cast->getOpcode()==Instruction::IntToPtr ?
        dyn_cast<ConstantInt>(cast->getOperand(0)):nullptr;
    if(id && id->getType()->isIntegerTy(64) &&
        ((id->getZExtValue()==154 && call.arg_size()==1) ||
         (id->getZExtValue()==153 && call.arg_size()==2 &&
          call.getArgOperand(1)->getType()->isIntegerTy(32))))return true;
  }
  auto *callee=call.getCalledFunction();
  if (!callee || callee->isIntrinsic() || index>=callee->arg_size())return false;
  if (checkedArgument(*callee->getArg(index)))return true;
  if (!callee->isDeclaration() || callee->getSection()!=".ksyms")return false;
  auto ids=types.image.find(BTF_KIND_FUNC,callee->getName());
  if (ids.size()!=1)return false;
  auto *proto=types.image.type(types.image.type(ids.front())->type);
  if (!proto || !btf_is_func_proto(proto) || btf_vlen(proto)!=call.arg_size())return false;
  auto *pointer=types.image.type(types.image.strip(btf_params(proto)[index].type));
  if (!pointer || !btf_is_ptr(pointer))return false;
  StringRef name=btf__name_by_offset(types.image.data,btf_params(proto)[index].name_off);
  if (name.ends_with("__nullable") || name.ends_with("__opt"))return false;
  // An address-value input observes representation bits, including zero. It
  // is not a dereferenceable kernel pointer; the actual native boundary keeps
  // its user access/fault handling and the verifier checks that contract.
  for (auto [flag,argument,tag]:types.image.storageDeclTags[ids.front()])
    if (!flag && argument==int(index) &&
        (tag=="arg:nullable" || tag=="arg:untrusted" || tag=="arg:address"))return false;
  return true;
}
// x86 stock exceptions require the native ORC unwinder. BTF registration
// alone does not establish JIT support. A raw BTF file or another architecture
// retains the existing terminal exit; no host configuration is guessed.
using component_link::hasStockExceptionUnwinder;
// The stock exception exit returns an error through the checked BPF entry.
// Import only the image's actual stock prototype. A local definition or
// incompatible declaration is never replaced, and absence retains the prior
// terminal-instruction path. Resource/lock obligations remain verifier checks.
using component_link::checkedExceptionExit;
// Optimizers may speculate address arithmetic out of a conditional dereference.
// A terminal NULL guard at that arithmetic would make the formerly skipped
// source path fail. Sink single-use GEPs to their actual consumer before placing
// guards. Memory operations, checked call contracts and verifier duties remain.
unsigned sinkSingleUseAddresses(Function &function) {
  SmallVector<GetElementPtrInst *,32> addresses;
  for (Instruction &instruction:instructions(function))
    if (auto *gep=dyn_cast<GetElementPtrInst>(&instruction))
      if (!gep->hasAllZeroIndices())addresses.push_back(gep);
  unsigned moved=0;
  // Sink the end of an address chain first, then its single-use predecessors.
  for (auto *gep:reverse(addresses)) {
    if (!gep->hasOneUse())continue;
    auto *consumer=dyn_cast<Instruction>(*gep->user_begin());
    // PHI operands are used on predecessor edges, not at the PHI instruction.
    if (!consumer || isa<PHINode>(consumer) ||
        consumer->getParent()==gep->getParent())continue;
    gep->moveBefore(consumer);
    ++moved;
  }
  return moved;
}
unsigned failureExit(Module &module,ebpfos::ImageTypes &types) {
  // Reuse the image's already registered exact terminal instruction. Never
  // synthesize a descriptor or guess an ID on unsupported configurations.
  if (!module.getNamedMetadata("ebpfos.koperation.bindings"))
    report_fatal_error("checked NULL uses require matching-image KOperation bindings");
  unsigned id=component_link::terminalTrapDescriptor(module,types.image);
  if (!id)
    report_fatal_error("checked NULL uses require the existing terminal UD2 descriptor");
  return id;
}
// Check a required argument before entering adjacent stock scopes. There is
// no branch or optional use between these points: on every path reaching the
// opener the same argument is required. Do not cross memory, opaque calls or
// CFG edges, and do not infer any incoming resource state or native effect.
Instruction *argumentGuardPoint(Instruction &use,Value *pointer,
                               ebpfos::ImageTypes &types) {
  if (!isa<Argument>(pointer))return &use;
  Instruction *point=&use;
  for (Instruction *previous=use.getPrevNode();previous;previous=previous->getPrevNode()) {
    if (previous->isDebugOrPseudoInst())continue;
    if (auto *call=dyn_cast<CallInst>(previous)) {
      auto *callee=call->getCalledFunction();
      if (!callee || !callee->isDeclaration() || callee->getSection()!=".ksyms" ||
          (callee->getName()!="bpf_preempt_disable" && callee->getName()!="bpf_rcu_read_lock") ||
          call->hasOperandBundles() || call->getCallingConv()!=CallingConv::C ||
          !call->getType()->isVoidTy() || call->arg_size() || callee->isVarArg() ||
          callee->arg_size())break;
      auto ids=types.image.find(BTF_KIND_FUNC,callee->getName());
      if (ids.size()!=1)break;
      auto *proto=types.image.type(types.image.type(ids.front())->type);
      if (!proto || !btf_is_func_proto(proto) || btf_vlen(proto) || proto->type)break;
      point=call;
    } else if (isa<PHINode>(previous) || previous->mayReadOrWriteMemory() ||
               previous->mayHaveSideEffects())break;
  }
  return point;
}
struct CheckedNullUses : PassInfoMixin<CheckedNullUses> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    const char *path=std::getenv("EBPFOS_TYPE_BTF");
    if (!path)report_fatal_error("checked NULL uses require matching-image BTF");
    ebpfos::ImageTypes types(path,module.getDataLayout());
    // Stock exceptions cannot unwind through helper callback frames. An
    // address-taken body may be a callback; retain the terminal exit in it
    // and every compiled callee it reaches. LLVM retention roots alone are
    // not callback uses. No function-name list or caller trust is introduced.
    auto callbackReachable=component_link::exceptionCallbackClosure(module);
    DenseMap<Function *,unsigned> sunk;
    unsigned sunkTotal=0;
    for (Function &function:module)if (!function.isDeclaration() && ebpfos::checkedCompileFunction(function)) {
      sunk[&function]=sinkSingleUseAddresses(function);
      sunkTotal+=sunk[&function];
    }
    // A bulk operation consumes its addresses before later scalar uses do.
    // In particular, a guard at the first GEP must not follow an unguarded
    // leading memset. Zero bytes consume neither address, including NULL.
    // Keep dynamic zero-length operations on their original no-access path;
    // only the positive-length path needs the ordinary pointer guards below.
    DenseMap<Function *,unsigned> lengthGuards;
    unsigned lengthGuardTotal=0;
    SmallVector<AnyMemIntrinsic *,16> memory;
    for (Function &function:module)if (ebpfos::checkedCompileFunction(function))for (Instruction &instruction:instructions(function))
      if(auto *operation=dyn_cast<AnyMemIntrinsic>(&instruction))memory.push_back(operation);
    for(auto *operation:memory) {
      Value *length=operation->getLength();
      if(isa<ConstantInt>(length))continue;
      DominatorTree tree(*operation->getFunction());
      if(!tree.isReachableFromEntry(operation->getParent()) ||
          unreachableByConstantBranch(*operation,tree))continue;
      auto needsGuard=[&](Value *pointer) {
        return !pointer->getType()->getPointerAddressSpace() &&
            !sourceNonnull(pointer,*operation,tree);
      };
      bool required=needsGuard(operation->getRawDest());
      if(auto *transfer=dyn_cast<AnyMemTransferInst>(operation))
        required|=needsGuard(transfer->getRawSource());
      if(!required || isKnownNonZero(length,module.getDataLayout(),0,nullptr,operation,&tree))continue;
      if(isa<UndefValue>(length)) {
        module.getContext().emitError("checked NULL use: undefined memory length requires a defined source operand");
        continue;
      }
      IRBuilder<> before(operation);
      auto *positive=before.CreateICmpNE(length,ConstantInt::get(length->getType(),0),"memory.nonempty");
      auto *end=SplitBlockAndInsertIfThen(positive,operation,false);
      operation->moveBefore(end);
      ++lengthGuards[operation->getFunction()];++lengthGuardTotal;
    }
    struct RequiredUse { Instruction *instruction;Value *pointer;bool contract=false; };
    SmallVector<RequiredUse,32> uses;
    for (Function &function:module)if (ebpfos::checkedCompileFunction(function))for (Instruction &instruction:instructions(function)) {
      Value *pointer=nullptr;
      if (auto *load=dyn_cast<LoadInst>(&instruction))pointer=load->getPointerOperand();
      else if (auto *store=dyn_cast<StoreInst>(&instruction)) {
        pointer=store->getPointerOperand();
        if(ebpfos::requiredStoredPointer(*store,types))
          uses.push_back({store,store->getValueOperand(),true});
      }
      else if (auto *atomic=dyn_cast<AtomicRMWInst>(&instruction))pointer=atomic->getPointerOperand();
      else if (auto *atomic=dyn_cast<AtomicCmpXchgInst>(&instruction))pointer=atomic->getPointerOperand();
      else if (auto *gep=dyn_cast<GetElementPtrInst>(&instruction)) {
        if (!gep->hasAllZeroIndices() && !addressOnlyUses(gep,types))
          pointer=gep->getPointerOperand();
      } else if (auto *operation=dyn_cast<BinaryOperator>(&instruction)) {
        // Retain a check at the arithmetic use, rather than at an earlier
        // cast that may also feed the source's legitimate NULL observation.
        for (Value *operand:operation->operands())
          if (auto *cast=dyn_cast<PtrToIntInst>(operand))
            uses.push_back({operation,cast->getPointerOperand()});
      } else if(auto *operation=dyn_cast<AnyMemIntrinsic>(&instruction)) {
        auto *length=dyn_cast<ConstantInt>(operation->getLength());
        if(!length || !length->isZero()) {
          uses.push_back({operation,operation->getRawDest()});
          if(auto *transfer=dyn_cast<AnyMemTransferInst>(operation))
            uses.push_back({operation,transfer->getRawSource()});
        }
      } else if (auto *call=dyn_cast<CallBase>(&instruction))
        for (unsigned index=0;index<call->arg_size();++index) {
          Value *actual=call->getArgOperand(index);
          if (actual->getType()->isPointerTy() && requiredCallArgument(*call,index,types))
            uses.push_back({call,actual,true});
        }
      if (pointer)uses.push_back({&instruction,pointer});
    }
    DenseMap<Function *,std::unique_ptr<DominatorTree>> trees;
    DenseMap<Function *,unsigned> inserted,comparisons,proven,conflicting,scopeGuards;
    SmallVector<BasicBlock *,32> failureBlocks;
    unsigned count=0,conflicts=0;
    Function *exception=nullptr;bool exitResolved=false;
    for (auto [use,pointer,contract]:uses) {
      // Use the same zero-offset identity for emitting and reusing a guard.
      pointer=pointer->stripPointerCasts();
      if (pointer->getType()->getPointerAddressSpace())continue;
      Function *function=use->getFunction();
      auto &tree=trees[function];if (!tree)tree=std::make_unique<DominatorTree>(*function);
      if (!tree->isReachableFromEntry(use->getParent()))continue;
      if (unreachableByConstantBranch(*use,*tree))continue;
      // IPO may leave poison in an unobserved native argument slot. Turning
      // that value into a branch introduces immediate UB, which later O2 can
      // erase before verification. Neither a chosen address nor an always
      // trapping replacement supplies the missing boundary contract.
      if (isa<UndefValue>(pointer)) {
        module.getContext().emitError(Twine("checked NULL use: ")+
            function->getName()+": undefined pointer requires a defined source operand");
        continue;
      }
      if (sourceNonnull(pointer,*use,*tree)) {++proven[function];continue;}
      // The same conflict can be carried by a select or PHI, including a
      // loop-carried join. A trapping NULL arm still changes source behavior.
      SmallPtrSet<Value *,32> nullArms;
      if (contract && explicitNullArm(pointer,*tree,nullArms)) {
        ++conflicts;++conflicting[function];continue;
      }
      Instruction *guard=argumentGuardPoint(*use,pointer,types);
      scopeGuards[function]+=guard!=use;
      IRBuilder<> before(guard);
      auto *condition=before.CreateICmpEQ(pointer,ConstantPointerNull::get(cast<PointerType>(pointer->getType())),"null.use");
      if (auto *constant=dyn_cast<ConstantInt>(condition);constant && constant->isZero())continue;
      if(!exitResolved) {
        exception=hasStockExceptionUnwinder(path) ? checkedExceptionExit(module,types) : nullptr;
        exitResolved=true;
      }
      auto *stockExit=callbackReachable.contains(function) ? nullptr : exception;
      unsigned abort=stockExit ? 0 : failureExit(module,types);
      comparisons[function]+=isa<ICmpInst>(condition);
      DomTreeUpdater update(*tree,DomTreeUpdater::UpdateStrategy::Eager);
      Instruction *end=SplitBlockAndInsertIfThen(condition,guard,true,nullptr,&update);
      IRBuilder<> failure(end);
      failureBlocks.push_back(end->getParent());
      if(stockExit) {
        // -EFAULT is an error, not a substitute value for the failed load.
        // Stock bpf_throw exits the entire program and checks live resources.
        component_link::closeCompilerRcuBeforeTerminal(failure);
        failure.CreateCall(stockExit,{failure.getInt64(uint64_t(int64_t(-14)))});
        // BPF still requires a structural exit after a final kfunc call.
        // The verifier knows bpf_throw exits the complete program, so this
        // typed epilogue is unreachable at runtime and grants no continuation.
        auto *result=function->getReturnType();
        if(result->isVoidTy())failure.CreateRetVoid();
        else failure.CreateRet(result->isIntegerTy() ?
            ConstantInt::get(result,uint64_t(int64_t(-14))) : Constant::getNullValue(result));
        end->eraseFromParent();
        function->setMemoryEffects(MemoryEffects::unknown());
        for(auto attr:{Attribute::WillReturn,Attribute::NoUnwind,Attribute::NoFree,
            Attribute::NoSync,Attribute::Speculatable})function->removeFnAttr(attr);
      } else asm_lifter::emitTerminalTrap(failure,abort);
      ++count;++inserted[function];
    }
    // NULL failures are additional exits from the source loop. Release only
    // private numeric iterators whose exact live state is known on that edge.
    // Compute state after all splits: the source use's original block can also
    // contain a later destroy, which says nothing about the new failure path.
    DenseMap<Function *,std::unique_ptr<ebpfos::CheckedLoopIteratorState>> states;
    DenseMap<Function *,unsigned> releases,unresolved;
    SmallPtrSet<Function *,16> mayThrow;
    unsigned releaseTotal=0,unresolvedTotal=0;
    for(auto *block:failureBlocks) {
      auto *function=block->getParent();auto &state=states[function];
      if(!state)state=std::make_unique<ebpfos::CheckedLoopIteratorState>(*function);
      if(!state->knownAt(block)) {
        ++unresolved[function];++unresolvedTotal;
        continue; // Keep the ordinary verifier's resource refusal visible.
      }
      unsigned live=state->cleanupKey(block).size();
      if(!live)continue;
      IRBuilder<> cleanup(&*block->getFirstInsertionPt());
      state->emitCleanup(cleanup,block);
      releases[function]+=live;releaseTotal+=live;mayThrow.insert(function);
    }
    if(exception || releaseTotal) {
      // Newly exceptional callees invalidate optimization-only control and
      // memory promises on their source callers too. Keep all pointer/caller
      // contracts intact; this changes no verifier resource obligation.
      if(exception)mayThrow.insert(exception);
      component_link::invalidateFailureEffects(module,mayThrow);
    }
    // Keep checked address construction dependent on its original block.
    // Otherwise LLVM's loop strength reduction can form base+constant in a
    // preheader before the dominating NULL check. A tied-register empty asm
    // keeps the identity on that path through loop strength reduction; the
    // pure BPF passthrough intrinsic is removed before that optimization.
    // The empty asm emits no instruction or helper call.
    // It supplies no pointer fact: the original branch and every offset are
    // still checked by the verifier.
    DenseMap<Function *,unsigned> addressDependencies;
    unsigned dependencyTotal=0;
    for (Function &function:module)if (ebpfos::checkedCompileFunction(function))for (Instruction &instruction:instructions(function)) {
      auto *gep=dyn_cast<GetElementPtrInst>(&instruction);
      if (!gep || gep->hasAllZeroIndices())continue;
      Value *base=gep->getPointerOperand();
      Value *origin=base->stripPointerCasts();
      if (base->getType()->getPointerAddressSpace() || isa<AllocaInst>(origin) ||
          isa<GlobalValue>(origin) || isa<GetElementPtrInst>(origin) ||
          addressDependencyInput(origin))continue;
      if (auto *argument=dyn_cast<Argument>(origin);argument && checkedArgument(*argument))continue;
      IRBuilder<> retain(gep);retain.SetCurrentDebugLocation(gep->getDebugLoc());
      auto *identity=InlineAsm::get(FunctionType::get(base->getType(),{base->getType()},false),
          "","=r,0",true);
      gep->setOperand(0,retain.CreateCall(identity,{base},"checked.address.base"));
      ++addressDependencies[&function];++dependencyTotal;
    }
    if (verifyModule(module,&errs()))report_fatal_error("invalid checked NULL use lowering");
    json::Array functions;
    for (Function &function:module)if (!function.isDeclaration() && ebpfos::checkedCompileFunction(function)) {
      unsigned checks=inserted.lookup(&function);
      functions.push_back(json::Object{{"function",function.getName()},
          {"memory_length_guards",lengthGuards.lookup(&function)},
          {"sunk_address_computations",sunk.lookup(&function)},
          {"address_dependencies",addressDependencies.lookup(&function)},
          {"inserted_checks",checks},{"proven_nonnull_uses",proven.lookup(&function)},
          {"null_contract_conflicts",conflicting.lookup(&function)},
          {"argument_checks_before_scopes",scopeGuards.lookup(&function)},
          {"iterator_failure_releases",releases.lookup(&function)},
          {"unresolved_iterator_failures",unresolved.lookup(&function)},
          {"added_ir_comparisons",comparisons.lookup(&function)+lengthGuards.lookup(&function)},
          {"added_ir_conditional_branches",checks+lengthGuards.lookup(&function)},
          {"added_ir_terminal_calls",checks},{"runtime_cycles",nullptr}});
    }
    outs()<<json::Value(json::Object{{"checked_null_uses",count},
        {"memory_length_guards",lengthGuardTotal},
        {"iterator_failure_releases",releaseTotal},
        {"unresolved_iterator_failures",unresolvedTotal},
        {"sunk_address_computations",sunkTotal},
        {"address_dependencies",dependencyTotal},
        {"null_contract_conflicts",conflicts},{"functions",std::move(functions)}})<<'\n';
    return count || lengthGuardTotal || sunkTotal || dependencyTotal ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"ebpfos-checked-null-uses",LLVM_VERSION_STRING,
    [](PassBuilder &builder) {builder.registerPipelineParsingCallback(
      [](StringRef name,ModulePassManager &passes,ArrayRef<PassBuilder::PipelineElement>) {
        if (name.starts_with("ebpfos-file-fault-scope<") && name.ends_with(">")) {
          passes.addPass(ebpfos::CheckedTaskFaultScope(name.drop_front(StringRef("ebpfos-file-fault-scope<").size()).drop_back(),false,true));return true;
        }
        if (name.starts_with("ebpfos-callback-fault-scope<") && name.ends_with(">")) {
          passes.addPass(ebpfos::CheckedTaskFaultScope(name.drop_front(StringRef("ebpfos-callback-fault-scope<").size()).drop_back(),true));return true;
        }
        if (name.starts_with("ebpfos-task-fault-scope<") && name.ends_with(">")) {
          passes.addPass(ebpfos::CheckedTaskFaultScope(name.drop_front(StringRef("ebpfos-task-fault-scope<").size()).drop_back()));return true;
        }
        if (name.starts_with("ebpfos-check-scope<") && name.ends_with(">")) {
          passes.addPass(ebpfos::CheckedCompileScope(name.drop_front(19).drop_back()));return true;
        }
        if (name!="ebpfos-checked-null-uses")return false;
        passes.addPass(CheckedNullUses());return true;
      });}};
}
