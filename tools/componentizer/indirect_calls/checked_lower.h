// SPDX-License-Identifier: GPL-2.0-only
// Included after Analysis. This pass requires P's matching-image definitions;
// a prototype never supplies a closed target set or a memory capability.
#include "checked_prototypes.h"
struct CheckedIndirectLower:PassInfoMixin<CheckedIndirectLower> {
  json::Object lower(Module &module,const char *sourcePath,const char *imagePath,const char *listPath) {
    Analysis source(module,sourcePath,false);
    CheckedCallPrototypes prototypes(source);
    ebpfos::ImageTypes sourceTypes(sourcePath,module.getDataLayout()),image(imagePath,module.getDataLayout());
    auto list=ebpfos::native_set::read(listPath);
    DIBuilder debug(module,true);auto *file=debug.createFile("checked_dispatch","compiler");
    ebpfos::DebugTypes sourceDebug(sourceTypes,debug,file,true),imageDebug(image,debug,file,true);
    struct Call {CallInst *instruction;unsigned prototype;};SmallVector<Call,32> calls;
    struct Reference {Use *use;Function *target;unsigned prototype;};SmallVector<Reference,32> references;
    for(auto &f:module)for(auto &i:instructions(f)) {
      if(auto *call=dyn_cast<CallInst>(&i);call && !call->isInlineAsm() && !function(call->getCalledOperand()) &&
          !ebpfos::cpuSelectionSource(*call) && !ebpfos::stockScalarHelperRead(*call))
        calls.push_back({call,prototypes.get(call)});
      for(auto &operand:i.operands())if(auto *target=function(operand);target && !target->isIntrinsic()) {
        if(auto *call=dyn_cast<CallBase>(&i);call && &operand==&call->getCalledOperandUse())continue;
        references.push_back({&operand,target,source.prototype(target)});
      }
    }
    // Registration metadata and native FUNC types are validated before any
    // rewrite. The standard native importer will validate them again when it
    // runs after this pass; it owns kfunc argument and result contracts.
    auto import=[&](StringRef name,FunctionType *physical,DISubroutineType *expected,unsigned sourcePrototype=0,
                    const ebpfos::CheckedDispatchABI *layout=nullptr)->Function * {
      auto declared=list.sources.find(name.str());
      if(declared==list.sources.end() || declared->second!=name || !list.entries.count(name.str()))return nullptr;
      auto ids=image.image.find(BTF_KIND_FUNC,name);if(ids.size()!=1)return nullptr;
      auto *native=image.image.type(ids[0]);
      std::set<std::pair<unsigned,DIType *>> matched;
      if(!expected || !image.describes(native->type,expected,matched,true,true))return nullptr;
      if(sourcePrototype) {
        auto *original=source.btf.type(sourcePrototype),*actual=image.image.type(native->type);
        if(!original || !actual || !layout || btf_vlen(actual)!=layout->nativeType()->getNumParams())return nullptr;
        unsigned count=layout->packed ? layout->pointers.size() : btf_vlen(original);
        for(unsigned i=0;i<count;++i) {
          unsigned index=layout->packed ? layout->pointers[i] : i;
          StringRef a=btf__name_by_offset(source.btf.data,btf_params(original)[index].name_off),
            b=btf__name_by_offset(image.image.data,btf_params(actual)[i].name_off);
          if((a.contains("__") || b.contains("__")) && a!=b)return nullptr;
        }
        if(layout->packed) {
          StringRef buffer=btf__name_by_offset(image.image.data,btf_params(actual)[count].name_off),
            size=btf__name_by_offset(image.image.data,btf_params(actual)[count+1].name_off);
          // Require the real memory/size contract, not our generator's
          // spelling. An ignored buffer or an ordinary scalar size would
          // bypass the usual stack-span/initialization checks.
          if(buffer.contains("__") || (!size.ends_with("__sz") && !size.ends_with("__szk")))return nullptr;
        }
      }
      auto *prior=module.getFunction(name);
      if(prior && (prior->getFunctionType()!=physical || prior->getCallingConv()!=CallingConv::C ||
          prior->isWeakForLinker() || prior->hasAvailableExternallyLinkage()))return nullptr;
      imageDebug.supported=true;
      auto *signature=dyn_cast_or_null<DISubroutineType>(imageDebug.get(native->type));
      if(!signature || !imageDebug.supported)return nullptr;
      auto *f=prior ? prior : Function::Create(physical,GlobalValue::ExternalLinkage,name,module);
      f->setSection(".ksyms");f->setDSOLocal(false);
      f->setSubprogram(debug.createFunction(file,name,name,file,0,signature,0,DINode::FlagPrototyped,DISubprogram::SPFlagZero));
      auto number=[&](unsigned n){return ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(module.getContext()),n));};
      f->setMetadata("ebpfos.native.entry",MDNode::get(module.getContext(),{
        MDString::get(module.getContext(),name),MDString::get(module.getContext(),name),number(ids[0]),number(native->type)}));
      return f;
    };
    auto exception=[&]()->Function * {
      auto ids=image.image.find(BTF_KIND_FUNC,"bpf_throw");if(ids.size()!=1)return nullptr;
      auto *native=image.image.type(ids[0]),*p=image.image.type(native->type);
      if(!p || !btf_is_func_proto(p) || p->type || btf_vlen(p)!=1)return nullptr;
      auto *arg=image.image.type(image.image.strip(btf_params(p)[0].type));
      if(!arg || !btf_is_int(arg) || arg->size!=8 || btf_int_bits(arg)!=64 || btf_int_encoding(arg))return nullptr;
      auto tags=image.image.storageDeclTags.find(ids[0]);bool registered=false;
      if(tags!=image.image.storageDeclTags.end())for(auto &tag:tags->second)
        registered |= !std::get<0>(tag) && std::get<1>(tag)==-1 && std::get<2>(tag)=="bpf_kfunc";
      if(!registered)return nullptr;
      auto *physical=FunctionType::get(Type::getVoidTy(module.getContext()),{Type::getInt64Ty(module.getContext())},false);
      auto *prior=module.getFunction("bpf_throw");
      if(prior && (prior->getFunctionType()!=physical || prior->getCallingConv()!=CallingConv::C ||
          prior->isWeakForLinker() || prior->hasAvailableExternallyLinkage()))return nullptr;
      imageDebug.supported=true;auto *signature=dyn_cast_or_null<DISubroutineType>(imageDebug.get(native->type));
      if(!signature || !imageDebug.supported)return nullptr;
      auto *f=prior ? prior : Function::Create(physical,GlobalValue::ExternalLinkage,"bpf_throw",module);
      if(!f->isDeclaration())f->deleteBody();
      f->setAttributes(f->getAttributes().removeFnAttributes(module.getContext()));
      f->setSection(".ksyms");f->setDSOLocal(false);
      f->setSubprogram(debug.createFunction(file,"bpf_throw","bpf_throw",file,0,signature,0,
        DINode::FlagPrototyped,DISubprogram::SPFlagZero));
      return f;
    };
    auto *integer=debug.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
    auto *referenceSignature=debug.createSubroutineType(debug.getOrCreateTypeArray({integer}));
    unsigned advanced=0,addresses=0;json::Array callRows,referenceRows;
    for(auto &[use,target,prototype]:references) {
      auto *instruction=dyn_cast<Instruction>(use->getUser());if(!instruction)continue;
      auto row=source.site(instruction);row["prototype"]=prototype;row["symbol"]=target->getName();
      auto name="__ebpfos_function_ref_"+target->getName().str();
      auto *getter=prototype ? import(name,FunctionType::get(Type::getInt64Ty(module.getContext()),false),referenceSignature) : nullptr;
      if(getter && target->getCallingConv()==CallingConv::C &&
         ebpfos::CheckedDispatch::replaceReference(*use,*getter)) {
        ++addresses;
        row["status"]="typed_function_reference";row["entry"]=getter->getName();
      } else row["status"]="unchanged";
      referenceRows.push_back(std::move(row));
    }
    for(auto &[old,prototype]:calls) {
      auto row=source.site(old);row["prototype"]=prototype;
      Function *entry=nullptr;
      auto safeName="__ebpfos_checked_status_p"+std::to_string(prototype);
      auto safeEntry=list.sources.find(safeName);
      bool status=safeEntry!=list.sources.end() && safeEntry->second==safeName && list.entries.count(safeName);
      ebpfos::CheckedDispatchABI layout(old->getFunctionType(),status);
      bool scalarContracts=false;
      auto *sourcePrototype=source.btf.type(prototype);
      bool complete=prototype && sourcePrototype && btf_is_func_proto(sourcePrototype) &&
        btf_vlen(sourcePrototype)==old->arg_size();
      if(complete && layout.packed)for(unsigned i:layout.scalars)
        scalarContracts |= StringRef(btf__name_by_offset(source.btf.data,btf_params(sourcePrototype)[i].name_off)).contains("__");
      if(complete && layout.valid && !scalarContracts) {
        sourceDebug.supported=true;
        auto *signature=dyn_cast_or_null<DISubroutineType>(sourceDebug.get(prototype));
        if(signature && sourceDebug.supported) {
          auto name=status ? safeName : "__ebpfos_checked_p"+std::to_string(prototype);
          entry=import(name,layout.nativeType(),layout.signature(signature,debug),prototype,&layout);
        }
      }
      if(entry && ebpfos::CheckedDispatch::replace(*old,*entry,status ? exception() : nullptr)) {
        ++advanced;row["status"]="checked_dispatch";row["entry"]=entry->getName();
      } else row["status"]="unchanged";
      callRows.push_back(std::move(row));
    }
    debug.finalize();
    return json::Object{{"advanced_calls",advanced},{"advanced_addresses",addresses},
      {"calls",std::move(callRows)},{"references",std::move(referenceRows)}};
  }
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    const char *source=std::getenv("EBPFOS_STATIC_CALL_BTF"),*image=std::getenv("EBPFOS_TYPE_BTF"),
      *list=std::getenv("EBPFOS_NATIVE_SET");
    if(!source || !image || !list)report_fatal_error("checked indirect calls need source BTF and P's matching-image native set");
    auto report=lower(module,source,image,list);
    if(const char *path=std::getenv("EBPFOS_CHECKED_INDIRECT_OUT")) {
      std::error_code error;raw_fd_ostream output(path,error);if(error)report_fatal_error("cannot write checked indirect report");
      output<<formatv("{0:2}\n",json::Value(std::move(report)));
    }
    return PreservedAnalyses::none();
  }
};

// The ordinary indirect-call pipeline also handles open calls once the native
// image provides typed entries. Historical/stock images have no such entries;
// leave their modules untouched, including debug metadata. Never turn a source
// prototype or an unregistered request file into a callable declaration.
struct RegisteredCheckedIndirectLower:PassInfoMixin<RegisteredCheckedIndirectLower> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &analyses) {
    const char *path=std::getenv("EBPFOS_NATIVE_SET");
    if(!path || !std::getenv("EBPFOS_STATIC_CALL_BTF") || !std::getenv("EBPFOS_TYPE_BTF"))
      return PreservedAnalyses::all();
    auto list=ebpfos::native_set::read(path);
    bool registered=false;
    for(auto &[source,native]:list.sources)
      if(source==native && list.entries.count(native) &&
         (StringRef(native).starts_with("__ebpfos_checked_p") ||
          StringRef(native).starts_with("__ebpfos_checked_status_p") ||
          StringRef(native).starts_with("__ebpfos_function_ref_")))registered=true;
    if(!registered)return PreservedAnalyses::all();
    return CheckedIndirectLower().run(module,analyses);
  }
};
