// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_debug_types.h"
#include "../btf_object_layout.h"
#include "global_storage_views.h"
#include "read_globals.h"
#include "static_data_identity.h"
#include "source_static_variables.h"
#include "encoded_storage_values.h"
#include "kernel_percpu_storage.h"
#include "cpu_instance_nulls.h"
#include "kernel_symbol_addresses.h"
#include "kernel_linker_arrays.h"
#include "flexible_storage_extent.h"
#include "kernel_storage_assembly.h"
#include "data_descriptions.h"
#include "../program_storage.h"
#include "../scalar_storage_expression.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/ValueMap.h"
#include "llvm/Support/JSON.h"

namespace ebpfos::native_set {
// Anonymous immutable byte strings have no C variable identity. LLVM's
// global unnamed-address promise permits their private constant storage.
// Named variables, mutable data and instruction-capture cells do not qualify.
inline bool anonymousKernelConstant(llvm::GlobalVariable &global) {
  using namespace llvm;
  if(!global.isConstant() || global.isExternallyInitialized() ||
      !global.hasGlobalUnnamedAddr() ||
      !global.hasInitializer())return false;
  auto *array=dyn_cast<ArrayType>(global.getValueType());
  if(!array || !array->getElementType()->isIntegerTy(8) ||
      (!isa<ConstantDataArray>(global.getInitializer()) &&
       !isa<ConstantAggregateZero>(global.getInitializer())))return false;
  SmallVector<DIGlobalVariableExpression *,2> source;
  ebpfos::sourceGlobalDebug(global,source);
  return llvm::all_of(source,[](auto *description) {
    return description->getVariable()->getName().empty() &&
        description->getExpression()->getNumElements()==0;
  });
}

// Publication cannot turn a Linux allocation into private program state.
// Follow executable operands and every live initializer, excluding debug
// witnesses. Unknown source assembly prevents proving that an allocation is
// dead. An unreferenced external declaration allocates no program memory;
// unresolved assembly still has to pass ordinary lowering and verification.
struct KernelStorageUses {
  llvm::SmallPtrSet<llvm::Constant *,32> live;
  bool opaque=false;
};
inline KernelStorageUses kernelStorageUses(llvm::Module &module) {
  using namespace llvm;
  KernelStorageUses uses;uses.opaque=!module.getModuleInlineAsm().empty();
  SmallVector<Constant *,32> pending;
  for(Function &function:module)for(Instruction &instruction:instructions(function)) {
    if(isa<DbgInfoIntrinsic>(instruction))continue;
    if(auto *call=dyn_cast<CallBase>(&instruction))
      if(auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand()))
        uses.opaque |= !kernelStorageAssemblyOperands(*call);
    for(Value *operand:instruction.operands())
      if(auto *constant=dyn_cast<Constant>(operand))pending.push_back(constant);
  }
  while(!pending.empty()) {
    auto *value=pending.pop_back_val();if(!uses.live.insert(value).second)continue;
    if(auto *alias=dyn_cast<GlobalAlias>(value))pending.push_back(alias->getAliasee());
    else if(auto *global=dyn_cast<GlobalVariable>(value)) {
      if(global->hasInitializer())pending.push_back(global->getInitializer());
    } else if(!isa<GlobalValue>(value))
      for(Value *operand:value->operands())
        if(auto *constant=dyn_cast<Constant>(operand))pending.push_back(constant);
  }
  return uses;
}
inline llvm::json::Array unboundKernelStorage(llvm::Module &module) {
  using namespace llvm;
  auto uses=kernelStorageUses(module);
  json::Array failures;
  for(GlobalVariable &global:module.globals()) {
    if(global.getSection()==".ksyms" || global.getSection()==".maps" ||
        anonymousKernelConstant(global) || ebpfos::isProgramStorage(global))continue;
    SmallVector<DIGlobalVariableExpression *,2> source;ebpfos::sourceGlobalDebug(global,source);
    if(!uses.live.contains(&global) &&
        (global.isDeclaration() || !uses.opaque || source.empty()))continue;
    failures.push_back(json::Object{{"symbol",global.getName().str()},
        {"status","live allocation is not bound to kernel storage"}});
  }
  return failures;
}

inline bool hasKernelStorageViews(const ebpfos::BTF &image) {
  if(!image.data)return false;
  for(unsigned id=1;id<btf__type_cnt(image.data);++id) {
    auto *variable=image.type(id);
    if(btf_is_var(variable) && globalStorageValue(image.data,variable->type))return true;
  }
  return false;
}

