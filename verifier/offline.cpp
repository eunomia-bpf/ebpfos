// SPDX-License-Identifier: GPL-2.0-only
// Read-only batch analyzer. Never linked into the compiler, kernel or runtime.
#include "tools/componentizer/effects/contract.h"
#include "llvm/Analysis/MemoryBuiltins.h"
#include "llvm/Transforms/Utils/Local.h"
#include "llvm/Support/FileSystem.h"

using namespace llvm;
using ebpfos::effects::source::Reader;
using ebpfos::effects::source::storageType;
using ebpfos::effects::source::sharedType;
static cl::opt<std::string> Input("input", cl::Required);
static cl::opt<std::string> Original("original", cl::init(""));
static cl::opt<std::string> Output("output", cl::init("-"));
static cl::opt<bool> Describe("describe",cl::desc("Describe native LLVM module identity for original/changed pairing"));
static cl::opt<bool> Trace("trace",cl::desc("Trace source analysis for a failed corpus module"));

static std::string typeKey(DIType *type) {
  SmallPtrSet<DIType *,16> active;
  return sharedType(type,active);
}
static DIType *sourceType(Reader &reader,const Value *value) {
  SmallPtrSet<const Value *,32> active;
  return storageType(reader.sourceAddress(value,active));
}
static bool local(const Value *pointer) {
  auto *allocation=dyn_cast<AllocaInst>(getUnderlyingObject(pointer));
  return allocation && !PointerMayBeCaptured(allocation,true,true);
}
struct Findings {
  json::Array sites;
  unsigned checked=0,unresolved=0,violated=0;
  void add(StringRef status,unsigned index,StringRef reason) {
    if(status=="checked")++checked;
    else if(status=="violated")++violated;
    else ++unresolved;
    sites.push_back(json::Object{{"instruction",index},{"status",status},{"reason",reason}});
  }
  json::Object report() {
    auto state=violated ? "violated" : unresolved ? "unresolved" : checked ? "conditional" : "not-applicable";
    return json::Object{{"status",state},{"checked",checked},{"unresolved",unresolved},
      {"violated",violated},{"sites",std::move(sites)}};
  }
};
static std::optional<std::string> destination(const Value *value,uint64_t bytes,const DataLayout &layout) {
  int64_t offset=0;
  auto *base=GetPointerBaseWithConstantOffset(value,offset,layout);
  std::string key;
  if(auto *arg=dyn_cast<Argument>(base))key="arg:"+std::to_string(arg->getArgNo());
  else if(auto *global=dyn_cast<GlobalVariable>(base))key="global:"+global->getName().str();
  else return {};
  if(offset<0)return {};
  // An unresolved variable index is never treated as its enclosing object.
  return key+":"+std::to_string(offset)+":"+std::to_string(bytes);
}
static std::set<std::string> authority(Function &function) {
  std::set<std::string> result;
  const auto &layout=function.getParent()->getDataLayout();
  for(auto &i:instructions(function)) {
    const Value *pointer=nullptr;Type *type=nullptr;
    if(auto *s=dyn_cast<StoreInst>(&i)){pointer=s->getPointerOperand();type=s->getValueOperand()->getType();}
    else if(auto *a=dyn_cast<AtomicRMWInst>(&i)){pointer=a->getPointerOperand();type=a->getValOperand()->getType();}
    else if(auto *a=dyn_cast<AtomicCmpXchgInst>(&i)){pointer=a->getPointerOperand();type=a->getNewValOperand()->getType();}
    if(pointer && type->isSized() && !layout.getTypeStoreSize(type).isScalable())
      if(auto key=destination(pointer,layout.getTypeStoreSize(type).getFixedValue(),layout))result.insert(*key);
  }
  return result;
}
static void store(Reader &reader,Instruction &i,const Value *pointer,const Value *value,
    unsigned index,Findings &typed,Findings &writes,const std::set<std::string> *permissions) {
  reader.memorySite=&i;
  const auto &layout=i.getModule()->getDataLayout();
  auto size=layout.getTypeStoreSize(value->getType());
  int64_t offset=0;
  auto *base=GetPointerBaseWithConstantOffset(pointer,offset,layout);
  auto *owner=sourceType(reader,base);
  DIType *slot=nullptr;
  bool overlaps=false;
  if(owner && offset>=0 && !size.isScalable()) {
    SmallPtrSet<DIType *,16> active;
    slot=reader.pointerField(owner,uint64_t(offset)*8,size.getFixedValue()*8,active);
    active.clear();
    overlaps=ebpfos::effects::source::touchesPointerStorage(
      owner,uint64_t(offset)*8,size.getFixedValue()*8,active);
    if(!slot)slot=storageType(reader.sourceMember(owner,uint64_t(offset)*8,size.getFixedValue()*8));
    if(!slot && offset==0 && owner->getSizeInBits()==size.getFixedValue()*8)slot=owner;
  }
  bool pointerSlot=slot && slot->getTag()==dwarf::DW_TAG_pointer_type;
  if(!owner)typed.add("unresolved",index,"destination_source_type_unresolved");
  else if(overlaps && !pointerSlot)typed.add("unresolved",index,"partial_or_ambiguous_pointer_storage");
  if(value->getType()->isPointerTy() || pointerSlot) {
    if(!slot || size.isScalable() || slot->getSizeInBits()!=size.getFixedValue()*8)
      typed.add("unresolved",index,"unique_full_source_slot_required");
    else if(!pointerSlot)typed.add("violated",index,"pointer_value_in_non_pointer_slot");
    else if(isa<ConstantPointerNull>(value))typed.add("checked",index,"whole_null_pointer_store");
    else if(!value->getType()->isPointerTy())typed.add("violated",index,"untyped_pointer_representation_store");
    else {
      auto *expected=storageType(cast<DIDerivedType>(slot)->getBaseType());
      auto *actual=sourceType(reader,value);
      if(!actual || !expected)typed.add("unresolved",index,"stored_pointer_origin_or_type_unknown");
      else if(typeKey(actual)!=typeKey(expected))typed.add("violated",index,"stored_pointee_type_differs");
      else typed.add("checked",index,"declared_pointee_matches_lifetime_still_assumed");
    }
  }
  if(local(pointer))return;
  if(!permissions)writes.add("unresolved",index,"original_version_required_for_authority");
  else if(size.isScalable())writes.add("unresolved",index,"scalable_store");
  else if(auto key=destination(pointer,size.getFixedValue(),layout))
    writes.add(permissions->count(*key)?"checked":"violated",index,
      permissions->count(*key)?"within_original_direct_write_footprint":"write_outside_original_footprint");
  else writes.add("unresolved",index,"alias_or_dynamic_write_destination");
}
static json::Object analyze(Function &function,Module *original,bool identical=false) {
  // Shared-state summaries retain nominal pointer targets. The ordinary
  // reader's full reachable type expansion is exponential on Linux graphs.
  Reader reader(*function.getParent(),{function.getName().str(),true,false,{},{},{},{}});
  Findings typed,writes,calls,data,control;
  Function *old=original?original->getFunction(function.getName()):nullptr;
  std::set<std::string> permissions;
  if(old && !old->isDeclaration())permissions=authority(*old);else old=nullptr;
  DominatorTree dominance(function);
  unsigned index=0;
  for(auto &i:instructions(function)) {
    ++index;
    if(Trace)errs()<<function.getName()<<":"<<index<<":"<<i.getOpcodeName()<<"\n";
    if(auto *s=dyn_cast<StoreInst>(&i))
      store(reader,i,s->getPointerOperand(),s->getValueOperand(),index,typed,writes,old?&permissions:nullptr);
    else if(auto *a=dyn_cast<AtomicRMWInst>(&i)) {
      store(reader,i,a->getPointerOperand(),a->getValOperand(),index,typed,writes,old?&permissions:nullptr);
      data.add("unresolved",index,"atomic_ir_semantics_known_native_encoding_flags_ordering_bridge_required");
    } else if(auto *a=dyn_cast<AtomicCmpXchgInst>(&i)) {
      store(reader,i,a->getPointerOperand(),a->getNewValOperand(),index,typed,writes,old?&permissions:nullptr);
      data.add("unresolved",index,"cmpxchg_failure_success_order_and_native_bridge_required");
    } else if(auto *call=dyn_cast<CallBase>(&i)) {
      if(isa<DbgInfoIntrinsic>(call))continue;
      auto *target=call->getCalledFunction();
      if(call->isInlineAsm()) {
        reader.memorySite=call;
        auto *decoded=reader.decodedAssembly(*call);
        // Use MC-based shared effect decoding, never assembly spelling.
        if(!decoded)control.add("unresolved",index,"assembly_semantics_unresolved_kept_separate");
        else if(decoded->reads || decoded->writes)
          data.add("unresolved",index,"MC_data_effects_decoded_emitted_proof_sequence_bridge_required");
        else control.add("unresolved",index,"control_or_register_state_requires_separate_semantics");
        continue;
      }
      if(isa<MemIntrinsic>(call)) {
        data.add("unresolved",index,"bulk_memory_bounds_aliasing_direction_native_bridge_required");
        writes.add("unresolved",index,"bulk_copy_requires_complete_typed_destination_and_authority");
        continue;
      }
      if(target && target->isIntrinsic())continue;
      if(!target){calls.add("unresolved",index,"indirect_target_contract_unclosed");continue;}
      bool unresolved=false,violated=false;
      reader.memorySite=call;
      if(target->isInterposable())unresolved=true;
      for(unsigned a=0;a<call->arg_size() && a<target->arg_size();++a) {
        auto *value=call->getArgOperand(a);
        if(target->hasParamAttribute(a,Attribute::NoUndef) &&
           !isGuaranteedNotToBeUndefOrPoison(value,nullptr,call,&dominance)) {
          if(isa<UndefValue>(value) || isa<PoisonValue>(value))violated=true;
          else unresolved=true;
        }
        if(!value->getType()->isPointerTy())continue;
        DIType *expected=nullptr;
        if(auto *debug=target->getSubprogram();debug && debug->getType() &&
           debug->getType()->getTypeArray().size()>a+1) {
          auto *declared=dyn_cast_or_null<DIDerivedType>(
            storageType(debug->getType()->getTypeArray()[a+1]));
          if(declared && declared->getTag()==dwarf::DW_TAG_pointer_type)
            expected=storageType(declared->getBaseType());
        }
        auto *actual=sourceType(reader,value);
        if(!isa<ConstantPointerNull>(value)) {
          if(!expected || !actual)unresolved=true;
          else if(typeKey(expected)!=typeKey(actual))violated=true;
        }
        if(isa<ConstantPointerNull>(value) && target->hasParamAttribute(a,Attribute::NonNull))violated=true;
        if(target->hasParamAttribute(a,Attribute::NonNull) &&
           !isKnownNonZero(value,function.getParent()->getDataLayout(),0,nullptr,call,&dominance))unresolved=true;
        if(auto align=target->getParamAlign(a))
          if(getKnownAlignment(value,function.getParent()->getDataLayout(),call,nullptr,&dominance)<*align)unresolved=true;
        auto extent=target->getParamDereferenceableBytes(a);
        if(extent) {
          uint64_t actual=0;
          if(!getObjectSize(value,actual,function.getParent()->getDataLayout(),nullptr) || actual<extent)unresolved=true;
        }
      }
      bool signature=call->getFunctionType()==target->getFunctionType() &&
        call->getCallingConv()==target->getCallingConv();
      calls.add(!signature || violated?"violated":unresolved?"unresolved":"checked",index,
        !signature || violated?"global_call_signature_pointee_or_precondition_differs":
        unresolved?"global_call_precondition_or_binding_unproved":
        "direct_ir_contract_satisfied_callee_postconditions_assumed");
    }
  }
  json::Object relative{{"allowed",false},{"checkable",false},{"reason","original_version_unavailable"}};
  if(old && identical)relative=json::Object{{"allowed",true},{"checkable",true},
    {"reason","identical_source_baseline"},{"identity_only",true}};
  else if(old)relative=ebpfos::effects::differential::compareFunctions(
    *original,*function.getParent(),*old,function);
  return json::Object{{"function",function.getName()},
    {"typed_pointer_stores",typed.report()},{"write_authority",writes.report()},
    {"global_contracts",calls.report()},{"data_koperations",data.report()},
    {"control_state_koperations",control.report()},{"relative_effects",std::move(relative)},
    {"assumptions",json::Array{"source/debug extraction is faithful",
      "incoming pointers are live and callers satisfy entry contracts",
      "all trusted/native writers preserve reader invariants",
      "callee postconditions and compiler/JIT correspondence remain external",
      "relative containment does not prove functional refinement or commuting effects"}}};
}
int main(int argc,char **argv) {
  cl::ParseCommandLineOptions(argc,argv);
  LLVMContext context,oldContext;SMDiagnostic diagnostic;
  auto module=parseIRFile(Input,diagnostic,context);
  if(!module){diagnostic.print(argv[0],errs());return 2;}
  if(Describe) {
    outs()<<json::Value(json::Object{{"source_filename",module->getSourceFileName()},
      {"target",module->getTargetTriple()},{"data_layout",module->getDataLayoutStr()}})<<'\n';
    return 0;
  }
  std::unique_ptr<Module> old;
  bool identical=!Original.empty() && Original.getValue()==Input.getValue();
  if(!Original.empty() && !identical){old=parseIRFile(Original,diagnostic,oldContext);if(!old){diagnostic.print(argv[0],errs());return 2;}}
  Module *baseline=identical?module.get():old.get();
  std::error_code error;raw_fd_ostream output(Output,error);
  if(error){errs()<<error.message()<<'\n';return 2;}
  for(auto &function:*module)if(!function.isDeclaration()) {
    if(Trace)errs()<<"BEGIN "<<function.getName()<<"\n";
    output<<json::Value(analyze(function,baseline,identical))<<'\n';
    output.flush();
  }
  if(old)for(auto &function:*old)if(!function.isDeclaration()) {
    auto *current=module->getFunction(function.getName());
    if(current && !current->isDeclaration())continue;
    Findings empty;
    auto row=analyze(function,nullptr);
    row["function_state"]="original-definition-removed";
    row["relative_effects"]=json::Object{{"allowed",false},{"checkable",!function.hasLocalLinkage()},
      {"reason",function.hasLocalLinkage()?"removed_internal_definition_needs_closure":"original_export_removed"}};
    output<<json::Value(std::move(row))<<'\n';
    output.flush();
  }
  return 0;
}
