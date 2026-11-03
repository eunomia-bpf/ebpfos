// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_debug_types.h"
#include "../btf_object_layout.h"
#include "global_storage_views.h"
#include "read_globals.h"
#include "static_data_identity.h"
#include "source_static_variables.h"
#include "encoded_storage_values.h"
#include "constant_local_initializers.h"
#include "kernel_percpu_storage.h"
#include "kernel_symbol_addresses.h"
#include "kernel_linker_arrays.h"
#include "scalar_linker_aliases.h"
#include "flexible_storage_extent.h"
#include "kernel_storage_assembly.h"
#include "data_descriptions.h"
#include "../program_storage.h"
#include "../side_storage.h"
#include "program_string_storage.h"
#include "../scalar_storage_expression.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/ValueMap.h"
#include "llvm/Support/JSON.h"

namespace ebpfos::native_set {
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
// Pointer equality observes the allocation address, not any stored field or
// callback signature. Keep the physical extent and unique native allocation
// checks below; permit this observation only when every executable use is an
// equality comparison of the base pointer. Loads, escapes, offsets and opaque
// assembly retain the complete source layout requirement.
inline bool kernelGlobalEqualityOnly(llvm::GlobalVariable &global) {
  using namespace llvm;
  bool compared=false;
  for(User *user:global.users()) {
    if(isa<DbgInfoIntrinsic>(user))continue;
    auto *compare=dyn_cast<ICmpInst>(user);
    if(!compare || !compare->isEquality() ||
        !compare->getOperand(0)->getType()->isPointerTy() ||
        compare->getOperand(0)->getType()->getPointerAddressSpace())return false;
    compared=true;
  }
  return compared;
}

// A pointer join retains one allocation only when every incoming address is
// a constant displacement from that same object. Cache intervals rather than
// enumerating paths; checking both endpoints covers every possible displacement.
inline std::optional<std::pair<int64_t,int64_t>> flexibleKernelStorageRange(
    llvm::Value *value,llvm::GlobalVariable &global,uint64_t bytes,
    llvm::DenseMap<llvm::Value *,std::pair<int64_t,int64_t>> &known,
    llvm::SmallPtrSetImpl<llvm::Value *> &active) {
  using namespace llvm;
  if(value==&global)return std::pair<int64_t,int64_t>{0,0};
  if(auto found=known.find(value);found!=known.end())return found->second;
  if(!active.insert(value).second)return {};
  struct Remove {SmallPtrSetImpl<Value *> &set;Value *value;~Remove(){set.erase(value);}} remove{active,value};
  using Range=std::pair<int64_t,int64_t>;
  std::optional<Range> range;
  auto merge=[&](Value *incoming) {
    auto part=flexibleKernelStorageRange(incoming,global,bytes,known,active);
    if(!part)return false;
    if(!range)range=part;
    else {range->first=std::min(range->first,part->first);range->second=std::max(range->second,part->second);}
    return true;
  };
  if(auto *gep=dyn_cast<GEPOperator>(value)) {
    auto base=flexibleKernelStorageRange(gep->getPointerOperand(),global,bytes,known,active);
    APInt delta(64,0);int64_t first,last;
    if(!base || !gep->accumulateConstantOffset(global.getParent()->getDataLayout(),delta) ||
        __builtin_add_overflow(base->first,delta.getSExtValue(),&first) ||
        __builtin_add_overflow(base->second,delta.getSExtValue(),&last))return {};
    range=Range{first,last};
  } else if(auto *cast=dyn_cast<BitCastOperator>(value)) {
    if(!cast->getType()->isPointerTy() || !merge(cast->getOperand(0)))return {};
  } else if(auto *phi=dyn_cast<PHINode>(value)) {
    for(Value *incoming:phi->incoming_values())if(!merge(incoming))return {};
  } else if(auto *select=dyn_cast<SelectInst>(value)) {
    if(!merge(select->getTrueValue()) || !merge(select->getFalseValue()))return {};
  } else return {};
  if(!range || range->first<0 || uint64_t(range->second)>bytes)return {};
  known[value]=*range;return range;
}

// BTF's flexible-array walk does not carry a static allocation's tail bound.
// Retain that bound in the compiler. Only constant, in-allocation direct
// accesses and whole-object checked calls/publications are supported here;
// unknown offsets withhold the typed view; ordinary symbol binding still runs.
inline bool flexibleKernelStorageUses(llvm::GlobalVariable &global,uint64_t bytes) {
  using namespace llvm;
  const DataLayout &layout=global.getParent()->getDataLayout();
  SmallVector<std::pair<Value *,int64_t>,16> pending{{&global,0}};
  std::set<std::pair<Value *,int64_t>> seen;
  DenseMap<Value *,std::pair<int64_t,int64_t>> joined;
  SmallPtrSet<Value *,16> active;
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
      if(isa<PHINode>(user) || isa<SelectInst>(user)) {
        auto range=flexibleKernelStorageRange(user,global,bytes,joined,active);
        if(!range)return false;
        pending.push_back({user,range->first});
        if(range->second!=range->first)pending.push_back({user,range->second});
        continue;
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

// Retained SROA locations describe a scalar member inside the original C
// object. Project only an exact integer member; keep the full witness intact.
inline llvm::DIType *scalarSourceFragment(llvm::DIType *type,uint64_t offset,
    uint64_t bits,std::set<llvm::DIType *> seen={}) {
  using namespace llvm;
  if(!type || !seen.insert(type).second)return nullptr;
  if(auto *derived=dyn_cast<DIDerivedType>(type)) {
    if(derived->getTag()!=dwarf::DW_TAG_typedef || ImageTypes::hasOtherTypeAnnotations(derived) ||
        derived->getDWARFAddressSpace())return nullptr;
    return scalarSourceFragment(derived->getBaseType(),offset,bits,seen);
  }
  if(auto *integer=dyn_cast<DIBasicType>(type)) {
    auto encoding=integer->getEncoding();
    return !offset && integer->getSizeInBits()==bits &&
        (encoding==dwarf::DW_ATE_signed || encoding==dwarf::DW_ATE_unsigned ||
         encoding==dwarf::DW_ATE_signed_char || encoding==dwarf::DW_ATE_unsigned_char)?type:nullptr;
  }
  auto *record=dyn_cast<DICompositeType>(type);
  if(!record || record->getTag()!=dwarf::DW_TAG_structure_type ||
      record->isForwardDecl() || ImageTypes::hasOtherTypeAnnotations(record) ||
      offset>record->getSizeInBits() || bits>record->getSizeInBits()-offset)return nullptr;
  DIType *result=nullptr;unsigned covering=0;
  for(auto *element:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(element)) {
    if(member->getTag()!=dwarf::DW_TAG_member || member->isStaticMember() ||
        member->getOffsetInBits()>offset || offset-member->getOffsetInBits()>=member->getSizeInBits())continue;
    if(++covering!=1 || member->isBitField() || !member->getAnnotations().empty())return nullptr;
    result=scalarSourceFragment(member->getBaseType(),offset-member->getOffsetInBits(),bits,seen);
  }
  return result;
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
  unsigned localInitializers=foldConstantCopies(module);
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
  const auto &locals=types.storageIdentities(imagePath);
  SourceStaticVariables sourceStatics(imagePath,locals);
  EncodedStorageValues encodedValues(imagePath,locals);
  json::Array rows;
  if(localInitializers)rows.push_back(json::Object{{"status","constant local initializers"},{"copies",localInitializers}});
  if(linkerArrays)rows.push_back(json::Object{{"status","bounded native linker arrays"},{"loops",linkerArrays}});
  auto storageUses=kernelStorageUses(module);
  auto sourceSpellings=sourceStatics.bindNames(module,[&](GlobalVariable &global) {
    return (!global.use_empty() || storageUses.opaque) && global.getSection()!=".ksyms" &&
        !global.getSection().contains("percpu") && global.getSection()!=".maps" &&
        !ebpfos::isSideStorage(global);
  });
  for(auto &row:importKernelSymbolAddresses(module,types.image,imagePath,
      storageUses.opaque))rows.push_back(std::move(row));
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
    auto originalSource=source;
    // An earlier unresolved symbol retains its real source witness separately
    // from the const-void loader descriptor. Recheck it when native storage
    // facts become available; explicit or already typed externs stay intact.
    SmallVector<DIGlobalVariableExpression *,2> loaderSource;
    bool addressOnly=false,generatedAddress=false;
    if(global.getSection()==".ksyms" && global.isDeclaration() &&
        global.hasExternalLinkage()) {
      global.getDebugInfo(loaderSource);
      if(loaderSource.size()==1) {
        auto *variable=loaderSource.front()->getVariable();
        auto *type=dyn_cast_or_null<DIDerivedType>(variable->getType());
        addressOnly=!loaderSource.front()->getExpression()->getNumElements() &&
            variable->getAnnotations().empty() && type &&
            type->getTag()==dwarf::DW_TAG_const_type && !type->getBaseType() &&
            type->getAnnotations().empty();
        auto *scope=dyn_cast_or_null<DICompileUnit>(variable->getScope());
        generatedAddress=addressOnly && !variable->getLine() && scope &&
            scope->getProducer()==NativeSymbolRelocationProducer;
      }
    }
    bool retainedAddress=addressOnly &&
        ebpfos::sourceGlobalMetadata(global,"ebpfos.source.global.debug");
    std::optional<std::string> scalarAlias;
    if(source.empty() || (generatedAddress && !retainedAddress)) {
      scalarAlias=scalarLinkerAlias(global,types,locals);
      if(!scalarAlias || global.getMetadata("ebpfos.runtime.capture") ||
          !scalarLinkerAliasReads(global))return;
      source.clear();
    }
    SourceStaticVariables::sourceDeclarations(global,source);
    // Opaque assembly can still name a source allocation after its last
    // ordinary IR use disappears. The liveness check retains that obligation;
    // bind it to the real object under the same layout/allocation checks.
    if((source.empty() && !scalarAlias) || (global.use_empty() && !storageUses.opaque) ||
        (global.getSection()==".ksyms" && !retainedAddress && !scalarAlias) ||
        global.getSection().contains("percpu") || global.getSection()==".maps" ||
        ebpfos::isSideStorage(global))return;
    if(!inspected.insert({&global,true}).second)return;
    std::string refusal;
    std::string symbol=scalarAlias.value_or(global.getName().str());bool capture=false;
    if(auto *record=ebpfos::sourceGlobalMetadata(global,"ebpfos.runtime.capture")) {
      auto *name=record->getNumOperands()==2 ? dyn_cast<MDString>(record->getOperand(0)):nullptr;
      auto *ready=record->getNumOperands()==2 ? dyn_cast<MDString>(record->getOperand(1)):nullptr;
      StringRef full=name ? name->getString():StringRef(),group=full;
      bool word=group.consume_front("runtime_ptr_");
      bool shift=!word && group.consume_front("runtime_shift_");
      if(!name || !ready || ready->getString()!="bound" ||
          global.getName()!=(Twine("__ebpfos_captured_")+full).str() ||
          (!word && !shift) || group.empty() ||
          (word ? (!global.getValueType()->isPointerTy() && !global.getValueType()->isIntegerTy(64)) :
                  !global.getValueType()->isIntegerTy(8)))refusal="unproved runtime capture";
      else {
        // Prefer the original boot patch's native capture cell when this
        // image provides it. Older images retain the immutable-source route.
        symbol=types.image.storageVariables(global.getName()).empty()?group.str():global.getName().str();
        capture=true;
      }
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
    bool fragmentView=false;
    auto spelling=sourceSpellings.find(&global);
    std::string sourceSymbol=spelling==sourceSpellings.end()?global.getName().str():spelling->second;
    bool renamed=spelling!=sourceSpellings.end() || scalarAlias.has_value(),linkerAlias=scalarAlias.has_value();
    auto ids=types.image.storageVariables(symbol);
    if(ids.empty() && !capture && refusal.empty())
      if(auto native=scalarLinkerAlias(global,types,locals)) {
        symbol=*native;ids=types.image.storageVariables(symbol);renamed=true;linkerAlias=true;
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
      else if(capture && symbol!=global.getName() && module.getNamedValue(symbol))refusal="runtime capture has a second source allocation";
      else if(btf_var(variable)->linkage==BTF_VAR_STATIC &&
          !locals.contains(symbol,bytes) && !flexible)refusal="ambiguous static allocation";
      else if(types.declarationTags.count(id) && !encoded)refusal="uncomposed variable contract";
      else if(extended && !tail)refusal="unproved flexible allocation identity";
      else if(!encoded && !storageMatches(global.getValueType(),value) && !flexible)refusal="physical layout mismatch";
      else if(tail && !flexibleKernelStorageUses(global,tail->bytes))refusal="unproved flexible allocation access";
      else if(!encoded)for(auto *description:source) {
        auto *type=description->getVariable()->getType();
        bool fragment=false;
        auto *expressionNode=description->getExpression();
        if(auto part=expressionNode->getFragmentInfo();part && expressionNode->getNumElements()==3 &&
            expressionNode->getElement(0)==dwarf::DW_OP_LLVM_fragment &&
            global.getValueType()->isIntegerTy(part->SizeInBits) &&
            !storageUses.opaque && scalarLinkerAliasReads(global))
          if(auto *projected=scalarSourceFragment(type,part->OffsetInBits,part->SizeInBits)) {
            type=projected;fragment=true;fragmentView=true;
          }
        if(capture && global.getMetadata("ebpfos.runtime.native"))
          if(auto *view=dyn_cast_or_null<DICompositeType>(type);
              view && view->getName().starts_with("__btf_global_storage_runtime_") &&
              view->getTag()==dwarf::DW_TAG_structure_type && view->getAnnotations().empty() &&
              view->getElements().size()==1)
            if(auto *field=dyn_cast<DIDerivedType>(view->getElements()[0]);field &&
                field->getTag()==dwarf::DW_TAG_member && field->getName()=="__value" &&
                field->getAnnotations().empty() && !field->getOffsetInBits() &&
                field->getSizeInBits()==view->getSizeInBits())type=field->getBaseType();
        auto *native=types.image.type(types.image.strip(value));
        std::vector<StorageValueOperation> expression;
        for(auto op:description->getExpression()->expr_ops())
          expression.push_back({op.getOp(),op.getNumArgs()?op.getArg(0):0});
        bool addressOnly=!storageUses.opaque && kernelGlobalEqualityOnly(global) &&
            type && type->getSizeInBits()==uint64_t(bytes)*8;
        bool identity=global.getValueType()->isIntegerTy() &&
            identityScalarStorage(expression,bytes);
        if((description->getExpression()->getNumElements() && !identity && !fragment) ||
            !description->getVariable()->getAnnotations().empty() ||
            !(addressOnly || (linkerAlias ? scalarLinkerAliasLayout(types,value,type) :
                objectParameterLayout(types,value,type,btf_is_ptr(native))))) {
          refusal="source layout mismatch";break;
        }
      }
    }
    DIType *view=nullptr;
    if(refusal.empty() && (storage!=value || scalarAlias)) {
      DebugTypes descriptions(types,debug,file,true);
      view=dyn_cast_or_null<DIType>(descriptions.get(storage));
      if(!view || !descriptions.supported)refusal="unsupported storage description";
    }
    Type *physicalStorage=global.getValueType();
    if(refusal.empty() && encoded) {
      if(!view)refusal="encoded value lacks physical storage description";
      else physicalStorage=encodedValues.materialize(global,*encoded);
    }
    if(!refusal.empty()) {
      rows.push_back(json::Object{{"symbol",global.getName().str()},{"status",refusal}});return;
    }
    GlobalVariable *bound=&global;
    if(scalarAlias) {
      global.setMetadata("ebpfos.source.global.debug",
          MDNode::get(module.getContext(),ArrayRef<Metadata *>{}));
      if(!module.getModuleFlag("Debug Info Version"))
        module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
    }
    if(fragmentView && !ebpfos::sourceGlobalMetadata(global,"ebpfos.source.global.debug")) {
      SmallVector<Metadata *,4> witness(originalSource.begin(),originalSource.end());
      global.setMetadata("ebpfos.source.global.debug",MDNode::get(module.getContext(),witness));
    }
    if(retainedAddress)for(auto *old:loaderSource)removed.insert(old);
    if(view) {
      if(encoded) {
        SmallVector<Metadata *,4> witness(source.begin(),source.end());
        global.setMetadata("ebpfos.source.encoded.value",MDNode::get(module.getContext(),witness));
      }
      for(auto *old:originalSource)removed.insert(old);
      auto *old=source.empty()?nullptr:source.front()->getVariable();
      if(!storageUnit)storageUnit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,
          "matching-image storage representation",true,"",0);
      auto *next=debug.createGlobalVariableExpression(storageUnit,symbol,
          symbol,old?old->getFile():file,old?old->getLine():0,view,false,false,
          debug.createExpression(),nullptr,nullptr,global.getAlign().valueOrOne().value()*8);
      global.eraseMetadata(LLVMContext::MD_dbg);global.addDebugInfo(next);added.push_back(next);
      // The wrapper's only field starts at zero and has the original extent.
      // Opaque-pointer users, source GEPs and executable operands retain the
      // same address. The declaration now carries its actual storage form.
      if(storage!=value) {
        auto *shape=StructType::get(module.getContext(),ArrayRef<Type *>{physicalStorage},false);
        auto *replacement=new GlobalVariable(module,shape,global.isConstant(),
            GlobalValue::ExternalLinkage,nullptr,"");
        replacement->copyAttributesFrom(&global);
        SmallVector<std::pair<unsigned,MDNode *>,8> metadata;global.getAllMetadata(metadata);
        for(auto [kind,node]:metadata)replacement->setMetadata(kind,node);
        replacement->takeName(&global);global.replaceAllUsesWith(replacement);
        global.eraseFromParent();bound=replacement;
      }
    } else if(retainedAddress || source.size()!=originalSource.size()) {
      global.eraseMetadata(LLVMContext::MD_dbg);
      for(auto *description:source)global.addDebugInfo(description);
      for(auto *old:originalSource)if(!is_contained(source,old))removed.insert(old);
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
    if(linkerAlias)rows.back().getAsObject()->insert({"linker_alias",true});
    if(encoded) {
      auto *row=rows.back().getAsObject();row->insert({"encoded_value",true});
      row->insert({"widened_loads",encoded->sourceBits<encoded->storageBits ? unsigned(encoded->loads.size()):0});
      row->insert({"widened_stores",encoded->sourceBits<encoded->storageBits ? unsigned(encoded->stores.size()):0});
    }
  };
  for(GlobalVariable &global:make_early_inc_range(module.globals()))bindGlobal(global);
  // Binding a definition can make a linker span available. Its lowering may
  // introduce further declarations, which need these same storage checks.
  // Each successful lowering consumes a source pointer induction and creates
  // only a scalar index, so this work finishes without an iteration cap.
  // Unavailable typed views are not promoted or inspected again. ValueMap
  // follows replacement/deletion when a storage view replaces a global.
  while(unsigned linked=lowerKernelLinkerArrays(module,types,imagePath,storageMatches)) {
    rows.push_back(json::Object{{"status","bounded native linker arrays"},{"loops",linked}});
    for(GlobalVariable &global:make_early_inc_range(module.globals()))bindGlobal(global);
  }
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
    auto ids=types.image.storageVariables("__per_cpu_offset");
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
  for(auto &global:module.globals())ebpfos::bindSideStorage(global);
  for(auto &function:module)ebpfos::bindSideWrites(function);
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