// BTF's flexible-array walk does not carry a static allocation's tail bound.
// Retain that bound in the compiler. Only constant, in-allocation direct
// accesses and whole-object checked calls/publications are supported here;
// unknown offsets keep the binding refused rather than relying on that walk.
inline bool flexibleKernelStorageUses(llvm::GlobalVariable &global,uint64_t bytes) {
  using namespace llvm;
  const DataLayout &layout=global.getParent()->getDataLayout();
  SmallVector<std::pair<Value *,int64_t>,16> pending{{&global,0}};
  std::set<std::pair<Value *,int64_t>> seen;
  auto within=[&](int64_t offset,Type *type) {
    if(offset<0 || !type->isSized())return false;
    auto size=layout.getTypeStoreSize(type);
    return !size.isScalable() && uint64_t(offset)<=bytes &&
        size.getFixedValue()<=bytes-uint64_t(offset);
  };
  while(!pending.empty()) {
    auto [value,offset]=pending.pop_back_val();
    if(!seen.insert({value,offset}).second)continue;
    for(User *user:value->users()) {
      if(isa<DbgInfoIntrinsic>(user))continue;
      if(auto *gep=dyn_cast<GEPOperator>(user)) {
        APInt delta(64,0);int64_t next;
        if(gep->getPointerOperand()!=value || !gep->accumulateConstantOffset(layout,delta) ||
            __builtin_add_overflow(offset,delta.getSExtValue(),&next) ||
            next<0 || uint64_t(next)>bytes)return false;
        pending.push_back({cast<Value>(user),next});continue;
      }
      if(auto *cast=dyn_cast<BitCastOperator>(user)) {
        if(!cast->getType()->isPointerTy())return false;
        pending.push_back({cast,offset});continue;
      }
      if(auto *load=dyn_cast<LoadInst>(user)) {
        if(load->getPointerOperand()!=value || !within(offset,load->getType()))return false;
      } else if(auto *atomic=dyn_cast<AtomicRMWInst>(user)) {
        if(atomic->getPointerOperand()!=value ||
            !within(offset,atomic->getValOperand()->getType()))return false;
      } else if(auto *atomic=dyn_cast<AtomicCmpXchgInst>(user)) {
        if(atomic->getPointerOperand()!=value ||
            !within(offset,atomic->getCompareOperand()->getType()))return false;
      } else if(auto *store=dyn_cast<StoreInst>(user)) {
        if(store->getPointerOperand()==value) {
          if(!within(offset,store->getValueOperand()->getType()))return false;
        } else if(store->getValueOperand()!=value || offset)return false;
      } else if(auto *call=dyn_cast<CallBase>(user)) {
        if(offset || call->getCalledOperand()==value)return false;
      } else if(isa<ICmpInst>(user)) {
        // Comparing a proven in-allocation address performs no access.
      } else if(!isa<ConstantAggregate>(user) && !isa<GlobalVariable>(user))return false;
    }
  }
  return true;
}

inline std::optional<StaticAllocation> flexibleKernelAllocation(llvm::GlobalVariable &global,
    ImageTypes &types,const StaticDataIdentities &locals,unsigned variable,unsigned value,
    bool *extended=nullptr) {
  std::optional<StaticAllocation> allocation;
  for(unsigned id=1;id<btf__type_cnt(types.image.data);++id) {
    auto *section=types.image.type(id);if(!btf_is_datasec(section))continue;
    for(unsigned j=0;j<btf_vlen(section);++j) {
      auto c=btf_var_secinfos(section)[j];if(c.type!=variable)continue;
      if(!flexibleStorageElement(types.image,value,c.size))return {};
      if(extended)*extended=true;
      if(allocation)return {};
      allocation=locals.namedAllocation(global.getName(),c.size);
      if(!allocation || types.image.name(id)!=allocation->section ||
          c.offset!=allocation->offset)return {};
    }
  }
  return allocation;
}

