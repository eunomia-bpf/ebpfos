// SPDX-License-Identifier: GPL-2.0-only
// Lower a typed scalar call to L1's existing context/u32 slot ABI.
#include "route_btf.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <cstdlib>
using namespace llvm;
namespace {
struct Frame {
  unsigned words=0, bytes=0;
  std::string error;
};
static Frame frame(const ebpfos::BTF &btf) {
  auto ids=btf.find(BTF_KIND_STRUCT,"ebpfos_component_irq_frame");
  if(ids.size()!=1)return {0,0,"slot_frame_btf_missing"};
  auto *record=btf.type(ids.front());
  if(btf_vlen(record)!=1)return {0,0,"slot_frame_layout"};
  auto *member=btf_members(record);
  auto *array=btf.type(btf.strip(member->type));
  if(member->offset || !array || !btf_is_array(array) ||
      btf.scalarSize(btf_array(array)->type)!=8 ||
      record->size!=8*btf_array(array)->nelems)
    return {0,0,"slot_frame_layout"};
  return {btf_array(array)->nelems,record->size,{}};
}
static std::string supported(Function &entry,const ebpfos::BTF &btf,
                             unsigned prototype,const Frame &layout) {
  if(!layout.error.empty())return layout.error;
  auto *proto=btf.type(prototype);
  if(!proto || !btf_is_func_proto(proto) || entry.isVarArg() ||
      btf_vlen(proto)!=entry.arg_size())return "slot_native_argument_count";
  if(entry.arg_size()>layout.words)return "slot_context_argument_count";
  auto *result=entry.getReturnType();
  if(!result->isVoidTy() && (!result->isIntegerTy() ||
      result->getIntegerBitWidth()>32))return "slot_result_not_u32_or_void";
  if(result->isVoidTy()!=(!btf.strip(proto->type)) ||
      (!result->isVoidTy() && (btf.scalarSize(proto->type)==0 ||
                              btf.scalarSize(proto->type)>4)))
    return "slot_result_btf_not_scalar";
  auto *params=btf_params(proto);
  for(unsigned i=0;i<entry.arg_size();i++) {
    auto *type=entry.getArg(i)->getType();
    if(!type->isIntegerTy() || type->getIntegerBitWidth()>64 ||
        !btf.scalarSize(params[i].type))return "slot_argument_not_scalar";
  }
  return {};
}
static MDNode *renamed(MDNode *record,StringRef name) {
  SmallVector<Metadata*> fields;
  for(auto &operand:record->operands())fields.push_back(operand.get());
  fields[1]=MDString::get(record->getContext(),name);
  return MDNode::get(record->getContext(),fields);
}
static void debugEntry(Module &module,Function &entry,DISubprogram *source,
                       bool context) {
  if(!source)return;
  DIBuilder debug(module,true);auto *prototype=source->getType();
  if(context) {
    auto *integer=debug.createBasicType("int",32,dwarf::DW_ATE_signed);
    auto *pointer=debug.createPointerType(nullptr,64);
    prototype=debug.createSubroutineType(debug.getOrCreateTypeArray({integer,pointer}));
  }
  auto *sp=debug.createFunction(source->getScope(),entry.getName(),entry.getName(),
    source->getFile(),source->getLine(),prototype,source->getScopeLine(),
    DINode::FlagPrototyped,DISubprogram::SPFlagDefinition|DISubprogram::SPFlagOptimized);
  sp->replaceUnit(source->getUnit());entry.setSubprogram(sp);
  auto types=prototype->getTypeArray();
  for(unsigned i=1;i<types.size() && i<=entry.arg_size();i++)
    if(auto *type=dyn_cast_or_null<DIType>(types[i])) {
      auto *argument=entry.getArg(i-1);argument->setName("arg"+std::to_string(i-1));
      auto *variable=debug.createParameterVariable(sp,argument->getName(),i,
        source->getFile(),source->getLine(),type,true);
      debug.insertDbgValueIntrinsic(argument,variable,debug.createExpression(),
        DILocation::get(module.getContext(),source->getLine(),0,sp),
        &*entry.getEntryBlock().getFirstInsertionPt());
    }
  for(auto &instruction:instructions(entry))
    instruction.setDebugLoc(DILocation::get(module.getContext(),source->getLine(),0,sp));
  // The module already owns its compile unit. DIBuilder::finalize() alone
  // does not attach tracked parameters when it did not create that unit.
  debug.finalizeSubprogram(sp);debug.finalize();
}
static GlobalVariable *global(Module &module,Type *type,StringRef name,Constant *initial) {
  if(module.getNamedValue(name))report_fatal_error("slot binding symbol already exists");
  auto *result=new GlobalVariable(module,type,false,GlobalValue::ExternalLinkage,initial,name);
  result->setDSOLocal(true);return result;
}
static void renamedDebug(Function &function) {
  auto *old=function.getSubprogram();if(!old)return;
  auto clone=old->clone();
  clone->replaceOperandWith(2,MDString::get(function.getContext(),function.getName()));
  clone->replaceLinkageName(MDString::get(function.getContext(),function.getName()));
  auto *fresh=MDNode::replaceWithDistinct(std::move(clone));
  ValueToValueMapTy values;values.MD()[old].reset(fresh);function.setSubprogram(fresh);
  for(auto &instruction:instructions(function))RemapInstruction(&instruction,values,RF_IgnoreMissingLocals);
  if(auto *nodes=old->getRawRetainedNodes())
    fresh->replaceRetainedNodes(cast<MDTuple>(MapMetadata(nodes,values,RF_IgnoreMissingLocals)));
}
static Function *nativeBridge(Module &module,Function &original,Function &entry,
                             MDNode *record,const Frame &layout,unsigned role) {
  auto &context=module.getContext();auto *word=Type::getInt64Ty(context);
  auto *pointer=PointerType::get(context,0);auto *status=Type::getInt32Ty(context);
  std::string suffix=ebpfos::digest(original.getName());
  auto *slot=global(module,pointer,"ebpfos_slot_"+suffix,ConstantPointerNull::get(pointer));
  auto *compiled=global(module,word,"ebpfos_compiled_"+suffix,ConstantInt::get(word,0));
  auto *fallback=global(module,word,"ebpfos_fallback_"+suffix,ConstantInt::get(word,0));
  std::string logicalName=original.getName().str();
  original.setName("ebpfos_native_body_"+suffix);
  renamedDebug(original);
  auto *bridge=Function::Create(entry.getFunctionType(),original.getLinkage(),logicalName,module);
  bridge->setCallingConv(CallingConv::C);bridge->setAttributes(entry.getAttributes());
  bridge->setDSOLocal(true);bridge->addFnAttr(Attribute::NoInline);
  auto *begin=BasicBlock::Create(context,"entry",bridge);
  auto *done=BasicBlock::Create(context,"compiled",bridge);
  auto *failed=BasicBlock::Create(context,"native.fallback",bridge);
  IRBuilder<> at(begin);auto *array=ArrayType::get(word,layout.words);
  auto *arguments=at.CreateAlloca(array,nullptr,"slot.arguments");
  auto *result=at.CreateAlloca(status,nullptr,"slot.result");
  at.CreateStore(Constant::getNullValue(array),arguments);
  SmallVector<Value*> values;unsigned index=0;
  for(auto &argument:bridge->args()) {
    values.push_back(&argument);
    at.CreateStore(at.CreateZExtOrTrunc(&argument,word),at.CreateConstGEP2_32(array,arguments,0,index++));
  }
  auto *bound=at.CreateLoad(pointer,slot,"slot");bound->setAtomic(AtomicOrdering::Acquire);
  bound->setAlignment(Align(8));
  auto service=module.getOrInsertFunction("ebpfos_component_call_slot",
    FunctionType::get(status,{pointer,word,pointer,pointer},false));
  auto *error=at.CreateCall(service,{bound,ConstantInt::get(word,role),arguments,result});
  at.CreateCondBr(at.CreateICmpEQ(error,at.getInt32(0)),done,failed);
  at.SetInsertPoint(done);at.CreateAtomicRMW(AtomicRMWInst::Add,compiled,
    ConstantInt::get(word,1),Align(8),AtomicOrdering::Monotonic);
  if(bridge->getReturnType()->isVoidTy())at.CreateRetVoid();
  else at.CreateRet(at.CreateTruncOrBitCast(at.CreateLoad(status,result),bridge->getReturnType()));
  at.SetInsertPoint(failed);at.CreateAtomicRMW(AtomicRMWInst::Add,fallback,
    ConstantInt::get(word,1),Align(8),AtomicOrdering::Monotonic);
  auto *call=at.CreateCall(&original,values);call->setCallingConv(original.getCallingConv());
  call->setAttributes(original.getAttributes());
  if(bridge->getReturnType()->isVoidTy())at.CreateRetVoid();else at.CreateRet(call);
  debugEntry(module,*bridge,entry.getSubprogram(),false);
  auto *metadata=renamed(record,bridge->getName());bridge->setMetadata("ebpfos.route.entry",metadata);
  // Keep the logical symbol at its stable bound entry, including address-taken
  // uses and external native callers. Only the bridge's counted native body
  // and the old ABI wrapper may still reference the original definition.
  SmallVector<CallInst*> callers;
  SmallVector<CallInst*> retained;
  for(auto &function:module)if(&function!=bridge && &function!=&entry)
    for(auto &instruction:instructions(function))if(auto *site=dyn_cast<CallInst>(&instruction))
      if(site->getCalledFunction()==&original)callers.push_back(site);
  for(auto *user:original.users())if(auto *site=dyn_cast<CallInst>(user))
    if(site->getFunction()==bridge || site->getFunction()==&entry)retained.push_back(site);
  original.replaceAllUsesWith(bridge);
  for(auto *site:retained)site->setCalledFunction(&original);
  for(auto *site:callers) {
    if(site->isMustTailCall() && site->getCallingConv()!=bridge->getCallingConv())
      report_fatal_error("cannot change a musttail native slot calling convention");
    site->setCallingConv(bridge->getCallingConv());
    site->setAttributes(bridge->getAttributes().removeFnAttribute(context,Attribute::NoInline));
  }
  module.getOrInsertNamedMetadata("ebpfos.route.entries")->addOperand(metadata);
  GlobalAlias::create(bridge->getFunctionType(),0,GlobalValue::ExternalLinkage,
    "ebpfos_native_call_"+suffix,bridge,&module);
  if(std::getenv("EBPFOS_ROUTE_SLOT_ORACLE")) {
    // Test instrumentation has one fixed tuple prototype, for every native
    // signature. The compiler emits its conversions from the actual IR type.
    for(bool oracle:{false,true}) {
      auto *probe=Function::Create(FunctionType::get(status,{pointer},false),
        GlobalValue::ExternalLinkage,(oracle ? "ebpfos_native_oracle_" : "ebpfos_native_probe_")+suffix,module);
      probe->setCallingConv(CallingConv::C);probe->setDSOLocal(true);
      probe->addFnAttr(Attribute::NoInline);
      IRBuilder<> body(BasicBlock::Create(context,"entry",probe));
      SmallVector<Value*> arguments;
      for(unsigned i=0;i<original.arg_size();i++) {
        auto *bits=body.CreateLoad(word,body.CreateConstGEP1_64(word,probe->getArg(0),i));
        arguments.push_back(body.CreateTruncOrBitCast(bits,original.getArg(i)->getType()));
      }
      auto *target=oracle ? &original : bridge;
      auto *value=body.CreateCall(target,arguments);value->setCallingConv(target->getCallingConv());
      value->setAttributes(target->getAttributes());
      body.CreateRet(original.getReturnType()->isVoidTy() ? body.getInt32(0) : body.CreateZExtOrTrunc(value,status));
      debugEntry(module,*probe,entry.getSubprogram(),true);
    }
  }
  return bridge;
}
static Function *program(Module &module,Function &original,Function &old,
                         MDNode *record,const Frame &layout) {
  auto &context=module.getContext();auto *pointer=PointerType::get(context,0);
  auto *status=Type::getInt32Ty(context);std::string name=old.getName().str();
  old.setName(name+".native.abi");
  auto *entry=Function::Create(FunctionType::get(status,{pointer},false),
    GlobalValue::ExternalLinkage,name,module);
  entry->setCallingConv(CallingConv::C);entry->setDSOLocal(true);
  entry->setSection("raw_tracepoint");entry->addFnAttr(Attribute::NoInline);
  auto *block=BasicBlock::Create(context,"entry",entry);IRBuilder<> at(block);
  SmallVector<Value*> arguments;
  for(unsigned i=0;i<original.arg_size();i++) {
    auto *address=at.CreateConstGEP1_64(at.getInt64Ty(),entry->getArg(0),i);
    auto *value=at.CreateLoad(at.getInt64Ty(),address);
    arguments.push_back(at.CreateTruncOrBitCast(value,original.getArg(i)->getType()));
  }
  auto *call=at.CreateCall(&original,arguments);call->setCallingConv(original.getCallingConv());
  call->setAttributes(original.getAttributes());
  at.CreateRet(original.getReturnType()->isVoidTy() ? at.getInt32(0) : at.CreateZExtOrTrunc(call,status));
  debugEntry(module,*entry,old.getSubprogram(),true);
  entry->setMetadata("ebpfos.route.context.entry",record);
  module.getOrInsertNamedMetadata("ebpfos.route.context.entries")->addOperand(record);
  if(!old.use_empty())report_fatal_error("typed entry already bound before context lowering");
  old.eraseFromParent();
  if(!module.getNamedValue("ebpfos_slot_license")) {
    auto *text=ConstantDataArray::getString(context,"GPL",true);
    auto *license=new GlobalVariable(module,text->getType(),true,
      GlobalValue::ExternalLinkage,text,"ebpfos_slot_license");license->setSection("license");
    // Load metadata has no instruction users. Retain it through the same
    // internalization and DCE that remove unused source definitions.
    appendToCompilerUsed(module,{license});
  }
  return entry;
}
struct ValidateSlot : PassInfoMixin<ValidateSlot> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    auto *records=module.getNamedMetadata("ebpfos.route.context.entries");
    if(!records || !records->getNumOperands())report_fatal_error("slot entry contract lost");
    const char *path=std::getenv("EBPFOS_ROUTE_BTF");
    if(!path)report_fatal_error("slot validation needs matching BTF");
    ebpfos::BTF btf(path);if(!btf.data)report_fatal_error(Twine(btf.error));
    auto layout=frame(btf);if(!layout.error.empty())report_fatal_error(Twine(layout.error));
    for(auto *record:records->operands()) {
      if(record->getNumOperands()<5)report_fatal_error("invalid slot entry contract");
      auto *version=mdconst::dyn_extract<ConstantInt>(record->getOperand(0));
      auto *name=dyn_cast<MDString>(record->getOperand(1));
      auto *source=dyn_cast<MDString>(record->getOperand(2));
      auto *role=mdconst::dyn_extract<ConstantInt>(record->getOperand(3));
      auto *proto=mdconst::dyn_extract<ConstantInt>(record->getOperand(4));
      if(!version || !version->equalsInt(1) || !name || !source || !role || !proto)
        report_fatal_error("invalid slot entry contract fields");
      auto *entry=module.getFunction(name->getString());
      if(!entry || entry->isDeclaration() || entry->isVarArg() ||
          entry->getCallingConv()!=CallingConv::C || entry->arg_size()!=1 ||
          !entry->getArg(0)->getType()->isPointerTy() ||
          entry->getArg(0)->getType()->getPointerAddressSpace()!=0 ||
          !entry->getReturnType()->isIntegerTy(32) ||
          entry->getSection()!="raw_tracepoint" ||
          entry->getMetadata("ebpfos.route.context.entry")!=record)
        report_fatal_error("slot entry ABI changed during lowering");
      auto *native=btf.type(role->getZExtValue());
      auto *signature=btf.type(proto->getZExtValue());
      if(!native || !btf_is_func(native) || native->type!=proto->getZExtValue() ||
          btf.name(role->getZExtValue())!=source->getString() ||
          !signature || !btf_is_func_proto(signature) ||
          btf_vlen(signature)>layout.words ||
          (btf.strip(signature->type) &&
           (btf.scalarSize(signature->type)<=0 || btf.scalarSize(signature->type)>4)))
        report_fatal_error("slot native contract changed");
      for(unsigned i=0;i<btf_vlen(signature);i++) {
        int size=btf.scalarSize(btf_params(signature)[i].type);
        if(size<=0 || size>8)report_fatal_error("slot native argument is not scalar");
      }
    }
    return PreservedAnalyses::all();
  }
};
struct Slot : PassInfoMixin<Slot> {
  bool native=false,automatic=false;
  explicit Slot(bool isNative=false,bool isAutomatic=false):native(isNative),automatic(isAutomatic) {}
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    auto *entries=module.getNamedMetadata("ebpfos.route.entries");
    if(!entries || !entries->getNumOperands())return PreservedAnalyses::all();
    const char *path=std::getenv("EBPFOS_ROUTE_BTF");
    if(!path)report_fatal_error("slot lowering needs matching BTF");
    ebpfos::BTF btf(path);if(!btf.data)report_fatal_error(Twine(btf.error));
    auto layout=frame(btf);json::Object report;
    SmallVector<MDNode*> records(entries->operands());
    SmallVector<MDNode*> kept;bool changed=false;
    for(auto *record:records) {
      auto exportName=cast<MDString>(record->getOperand(1))->getString();
      auto sourceName=cast<MDString>(record->getOperand(2))->getString();
      auto *entry=module.getFunction(exportName);auto *source=module.getFunction(sourceName);
      unsigned role=mdconst::extract<ConstantInt>(record->getOperand(3))->getZExtValue();
      unsigned proto=mdconst::extract<ConstantInt>(record->getOperand(4))->getZExtValue();
      std::string error=entry && source ? supported(*entry,btf,proto,layout) : "slot_source_missing";
      json::Object row;
      if(!error.empty()) {
        if(!automatic && std::getenv("EBPFOS_ROUTE_SYMBOL"))report_fatal_error("scalar slot lowering: "+sourceName+": "+error);
        row["error"]=error;kept.push_back(record);
      }
      else {
        unsigned resultBits=entry->getReturnType()->isVoidTy() ? 0 :
            entry->getReturnType()->getIntegerBitWidth();
        Function *result=native ? nativeBridge(module,*source,*entry,record,layout,role)
                                : program(module,*source,*entry,record,layout);
        row["entry"]=result->getName().str();row["role"]=role;
        row["context_bytes"]=layout.bytes;row["context_words"]=layout.words;
        row["result_bits"]=resultBits;
        if(native) {
          std::string suffix=ebpfos::digest(sourceName);
          row["slot"]= "ebpfos_slot_"+suffix;row["compiled"]= "ebpfos_compiled_"+suffix;
          row["fallback"]= "ebpfos_fallback_"+suffix;kept.push_back(record);
          row["native_body"]=source->getName().str();
          row["native_call"]= "ebpfos_native_call_"+suffix;
          if(std::getenv("EBPFOS_ROUTE_SLOT_ORACLE")) {
            row["native_probe"]= "ebpfos_native_probe_"+suffix;
            row["native_oracle"]= "ebpfos_native_oracle_"+suffix;
          }
        }
        changed=true;
      }
      report[sourceName]=std::move(row);
    }
    // Native bridges appended records above; context adapters instead consume
    // native wrappers and retain their contract in context-entry metadata.
    if(!native) {entries->clearOperands();for(auto *record:kept)entries->addOperand(record);}
    if(verifyModule(module,&errs()))report_fatal_error("invalid scalar slot entry");
    if(!automatic)outs()<<json::Value(std::move(report))<<'\n';
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"ebpfos-route-slot",LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineStartEPCallback([](ModulePassManager &pm,OptimizationLevel) {
        const char *enabled=std::getenv("EBPFOS_ROUTE_SLOT_NATIVE");
        if(enabled && StringRef(enabled)=="1")pm.addPass(Slot(true,true));
      });
      builder.registerPipelineParsingCallback([](StringRef name,ModulePassManager &pm,
          ArrayRef<PassBuilder::PipelineElement>) {
        if(name=="ebpfos-route-slot-program")pm.addPass(Slot{});
        else if(name=="ebpfos-route-slot-native")pm.addPass(Slot(true));
        else if(name=="ebpfos-route-validate-slot")pm.addPass(ValidateSlot());
        else return false;return true;
      });}};
}
