// SPDX-License-Identifier: GPL-2.0-only
// Native call-site binding. L1 owns the lease, not argument/result conversion.
#include "route_btf.h"
#include "route_debug.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include <cstdlib>
using namespace llvm;
namespace {
static void renameDebug(Function &function) {
  auto *old=function.getSubprogram();if (!old) return;
  auto clone=old->clone();
  clone->replaceOperandWith(2,MDString::get(function.getContext(),function.getName()));
  clone->replaceLinkageName(MDString::get(function.getContext(),function.getName()));
  auto *fresh=MDNode::replaceWithDistinct(std::move(clone));
  ValueToValueMapTy values;values.MD()[old].reset(fresh);function.setSubprogram(fresh);
  for (auto &instruction:instructions(function)) RemapInstruction(&instruction,values,RF_IgnoreMissingLocals);
  if (auto *nodes=old->getRawRetainedNodes())
    fresh->replaceRetainedNodes(cast<MDTuple>(MapMetadata(nodes,values,RF_IgnoreMissingLocals)));
}
static void bridgeDebug(Module &module,Function &bridge,Function &entry) {
  auto *source=entry.getSubprogram();
  if (!source) return;
  DIBuilder debug(module,true);
  auto *sp=debug.createFunction(source->getScope(),bridge.getName(),bridge.getName(),source->getFile(),
    source->getLine(),source->getType(),source->getScopeLine(),source->getFlags(),
    DISubprogram::SPFlagDefinition | DISubprogram::SPFlagOptimized);
  sp->replaceUnit(source->getUnit());bridge.setSubprogram(sp);
  ebpfos::copyParameterDebug(debug,sp,entry);
  for (auto &instruction:instructions(bridge))
    instruction.setDebugLoc(DILocation::get(module.getContext(),source->getLine(),0,sp));
  debug.finalizeSubprogram(sp);debug.finalize();
}
static GlobalVariable *global(Module &module,Type *type,StringRef name,Constant *initial) {
  if (module.getNamedValue(name)) report_fatal_error("typed_binding_symbol_already_exists");
  auto *value=new GlobalVariable(module,type,false,GlobalValue::ExternalLinkage,initial,name);
  value->setDSOLocal(true);return value;
}
// New functions do not inherit the frontend's target options. In particular,
// kernel -mno-sse must also constrain the bridge's pointer checks; otherwise
// vectorization can introduce an FPU instruction into an ordinary kernel call.
static void nativeTarget(Function &generated,const Function &source) {
  for (auto name:{"target-cpu","target-features","tune-cpu"}) {
    auto attr=source.getFnAttribute(name);
    if (attr.isValid()) generated.addFnAttr(attr);
  }
  for (auto kind:{Attribute::NoImplicitFloat,Attribute::NoRedZone})
    if (source.hasFnAttribute(kind)) generated.addFnAttr(kind);
}
static bool service(ebpfos::BTF &btf,StringRef name,std::initializer_list<Type *> parameters) {
  auto ids=btf.find(BTF_KIND_FUNC,name);
  if (ids.size()!=1) return false;
  auto *prototype=btf.type(btf.type(ids.front())->type);
  if (!prototype || !btf_is_func_proto(prototype) || btf_vlen(prototype)!=parameters.size() ||
      btf.scalarSize(prototype->type)!=4) return false;
  unsigned i=0;
  // Check the emitted C ABI, rather than assigning widths by position.
  // The NULL-aware caller API has two final word arguments, not one.
  for (auto *parameter:parameters) {
    auto *type=btf.type(btf.strip(btf_params(prototype)[i++].type));
    if (!type) return false;
    if (parameter->isPointerTy()) {
      if (!btf_is_ptr(type)) return false;
    } else if (!parameter->isIntegerTy() || !btf_is_int(type) ||
               type->size*8!=parameter->getIntegerBitWidth()) return false;
  }
  return true;
}
// Use the same flattened word layout as publication's native context. One
// native aggregate can occupy several LLVM arguments, or one byval pointer;
// neither its pieces nor its storage pointer is a native pointer parameter.
static SmallVector<std::pair<unsigned,unsigned>> nativePointerArguments(
    ebpfos::BTF &btf, StringRef name, Function &function) {
  auto ids=btf.find(BTF_KIND_FUNC,name);
  if (ids.size()!=1) report_fatal_error("typed_binding_native_prototype_missing");
  auto *prototype=btf.type(btf.type(ids.front())->type);
  std::map<unsigned,unsigned> pointers;
  unsigned nativeWords=0;
  for (unsigned i=0;i<btf_vlen(prototype);++i) {
    auto id=btf_params(prototype)[i].type;
    auto *type=btf.type(btf.strip(id));
    auto size=btf__resolve_size(btf.data,id);
    if (size<=0) report_fatal_error("typed_binding_native_argument_size");
    if (type && btf_is_ptr(type)) pointers[nativeWords]=i;
    nativeWords+=(size+7)/8;
  }
  unsigned offset=0;
  SmallVector<std::pair<unsigned,unsigned>> arguments;
  for (auto &arg:function.args()) {
    if (arg.hasStructRetAttr()) continue;
    auto found=pointers.find(offset);
    if (found!=pointers.end()) {
      if (!arg.getType()->isPointerTy() || arg.hasByValAttr())
        report_fatal_error("typed_binding_native_pointer_layout");
      arguments.push_back({arg.getArgNo(),found->second});
      pointers.erase(found);
    }
    auto *type=arg.hasByValAttr() ? arg.getParamByValType() : arg.getType();
    offset+=type->isIntegerTy() ? (type->getIntegerBitWidth()+63)/64 :
        (function.getParent()->getDataLayout().getTypeAllocSize(type).getFixedValue()+7)/8;
  }
  if (!pointers.empty()) report_fatal_error("typed_binding_native_pointer_layout");
  return arguments;
}
struct NativeBinding : PassInfoMixin<NativeBinding> {
  bool automatic=false;
  explicit NativeBinding(bool value=false):automatic(value) {}
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    auto *records=module.getNamedMetadata("ebpfos.route.entries");
    if (!records || !records->getNumOperands()) return PreservedAnalyses::all();
    const char *path=std::getenv("EBPFOS_ROUTE_BTF");
    if (!path) report_fatal_error("typed_binding_requires_matching_btf");
    // Entry/source types use the canonical image. Runtime layout can come
    // from the bootstrap image that first adds L1, before native bindings
    // are emitted. Role identity must not change between those two builds.
    const char *runtimePath=std::getenv("EBPFOS_ROUTE_RUNTIME_BTF");
    ebpfos::BTF btf(runtimePath ? runtimePath : path);
    if (!btf.data) report_fatal_error(Twine(btf.error));
    ebpfos::BTF nativeBtf(path);
    if (!nativeBtf.data) report_fatal_error(Twine(nativeBtf.error));
    auto &context=module.getContext();auto *pointer=PointerType::getUnqual(context);
    auto *word=Type::getInt64Ty(context);auto *status=Type::getInt32Ty(context);
    auto scopes=btf.find(BTF_KIND_STRUCT,"ebpfos_component_call");
    if (scopes.size()!=1 || !btf.type(scopes.front())->size)
      report_fatal_error("typed_binding_l1_call_scope_missing");
    if (!service(btf,"ebpfos_component_typed_enter",{pointer,word,status,pointer,pointer}) ||
        !service(btf,"ebpfos_component_typed_exit",{pointer}))
      report_fatal_error("typed_binding_l1_service_signature_missing");
    auto *storage=ArrayType::get(Type::getInt8Ty(context),btf.type(scopes.front())->size);
    auto enter=module.getOrInsertFunction("ebpfos_component_typed_enter",
      FunctionType::get(status,{pointer,word,status,pointer,pointer},false));
    auto exit=module.getOrInsertFunction("ebpfos_component_typed_exit",FunctionType::get(status,{pointer},false));
    json::Object report;
    for (auto *record:records->operands()) {
      auto *exportName=cast<MDString>(record->getOperand(1));
      auto *logical=cast<MDString>(record->getOperand(2));
      auto *entry=module.getFunction(exportName->getString());
      auto *original=module.getFunction(logical->getString());
      if (!entry || !original || original->isDeclaration()) report_fatal_error("typed_binding_source_missing");
      bool needsCaller = false;
      for (Instruction &inst : instructions(*original))
        if (auto *intrinsic = dyn_cast<IntrinsicInst>(&inst))
          needsCaller |= intrinsic->getIntrinsicID() == Intrinsic::returnaddress;
      if (needsCaller && !service(btf,"ebpfos_component_typed_enter_caller",
          {pointer,word,status,pointer,pointer,word}))
        report_fatal_error("typed_binding_l1_source_caller_service_missing");
      bool nullService = service(btf,"ebpfos_component_typed_enter_args",
          {pointer,word,status,pointer,pointer,word});
      if (needsCaller)
        nullService &= service(btf,"ebpfos_component_typed_enter_caller_args",
            {pointer,word,status,pointer,pointer,word,word});
      nativeTarget(*entry,*original);
      auto sourceName=logical->getString().str();auto suffix=ebpfos::digest(sourceName);
      auto *slot=global(module,pointer,"ebpfos_slot_"+suffix,ConstantPointerNull::get(pointer));
      auto *compiled=global(module,word,"ebpfos_compiled_"+suffix,ConstantInt::get(word,0));
      auto *fallback=global(module,word,"ebpfos_fallback_"+suffix,ConstantInt::get(word,0));
      // Standard resolve_btfids fills this against the final instrumented image.
      // A BTF ID from an earlier image must never type a live invocation.
      auto *nativeId=global(module,status,"__BTF_ID__func__"+sourceName+"__"+suffix,ConstantInt::get(status,0));
      // Native weak defaults must remain replaceable by their strong
      // architecture definitions, including every generated binding symbol.
      auto linkage=original->isWeakForLinker() ? original->getLinkage() : GlobalValue::ExternalLinkage;
      for (auto *value:{slot,compiled,fallback,nativeId}) value->setLinkage(linkage);
      nativeId->setSection(".BTF_ids");nativeId->setAlignment(Align(4));nativeId->setExternallyInitialized(true);
      appendToCompilerUsed(module,{nativeId});
      GlobalAlias::create(status,0,linkage,"ebpfos_native_btf_id_"+suffix,nativeId,&module);
      original->setName("ebpfos_native_body_"+suffix);renameDebug(*original);
      auto *bridge=Function::Create(entry->getFunctionType(),original->getLinkage(),sourceName,module);
      bridge->setCallingConv(CallingConv::C);bridge->setAttributes(entry->getAttributes());
      // The bridge performs binding/counter atomics even for a pure source.
      bridge->removeFnAttr(Attribute::Memory);
      bridge->removeFnAttr(Attribute::NoSync);
      bridge->addFnAttr(Attribute::NoInline);bridge->setDSOLocal(true);
      SmallVector<Value*> args;
      for (auto &arg:bridge->args()) args.push_back(&arg);
      auto *begin=BasicBlock::Create(context,"entry",bridge);
      auto *run=BasicBlock::Create(context,"typed.call",bridge);
      auto *done=BasicBlock::Create(context,"compiled",bridge);
      auto *failed=BasicBlock::Create(context,"native.fallback",bridge);
      IRBuilder<> builder(begin);
      auto *scope=builder.CreateAlloca(storage,nullptr,"l1.call");scope->setAlignment(Align(8));
      auto *target=builder.CreateAlloca(pointer,nullptr,"typed.entry");
      // The live checked export, rather than native BTF alone, decides NULL
      // admissibility. Stock unannotated global memory pointers are nullable;
      // tagged nonnull/trusted/context contracts and checked roots can differ.
      Value *nullArgs=builder.getInt64(0);
      Value *nonnull=builder.getTrue();
      for (auto argument:nativePointerArguments(nativeBtf,sourceName,*bridge)) {
        auto *arg=bridge->getArg(argument.first);
        unsigned argumentIndex=argument.second;
        if (argumentIndex >= 64) report_fatal_error("typed_binding_null_mask_argument_count");
        auto *isNull=builder.CreateICmpEQ(arg,ConstantPointerNull::get(pointer));
        nullArgs=builder.CreateOr(nullArgs,builder.CreateSelect(isNull,
            builder.getInt64(UINT64_C(1)<<argumentIndex),builder.getInt64(0)));
        nonnull=builder.CreateAnd(nonnull,builder.CreateNot(isNull));
      }
      auto *acquire=BasicBlock::Create(context,"acquire",bridge);
      if (nullService) builder.CreateBr(acquire);
      else builder.CreateCondBr(nonnull,acquire,failed);
      builder.SetInsertPoint(acquire);
      auto *bound=builder.CreateLoad(pointer,slot);bound->setAtomic(AtomicOrdering::Acquire);bound->setAlignment(Align(8));
      auto *id=builder.CreateLoad(status,nativeId);id->setVolatile(true);
      auto *role=mdconst::extract<ConstantInt>(record->getOperand(3));
      SmallVector<Value *> enterArgs{bound,ConstantInt::get(word,role->getZExtValue()),id,scope,target};
      FunctionCallee acquireService = enter;
      if (nullService) {
        enterArgs.push_back(nullArgs);
        acquireService = module.getOrInsertFunction("ebpfos_component_typed_enter_args",
            FunctionType::get(status,{pointer,word,status,pointer,pointer,word},false));
      }
      if (needsCaller) {
        auto *intrinsic = Intrinsic::getDeclaration(&module, Intrinsic::returnaddress);
        Value *caller = builder.CreateCall(intrinsic, {builder.getInt32(0)});
        enterArgs.push_back(builder.CreatePtrToInt(caller, word));
        acquireService = nullService ?
            module.getOrInsertFunction("ebpfos_component_typed_enter_caller_args",
                FunctionType::get(status,{pointer,word,status,pointer,pointer,word,word},false)) :
            module.getOrInsertFunction("ebpfos_component_typed_enter_caller",
                FunctionType::get(status,{pointer,word,status,pointer,pointer,word},false));
      }
      auto *error=builder.CreateCall(acquireService,enterArgs);
      builder.CreateCondBr(builder.CreateICmpEQ(error,builder.getInt32(0)),run,failed);
      builder.SetInsertPoint(run);
      auto *call=builder.CreateCall(entry->getFunctionType(),builder.CreateLoad(pointer,target),args);
      call->setCallingConv(CallingConv::C);call->setAttributes(entry->getAttributes());
      // This is one physical entry, which can yield even when the logical
      // source never returns. Source progress/effect promises cannot delete
      // the exit/re-entry protocol or move it outside the invocation scope.
      for (auto attribute : {Attribute::NoReturn, Attribute::WillReturn,
                             Attribute::MustProgress, Attribute::Memory,
                             Attribute::NoSync})
        call->removeFnAttr(attribute);
      auto *finish=builder.CreateCall(exit,{scope});
      auto *switcher=builder.CreateSwitch(finish,failed,2);
      switcher->addCase(builder.getInt32(0),done);switcher->addCase(builder.getInt32(1),run);
      builder.SetInsertPoint(done);
      builder.CreateAtomicRMW(AtomicRMWInst::Add,compiled,builder.getInt64(1),Align(8),AtomicOrdering::Monotonic);
      if (bridge->getReturnType()->isVoidTy()) builder.CreateRetVoid();else builder.CreateRet(call);
      builder.SetInsertPoint(failed);
      builder.CreateAtomicRMW(AtomicRMWInst::Add,fallback,builder.getInt64(1),Align(8),AtomicOrdering::Monotonic);
      auto *native=builder.CreateCall(original,args);native->setCallingConv(original->getCallingConv());
      native->setAttributes(original->getAttributes());
      // A source returnaddress must also observe the original caller when
      // unbound or faulted. An ordinary fallback call would expose this
      // bridge's return PC instead. The native prototype is unchanged.
      if (needsCaller) native->setTailCallKind(CallInst::TCK_MustTail);
      if (bridge->getReturnType()->isVoidTy()) builder.CreateRetVoid();else builder.CreateRet(native);
      bridgeDebug(module,*bridge,*entry);
      SmallVector<CallBase*> retained;
      for (auto *user:original->users()) if (auto *site=dyn_cast<CallBase>(user))
        if (site->getFunction()==bridge || site->getFunction()==entry) retained.push_back(site);
      original->replaceAllUsesWith(bridge);
      for (auto *site:retained) site->setCalledFunction(original);
      for (auto *user:bridge->users()) if (auto *site=dyn_cast<CallBase>(user))
        if (site->getCalledFunction()==bridge) {
          site->setCallingConv(CallingConv::C);site->setAttributes(bridge->getAttributes());
        }
      bridge->setMetadata("ebpfos.route.native_binding",record);
      GlobalAlias::create(bridge->getFunctionType(),0,linkage,
                          "ebpfos_native_call_"+suffix,bridge,&module);
      // Diagnostics can call a static original without changing its body or
      // linkage. Product builds need only the native fallback within bridge.
      if (std::getenv("EBPFOS_ROUTE_TYPED_ORACLE"))
        GlobalAlias::create(original->getFunctionType(),0,GlobalValue::ExternalLinkage,
                            "ebpfos_native_oracle_"+suffix,original,&module);
      json::Object binding{{"native_call","ebpfos_native_call_"+suffix},
        {"slot","ebpfos_slot_"+suffix},{"compiled","ebpfos_compiled_"+suffix},
        {"fallback","ebpfos_fallback_"+suffix},{"native_btf_id","ebpfos_native_btf_id_"+suffix},
        {"native_body",original->getName()},
        {"scope_bytes",storage->getNumElements()},
        {"null_contract",nullService ? "published-export" : "legacy-nonnull"},
        {"role",role->getZExtValue()}};
      if (std::getenv("EBPFOS_ROUTE_TYPED_ORACLE"))
        binding["native_oracle"]="ebpfos_native_oracle_"+suffix;
      report[sourceName]=std::move(binding);
    }
    if (verifyModule(module,&errs())) report_fatal_error("typed_binding_invalid_ir");
    if (!automatic) outs()<<json::Value(std::move(report))<<'\n';
    return PreservedAnalyses::none();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"ebpfos-route-binding",LLVM_VERSION_STRING,[](PassBuilder &builder) {
    builder.registerPipelineStartEPCallback([](ModulePassManager &pm,OptimizationLevel) {
      auto *enabled=std::getenv("EBPFOS_ROUTE_TYPED_NATIVE");
      if (enabled && StringRef(enabled)=="1") pm.addPass(NativeBinding(true));
    });
    builder.registerPipelineParsingCallback([](StringRef name,ModulePassManager &pm,ArrayRef<PassBuilder::PipelineElement>) {
      if (name!="ebpfos-route-native-binding") return false;
      pm.addPass(NativeBinding());return true;
    });
  }};
}