template<class StorageMatches>
bool matchesFlexibleKernelStorage(llvm::GlobalVariable &global,ImageTypes &types,
    const StaticDataIdentities &locals,unsigned variable,unsigned value,StorageMatches matches) {
  using namespace llvm;
  auto *physical=dyn_cast<StructType>(global.getValueType());
  if(!physical || !physical->isSized() || physical->containsScalableVectorType() ||
      physical->getNumElements()<2)return false;
  uint64_t bytes=types.layout.getTypeAllocSize(physical).getFixedValue();
  unsigned element=flexibleStorageElement(types.image,value,bytes);
  if(!element)return false;
  auto allocation=flexibleKernelAllocation(global,types,locals,variable,value);
  if(!allocation || allocation->bytes!=bytes)return false;
  auto *native=types.image.type(types.image.strip(value));
  unsigned last=physical->getNumElements()-1;
  auto *tail=dyn_cast<ArrayType>(physical->getElementType(last));
  auto *layout=types.layout.getStructLayout(physical);
  auto *elementType=types.image.type(types.image.strip(element));
  if(!tail || !tail->getNumElements() || layout->getElementOffset(last)!=native->size ||
      types.layout.getTypeAllocSize(tail).getFixedValue()!=bytes-native->size)return false;
  Type *leaf=tail->getElementType();
  if(!matches(leaf,element)) {
    // LLVM may represent a scalar tail initializer as bytes. That spelling
    // cannot establish the fields or pointer types of an aggregate element.
    if(!leaf->isIntegerTy(8) || (!btf_is_int(elementType) &&
        !btf_is_enum(elementType) && !btf_is_enum64(elementType)))return false;
    leaf=IntegerType::get(global.getContext(),elementType->size*8);
  }
  // Project only the proof shape back to the C flexible record. Executable
  // GEPs and the actual global allocation keep their original physical type.
  SmallVector<Type *,16> fields(physical->elements());
  fields.back()=ArrayType::get(leaf,0);
  auto *prefix=StructType::get(global.getContext(),fields,physical->isPacked());
  auto *prefixLayout=types.layout.getStructLayout(prefix);
  for(unsigned j=0;j<last;++j)
    if(layout->getElementOffset(j)!=prefixLayout->getElementOffset(j))return false;
  return matches(prefix,value);
}

