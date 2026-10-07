// SPDX-License-Identifier: GPL-2.0-only
// Included after SourceTypes: read-only code-reference sites, not a rebind pass.
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/Operator.h"

struct CodeTargets {
  std::set<std::string> names;
  bool complete=true, nullable=false, encoded=false;
};
static void codeTargets(const Value *value,CodeTargets &out,std::set<const Value *> &path,
                        unsigned &budget) {
  if (!budget || !path.insert(value).second) { out.complete=false; return; }
  --budget;
  const Value *resolved=value->stripPointerCastsAndAliases();
  if (auto *function=dyn_cast<Function>(resolved)) {
    if (!function->isIntrinsic()) out.names.insert(function->getName().str());
    else out.complete=false;
  } else if (isa<ConstantPointerNull>(resolved)) out.nullable=true;
  else if (auto *select=dyn_cast<SelectInst>(resolved)) {
    codeTargets(select->getTrueValue(),out,path,budget);
    codeTargets(select->getFalseValue(),out,path,budget);
  } else if (auto *phi=dyn_cast<PHINode>(resolved)) {
    for (const Value *input:phi->incoming_values()) codeTargets(input,out,path,budget);
  } else if (auto *freeze=dyn_cast<FreezeInst>(resolved)) {
    codeTargets(freeze->getOperand(0),out,path,budget);
  } else if (isa<GlobalVariable>(resolved) || isa<LoadInst>(resolved) ||
             isa<CallBase>(resolved) || isa<Argument>(resolved) ||
             isa<UndefValue>(resolved) || isa<PoisonValue>(resolved)) {
    // A table address is not its entries; loads/calls are not initializer proofs.
    out.complete=false;
  } else if (auto *user=dyn_cast<User>(resolved)) {
    // Retain seeds in casts/arithmetic/aggregates without asserting an exact
    // runtime entry address, representation or exhaustive set of targets.
    out.complete=false; out.encoded=true;
    for (const Value *input:user->operands()) codeTargets(input,out,path,budget);
  } else out.complete=false;
  path.erase(value);
}
static CodeTargets codeTargets(const Value *value) {
  CodeTargets result;
  unsigned budget=512; std::set<const Value *> path;
  codeTargets(value,result,path,budget); return result;
}
static json::Array codeNames(const std::set<std::string> &names) {
  json::Array result; for (const auto &name:names) result.push_back(name); return result;
}

