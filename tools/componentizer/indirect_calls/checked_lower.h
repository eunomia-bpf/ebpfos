// SPDX-License-Identifier: GPL-2.0-only
// Included after Analysis. This pass requires P's matching-image definitions;
// a prototype never supplies a closed target set or a memory capability.
#include "checked_requests.h"
#include "../component_link/exception_paths.h"

// The image registry can retain both an original body and its ABI adapter.
// Checked dispatch consumes only its own explicit source bindings; choosing
// an ordinary call's adapter remains the native importer's separate task.
inline bool checkedEntryName(StringRef name) {
  return name.starts_with("__ebpfos_checked_p") ||
    ebpfos::checkedStatusEntry(name) ||
    name.starts_with("__ebpfos_function_ref_");
}
inline bool checkedEntryFlags(StringRef name,StringRef declaration) {
  if(!ebpfos::checkedDestructiveEntry(name))return true;
  SmallVector<StringRef> flags;bool required=false;declaration.split(flags,'|');
  for(auto flag:flags) {
    flag=flag.trim();required |= flag=="KF_DESTRUCTIVE";
    if(flag!="0" && flag!="KF_RET_NULL" && flag!="KF_DESTRUCTIVE")return false;
  }
  return required;
}
inline ebpfos::native_set::List checkedRegistrations(const char *path) {
  auto list=ebpfos::native_set::read(path,false);
  for(auto &row:list.directives) {
    if(row.arguments.size()<2 || !checkedEntryName(row.arguments[0]) ||
       (row.macro!="NATIVE_FUNCTION" && row.macro!="NATIVE_INLINE_FUNCTION" &&
        row.macro!="NATIVE_STATIC_CALL" && row.macro!="NATIVE_ALIAS"))continue;
    auto inserted=list.sources.emplace(row.arguments[0],row.arguments[1]);
    if(!inserted.second && inserted.first->second!=row.arguments[1])
      report_fatal_error("ambiguous checked entry source binding");
  }
  for(auto &[source,native]:list.sources)if(!list.entries.count(native))
    report_fatal_error("checked entry source has no registered native symbol");
  return list;
}
struct CheckedIndirectLower:PassInfoMixin<CheckedIndirectLower> {
  json::Object lower(Module &module,const char *sourcePath,const char *imagePath,const char *listPath) {
    Analysis source(module,sourcePath,false);
    ebpfos::ImageTypes sourceTypes(sourcePath,module.getDataLayout()),image(imagePath,module.getDataLayout());
    auto list=checkedRegistrations(listPath);
    DIBuilder debug(module,true);auto *file=debug.createFile("checked_dispatch","compiler");
    ebpfos::DebugTypes sourceDebug(sourceTypes,debug,file,true),imageDebug(image,debug,file,true);
    // An integer-returning getter carries no target prototype in its public
    // ABI. Re-check the original symbol against the complete source graph;
    // declaration-only forward pointees cannot establish that correspondence.
    ebpfos::DebugTypes referenceDebug(sourceTypes,debug,file,false);
    CheckedIndirectSites sites(source);auto &calls=sites.calls;auto &references=sites.references;
    auto callbackReachable=component_link::exceptionCallbackClosure(module);
    bool unwinder=component_link::hasStockExceptionUnwinder(imagePath);
    unsigned terminal=component_link::terminalTrapDescriptor(module,image.image);
    // Registration metadata and native FUNC types are validated before any
    // rewrite. The standard native importer will validate them again when it
    // runs after this pass; it owns kfunc argument and result contracts.
    auto import=[&](StringRef name,FunctionType *physical,DISubroutineType *expected,unsigned sourcePrototype=0,
                    const ebpfos::CheckedDispatchABI *layout=nullptr)->Function * {
      auto declared=list.sources.find(name.str());
      if(declared==list.sources.end() || declared->second!=name || !list.entries.count(name.str()))return nullptr;
      // The new guard may admit destructive targets only behind an entry
      // carrying the existing verifier privilege requirement. A symbol name
      // or matching prototype cannot stand in for that registration flag.
      if(!checkedEntryFlags(name,list.entries.at(name.str()).arguments.back()))return nullptr;
      auto ids=image.image.find(BTF_KIND_FUNC,name);if(ids.size()!=1)return nullptr;
      auto *native=image.image.type(ids[0]);
      std::set<std::pair<unsigned,DIType *>> matched;
      if(!expected || !image.describes(native->type,expected,matched,true,true))return nullptr;
      if(sourcePrototype) {
        auto *original=source.btf.type(sourcePrototype),*actual=image.image.type(native->type);
        if(!original || !actual || !layout || btf_vlen(actual)!=layout->nativeType()->getNumParams())return nullptr;
        ebpfos::CheckedSourceABI sourceABI(source.btf,layout->source,sourcePrototype,module.getTargetTriple());
        if(!sourceABI.valid)return nullptr;
        unsigned count=layout->packed ? layout->pointers.size() : layout->source->getNumParams();
        for(unsigned i=0;i<count;++i) {
          unsigned index=layout->packed ? layout->pointers[i] : i;
          std::string sourceName=sourceABI.name(sourcePrototype,index);
          StringRef a=sourceName,b=btf__name_by_offset(image.image.data,btf_params(actual)[i].name_off);
          if((a.contains("__") || b.contains("__")) && a!=b)return nullptr;
        }
        if(layout->packed) {
          StringRef buffer=btf__name_by_offset(image.image.data,btf_params(actual)[count].name_off);
          // The complete record graph above supplies a fixed span. Other
          // packets need a real memory/size contract: an ignored buffer or
          // an ordinary scalar size would bypass stack initialization checks.
          if(buffer.contains("__"))return nullptr;
          if(!layout->fixed) {
            StringRef size=btf__name_by_offset(image.image.data,btf_params(actual)[count+1].name_off);
            if(!size.ends_with("__sz") && !size.ends_with("__szk"))return nullptr;
          }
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
          prior->hasLocalLinkage() || prior->isWeakForLinker() || prior->hasAvailableExternallyLinkage()))return nullptr;
      imageDebug.supported=true;auto *signature=dyn_cast_or_null<DISubroutineType>(imageDebug.get(native->type));
      if(!signature || !imageDebug.supported)return nullptr;
      auto *f=prior ? prior : Function::Create(physical,GlobalValue::ExternalLinkage,"bpf_throw",module);
      if(!f->isDeclaration())f->deleteBody();
      f->setAttributes(f->getAttributes().removeFnAttributes(module.getContext()));
      // The linked kernel's definition can be hidden and dso_local. This is
      // now an external stock kfunc declaration, not that executable body.
      f->setVisibility(GlobalValue::DefaultVisibility);
      f->setSection(".ksyms");f->setDSOLocal(false);
      f->setSubprogram(debug.createFunction(file,"bpf_throw","bpf_throw",file,0,signature,0,
        DINode::FlagPrototyped,DISubprogram::SPFlagZero));
      return f;
    };
    auto *integer=debug.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
    auto *referenceSignature=debug.createSubroutineType(debug.getOrCreateTypeArray({integer}));
    unsigned advanced=0,addresses=0;json::Array callRows,referenceRows;
    SmallPtrSet<Function *,16> failureOwners;
    std::map<std::pair<unsigned,unsigned>,std::vector<std::string>> compatibleEntries;
    auto safeEntries=[&](unsigned prototype,unsigned mask=0)->const std::vector<std::string> & {
      auto key=std::make_pair(prototype,mask);
      auto found=compatibleEntries.find(key);if(found!=compatibleEntries.end())return found->second;
      std::vector<std::string> names;std::string exact="__ebpfos_checked_status_p"+std::to_string(prototype);
      if(mask)exact+="_null"+std::to_string(mask);
      std::string privileged="__ebpfos_checked_destructive_status_p"+std::to_string(prototype);
      if(mask)privileged+="_null"+std::to_string(mask);
      auto extended=list.sources.find(privileged);
      if(extended!=list.sources.end() && extended->second==privileged && list.entries.count(privileged))names.push_back(privileged);
      auto original=list.sources.find(exact);
      if(original!=list.sources.end() && original->second==exact && list.entries.count(exact))names.push_back(exact);
      for(auto &[sourceName,nativeName]:list.sources) {
        StringRef suffix=sourceName;unsigned other=0;
        if(sourceName==exact || sourceName==privileged || sourceName!=nativeName || !list.entries.count(nativeName))continue;
        if(!suffix.consume_front("__ebpfos_checked_status_p") &&
           !suffix.consume_front("__ebpfos_checked_destructive_status_p"))continue;
        if(ebpfos::CheckedDispatch::entryNullMask(sourceName)!=mask)continue;
        if(mask)suffix=suffix.take_front(suffix.find("_null"));
        if(suffix.getAsInteger(10,other) ||
           !CheckedPrototypeValues::samePrototype(source,prototype,other))continue;
        names.push_back(sourceName);
      }
      return compatibleEntries.emplace(key,std::move(names)).first->second;
    };
    auto referenceGetter=[&](Function *target,unsigned prototype,json::Object &row)->Function * {
      row["prototype"]=prototype;row["symbol"]=target->getName();
      auto name="__ebpfos_function_ref_"+target->getName().str();
      bool compatible=prototype && ebpfos::CheckedDispatch::nativeABI(*target,sourceTypes,prototype);
      std::string reason=compatible ? "native_reference_prototype" : "source_reference_abi";
      auto originals=image.image.find(BTF_KIND_FUNC,target->getName());
      if(compatible && originals.size()==1) {
        referenceDebug.supported=true;
        auto *signature=dyn_cast_or_null<DISubroutineType>(referenceDebug.get(prototype));
        std::set<std::pair<unsigned,DIType *>> matched;
        compatible=signature && referenceDebug.supported &&
          image.describes(image.image.type(originals[0])->type,signature,matched,true,true);
        if(signature && !compatible) {
          row["source_graph_supported"]=referenceDebug.supported;
          if(auto mismatch=image.describeMismatch(image.image.type(originals[0])->type,signature,true,true)) {
            auto *type=image.image.type(mismatch->type);auto *description=mismatch->description;
            row["native_mismatch_type"]=type ? image.image.name(mismatch->type):"void";
            row["native_mismatch_bytes"]=type ? btf__resolve_size(image.image.data,mismatch->type):0;
            row["source_mismatch_type"]=description ? description->getName():"void";
            row["source_mismatch_bits"]=description ? int64_t(description->getSizeInBits()):0;
          }
        }
        auto *expected=sourceTypes.image.type(prototype);
        auto *actual=image.image.type(image.image.type(originals[0])->type);
        if(compatible)for(unsigned i=0;i<btf_vlen(expected);++i) {
          StringRef a=btf__name_by_offset(sourceTypes.image.data,btf_params(expected)[i].name_off);
          StringRef b=btf__name_by_offset(image.image.data,btf_params(actual)[i].name_off);
          if((a.contains("__") || b.contains("__")) && a!=b)compatible=false;
        }
      } else compatible=false;
      auto *getter=compatible ? import(name,FunctionType::get(Type::getInt64Ty(module.getContext()),false),referenceSignature) : nullptr;
      if(!getter || target->getCallingConv()!=CallingConv::C)
        row["reason"]=compatible ? "reference_getter_unavailable" : reason;
      return target->getCallingConv()==CallingConv::C ? getter : nullptr;
    };
    for(auto &[use,target,prototype]:references) {
      auto *instruction=dyn_cast<Instruction>(use->getUser());if(!instruction)continue;
      auto row=source.site(instruction);auto *getter=referenceGetter(target,prototype,row);
      if(getter && ebpfos::CheckedDispatch::replaceReference(*use,*getter)) {
        ++addresses;row["status"]="typed_function_reference";row["entry"]=getter->getName();
      } else row["status"]="unchanged";
      referenceRows.push_back(std::move(row));
    }
    json::Array encodedRows;unsigned encodedAddresses=0;
    for(auto &reference:sites.encodedReferences) {
      auto *instruction=cast<Instruction>(reference.use->getUser());
      auto row=source.site(instruction);json::Array symbols;
      std::map<Function *,Function *> getters;
      for(auto *target:reference.targets) {
        json::Object symbol;auto *getter=referenceGetter(target,source.prototype(target),symbol);
        if(getter) {getters[target]=getter;symbol["entry"]=getter->getName();}
        symbols.push_back(std::move(symbol));
      }
      bool replaced=reference.replace(getters);encodedAddresses+=replaced;
      row["status"]=replaced ? "typed_encoded_function_reference" : "unchanged";
      row["symbols"]=std::move(symbols);encodedRows.push_back(std::move(row));
    }
    for(auto &[old,prototype]:calls) {
      auto row=source.site(old);row["prototype"]=prototype;
      if(auto found=sites.unionPrototypes.find(old);!prototype && found!=sites.unionPrototypes.end()) {
        SmallVector<Function *,2> entries;json::Array prototypes,names;
        ebpfos::CheckedDispatchABI layout(old->getFunctionType(),true);
        for(unsigned alternative:found->second) {
          Function *entry=nullptr;auto *p=source.btf.type(alternative);
          ebpfos::CheckedSourceABI sourceABI(source.btf,old->getFunctionType(),alternative,module.getTargetTriple());
          bool complete=layout.valid && sourceABI.valid;
          if(complete)for(unsigned i:layout.scalars)
            complete &= sourceABI.name(alternative,i).find("__")==std::string::npos;
          sourceDebug.supported=true;
          auto *signature=complete ? dyn_cast_or_null<DISubroutineType>(sourceDebug.get(alternative)) : nullptr;
          if(signature && sourceDebug.supported) {
            auto *flattened=sourceABI.signature(signature,debug);
            auto *expected=flattened ? layout.signature(flattened,debug) : nullptr;
            for(auto &name:safeEntries(alternative))
              if((entry=import(name,layout.nativeType(),expected,alternative,&layout)))break;
          }
          if(!entry){entries.clear();break;}
          entries.push_back(entry);prototypes.push_back(alternative);names.push_back(entry->getName());
        }
        auto *owner=old->getFunction();
        unsigned trap=terminal && (!unwinder || callbackReachable.contains(owner)) ? terminal : 0;
        if(!entries.empty() && ebpfos::CheckedDispatch::replaceAlternatives(*old,entries,
             trap ? nullptr : exception(),trap)) {
          ++advanced;row["status"]="checked_union_dispatch";row["prototypes"]=std::move(prototypes);
          row["entries"]=std::move(names);row["failure_exit"]=trap ? "terminal_instruction" : "stock_exception";
          failureOwners.insert(owner);
        } else row["status"]="unchanged";
        callRows.push_back(std::move(row));continue;
      }
      Function *entry=nullptr;
      unsigned mask=ebpfos::CheckedDispatch::literalNullMask(*old,true);
      if(mask && !ebpfos::CheckedDispatch::canReplace(*old,true,mask))mask=0;
      auto &safeNames=safeEntries(prototype,mask);
      bool status=!safeNames.empty();
      ebpfos::CheckedDispatchABI layout(old->getFunctionType(),status,mask);
      bool scalarContracts=false;
      auto *sourcePrototype=source.btf.type(prototype);
      ebpfos::CheckedSourceABI sourceABI(source.btf,old->getFunctionType(),prototype,module.getTargetTriple());
      bool complete=prototype && sourceABI.valid;
      complete &= ebpfos::CheckedDispatch::nullProjectionSupported(sourceTypes,old->getFunctionType(),prototype,mask);
      if(complete && layout.packed)for(unsigned i:layout.scalars)
        scalarContracts |= sourceABI.name(prototype,i).find("__")!=std::string::npos;
      if(complete && layout.valid && !scalarContracts) {
        sourceDebug.supported=true;
        auto *signature=dyn_cast_or_null<DISubroutineType>(sourceDebug.get(prototype));
        if(signature && sourceDebug.supported) {
          auto *flattened=sourceABI.signature(signature,debug);
          auto *expected=flattened ? layout.signature(flattened,debug) : nullptr;
          if(status) {
            // Equivalent source BTF IDs do not require duplicate providers.
            // Full source graphs/contracts were checked above; every actual
            // image signature and pointer/packet contract is still imported.
            for(auto &name:safeNames)
              if((entry=import(name,layout.nativeType(),expected,prototype,&layout)))break;
          } else entry=import("__ebpfos_checked_p"+std::to_string(prototype),layout.nativeType(),expected,prototype,&layout);
        }
      }
      auto *owner=old->getFunction();
      unsigned trap=status && terminal && (!unwinder || callbackReachable.contains(old->getFunction())) ? terminal : 0;
      if(entry && ebpfos::CheckedDispatch::replace(*old,*entry,status && !trap ? exception() : nullptr,trap)) {
        ++advanced;row["status"]="checked_dispatch";row["entry"]=entry->getName();
        if(status) {row["failure_exit"]=trap ? "terminal_instruction" : "stock_exception";failureOwners.insert(owner);}
      } else row["status"]="unchanged";
      callRows.push_back(std::move(row));
    }
    component_link::invalidateFailureEffects(module,failureOwners);
    debug.finalize();
    return json::Object{{"advanced_calls",advanced},{"advanced_addresses",addresses},
      {"calls",std::move(callRows)},{"references",std::move(referenceRows)},
      {"advanced_encoded_addresses",encodedAddresses},{"encoded_references",std::move(encodedRows)}};
  }
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    if(ebpfos::scope::usesCallx(module))return PreservedAnalyses::all();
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
    if(ebpfos::scope::usesCallx(module)) {
      if(const char *path=std::getenv("EBPFOS_CHECKED_REQUESTS_OUT")) {
        std::error_code error;raw_fd_ostream output(path,error);
        if(error)report_fatal_error("cannot write callx request report");
        output<<json::Value(json::Object{{"mode","callx"},{"target_enumeration",false},
          {"dispatch",json::Array{}},{"references",json::Array{}}})<<'\n';
      }
      return PreservedAnalyses::all();
    }
    if(std::getenv("EBPFOS_CHECKED_REQUESTS_OUT"))CheckedIndirectRequests().run(module,analyses);
    const char *path=std::getenv("EBPFOS_NATIVE_SET");
    if(!path || !std::getenv("EBPFOS_STATIC_CALL_BTF") || !std::getenv("EBPFOS_TYPE_BTF"))
      return PreservedAnalyses::all();
    auto list=checkedRegistrations(path);
    bool registered=false;
    for(auto &[source,native]:list.sources)
      if(source==native && list.entries.count(native) &&
         checkedEntryName(native))registered=true;
    if(!registered)return PreservedAnalyses::all();
    return CheckedIndirectLower().run(module,analyses);
  }
};