// Binding storage is independent of its consumers. The original allocation,
// complete physical/source layout and lifetime must match; the ordinary
// verifier then checks every access, pointer store and native call. No loaded
// pointer becomes trusted or non-null through this representation rule.
template<class StorageMatches>
llvm::json::Array importTypedKernelGlobals(llvm::Module &module,ImageTypes &types,
    const char *imagePath,StorageMatches storageMatches) {
  using namespace llvm;
  // Recover a genuine matching-image scalar description for line-zero LLVM
  // storage placeholders before the ordinary source/layout comparison. This
  // consumes an allocated VAR; it cannot create one from physical bits.
  materializeImageDataDescriptions<DebugTypes>(module,types,storageMatches);
  bool cpuSources=llvm::any_of(module.globals(),[](auto &global) {
    return global.getSection().starts_with(".data..percpu");
  });
  if(cpuSources)x86_effects::bindCpuSymbols(module,imagePath);
  unsigned linkerArrays=lowerKernelLinkerArrays(module,types,imagePath,storageMatches);
  auto allocated=persistentGlobalVariables(types);
  SmallPtrSet<const btf_type *,16> afterInit;
  for(unsigned id=1;id<btf__type_cnt(types.image.data);++id) {
    auto *section=types.image.type(id);
    if(btf_is_datasec(section) && StringRef(types.image.name(id)).contains("ro_after_init"))
      for(unsigned i=0;i<btf_vlen(section);++i)
        afterInit.insert(types.image.type(btf_var_secinfos(section)[i].type));
  }
  StaticDataIdentities locals(imagePath);
  SourceStaticVariables sourceStatics(imagePath,locals);
  EncodedStorageValues encodedValues(imagePath,locals);
  SmallPtrSet<Function *,16> exceptional;
  json::Array rows;
  if(linkerArrays)rows.push_back(json::Object{{"status","bounded native linker arrays"},{"loops",linkerArrays}});
  for(auto &row:importKernelSymbolAddresses(module,types.image,imagePath,
      kernelStorageUses(module).opaque))rows.push_back(std::move(row));
  DIBuilder debug(module,true);
  auto *file=debug.createFile("typed-kernel-storage","/");
  DICompileUnit *storageUnit=nullptr;
  SmallPtrSet<DIGlobalVariableExpression *,16> removed;
  SmallVector<DIGlobalVariableExpression *,16> added;
  bool boundCpuOffsets=false;
  SmallPtrSet<GlobalVariable *,16> boundGlobals;
  ValueMap<GlobalVariable *,bool> inspected;
  auto bindGlobal=[&](GlobalVariable &global) {
    SmallVector<DIGlobalVariableExpression *,2> source;
    ebpfos::sourceGlobalDebug(global,source);
    if(source.empty() || global.use_empty() || global.getSection()==".ksyms" ||
        global.getSection().contains("percpu") || global.getSection()==".maps")return;
    if(!inspected.insert({&global,true}).second)return;
    std::string refusal;
    std::string symbol=global.getName().str();bool capture=false;
    if(auto *record=ebpfos::sourceGlobalMetadata(global,"ebpfos.runtime.capture")) {
      auto *name=record->getNumOperands()==2 ? dyn_cast<MDString>(record->getOperand(0)):nullptr;
      auto *ready=record->getNumOperands()==2 ? dyn_cast<MDString>(record->getOperand(1)):nullptr;
      StringRef group=name ? name->getString():StringRef();
      if(!name || !ready || ready->getString()!="bound" ||
          global.getName()!=(Twine("__ebpfos_captured_")+group).str() ||
          !group.consume_front("runtime_ptr_") || group.empty() ||
          (!global.getValueType()->isPointerTy() &&
           !global.getValueType()->isIntegerTy(64)))refusal="unproved runtime capture";
      else {symbol=group.str();capture=true;}
      if(capture)for(auto *user:global.users()) {
        if(isa<DbgInfoIntrinsic>(user))continue;
        auto *load=dyn_cast<LoadInst>(user);
        if(!load || load->getPointerOperand()!=&global || load->isAtomic() ||
            load->getType()!=global.getValueType()) {
          refusal="runtime capture has non-read uses";break;
        }
      }
    }
    unsigned id=0,value=0,storage=0;
    std::optional<EncodedStorageValues::Proof> encoded;
    std::string sourceSymbol=global.getName().str();bool renamed=false;
    auto ids=types.image.find(BTF_KIND_VAR,symbol);
    if(ids.empty() && !capture && refusal.empty())
      if(auto native=sourceStatics.find(global);native && !module.getNamedValue(*native)) {
        symbol=*native;ids=types.image.find(BTF_KIND_VAR,symbol);renamed=!ids.empty();
      }
    if(!refusal.empty()) {}
    else if(global.getAddressSpace() || global.isThreadLocal())refusal="non-kernel address space";
    else if(ids.size()!=1)refusal="missing or ambiguous image VAR";
    else {
      id=ids.front();auto *variable=types.image.type(id);storage=variable->type;
      value=globalStorageValue(types.image.data,storage);if(!value)value=storage;
      if(!capture)encoded=encodedValues.prove(global,symbol,types,id,value);
      auto bytes=btf__resolve_size(types.image.data,value);
      bool flexible=bytes>0 && matchesFlexibleKernelStorage(global,types,locals,id,value,storageMatches);
      bool extended=false;
      auto tail=bytes>0 ? flexibleKernelAllocation(global,types,locals,id,value,&extended) : std::nullopt;
      if(!allocated.count(variable) || bytes<=0 ||
          btf_var(variable)->linkage==BTF_VAR_GLOBAL_EXTERN)refusal="no persistent allocation";
      else if(capture && !afterInit.contains(variable) &&
          !locals.readonlyAfterInit(symbol,bytes))refusal="runtime capture is not immutable after boot";
      else if(capture && module.getNamedValue(symbol))refusal="runtime capture has a second source allocation";
      else if(btf_var(variable)->linkage==BTF_VAR_STATIC &&
          !locals.contains(symbol,bytes) && !flexible)refusal="ambiguous static allocation";
      else if(types.declarationTags.count(id) && !encoded)refusal="uncomposed variable contract";
      else if(extended && !tail)refusal="unproved flexible allocation identity";
      else if(!encoded && !storageMatches(global.getValueType(),value) && !flexible)refusal="physical layout mismatch";
      else if(tail && !flexibleKernelStorageUses(global,tail->bytes))refusal="unproved flexible allocation access";
      else if(!encoded)for(auto *description:source) {
        auto *type=description->getVariable()->getType();
        auto *native=types.image.type(types.image.strip(value));
        std::vector<StorageValueOperation> expression;
        for(auto op:description->getExpression()->expr_ops())
          expression.push_back({op.getOp(),op.getNumArgs()?op.getArg(0):0});
        bool identity=global.getValueType()->isIntegerTy() &&
            identityScalarStorage(expression,bytes);
        if((description->getExpression()->getNumElements() && !identity) ||
            !description->getVariable()->getAnnotations().empty() ||
            !objectParameterLayout(types,value,type,btf_is_ptr(native))) {
          refusal="source layout mismatch";break;
        }
      }
    }
    DIType *view=nullptr;
    if(refusal.empty() && storage!=value) {
      DebugTypes descriptions(types,debug,file,true);
      view=dyn_cast_or_null<DIType>(descriptions.get(storage));
      if(!view || !descriptions.supported)refusal="unsupported storage description";
    }
    Type *physicalStorage=global.getValueType();
    if(refusal.empty() && encoded) {
      if(!view)refusal="encoded value lacks physical storage description";
      else {
        physicalStorage=encodedValues.materialize(global,*encoded,types,exceptional);
        if(!physicalStorage)refusal="encoded value lacks checked failure exit";
      }
    }
    if(!refusal.empty()) {
      rows.push_back(json::Object{{"symbol",global.getName().str()},{"status",refusal}});return;
    }
    GlobalVariable *bound=&global;
    if(view) {
      if(encoded) {
        SmallVector<Metadata *,4> witness(source.begin(),source.end());
        global.setMetadata("ebpfos.source.encoded.value",MDNode::get(module.getContext(),witness));
      }
      for(auto *old:source)removed.insert(old);
      auto *old=source.front()->getVariable();
      if(!storageUnit)storageUnit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,
          "matching-image storage representation",true,"",0);
      auto *next=debug.createGlobalVariableExpression(storageUnit,symbol,
          symbol,old->getFile(),old->getLine(),view,false,false,
          debug.createExpression(),nullptr,nullptr,global.getAlign().valueOrOne().value()*8);
      global.eraseMetadata(LLVMContext::MD_dbg);global.addDebugInfo(next);added.push_back(next);
      // The wrapper's only field starts at zero and has the original extent.
      // Opaque-pointer users, source GEPs and executable operands retain the
      // same address. The declaration now carries its actual storage form.
      auto *shape=StructType::get(module.getContext(),ArrayRef<Type *>{physicalStorage},false);
      auto *replacement=new GlobalVariable(module,shape,global.isConstant(),
          GlobalValue::ExternalLinkage,nullptr,"");
      replacement->copyAttributesFrom(&global);
      SmallVector<std::pair<unsigned,MDNode *>,8> metadata;global.getAllMetadata(metadata);
      for(auto [kind,node]:metadata)replacement->setMetadata(kind,node);
      replacement->takeName(&global);global.replaceAllUsesWith(replacement);
      global.eraseFromParent();bound=replacement;
    }
    // The running kernel owns initialization and storage. This is a reference
    // to that original symbol, never a private initializer or map allocation.
    bound->setInitializer(nullptr);bound->setLinkage(GlobalValue::ExternalLinkage);
    if(capture || renamed)bound->setName(symbol);
    bound->setSection(".ksyms");bound->setDSOLocal(false);
    bound->setVisibility(GlobalValue::DefaultVisibility);
    bound->setComdat(nullptr);bound->setUnnamedAddr(GlobalValue::UnnamedAddr::None);
    boundCpuOffsets |= !capture && symbol=="__per_cpu_offset";
    boundGlobals.insert(bound);
    rows.push_back(json::Object{{"symbol",bound->getName().str()},{"status","typed kernel symbol"},
        {"var",id},{"storage",storage},{"value",value},{"storage_view",storage!=value}});
    if(renamed)rows.back().getAsObject()->insert({"source_symbol",sourceSymbol});
    if(encoded) {
      auto *row=rows.back().getAsObject();row->insert({"encoded_value",true});
      row->insert({"checked_loads",encoded->sourceBits<encoded->storageBits ? unsigned(encoded->loads.size()):0});
      row->insert({"widened_stores",encoded->sourceBits<encoded->storageBits ? unsigned(encoded->stores.size()):0});
    }
  };
  for(GlobalVariable &global:make_early_inc_range(module.globals()))bindGlobal(global);
  // Binding a definition can make a linker span available. Its lowering may
  // introduce further declarations, which need these same storage checks.
  // Each successful lowering consumes a source pointer induction and creates
  // only a scalar index, so this work finishes without an iteration cap.
  // Already-inspected refusals are not promoted or counted again. ValueMap
  // follows replacement/deletion when a storage view replaces a global.
  while(unsigned linked=lowerKernelLinkerArrays(module,types,imagePath,storageMatches)) {
    rows.push_back(json::Object{{"status","bounded native linker arrays"},{"loops",linked}});
    for(GlobalVariable &global:make_early_inc_range(module.globals()))bindGlobal(global);
  }
  if(!exceptional.empty())component_link::invalidateFailureEffects(module,exceptional);
  debug.finalize();
  if(!removed.empty())if(auto *units=module.getNamedMetadata("llvm.dbg.cu")) {
    for(auto *node:units->operands()) {
      auto *unit=cast<DICompileUnit>(node);SmallVector<Metadata *,16> retained;
      for(auto *value:unit->getGlobalVariables())if(!removed.contains(value))retained.push_back(value);
      if(unit==storageUnit)for(auto *value:added)
        if(!is_contained(retained,value))retained.push_back(value);
      unit->replaceGlobalVariables(MDTuple::get(module.getContext(),retained));
    }
  }
  if(cpuSources || boundCpuOffsets) {
    bool immutableOffsets=false;
    auto ids=types.image.find(BTF_KIND_VAR,"__per_cpu_offset");
    if(ids.size()==1) {
      auto *variable=types.image.type(ids.front());
      auto bytes=btf__resolve_size(types.image.data,variable->type);
      immutableOffsets=afterInit.contains(variable) ||
          (bytes>0 && locals.readonlyAfterInit("__per_cpu_offset",bytes));
    }
    unsigned selections=selectKernelCpuInstances(module,boundCpuOffsets && immutableOffsets,
        types.image,boundGlobals);
    unsigned templates=x86_effects::exposeCpuTemplateAddresses(module);
    if(selections || templates)rows.push_back(json::Object{
        {"status","original per-CPU storage"},{"selected_instances",selections},
        {"template_addresses",templates}});
  }
  // Retained units may already contain bound storage and checked producers.
  // Recheck the offset array against its actual persistent image allocation
  // before reusing a producer for an integer-spelled source NULL test.
  if(auto *offsets=module.getGlobalVariable("__per_cpu_offset",true);
      offsets && offsets->getSection()==".ksyms" && !offsets->hasInitializer() &&
      !offsets->getAddressSpace() && !offsets->isThreadLocal()) {
    auto ids=types.image.find(BTF_KIND_VAR,"__per_cpu_offset");
    if(ids.size()==1) {
      auto *variable=types.image.type(ids.front());
      unsigned storage=variable->type,value=globalStorageValue(types.image.data,storage);
      if(!value)value=storage;
      auto *array=types.image.type(types.image.strip(value));
      auto bytes=btf__resolve_size(types.image.data,storage);
      SmallVector<DIGlobalVariableExpression *,2> source;ebpfos::sourceGlobalDebug(*offsets,source);
      bool matches=!source.empty();
      for(auto *description:source)
        matches &= description->getExpression()->getNumElements()==0 &&
            ebpfos::objectParameterLayout(types,storage,description->getVariable()->getType());
      if(allocated.contains(variable) && !types.declarationTags.count(ids.front()) &&
          array && btf_is_array(array) && bytes>0 && matches &&
          storageMatches(offsets->getValueType(),storage) &&
          (afterInit.contains(variable) || locals.readonlyAfterInit("__per_cpu_offset",bytes))) {
        unsigned comparisons=reuseCpuInstanceNullComparisons(module,types.image,*offsets,btf_array(array)->nelems);
        if(comparisons)rows.push_back(json::Object{{"status","original CPU instance NULL comparisons"},
            {"comparisons",comparisons}});
      }
    }
  }
  // Native allocations own their original initializers. A source-only cycle
  // left behind by binding one must not become a private Linux object in the
  // BPF ELF. Retain its compiler evidence, while following every executable
  // operand and the initializer graph of every still-live allocation.
  auto uses=kernelStorageUses(module);
  if(!uses.opaque) {
    for(GlobalVariable &global:module.globals()) {
      SmallVector<DIGlobalVariableExpression *,2> source;ebpfos::sourceGlobalDebug(global,source);
      if(source.empty() || uses.live.contains(&global) || !global.hasInitializer() ||
          global.hasAvailableExternallyLinkage() ||
          global.getSection()==".maps" || global.getSection()==".ksyms" ||
          !ebpfos::initializerWitnessEligible(global))continue;
      ebpfos::recordInitializerWitness(global,false);
      global.setLinkage(GlobalValue::AvailableExternallyLinkage);
      if(!source.empty()) {
        SmallVector<Metadata *,2> retained(source.begin(),source.end());
        global.setMetadata("ebpfos.source.global.debug",MDNode::get(module.getContext(),retained));
        global.eraseMetadata(LLVMContext::MD_dbg);
      }
      rows.push_back(json::Object{{"symbol",global.getName().str()},{"status","source initializer only"}});
    }
  }
  return rows;
}
} // namespace ebpfos::native_set