class CodeReferences {
  Module &module;
  const SourceTypes &source;
  const DataLayout &layout;
  json::Array initializers,sites,transfers;
  struct SeedSlot {
    uint64_t offset,bytes;
    std::set<std::string> names;
    bool encoded;
  };
  std::map<const GlobalVariable *,std::vector<SeedSlot>> seedSlots;
  std::map<const Value *,CodeTargets> targetCache;
  CodeTargets targets(const Value *value) {
    auto found=targetCache.find(value);
    if (found!=targetCache.end()) return found->second;
    return targetCache.emplace(value,codeTargets(value)).first->second;
  }
  json::Object residence(Value *destination,uint64_t bytes,const btf_type *signature,
                         bool &typed) const {
    int64_t offset=0;
    auto *base=GetPointerBaseWithConstantOffset(destination,offset,layout)->stripPointerCastsAndAliases();
    return residenceBase(base,offset,bytes,signature,typed);
  }
  json::Object residenceBase(Value *base,int64_t offset,uint64_t bytes,
                             const btf_type *signature,bool &typed) const {
    json::Object row;
    if (auto *global=dyn_cast<GlobalVariable>(base)) row["global"]=global->getName();
    else if (auto *argument=dyn_cast<Argument>(base)) row["argument"]=argument->getArgNo();
    else if (isa<AllocaInst>(base)) row["alloca"]=true;
    else row["reason"]="no_unique_residence_base";
    if (!row.getString("reason")) row["constant_offset"]=offset;
    unsigned object=source.object(base,signature,layout);
    auto field=offset>=0 ? source.field(object,offset,bytes) : std::nullopt;
    if (field) {
      row["btf_field"]=field->name;
      row["btf_identity"]=std::to_string(field->record)+":"+std::to_string(field->member);
      typed=source.isCodeField(*field);
    } else typed=offset==0 && bytes==layout.getPointerSize() && source.isCodePointer(object);
    row["declared_function_pointer"]=typed;
    return row;
  }
  void initializer(GlobalVariable &global,Constant *value,Type *type,uint64_t offset,
                   std::string indices,unsigned depth=0) {
    if (depth>32 || !type->isSized()) return;
    if (auto *record=dyn_cast<StructType>(type)) {
      const auto *span=layout.getStructLayout(record);
      for (unsigned index=0;index<record->getNumElements();++index)
        if (auto *child=value->getAggregateElement(index))
          initializer(global,child,record->getElementType(index),offset+span->getElementOffset(index),
                      indices+"/"+std::to_string(index),depth+1);
      return;
    }
    if (auto *array=dyn_cast<ArrayType>(type)) {
      auto size=layout.getTypeAllocSize(array->getElementType());
      if (size.isScalable()) return;
      // Empty/zero/data-only arrays need no element walk.
      if (isa<ConstantAggregateZero>(value) || isa<ConstantDataSequential>(value)) return;
      for (uint64_t index=0;index<array->getNumElements();++index)
        if (auto *child=value->getAggregateElement(index))
          initializer(global,child,array->getElementType(),offset+index*size.getFixedValue(),
                      indices+"/"+std::to_string(index),depth+1);
      return;
    }
    auto found=targets(value);
    if (found.names.empty()) return;
    bool typed=false;
    auto span=layout.getTypeStoreSize(type);
    if (span.isScalable()) return;
    auto location=residenceBase(&global,offset,span.getFixedValue(),nullptr,typed);
    bool metadata=global.getName().starts_with("llvm.") || global.getSection()=="llvm.metadata";
    if (!metadata) seedSlots[&global].push_back({offset,span.getFixedValue(),found.names,found.encoded});
    initializers.push_back(json::Object{{"global",global.getName()},{"byte_offset",offset},
      {"bytes",span.getFixedValue()},
      {"aggregate_indices",indices},{"global_constant",global.isConstant()},
      {"section",global.getSection()},
      {"compiler_metadata",metadata},
      {"known_targets",codeNames(found.names)},{"complete_targets",found.complete},
      {"encoded",found.encoded},{"location",std::move(location)}});
  }
  void transfer(Function &function,MemTransferInst &copy,unsigned ordinal,
                const btf_type *signature) {
    auto *length=dyn_cast<ConstantInt>(copy.getLength());
    bool bounded=length && length->getValue().getActiveBits()<=63;
    uint64_t bytes=bounded?length->getZExtValue():0;
    int64_t sourceOffset=0,targetOffset=0;
    auto *from=GetPointerBaseWithConstantOffset(copy.getRawSource(),sourceOffset,layout)->stripPointerCastsAndAliases();
    auto *to=GetPointerBaseWithConstantOffset(copy.getRawDest(),targetOffset,layout)->stripPointerCastsAndAliases();
    bool sourceTyped=false,targetTyped=false;
    auto sourceLocation=residenceBase(from,sourceOffset,bytes,signature,sourceTyped);
    auto targetLocation=residenceBase(to,targetOffset,bytes,signature,targetTyped);
    json::Array intersections;
    // Initializers supply declaration seeds only. Even a complete byte copy
    // never proves current runtime values, liveness or a registration effect.
    if (bounded) if (auto *global=dyn_cast<GlobalVariable>(from))
      for (const auto &slot:seedSlots[global]) {
        __int128 left=std::max<__int128>(sourceOffset,slot.offset);
        __int128 right=std::min<__int128>((__int128)sourceOffset+bytes,
                                        (__int128)slot.offset+slot.bytes);
        if (left>=right) continue;
        __int128 delta=left-sourceOffset,destination=(__int128)targetOffset+delta;
        bool full=left==slot.offset && right==(__int128)slot.offset+slot.bytes;
        json::Object row{{"source_slot_offset",slot.offset},{"source_slot_bytes",slot.bytes},
          {"copied_bytes",(int64_t)(right-left)},{"relative_destination_offset",(int64_t)delta},
          {"fully_copied",full},{"known_initializer_targets",codeNames(slot.names)},
          {"encoded",slot.encoded},{"complete_runtime_targets",false}};
        if (destination>=INT64_MIN && destination<=INT64_MAX) {
          bool typed=false;
          row["destination"]=residenceBase(to,(int64_t)destination,(uint64_t)(right-left),signature,typed);
        } else row["destination_reason"]="offset_overflow";
        intersections.push_back(std::move(row));
      }
    json::Object row{{"function",function.getName()},{"instruction",ordinal},
      {"kind",isa<MemMoveInst>(copy)?"memmove":"memcpy"},{"volatile",copy.isVolatile()},
      {"constant_length",bounded},{"source",std::move(sourceLocation)},
      {"destination",std::move(targetLocation)},
      {"source_declared_callback",sourceTyped},{"destination_declared_callback",targetTyped},
      {"initializer_intersections",std::move(intersections)},{"complete_runtime_targets",false}};
    if (bounded) row["bytes"]=bytes;
    else row["range_reason"]=length?"constant_length_exceeds_signed_offsets":"dynamic_length";
    transfers.push_back(std::move(row));
  }
  void record(Function &function,unsigned ordinal,StringRef kind,Value *value,
              Value *destination,const btf_type *signature,bool typed=false,
              StringRef callee="",int argument=-1) {
    auto found=targets(value);
    json::Object location;
    if (destination) {
      auto span=layout.getTypeStoreSize(value->getType());
      if (!span.isScalable()) location=residence(destination,span.getFixedValue(),signature,typed);
    }
    if (found.names.empty() && !typed) return;
    json::Object row{{"function",function.getName()},{"instruction",ordinal},{"kind",kind},
      {"known_targets",codeNames(found.names)},{"complete_targets",found.complete},
      {"may_be_null",found.nullable},{"encoded",found.encoded},
      {"declared_function_pointer",typed}};
    if (destination) row["location"]=std::move(location);
    if (!callee.empty()) row["callee"]=callee;
    if (argument>=0) row["argument_index"]=argument;
    sites.push_back(std::move(row));
  }
public:
  CodeReferences(Module &module,const SourceTypes &source)
    :module(module),source(source),layout(module.getDataLayout()) {
    for (GlobalVariable &global:module.globals())
      if (global.hasInitializer()) initializer(global,global.getInitializer(),global.getValueType(),0,"");
  }
  void instruction(Function &function,Instruction &instruction,unsigned ordinal,
                   const btf_type *signature) {
    if (auto *copy=dyn_cast<MemTransferInst>(&instruction)) transfer(function,*copy,ordinal,signature);
    if (auto *store=dyn_cast<StoreInst>(&instruction))
      record(function,ordinal,"store",store->getValueOperand(),store->getPointerOperand(),signature);
    else if (auto *atomic=dyn_cast<AtomicRMWInst>(&instruction))
      record(function,ordinal,"atomic_store",atomic->getValOperand(),atomic->getPointerOperand(),signature);
    else if (auto *atomic=dyn_cast<AtomicCmpXchgInst>(&instruction))
      record(function,ordinal,"cmpxchg_new_value",atomic->getNewValOperand(),atomic->getPointerOperand(),signature);
    else if (auto *result=dyn_cast<ReturnInst>(&instruction);result && result->getReturnValue())
      record(function,ordinal,"return",result->getReturnValue(),nullptr,signature,
             signature && source.isCodePointer(signature->type));
    else if (auto *convert=dyn_cast<PtrToIntInst>(&instruction))
      record(function,ordinal,"ptrtoint",convert,nullptr,signature);
    if (auto *call=dyn_cast<CallBase>(&instruction);call && !call->isInlineAsm() && !isa<IntrinsicInst>(call)) {
      auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
      const auto *proto=callee && call->getFunctionType()==callee->getFunctionType() ? source.signature(*callee) : nullptr;
      for (unsigned index=0;index<call->arg_size();++index)
        record(function,ordinal,"call_argument",call->getArgOperand(index),nullptr,signature,
          proto && index<btf_vlen(proto) && source.isCodePointer(btf_params(proto)[index].type),
          callee ? callee->getName() : StringRef(),index);
    }
  }
  json::Object report() {
    return json::Object{{"initializer_slots",std::move(initializers)},{"instruction_sites",std::move(sites)},
      {"memory_transfers",std::move(transfers)},
      {"scope","Known function-address seeds, exact constant initializer leaf offsets and nominal store/copy residences. Direct aliases and acyclic PHI/select alternatives retain target sets; unknown alternatives, integer encodings and cycles stay incomplete. A declared callback field retains unknown/NULL assignments. Memory transfers intersect initializer declaration spans only; all runtime copy target sets remain incomplete, including constant sources and partial copies. No runtime reference, registration inverse, lifetime, exhaustive escaped-address set, publication authority or rebinding proof. Ordinary indirect loads, assembly, erased/dynamic copy flows and metadata uses are not runtime table-value proofs."}};
  }
};
