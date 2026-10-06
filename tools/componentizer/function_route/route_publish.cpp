// SPDX-License-Identifier: GPL-2.0-only
// Stock tracing admission root and checked native-context component entry.
#include "route_btf.h"
#include "route_result_types.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include <cstdlib>
using namespace llvm;
namespace {
static DICompositeType *emptyRecord(DIBuilder &debug,DIFile *file,StringRef name) {
  return debug.createStructType(file,name,file,0,0,0,DINode::FlagZero,nullptr,debug.getOrCreateArray({}));
}
static Function *service(Module &module,DIBuilder &debug,DISubprogram *owner,StringRef name,
                         Type *result,ArrayRef<Type *> arguments,ArrayRef<Metadata *> description,
                         ArrayRef<StringRef> names) {
  auto *shape=FunctionType::get(result,arguments,false);
  auto *function=module.getFunction(name);
  if (function) {
    if (function->getFunctionType()!=shape) report_fatal_error("publish_entry_service_type_mismatch");
    return function;
  }
  function=Function::Create(shape,GlobalValue::ExternalLinkage,name,module);
  function->setSection(".ksyms");
  auto *sp=debug.createFunction(owner->getScope(),name,name,owner->getFile(),0,
      debug.createSubroutineType(debug.getOrCreateTypeArray(description)),0,DINode::FlagPrototyped,
      DISubprogram::SPFlagZero);
  function->setSubprogram(sp);
  for (unsigned i=0;i<names.size();i++) {
    function->getArg(i)->setName(names[i]);
    debug.createParameterVariable(sp,names[i],i+1,owner->getFile(),0,cast<DIType>(description[i+1]),true);
  }
  debug.finalizeSubprogram(sp);return function;
}
static GlobalVariable *pointerMap(Module &module,DIBuilder &debug,DISubprogram *owner,DIType *pointee) {
  if (module.getNamedValue("ebpfos_result")) report_fatal_error("publish_entry_result_map_already_exists");
  auto &context=module.getContext();auto *file=owner->getFile();
  auto *integer=debug.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned);
  auto tag=debug.getOrCreateArray({MDTuple::get(context,{MDString::get(context,"btf_type_tag"),
      MDString::get(context,"kptr_untrusted")})});
  auto *pointer=debug.createPointerType(pointee,64,0,std::nullopt,"",tag);
  auto resultTag=debug.getOrCreateArray({MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),
      MDString::get(context,"ebpfos.component.pointer_result")})});
  auto *value=DICompositeType::getDistinct(context,dwarf::DW_TAG_structure_type,
      "ebpfos_pointer_result",file,0,file,nullptr,64,64,0,DINode::FlagZero,
      debug.getOrCreateArray({}),0,nullptr,nullptr,"",nullptr,nullptr,nullptr,nullptr,nullptr,resultTag);
  debug.replaceArrays(value,debug.getOrCreateArray({debug.createMemberType(value,"value",file,0,64,64,0,
      DINode::FlagZero,pointer)}));
  auto *definition=debug.createStructType(file,"ebpfos_pointer_result_map",file,0,256,64,DINode::FlagZero,
      nullptr,debug.getOrCreateArray({}));
  auto count=[&](unsigned n) {
    return debug.createPointerType(debug.createArrayType(n*32,32,integer,
        debug.getOrCreateArray({debug.getOrCreateSubrange(0,n)})),64);
  };
  SmallVector<Metadata *> members;
  SmallVector<DIType *> fields{count(6),count(1),debug.createPointerType(integer,64),debug.createPointerType(value,64)};
  StringRef names[]{"type","max_entries","key","value"};
  for (unsigned i=0;i<4;i++) members.push_back(debug.createMemberType(definition,names[i],file,0,64,64,i*64,
      DINode::FlagZero,fields[i]));
  debug.replaceArrays(definition,debug.getOrCreateArray(members));
  auto *storage=ArrayType::get(PointerType::getUnqual(context),4);
  auto *map=new GlobalVariable(module,storage,false,GlobalValue::ExternalLinkage,
      ConstantAggregateZero::get(storage),"ebpfos_result");
  map->setSection(".maps");map->setAlignment(Align(8));
  map->addDebugInfo(debug.createGlobalVariableExpression(owner->getUnit(),map->getName(),map->getName(),
      file,0,definition,false,true));
  appendToCompilerUsed(module,{map});return map;
}
static void privateFunction(Module &module,DIBuilder &debug,Function &entry) {
  auto *old=entry.getSubprogram();
  entry.setLinkage(GlobalValue::InternalLinkage);
  if (!old) report_fatal_error("publish_entry_pointer_helper_debug_missing");
  auto *sp=debug.createFunction(old->getScope(),entry.getName(),entry.getName(),old->getFile(),old->getLine(),
      old->getType(),old->getScopeLine(),old->getFlags(),
      DISubprogram::SPFlagDefinition|DISubprogram::SPFlagOptimized|DISubprogram::SPFlagLocalToUnit);
  sp->replaceUnit(old->getUnit());entry.setSubprogram(sp);
  ValueToValueMapTy mapping;mapping.MD()[old]=TrackingMDRef(sp);
  // Compile units are module roots. Cloning one through a function-local
  // type scope leaves an unlisted CU, and LLVM drops all BTF on input.
  if (auto *units=module.getNamedMetadata("llvm.dbg.cu"))
    for (auto *unit:units->operands()) mapping.MD()[unit]=TrackingMDRef(unit);
  for (auto &argument:entry.args()) mapping[&argument]=&argument;
  for (auto &block:entry) {
    mapping[&block]=&block;
    for (auto &instruction:block) mapping[&instruction]=&instruction;
  }
  // Remap locations, local variables, inlined scopes and all retained debug
  // nodes, rather than dropping source debug information or changing code.
  for (auto &block:entry) for (auto &instruction:block)
    RemapInstruction(&instruction,mapping,RF_IgnoreMissingLocals);
  SmallVector<Metadata *> retained;
  for (auto *node:old->getRetainedNodes()) retained.push_back(MapMetadata(node,mapping,
      RF_IgnoreMissingLocals));
  sp->replaceRetainedNodes(debug.getOrCreateArray(retained));
  debug.finalizeSubprogram(sp);
}
static MDNode *privateEntry(Module &module,DIBuilder &debug,Function &entry,MDNode *record) {
  entry.setName("ebpfos_typed_body");
  SmallVector<Function *> pending{&entry};SmallPtrSet<Function *,16> seen;
  while (!pending.empty()) {
    auto *function=pending.pop_back_val();
    if (!seen.insert(function).second) continue;
    for (auto &block:*function) for (auto &instruction:block)
      if (auto *call=dyn_cast<CallBase>(&instruction))
        if (auto *callee=call->getCalledFunction();callee && !callee->isDeclaration()) pending.push_back(callee);
    if (function->getReturnType()->isPointerTy()) privateFunction(module,debug,*function);
  }
  SmallVector<Metadata *> contract;
  for (auto &operand:record->operands()) contract.push_back(operand.get());
  contract[1]=MDString::get(module.getContext(),entry.getName());
  auto *replacement=MDNode::get(module.getContext(),contract);
  entry.setMetadata("ebpfos.route.entry",replacement);
  module.getNamedMetadata("ebpfos.route.entries")->setOperand(0,replacement);
  return replacement;
}
static void privateCallees(Module &module,DIBuilder &debug,Function &entry) {
  SmallVector<Function *> pending{&entry};SmallPtrSet<Function *,16> seen;
  while (!pending.empty()) {
    auto *function=pending.pop_back_val();
    if (!seen.insert(function).second) continue;
    for (auto &block:*function) for (auto &instruction:block)
      if (auto *call=dyn_cast<CallBase>(&instruction))
        if (auto *callee=call->getCalledFunction();callee && !callee->isDeclaration()) pending.push_back(callee);
    privateFunction(module,debug,*function);
  }
}
static unsigned words(Type *type, const DataLayout &layout) {
  if (type->isPointerTy()) return 1;
  if (type->isIntegerTy()) return (type->getIntegerBitWidth()+63)/64;
  if (type->isStructTy() || type->isArrayTy()) {
    if (!type->isSized()) report_fatal_error("publish_entry_unsized_argument");
    return (layout.getTypeAllocSize(type).getFixedValue()+7)/8;
  }
  report_fatal_error("publish_entry_unsupported_argument");
}
static Value *decode(IRBuilder<> &builder, Value *context, Type *type,
                     uint64_t offset, const DataLayout &layout) {
  auto *address=builder.CreateConstGEP1_64(builder.getInt8Ty(),context,offset);
  if (type->isIntegerTy() || type->isPointerTy()) {
    auto *value=builder.CreateLoad(type,address);
    value->setAlignment(Align(std::min<uint64_t>(8,layout.getABITypeAlign(type).value())));
    return value;
  }
  Value *result=UndefValue::get(type);
  if (auto *structure=dyn_cast<StructType>(type)) {
    auto *shape=layout.getStructLayout(structure);
    for (unsigned i=0;i<structure->getNumElements();i++)
      result=builder.CreateInsertValue(result,decode(builder,context,structure->getElementType(i),
                                        offset+shape->getElementOffset(i),layout),i);
  } else if (auto *array=dyn_cast<ArrayType>(type)) {
    auto stride=layout.getTypeAllocSize(array->getElementType()).getFixedValue();
    for (unsigned i=0;i<array->getNumElements();i++)
      result=builder.CreateInsertValue(result,decode(builder,context,array->getElementType(),offset+i*stride,layout),i);
  } else report_fatal_error("publish_entry_unsupported_argument");
  return result;
}
struct PublishEntry : PassInfoMixin<PublishEntry> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    auto *records=module.getNamedMetadata("ebpfos.route.entries");
    if (!records || !records->getNumOperands()) return PreservedAnalyses::all();
    if (records->getNumOperands()!=1) report_fatal_error("publish_entry_requires_one_component");
    const char *path=std::getenv("EBPFOS_ROUTE_BTF");
    if (!path) report_fatal_error("publish_entry_requires_matching_btf");
    ebpfos::BTF btf(path);
    if (!btf.data) report_fatal_error(Twine(btf.error));
    auto *record=records->getOperand(0);
    auto *name=dyn_cast<MDString>(record->getOperand(1));
    auto *source=dyn_cast<MDString>(record->getOperand(8));
    if (!name || !source) report_fatal_error("publish_entry_invalid_contract");
    auto *entry=module.getFunction(name->getString());
    if (!entry || entry->isDeclaration()) report_fatal_error("publish_entry_export_missing");
    // BPF subprogram calls have five argument registers. A wide native
    // signature enters through L1's checked root marshaller; private calls
    // may then use the normal compiler's argument packing.
    bool checkedContext=entry->arg_size()>5;
    bool byValue=false;
    for (auto &argument:entry->args()) byValue|=argument.hasByValAttr();
    checkedContext|=byValue;
    // libbpf links subprogram calls only from the standard .text section.
    // This changes ELF placement, not the exported function's calling ABI.
    entry->setSection(".text");
    auto ids=btf.find(BTF_KIND_FUNC,source->getString());
    if (ids.size()!=1) report_fatal_error("publish_entry_btf_function_missing");
    auto *prototype=btf.type(btf.type(ids.front())->type);
    if (!prototype || !btf_is_func_proto(prototype)) report_fatal_error("publish_entry_btf_prototype_missing");
    // The native frontend has already coerced an integer-register
    // aggregate result. Keep its C BTF result and check the actual body from
    // the native context, rather than presenting a scalar public prototype.
    auto *nativeResult=btf.type(btf.strip(prototype->type));
    bool aggregateResult=nativeResult && (btf_is_struct(nativeResult) || btf_is_union(nativeResult));
    bool wideResult=aggregateResult && nativeResult->size>8 && nativeResult->size<=16;
    checkedContext|=aggregateResult;
    auto *resultType=entry->getReturnType();
    auto *pairType=dyn_cast<StructType>(resultType);
    bool integerPair=wideResult && pairType && pairType->getNumElements()==2 &&
        pairType->getElementType(0)->isIntegerTy() && pairType->getElementType(1)->isIntegerTy() &&
        pairType->getElementType(0)->getIntegerBitWidth()<=64 &&
        pairType->getElementType(1)->getIntegerBitWidth()<=64;
    bool wideInteger=wideResult && resultType->isIntegerTy() && resultType->getIntegerBitWidth()<=128;
    // A global BPF struct-pointer contract resolves its record by name.
    // Native BTF can have multiple complete records with that spelling;
    // even equivalent layouts cannot identify one native reference type.
    // Enter through the checked native context instead, whose source FUNC
    // and argument index retain the exact BTF ID. This makes the root the
    // actual exported entry; its callees are private and checked from their
    // real caller context. No public native-ABI helper remains unverified.
    for (unsigned i=0;i<btf_vlen(prototype);++i) {
      auto *pointer=btf.type(btf.strip(btf_params(prototype)[i].type));
      if (!pointer || !btf_is_ptr(pointer)) continue;
      auto id=btf.strip(pointer->type);
      auto *recordType=btf.type(id);
      if (!recordType || !btf_is_struct(recordType)) continue;
      auto essential=[](StringRef name) {return name.split("___").first;};
      unsigned names=0;
      for (unsigned next=1;next<btf__type_cnt(btf.data);++next)
        if (btf_is_struct(btf.type(next)) &&
            essential(btf.name(next))==essential(btf.name(id))) ++names;
      checkedContext|=names>1;
    }
    if (checkedContext && !entry->getReturnType()->isVoidTy() &&
        !entry->getReturnType()->isPointerTy() &&
        !integerPair && !wideInteger &&
        (!entry->getReturnType()->isIntegerTy() || entry->getReturnType()->getIntegerBitWidth()>64))
      report_fatal_error("publish_entry_context_result_abi");
    unsigned pointeeId=0;
    if (entry->getReturnType()->isPointerTy()) {
      auto *result=btf.type(btf.strip(prototype->type));
      if (!result || !btf_is_ptr(result)) report_fatal_error("publish_entry_pointer_result_contract");
      pointeeId=btf.strip(result->type);
      auto *pointee=btf.type(pointeeId);
      if (!pointee || !btf_is_struct(pointee)) report_fatal_error("publish_entry_nonstruct_pointer_result");
    }
    unsigned nativeWords=0;
    for (unsigned i=0;i<btf_vlen(prototype);i++) {
      auto id=btf_params(prototype)[i].type;
      if (!id) report_fatal_error("publish_entry_variadic");
      auto size=btf__resolve_size(btf.data,id);
      if (size<=0 || size>16) report_fatal_error("publish_entry_argument_size");
      nativeWords+=(size+7)/8;
    }
    unsigned llvmWords=0;
    for (auto &argument:entry->args()) {
      auto attrs=entry->getAttributes().getParamAttrs(argument.getArgNo());
      if (attrs.hasAttribute(Attribute::StructRet) ||
          attrs.hasAttribute(Attribute::ByRef) || attrs.hasAttribute(Attribute::InAlloca))
        report_fatal_error("publish_entry_memory_argument_abi");
      auto *type=argument.hasByValAttr() ? argument.getParamByValType() : argument.getType();
      llvmWords+=words(type,module.getDataLayout());
    }
    if (llvmWords!=nativeWords) report_fatal_error("publish_entry_native_word_layout_mismatch");
    if (nativeWords>12) report_fatal_error("publish_entry_argument_word_limit");
    if (module.getNamedValue("ebpfos_program")) report_fatal_error("publish_entry_root_already_exists");
    auto &context=module.getContext();
    auto *root=Function::Create(FunctionType::get(Type::getInt32Ty(context),
      {PointerType::getUnqual(context)},false),GlobalValue::ExternalLinkage,"ebpfos_program",module);
    root->setDSOLocal(true);
    root->setSection("fentry/"+source->getString().str());
    root->addFnAttr(Attribute::NoInline);
    root->getArg(0)->setName("ctx");
    IRBuilder<> builder(BasicBlock::Create(context,"entry",root));
    DIBuilder debug(module,true);
    if (checkedContext) privateCallees(module,debug,*entry);
    else if (pointeeId) record=privateEntry(module,debug,*entry,record);
    if (auto *original=entry->getSubprogram()) {
      auto *file=original->getFile();
      auto *integer=debug.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
      auto *pointer=debug.createPointerType(integer,64);
      auto *status=debug.createBasicType("int",32,dwarf::DW_ATE_signed);
      auto *shape=debug.createSubroutineType(debug.getOrCreateTypeArray({status,pointer}));
      auto *sp=debug.createFunction(original->getScope(),root->getName(),root->getName(),file,
        original->getLine(),shape,original->getLine(),DINode::FlagZero,DISubprogram::SPFlagDefinition);
      sp->replaceUnit(original->getUnit());root->setSubprogram(sp);
      auto *arg=debug.createParameterVariable(sp,"ctx",1,file,original->getLine(),pointer,true);
      auto *location=DILocation::get(context,original->getLine(),0,sp);
      builder.SetCurrentDebugLocation(location);
      debug.insertDbgValueIntrinsic(root->getArg(0),arg,debug.createExpression(),location,builder.GetInsertBlock());
      debug.finalizeSubprogram(sp);
    }
    GlobalVariable *map=nullptr;Value *resultSlot=nullptr;Function *capture=nullptr;
    if (pointeeId) {
      auto *owner=root->getSubprogram();
      if (!owner) report_fatal_error("publish_entry_pointer_result_debug_missing");
      ebpfos::ResultTypes types(btf,debug,owner->getFile());
      auto *pointee=types.get(pointeeId);
      map=pointerMap(module,debug,owner,pointee);
      // This storage belongs to this compiled entry, not native shared state.
      // A component linker can give it a stable per-source identity before
      // merging independently published units with the same local spelling.
      auto *storageOwner=MDNode::get(context,source);
      map->setMetadata("ebpfos.entry.private",storageOwner);
      // The standard LLVM BPF type-ID operand retains the complete STRUCT,
      // including when ordinary pointer debug references would emit a FWD.
      // Use its lowered IR form because these per-function modules inherit
      // the native triple and do not run Clang's BPF target optimizer.
      auto *typeId=new GlobalVariable(module,builder.getInt64Ty(),false,GlobalValue::ExternalLinkage,
          nullptr,"llvm.btf_type_id.ebpfos.result$6"); // BPF_CORE_TYPE_ID_LOCAL
      typeId->addAttribute("btf_type_id");
      typeId->setMetadata(LLVMContext::MD_preserve_access_index,pointee);
      typeId->setMetadata("ebpfos.entry.private",storageOwner);
      auto *id=builder.CreateLoad(builder.getInt64Ty(),typeId);
      auto *keep=builder.CreateAlloca(builder.getInt64Ty());
      builder.CreateStore(id,keep)->setVolatile(true);
      auto *key=builder.CreateAlloca(builder.getInt32Ty());builder.CreateStore(builder.getInt32(0),key);
      auto *ptr=builder.getPtrTy();
      auto *lookup=FunctionType::get(ptr,{ptr,ptr},false);
      resultSlot=builder.CreateCall(lookup,ConstantExpr::getIntToPtr(builder.getInt64(1),ptr),{map,key});
      auto *body=BasicBlock::Create(context,"body",root),*failed=BasicBlock::Create(context,"no.result.slot",root);
      builder.CreateCondBr(builder.CreateICmpEQ(resultSlot,ConstantPointerNull::get(ptr)),failed,body);
      builder.SetInsertPoint(failed);
      auto *signedInt=debug.createBasicType("int",32,dwarf::DW_ATE_signed);
      auto *fault=service(module,debug,owner,"bpf_ebpfos_component_fault",builder.getVoidTy(),
          {builder.getInt32Ty()},{nullptr,signedInt},{"error"});
      builder.CreateCall(fault,{builder.getInt32(-12)});builder.CreateRet(builder.getInt32(0));
      builder.SetInsertPoint(body);
      capture=service(module,debug,owner,"bpf_ebpfos_component_pointer_result",builder.getVoidTy(),{ptr,ptr},
          {nullptr,debug.createPointerType(emptyRecord(debug,owner->getFile(),"bpf_map"),64),
              debug.createPointerType(emptyRecord(debug,owner->getFile(),"bpf_prog_aux"),64)}, {"map__map","aux"});
    } else if (checkedContext && !entry->getReturnType()->isVoidTy()) {
      auto *owner=root->getSubprogram();
      if (!owner) report_fatal_error("publish_entry_context_result_debug_missing");
      auto *word=debug.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
      auto *aux=debug.createPointerType(emptyRecord(debug,owner->getFile(),"bpf_prog_aux"),64);
      if (wideResult)
        capture=service(module,debug,owner,"bpf_ebpfos_component_result_pair",builder.getVoidTy(),
            {builder.getInt64Ty(),builder.getInt64Ty(),builder.getPtrTy()},
            {nullptr,word,word,aux},{"first","second","aux"});
      else
        capture=service(module,debug,owner,"bpf_ebpfos_component_result",builder.getVoidTy(),
            {builder.getInt64Ty(),builder.getPtrTy()}, {nullptr,word,aux}, {"value","aux"});
    }
    SmallVector<Value*> args;uint64_t offset=0;
    for (auto &arg:entry->args()) {
      auto *type=arg.hasByValAttr() ? arg.getParamByValType() : arg.getType();
      if (arg.hasByValAttr()) {
        // The stock typed context exposes aggregate arguments in complete
        // eight-byte slots. A memcpy of a packed record becomes byte loads
        // at unaligned context offsets, which that contract rejects. Read
        // each slot intact before decoding the aggregate on our own stack.
        // Volatile prevents later scalarization from narrowing these loads.
        auto count=words(type,module.getDataLayout());
        auto *slots=ArrayType::get(builder.getInt64Ty(),count);
        auto *storage=builder.CreateAlloca(slots);
        storage->setAlignment(std::max(Align(8),module.getDataLayout().getABITypeAlign(type)));
        for (uint64_t slot=0;slot<count;slot++) {
          auto *word=builder.CreateAlignedLoad(builder.getInt64Ty(),
              builder.CreateConstGEP1_64(builder.getInt8Ty(),root->getArg(0),offset+slot*8),Align(8));
          word->setVolatile(true);
          builder.CreateAlignedStore(word,
              builder.CreateConstGEP2_64(slots,storage,0,slot),Align(8));
        }
        args.push_back(storage);
      } else args.push_back(decode(builder,root->getArg(0),type,offset,module.getDataLayout()));
      offset+=words(type,module.getDataLayout())*8;
    }
    auto *call=builder.CreateCall(entry->getFunctionType(),entry,args);
    call->setCallingConv(entry->getCallingConv());
    call->setAttributes(entry->getAttributes());
    if (pointeeId) {
      builder.CreateStore(call,resultSlot)->setAlignment(Align(8));
      builder.CreateCall(capture,{map,ConstantPointerNull::get(builder.getPtrTy())});
    } else if (capture) {
      if (wideResult) {
        Value *first, *second;
        if (integerPair) {
          first=builder.CreateZExtOrTrunc(builder.CreateExtractValue(call,0),builder.getInt64Ty());
          second=builder.CreateZExtOrTrunc(builder.CreateExtractValue(call,1),builder.getInt64Ty());
        } else {
          auto *bits=builder.CreateZExtOrTrunc(call,builder.getInt128Ty());
          first=builder.CreateTrunc(bits,builder.getInt64Ty());
          second=builder.CreateTrunc(builder.CreateLShr(bits,64),builder.getInt64Ty());
        }
        builder.CreateCall(capture,{first,second,ConstantPointerNull::get(builder.getPtrTy())});
      } else builder.CreateCall(capture,{builder.CreateZExtOrTrunc(call,builder.getInt64Ty()),
          ConstantPointerNull::get(builder.getPtrTy())});
    }
    builder.CreateRet(builder.getInt32(0));
    debug.finalize();
    std::string typedName=entry->getName().str();
    if (checkedContext) {
      // The wrapper has no effects beyond forwarding its actual native ABI.
      // Fold it with LLVM's inliner, leaving the original body eligible for
      // ordinary private-call packing. No packed helper is a native export.
      InlineFunctionInfo info;
      if (!InlineFunction(*call,info).isSuccess()) report_fatal_error("publish_entry_native_wrapper_inline");
      if (byValue || wideResult) {
        // The native byval attribute belongs to the native caller ABI.
        // Fold the called definition into its checked root rather than
        // sending a native memory-passing call or two-register result to
        // the BPF backend, whose private call ABI has only one result.
        auto *implementation=module.getFunction(cast<MDString>(record->getOperand(2))->getString());
        SmallVector<CallBase *> calls;
        for (auto &instruction:instructions(root)) if (auto *sourceCall=dyn_cast<CallBase>(&instruction))
          if (sourceCall->getCalledFunction()==implementation) calls.push_back(sourceCall);
        for (auto *sourceCall:calls) {
          InlineFunctionInfo sourceInfo;
          if (!InlineFunction(*sourceCall,sourceInfo).isSuccess()) report_fatal_error("publish_entry_byval_body_inline");
        }
      }
      if (!entry->use_empty()) report_fatal_error("publish_entry_native_wrapper_escapes");
      entry->eraseFromParent();
      SmallVector<Metadata *> contract;
      for (auto &operand:record->operands()) contract.push_back(operand.get());
      contract[1]=MDString::get(context,root->getName());
      contract.push_back(MDString::get(context,"native-context"));
      record=MDNode::get(context,contract);
      root->setMetadata("ebpfos.route.context.entry",record);
      module.getNamedMetadata("ebpfos.route.entries")->clearOperands();
      module.getOrInsertNamedMetadata("ebpfos.route.context.entries")->addOperand(record);
      typedName.clear();
    } else root->setMetadata("ebpfos.route.admission",record);
    if (!module.getGlobalVariable("ebpfos_entry_license")) {
      auto *license=new GlobalVariable(module,ArrayType::get(builder.getInt8Ty(),4),true,
        GlobalValue::ExternalLinkage,ConstantDataArray::getString(context,"GPL"),"ebpfos_entry_license");
      license->setSection("license");
    }
    if (verifyModule(module,&errs())) report_fatal_error("publish_entry_invalid_ir");
    outs()<<json::Value(json::Object{{source->getString(),json::Object{
      {"source",source->getString()},{"entry",root->getName()},{"typed_entry",typedName},
      {"attach_btf_id",ids.front()},{"argument_words",nativeWords},
      {"role",mdconst::extract<ConstantInt>(record->getOperand(3))->getZExtValue()},
      {"program_type",26},{"expected_attach_type",24},
      {"entry_mode",checkedContext ? "typed-native-context" : pointeeId ? "typed-pointer-context" : "typed-export"}}}})<<'\n';
    return PreservedAnalyses::none();
  }
};
struct FinalizeMaps : PassInfoMixin<FinalizeMaps> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    SmallVector<GlobalValue *> maps,used,otherUsed;
    for (auto &global:module.globals()) if (global.hasInitializer() && global.getSection()==".maps") {
      // Map definitions are ELF exports consumed by libbpf, including maps
      // introduced by lowering after entry emission. Internalize the code,
      // then restore this data interface before ordinary LLVM BPF codegen.
      global.setLinkage(GlobalValue::ExternalLinkage);
      global.setVisibility(GlobalValue::DefaultVisibility);
      global.setComdat(nullptr);maps.push_back(&global);
    }
    if (maps.empty()) return PreservedAnalyses::all();
    if (auto *list=collectUsedGlobalVariables(module,used,false)) {
      bool changed=false;
      for (auto *value:used) {
        auto *global=dyn_cast<GlobalVariable>(value);
        if (global && global->getSection()==".maps") changed=true;
        else otherUsed.push_back(value);
      }
      // llvm.used forces a unique GNU-retained ELF section per global,
      // even when flags match. libbpf expects one .maps data section.
      if (changed) {list->eraseFromParent();appendToUsed(module,otherUsed);}
    }
    appendToCompilerUsed(module,maps);
    return PreservedAnalyses::none();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"ebpfos-route-publish",LLVM_VERSION_STRING,[](PassBuilder &builder) {
    builder.registerPipelineParsingCallback([](StringRef name,ModulePassManager &pm,ArrayRef<PassBuilder::PipelineElement>) {
      if (name=="ebpfos-route-publish-entry") pm.addPass(PublishEntry());
      else if (name=="ebpfos-route-finalize-maps") pm.addPass(FinalizeMaps());
      else return false;
      return true;
    });
  }};
}
