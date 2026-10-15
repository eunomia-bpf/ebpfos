// SPDX-License-Identifier: GPL-2.0-only
// An explicit checked failure exit never supplies pointer type or lifetime.
#include "../btf_image_types.h"
#include "../btf_debug_types.h"
#include "image_nonnull_arguments.h"
#include "llvm/Analysis/DomTreeUpdater.h"
#include "llvm/Object/ObjectFile.h"
#include "../plan/koperation_binding.h"
#include "../plan/asm_terminal_trap.h"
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
bool sourceNonnull(Value *pointer,Instruction &use,DominatorTree &dominance) {
  pointer=pointer->stripPointerCasts();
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
bool requiredCallArgument(CallBase &call,unsigned index,ebpfos::ImageTypes &types) {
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
  for (auto [flag,argument,tag]:types.image.storageDeclTags[ids.front()])
    if (!flag && argument==int(index) && (tag=="arg:nullable" || tag=="arg:untrusted"))return false;
  return true;
}
// x86 stock exceptions require the native ORC unwinder. BTF registration
// alone does not establish JIT support. A raw BTF file or another architecture
// retains the existing terminal exit; no host configuration is guessed.
bool hasStockExceptionUnwinder(StringRef path) {
  auto image=object::ObjectFile::createObjectFile(path);
  if(!image) {consumeError(image.takeError());return false;}
  if(image->getBinary()->getArch()!=Triple::x86_64)return false;
  bool unwind=false,ips=false;
  for(auto section:image->getBinary()->sections()) {
    auto name=section.getName();
    if(!name) {consumeError(name.takeError());return false;}
    unwind |= *name==".orc_unwind" && section.getSize();
    ips |= *name==".orc_unwind_ip" && section.getSize();
  }
  return unwind && ips;
}
// The stock exception exit returns an error through the checked BPF entry.
// Import only the image's actual stock prototype. A local definition or
// incompatible declaration is never replaced, and absence retains the prior
// terminal-instruction path. Resource/lock obligations remain verifier checks.
Function *exceptionExit(Module &module,ebpfos::ImageTypes &types) {
  auto ids=types.image.find(BTF_KIND_FUNC,"bpf_throw");
  if(ids.size()!=1)return nullptr;
  auto *native=types.image.type(ids.front());
  auto *proto=types.image.type(native->type);
  if(!proto || !btf_is_func_proto(proto) || proto->type || btf_vlen(proto)!=1)return nullptr;
  auto *cookie=types.image.type(types.image.strip(btf_params(proto)[0].type));
  if(!cookie || !btf_is_int(cookie) || cookie->size!=8 ||
      btf_int_bits(cookie)!=64 || btf_int_encoding(cookie))return nullptr;
  // Stock __bpf_kfunc supplies no BTF declaration tag. The kernel's real
  // kfunc registration and program-type restrictions are checked at load.
  auto *physical=FunctionType::get(Type::getVoidTy(module.getContext()),
      {Type::getInt64Ty(module.getContext())},false);
  auto *prior=module.getFunction("bpf_throw");
  if(prior && (!prior->isDeclaration() || prior->getFunctionType()!=physical ||
      prior->getCallingConv()!=CallingConv::C || prior->getAddressSpace() ||
      prior->isWeakForLinker() || prior->hasAvailableExternallyLinkage()))return nullptr;
  DIBuilder debug(module,true);
  auto *file=debug.createFile("checked-null-uses",".");
  ebpfos::DebugTypes source(types,debug,file,true);
  auto *signature=dyn_cast_or_null<DISubroutineType>(source.get(native->type));
  if(!signature || !source.supported) {debug.finalize();return nullptr;}
  auto *entry=prior ? prior : Function::Create(physical,GlobalValue::ExternalLinkage,"bpf_throw",module);
  entry->setSection(".ksyms");entry->setDSOLocal(false);
  // Conservative IR effects retain the structural BPF epilogue even when a
  // prior declaration spelled this stock nonlocal exit as noreturn/readnone.
  entry->setMemoryEffects(MemoryEffects::unknown());
  for(auto attr:{Attribute::NoReturn,Attribute::WillReturn,Attribute::NoUnwind,
      Attribute::NoFree,Attribute::NoSync,Attribute::Speculatable})entry->removeFnAttr(attr);
  entry->setSubprogram(debug.createFunction(file,"bpf_throw","bpf_throw",file,0,
      signature,0,DINode::FlagPrototyped,DISubprogram::SPFlagZero));
  debug.finalize();return entry;
}
unsigned failureExit(Module &module,ebpfos::ImageTypes &types) {
  // Reuse the image's already registered exact terminal instruction. Never
  // synthesize a descriptor or guess an ID on unsupported configurations.
  if (!module.getNamedMetadata("ebpfos.koperation.bindings"))
    report_fatal_error("checked NULL uses require matching-image KOperation bindings");
  unsigned id=koperation_data::descriptorId(module,"ud2_terminal");
  auto ids=types.image.find(BTF_KIND_FUNC,"bpf_ebpfos_kop_ud2_terminal");
  if (!id || ids.size()!=1 || ids.front()!=id)
    report_fatal_error("checked NULL uses require the existing terminal UD2 descriptor");
  return id;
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
    SmallPtrSet<Function *,16> callbackReachable;
    SmallVector<Function *,16> pendingCallbacks;
    for(Function &function:module)
      if(!function.isDeclaration() && function.hasAddressTaken(nullptr,false,true,true)) {
        callbackReachable.insert(&function);pendingCallbacks.push_back(&function);
      }
    while(!pendingCallbacks.empty())
      for(Instruction &instruction:instructions(pendingCallbacks.pop_back_val()))
        if(auto *call=dyn_cast<CallBase>(&instruction))
          if(auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
              callee && !callee->isDeclaration() && callbackReachable.insert(callee).second)
            pendingCallbacks.push_back(callee);
    SmallVector<std::pair<Instruction *,Value *>,32> uses;
    for (Function &function:module)for (Instruction &instruction:instructions(function)) {
      Value *pointer=nullptr;
      if (auto *load=dyn_cast<LoadInst>(&instruction))pointer=load->getPointerOperand();
      else if (auto *store=dyn_cast<StoreInst>(&instruction))pointer=store->getPointerOperand();
      else if (auto *atomic=dyn_cast<AtomicRMWInst>(&instruction))pointer=atomic->getPointerOperand();
      else if (auto *atomic=dyn_cast<AtomicCmpXchgInst>(&instruction))pointer=atomic->getPointerOperand();
      else if (auto *gep=dyn_cast<GetElementPtrInst>(&instruction)) {
        if (!gep->hasAllZeroIndices())pointer=gep->getPointerOperand();
      } else if (auto *operation=dyn_cast<BinaryOperator>(&instruction)) {
        // Retain a check at the arithmetic use, rather than at an earlier
        // cast that may also feed the source's legitimate NULL observation.
        for (Value *operand:operation->operands())
          if (auto *cast=dyn_cast<PtrToIntInst>(operand))
            uses.push_back({operation,cast->getPointerOperand()});
      } else if (auto *call=dyn_cast<CallBase>(&instruction))
        for (unsigned index=0;index<call->arg_size();++index) {
          Value *actual=call->getArgOperand(index);
          if (actual->getType()->isPointerTy() && requiredCallArgument(*call,index,types))
            uses.push_back({call,actual});
        }
      if (pointer)uses.push_back({&instruction,pointer});
    }
    DenseMap<Function *,std::unique_ptr<DominatorTree>> trees;
    DenseMap<Function *,unsigned> inserted,comparisons,proven,conflicting;
    unsigned count=0,conflicts=0;
    Function *exception=nullptr;bool exitResolved=false;
    for (auto [use,pointer]:uses) {
      // Use the same zero-offset identity for emitting and reusing a guard.
      pointer=pointer->stripPointerCasts();
      if (pointer->getType()->getPointerAddressSpace())continue;
      Function *function=use->getFunction();
      auto &tree=trees[function];if (!tree)tree=std::make_unique<DominatorTree>(*function);
      if (!tree->isReachableFromEntry(use->getParent()))continue;
      if (unreachableByConstantBranch(*use,*tree))continue;
      if (sourceNonnull(pointer,*use,*tree)) {++proven[function];continue;}
      // A source call deliberately passing NULL conflicts with this boundary's
      // nonnullable prototype. Keep the ordinary call/checker refusal visible;
      // an always-trapping replacement would conceal a live source operation.
      if (isa<ConstantPointerNull>(pointer) && isa<CallBase>(use)) {
        ++conflicts;++conflicting[function];continue;
      }
      IRBuilder<> before(use);
      auto *condition=before.CreateICmpEQ(pointer,ConstantPointerNull::get(cast<PointerType>(pointer->getType())),"null.use");
      if (auto *constant=dyn_cast<ConstantInt>(condition);constant && constant->isZero())continue;
      if(!exitResolved) {
        exception=hasStockExceptionUnwinder(path) ? exceptionExit(module,types) : nullptr;
        exitResolved=true;
      }
      auto *stockExit=callbackReachable.contains(function) ? nullptr : exception;
      unsigned abort=stockExit ? 0 : failureExit(module,types);
      comparisons[function]+=isa<ICmpInst>(condition);
      DomTreeUpdater update(*tree,DomTreeUpdater::UpdateStrategy::Eager);
      Instruction *end=SplitBlockAndInsertIfThen(condition,use,true,nullptr,&update);
      IRBuilder<> failure(end);
      if(stockExit) {
        // -EFAULT is an error, not a substitute value for the failed load.
        // Stock bpf_throw exits the entire program and checks live resources.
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
    if(exception) {
      // Newly exceptional callees invalidate optimization-only control and
      // memory promises on their source callers too. Keep all pointer/caller
      // contracts intact; this changes no verifier resource obligation.
      SmallPtrSet<Function *,16> mayThrow;
      mayThrow.insert(exception);
      bool changed=true;
      while(changed) {
        changed=false;
        for(Function &function:module)for(Instruction &instruction:instructions(function)) {
          auto *call=dyn_cast<CallBase>(&instruction);
          if(!call || !mayThrow.contains(call->getCalledFunction()))continue;
          call->setMemoryEffects(MemoryEffects::unknown());
          function.setMemoryEffects(MemoryEffects::unknown());
          for(auto attr:{Attribute::WillReturn,Attribute::NoUnwind,Attribute::NoFree,
              Attribute::NoSync,Attribute::Speculatable}) {
            call->removeFnAttr(attr);function.removeFnAttr(attr);
          }
          changed |= mayThrow.insert(&function).second;
        }
      }
    }
    if (verifyModule(module,&errs()))report_fatal_error("invalid checked NULL use lowering");
    json::Array functions;
    for (Function &function:module)if (!function.isDeclaration()) {
      unsigned checks=inserted.lookup(&function);
      functions.push_back(json::Object{{"function",function.getName()},
          {"inserted_checks",checks},{"proven_nonnull_uses",proven.lookup(&function)},
          {"null_contract_conflicts",conflicting.lookup(&function)},
          {"added_ir_comparisons",comparisons.lookup(&function)},
          {"added_ir_conditional_branches",checks},
          {"added_ir_terminal_calls",checks},{"runtime_cycles",nullptr}});
    }
    outs()<<json::Value(json::Object{{"checked_null_uses",count},
        {"null_contract_conflicts",conflicts},{"functions",std::move(functions)}})<<'\n';
    return count ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"ebpfos-checked-null-uses",LLVM_VERSION_STRING,
    [](PassBuilder &builder) {builder.registerPipelineParsingCallback(
      [](StringRef name,ModulePassManager &passes,ArrayRef<PassBuilder::PipelineElement>) {
        if (name!="ebpfos-checked-null-uses")return false;
        passes.addPass(CheckedNullUses());return true;
      });}};
}
