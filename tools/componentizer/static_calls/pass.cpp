// SPDX-License-Identifier: GPL-2.0-only
// Linux static-call definitions and updates are compiler/runtime bindings.
#include "../btf_image.h"
#include "../btf_image_types.h"
#include "binding.h"
#include "function_references.h"
#include "../indirect_calls/checked_dispatch.h"
#include "../native_set/declarations.h"
#include "../native_set/source_call_boundaries.h"
#include "registered_objects.h"
#include "../indirect_calls/asm_memory_effects.h"
#include "../indirect_calls/asm_body_calls.h"
#include "../plan/koperation_result.h"
#include "../idioms/percpu_current_offset.h"
#include "../idioms/percpu_selection.h"
#include "../idioms/native_memory_effects.h"
#include "../idioms/stock_helper_reads.h"
#include "../idioms/percpu_store_footprint.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "../component_link/parameter_debug.h"
#include "../component_link/exception_paths.h"
#if __has_include("../scope/callx.h")
#include "../scope/callx.h"
#endif
#include "../debug_linkage.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include "llvm/Transforms/Utils/GlobalStatus.h"
#include "llvm/Transforms/Utils/Local.h"
#include "llvm/Analysis/InlineCost.h"
#include "llvm/Transforms/Scalar/SROA.h"
#include "llvm/Transforms/InstCombine/InstCombine.h"
#include "llvm/Transforms/Scalar/SimplifyCFG.h"
#include "llvm/Transforms/Scalar/EarlyCSE.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/LazyValueInfo.h"
#include "llvm/Analysis/ConstantFolding.h"
#include "llvm/ADT/ScopeExit.h"
#include "llvm/ADT/SCCIterator.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/ConstantRange.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SHA256.h"
#include "llvm/ADT/StringExtras.h"
#include "llvm/Support/KnownBits.h"
#include "llvm/Support/raw_ostream.h"
#include <cstdlib>
#include <array>
#include <functional>
#include <map>
#include <set>
using namespace llvm;
namespace {
using ebpfos::ImageTypes;
using ebpfos::Address;
#include "../btf_storage_types.h"
std::string operand(Value *v) {
  if(auto *g=dyn_cast<GlobalValue>(v))return "@"+g->getName().str();
  if(auto *a=dyn_cast<Argument>(v))return a->getParent()->getName().str()+":argument:"+std::to_string(a->getArgNo());
  if(auto *i=dyn_cast<Instruction>(v))return i->getFunction()->getName().str()+":"+i->getOpcodeName()+":"+i->getName().str();
  std::string s;raw_string_ostream o(s);v->printAsOperand(o,false);return s;
}
std::string spelling(Type *t) { std::string s; raw_string_ostream o(s); t->print(o); return s; }
Function *function(Value *v) { return dyn_cast<Function>(v->stripPointerCastsAndAliases()); }
json::Array strings(const std::set<std::string> &s) { json::Array a; for(auto &n:s)a.push_back(n);return a; }
struct Flow {
  unsigned visits = 0;
  std::set<Function *> targets;
  std::set<std::string> unknown;
  json::Array origins;
  std::set<unsigned> storageTypes;
  bool null = false;
};
struct Binding {
  GlobalVariable *key = nullptr, *tracepoint = nullptr;
  Function *tramp = nullptr, *iterator = nullptr;
  Value *initial = nullptr;
  unsigned var = 0, proto = 0;
  std::string protoSource;
  std::set<Function *> targets;
  std::set<std::string> unknown;
  bool null = false;
  std::vector<CallBase *> calls, updates;
  std::vector<std::pair<CallBase *,Flow>> updateEffects;
  std::vector<StoreInst *> stores;
  json::Array memoryWrites;
  std::vector<std::pair<CallBase *,unsigned>> registrations;
};
bool sameType(ebpfos::BTF &,unsigned,unsigned,std::set<std::pair<unsigned,unsigned>> &);
bool abiType(ebpfos::BTF &,Type *,unsigned);
struct Analysis {
  Module &m;
  ebpfos::BTF btf;
  std::string btfPath;
  bool recordFlows;
  ebpfos::RegisteredObjectTables registeredObjects;
  unsigned sourceParameterKind=~0U;
  unsigned sourceInputsKind=~0U;
  std::map<GlobalVariable *,Binding> bindings;
  std::set<unsigned> bindingRecords;
  std::function<bool(Value *,uint64_t,Instruction *)> bindingWriteDisjoint;
  std::map<Function *,Binding *> trampolines;
  std::map<Function *,std::vector<CallBase *>> callers;
  // Physical callers are used when rewriting the callback representation.
  // Source inputs also retain calls redirected to specializations: otherwise
  // the retained private definition gains spurious unknown registration inputs.
  std::map<Function *,std::vector<CallBase *>> effectCallers;
  std::set<Function *> incompleteSourceInputs;
  std::map<std::pair<CallBase *,Function *>,SmallVector<Value *>> sourceInputs;
  std::map<Function *,unsigned> prototypes;
  std::unique_ptr<ImageTypes> sourceTypes;
  std::map<Value *,Flow> flows;
  DenseMap<GlobalVariable *,Address> sourceStorage;
  DenseMap<AllocaInst *,unsigned> localStorage;
  // Ambiguous native record identities remain unavailable to call/value
  // discovery. Effects can still exclude a span when every complete source
  // declaration and matching native record says it contains no code.
  DenseMap<AllocaInst *,SmallVector<unsigned,2>> localEffectStorage;
  std::set<AllocaInst *> localConflicts;
  std::map<Value *,unsigned> objectAssumptions;
  std::set<Value *> objectTypePath;
  std::map<std::string,std::optional<ebpfos::AssemblyMemoryEffects>> assemblyReadSources;
  std::map<CallBase *,Value *> assemblyReadAddresses;
  StringMap<bool> cpuOffsetInstructions;
  struct SourceView {
    Value *root; int64_t offset; unsigned record;
    SmallVector<Instruction *,2> definitions;
  };
  std::map<Value *,std::vector<SourceView>> sourceViews;
  // Equivalent native declarations can constrain a memory effect without
  // choosing which nominal field supplies a call target. Keep these views
  // separate from address/type discovery and visit every alternative.
  std::map<Value *,std::vector<SourceView>> effectSourceViews;
  std::map<Function *,std::unique_ptr<DominatorTree>> sourceDominators;
  DenseMap<const Instruction *,unsigned> positions;
  std::map<unsigned,bool> uniqueRecordViews;
  // A source effect may use any exact duplicate native graph. Keep the
  // identities separate: callbacks, producers and erased-code marks belong
  // to all of them, never to one layout-selected representative.
  std::map<unsigned,SmallVector<unsigned,2>> effectRecordAliases;
  unsigned effectAliasTypeCount=0;
  using Field = std::pair<unsigned,int64_t>;
  struct FieldStore { StoreInst *instruction; GlobalVariable *object; };
  struct FieldObject { GlobalVariable *object; int64_t offset; };
  std::map<unsigned,std::vector<FieldObject>> fieldObjects;
  std::map<Field,std::vector<FieldStore>> fieldStores;
  std::map<unsigned,SmallVector<unsigned,2>> producerRecordCache;
  std::vector<CallBase *> updateSites;
  struct CallbackTable {
    unsigned variable,prototype;
    Flow values;
    bool readonly=true;
    std::vector<StoreInst *> stores;
    bool closedStorage=true;
    bool indexedStorage=true;
    std::vector<Instruction *> writers;
  };
  std::map<GlobalVariable *,CallbackTable> callbackTables;
  json::Array unassociated,registrationEffects;
  explicit Analysis(Module &mod,const char *path,bool records=true):m(mod),btf(path),btfPath(path),recordFlows(records),
    registeredObjects(mod,std::getenv("EBPFOS_SOURCE_ELF")) {
    if(!btf.data)report_fatal_error(Twine(btf.error));
    ImageTypes storage(path,mod.getDataLayout());
    sourceStorageRoots(mod,storage,sourceStorage,true);
    indexLocalStorage(storage);
    SmallVector<StringRef> metadataKinds;mod.getContext().getMDKindNames(metadataKinds);
    for(unsigned i=0;i<metadataKinds.size();++i) {
      if(metadataKinds[i]=="ebpfos.source.parameters")sourceParameterKind=i;
      if(metadataKinds[i]=="ebpfos.specialization.inputs")sourceInputsKind=i;
    }
    for(auto &f:m) { unsigned index=0;
      for(auto &i:instructions(f)) {positions[&i]=++index;
        if(auto *c=dyn_cast<CallBase>(&i)) {
          auto *target=sourceCallee(c);
          if(target){callers[target].push_back(c);indexSourceInputs(c,target);}
        }
      }
    }
    indexSourceViews(storage);
    // Index source storage, not function prototypes: two fields with the
    // same function type need not carry the same functions.
    for(auto &g:m.globals()) {
      unsigned type=objectType(&g);
      if(type)indexObject(&g,type,0);
    }
    for(auto &f:m)for(auto &i:instructions(f))if(auto *s=dyn_cast<StoreInst>(&i))
      if(s->getValueOperand()->getType()->isPointerTy()) {
        auto field=addressField(s->getPointerOperand(),0,s);
        if(field.first) {
          int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(s->getPointerOperand(),offset,m.getDataLayout());
          fieldStores[field].push_back({s,dyn_cast<GlobalVariable>(base)});
        }
      }
    auto arrayInputs=immutableCallbackArrayInputs();
    for(auto &g:m.globals()) {
      if(!g.hasDefinitiveInitializer() || g.isExternallyInitialized() || g.isThreadLocal())continue;
      auto var=variable(&g);
      unsigned source=var ? btf.strip(btf.type(var)->type) : 0;Type *type=g.getValueType();
      // Optimized automatic callback arrays can have no BTF VAR. Their
      // retained source actual/formal pair supplies the element contract;
      // the immutable LLVM array supplies its storage extent, not a guessed
      // native record or a pool of functions with matching prototypes.
      if(!var) {
        auto input=arrayInputs.find(&g);if(input==arrayInputs.end())continue;
        source=input->second;type=cast<ArrayType>(type)->getElementType();
      }
      while(auto *array=dyn_cast<ArrayType>(type)) {
        auto *record=btf.type(source);
        if(!record || !btf_is_array(record) || btf_array(record)->nelems!=array->getNumElements())break;
        source=btf.strip(btf_array(record)->type);type=array->getElementType();
      }
      auto *pointer=btf.type(source);
      auto *proto=pointer && btf_is_ptr(pointer) ? btf.type(btf.strip(pointer->type)) : nullptr;
      if(!type->isPointerTy() || type->getPointerAddressSpace()!=0 || !proto || !btf_is_func_proto(proto))continue;
      GlobalStatus status;
      // The ordinary use graph indexes private storage and its IR writers.
      // Symbolic assembly can acquire even this private address without a
      // use, so retain its uncertainty alongside the known producers.
      bool indexedStorage=g.isConstant() || (g.hasLocalLinkage() && !GlobalStatus::analyzeGlobal(&g,status));
      bool closedStorage=indexedStorage && (g.isConstant() || !registeredObjects.assemblyWrites);
      // An escaped scalar still has an exact source slot. Retain its known
      // producers without treating them as the complete writer set. Arrays
      // require their separate index/escape proof.
      if(!indexedStorage && !g.getValueType()->isPointerTy())continue;
      CallbackTable table{var,btf.strip(pointer->type),{},true,{}};
      table.closedStorage=closedStorage;
      table.indexedStorage=indexedStorage;
      table.readonly=g.isConstant() || (closedStorage && status.StoredType==GlobalStatus::NotStored);
      if(!closedStorage)table.values.unknown.insert("unclosed_callback_storage");
      std::function<void(Constant *)> visit=[&](Constant *value) {
        if(auto *array=dyn_cast<ArrayType>(value->getType())) {
          // Zero arrays contribute NULL without enumerating identical leaves.
          uint64_t count=isa<ConstantAggregateZero>(value) ? std::min<uint64_t>(1,array->getNumElements()) : array->getNumElements();
          for(uint64_t i=0;i<count;++i)visit(value->getAggregateElement(i));
        } else if(auto *target=function(value)) {
          table.values.targets.insert(target);
          std::set<std::pair<unsigned,unsigned>> seen;
          if(!sameType(btf,table.prototype,prototype(target),seen))table.values.unknown.insert("btf_prototype_mismatch");
        } else if(isa<ConstantPointerNull>(value))table.values.null=true;
        else table.values.unknown.insert("unresolved_table_initializer");
      };
      visit(g.getInitializer());callbackTables.emplace(&g,std::move(table));
    }
    for(auto &[g,table]:callbackTables)if(!table.readonly) {
      std::set<Value *> pending{g},seen;
      while(!pending.empty()) {
        auto *address=*pending.begin();pending.erase(pending.begin());if(!seen.insert(address).second)continue;
        for(auto *user:address->users()) {
          if(auto *gep=dyn_cast<GEPOperator>(user)) {
            if(callbackTable(gep)==g)pending.insert(gep);
            else table.values.unknown.insert("unsupported_callback_storage_address");
          } else if(auto *load=dyn_cast<LoadInst>(user)) {
            if(load->getPointerOperand()!=address || !load->getType()->isPointerTy() ||
               load->getType()->getPointerAddressSpace()!=0)
              table.values.unknown.insert("partial_callback_table_load");
          } else if(auto *store=dyn_cast<StoreInst>(user)) {
            if(store->getPointerOperand()==address)table.writers.push_back(store);
            if(store->getPointerOperand()!=address || !store->getValueOperand()->getType()->isPointerTy() ||
               store->getValueOperand()->getType()->getPointerAddressSpace()!=0)
              table.values.unknown.insert("partial_callback_table_store");
            else table.stores.push_back(store);
          } else if(auto *atomic=dyn_cast<AtomicRMWInst>(user)) {
            if(callbackTable(atomic->getPointerOperand())==g)table.writers.push_back(atomic);
            table.values.unknown.insert("atomic_callback_storage");
          } else if(auto *atomic=dyn_cast<AtomicCmpXchgInst>(user)) {
            if(callbackTable(atomic->getPointerOperand())==g)table.writers.push_back(atomic);
            table.values.unknown.insert("atomic_callback_storage");
          } else table.values.unknown.insert("unsupported_callback_storage_user");
        }
      }
      // Memory-valued producers need an additional source dependency proof.
      // Do not seed a mutable storage cycle from its initializer and call it
      // closed, or depend on the order in which tables were indexed.
      LoadEffect loads=[](LoadInst *,Flow &r,const CallContext *) {
        r.unknown.insert("callback_store_memory_source");return true;
      };
      for(auto *writer:table.writers) {
        Value *stored=nullptr;
        if(auto *store=dyn_cast<StoreInst>(writer))stored=store->getValueOperand();
        if(auto *atomic=dyn_cast<AtomicRMWInst>(writer))stored=atomic->getValOperand();
        if(auto *atomic=dyn_cast<AtomicCmpXchgInst>(writer))stored=atomic->getNewValOperand();
        Flow values;std::set<Value *> active;
        flow(stored,values,active,0,nullptr,&loads);
        table.values.targets.insert(values.targets.begin(),values.targets.end());
        table.values.unknown.insert(values.unknown.begin(),values.unknown.end());table.values.null|=values.null;
        for(auto *target:values.targets) {
          std::set<std::pair<unsigned,unsigned>> checked;
          if(!sameType(btf,table.prototype,prototype(target),checked))table.values.unknown.insert("btf_prototype_mismatch");
        }
      }
    }
  }
  std::map<GlobalVariable *,unsigned> immutableCallbackArrayInputs() {
    std::map<GlobalVariable *,unsigned> inputs;std::set<GlobalVariable *> conflicts;
    for(auto &[callee,calls]:effectCallers) {
      auto *proto=btf.type(prototype(callee));if(!proto || !btf_is_func_proto(proto))continue;
      for(auto &argument:callee->args()) {
        int index=sourceParameter(&argument);if(index<0)continue;
        auto *outer=btf.type(btf.strip(btf_params(proto)[index].type));
        unsigned element=outer && btf_is_ptr(outer) ? btf.strip(outer->type) : 0;
        auto *pointer=btf.type(element);
        auto *callback=pointer && btf_is_ptr(pointer) ? btf.type(btf.strip(pointer->type)) : nullptr;
        if(!callback || !btf_is_func_proto(callback) || !argument.getType()->isPointerTy() ||
           argument.getType()->getPointerAddressSpace()!=0)continue;
        for(auto *call:calls) {
          auto *actual=actualArgument(call,&argument);
          auto *global=actual ? dyn_cast<GlobalVariable>(actual->stripPointerCastsAndAliases()) : nullptr;
          auto *array=global ? dyn_cast<ArrayType>(global->getValueType()) : nullptr;
          if(!array || !array->getNumElements() || !array->getElementType()->isPointerTy() ||
             array->getElementType()->getPointerAddressSpace()!=0 || global->getAddressSpace()!=0 ||
             !global->isConstant() || !global->hasDefinitiveInitializer() ||
             global->isExternallyInitialized() || global->isThreadLocal() ||
             m.getDataLayout().getTypeStoreSize(array->getElementType())!=8)continue;
          auto previous=inputs.find(global);std::set<std::pair<unsigned,unsigned>> checked;
          if(previous!=inputs.end() && !sameType(btf,previous->second,element,checked))conflicts.insert(global);
          else inputs[global]=element;
        }
      }
    }
    for(auto *global:conflicts)inputs.erase(global);
    return inputs;
  }
  std::string operand(Value *v) {
    if(auto *i=dyn_cast<Instruction>(v))return i->getFunction()->getName().str()+":instruction:"+std::to_string(positions[i]);
    return ::operand(v);
  }
  json::Object site(Instruction *i) {
    json::Object r{{"function",i->getFunction()->getName()},{"instruction",positions[i]}};
    if(auto loc=i->getDebugLoc()) {r["line"]=loc.getLine();r["file"]=loc->getFilename();r["directory"]=loc->getDirectory();}
    return r;
  }
  GlobalVariable *callbackTable(Value *address) {
    // Pointer-array strides preserve slots. Byte arithmetic, records and
    // merged pointers need a separate span/value-flow analysis.
    int64_t offset=0;
    auto *base=GetPointerBaseWithConstantOffset(address,offset,m.getDataLayout());
    if(auto *global=dyn_cast<GlobalVariable>(base->stripPointerCastsAndAliases()))
      if(auto found=callbackTables.find(global);found!=callbackTables.end() && !found->second.indexedStorage)
        return offset==0 ? global : nullptr;
    std::set<Value *> active;
    while(active.insert(address).second) {
      address=address->stripPointerCastsAndAliases();
      if(auto *g=dyn_cast<GlobalVariable>(address)) {
        auto found=callbackTables.find(g);
        return found!=callbackTables.end() && found->second.indexedStorage ? g : nullptr;
      }
      auto *gep=dyn_cast<GEPOperator>(address);if(!gep)return nullptr;
      Type *type=gep->getSourceElementType();
      while(auto *array=dyn_cast<ArrayType>(type))type=array->getElementType();
      if(!type->isPointerTy())return nullptr;
      address=gep->getPointerOperand();
    }
    return nullptr;
  }
  bool callbackTableFlow(LoadInst *load,Flow &out) {
    auto *g=callbackTable(load->getPointerOperand());if(!g)return false;
    auto &table=callbackTables.at(g);
    auto origin=site(load);origin["kind"]=!table.closedStorage ? "unclosed_callback_storage" :
      table.readonly ? "readonly_callback_table" : "private_callback_storage";
    origin["object"]=g->getName();origin["btf_variable"]=table.variable;
    origin["btf_prototype"]=table.prototype;if(recordFlows)out.origins.push_back(std::move(origin));
    if(!load->getType()->isPointerTy() || load->getType()->getPointerAddressSpace()!=0 ||
       m.getDataLayout().getTypeStoreSize(load->getType())!=8) {
      out.unknown.insert("partial_callback_table_load");return true;
    }
    out.targets.insert(table.values.targets.begin(),table.values.targets.end());
    out.unknown.insert(table.values.unknown.begin(),table.values.unknown.end());out.null|=table.values.null;
    return true;
  }
  unsigned variable(GlobalVariable *g) {
    auto ids=btf.find(BTF_KIND_VAR,g->getName());return ids.size()==1 ? ids[0] : 0;
  }
  unsigned prototype(Function *f) {
    auto cached=prototypes.find(f);if(cached!=prototypes.end())return cached->second;
    if(auto *record=ebpfos::binding(*f))
      return prototypes[f]=mdconst::extract<ConstantInt>(record->getOperand(1))->getZExtValue();
    // A specialization's parameter map indexes its original source contract,
    // even after its physical debug signature loses the bound inputs.
    if(auto origin=f->getFnAttribute("ebpfos.specialization.source");origin.isStringAttribute())
      if(auto *definition=m.getFunction(origin.getValueAsString());definition && definition!=f)
        return prototypes[f]=prototype(definition);
    auto ids=btf.find(BTF_KIND_FUNC,f->getName());
    if(ids.empty() && f->getSubprogram())ids=btf.find(BTF_KIND_FUNC,f->getSubprogram()->getName());
    if(ids.empty()) {
      // Native optimization can remove a FUNC while linked IR still has its
      // definition. Recover that definition's complete source contract from
      // an existing BTF type graph; this never supplies additional callees.
      auto *scope=f->getSubprogram();auto *signature=scope ? scope->getType() : nullptr;
      // NativeSet declarations carry the registered interface's complete
      // debug signature. Its BTF IDs belong to the native image: reconstruct
      // the equivalent prototype in this source graph rather than using those
      // numbers here. An ordinary unavailable declaration has no such fact.
      bool nativeDeclaration=false;
      if(f->isDeclaration() && f->getSection()==".ksyms" &&
         f->getCallingConv()==CallingConv::C) {
        auto *entry=f->getMetadata("ebpfos.native.entry");
        auto *name=entry && entry->getNumOperands()==4 ?
          dyn_cast<MDString>(entry->getOperand(1)) : nullptr;
        nativeDeclaration=name && name->getString()==f->getName();
      }
      if((f->isDeclaration() && !nativeDeclaration) || f->isVarArg() || !signature)
        return prototypes[f]=0;
      if(!sourceTypes)sourceTypes=std::make_unique<ImageTypes>(btfPath.c_str(),m.getDataLayout());
      unsigned id=sourceTypes->fromDebug(signature);auto *proto=btf.type(id);
      if(!proto || !btf_is_func_proto(proto) || btf_vlen(proto)!=f->arg_size() ||
         !abiType(btf,f->getReturnType(),proto->type))return prototypes[f]=0;
      for(auto &argument:f->args())
        if(!abiType(btf,argument.getType(),btf_params(proto)[argument.getArgNo()].type))return prototypes[f]=0;
      return prototypes[f]=id;
    }
    unsigned type=btf.strip(btf.type(ids[0])->type);
    // Optimized clones can leave multiple FUNC records with the same source
    // spelling. Accept them only when their source contracts agree.
    for(auto id:ids) {
      std::set<std::pair<unsigned,unsigned>> seen;
      if(!sameType(btf,type,btf.type(id)->type,seen))return prototypes[f]=0;
    }
    return prototypes[f]=type;
  }
  unsigned atOffset(unsigned id,int64_t offset) {
    id=btf.strip(id);auto *t=btf.type(id);if(!t || offset<0)return 0;
    if(btf_is_struct(t))for(unsigned i=0;i<btf_vlen(t);++i) {
      int64_t start=btf_member_bit_offset(t,i)/8;
      auto size=btf__resolve_size(btf.data,btf_members(t)[i].type);
      if(!btf_member_bitfield_size(t,i) && offset>=start && offset<start+size)
        return atOffset(btf_members(t)[i].type,offset-start);
    }
    if(btf_is_array(t)) {auto *a=btf_array(t);auto size=btf__resolve_size(btf.data,a->type);
      if(size>0 && offset<size*a->nelems)return atOffset(a->type,offset%size);}
    return offset==0 ? id : 0;
  }
  // A union load retains one nominal pointee only when every source view
  // is the same complete pointer cell. Do not select one union member by its
  // layout, or treat an integer/void/conflicting alternative as that pointer.
  unsigned uniformPointerPointee(unsigned id) {
    id=btf.strip(id);auto *record=btf.type(id);
    if(!record || !btf_is_union(record) || !btf_vlen(record) || record->size!=8 ||
       m.getDataLayout().getPointerSizeInBits(0)!=64)return 0;
    unsigned result=0;
    for(unsigned index=0;index<btf_vlen(record);++index) {
      auto member=btf_members(record)[index];
      auto *pointer=btf.type(btf.strip(member.type));
      if(btf_member_bit_offset(record,index) || btf_member_bitfield_size(record,index) ||
         !pointer || !btf_is_ptr(pointer))return 0;
      unsigned pointee=btf.strip(pointer->type);
      if(!pointee || (result && result!=pointee))return 0;
      result=pointee;
    }
    return result;
  }
  // Memory effects depend on the allocation's storage, not the layouts behind
  // its pointer members. Keep this proof out of objectType/addressField: a
  // matching storage view cannot select a callback prototype or producer set.
  bool effectStorageDescription(ImageTypes &types,unsigned id,DIType *source,
      std::set<std::pair<unsigned,DIType *>> &seen) {
    if(!id || !source)return !id && !source;
    auto *native=types.image.type(id);if(!native)return false;
    if(!seen.insert({id,source}).second)return true;
    auto *derived=dyn_cast<DIDerivedType>(source);
    if(btf_is_typedef(native) || btf_is_const(native) || btf_is_volatile(native) || btf_is_restrict(native)) {
      unsigned tag=btf_is_typedef(native) ? dwarf::DW_TAG_typedef : btf_is_const(native) ?
        dwarf::DW_TAG_const_type : btf_is_volatile(native) ? dwarf::DW_TAG_volatile_type : dwarf::DW_TAG_restrict_type;
      return derived && source->getTag()==tag && (!btf_is_typedef(native) || source->getName()==types.image.name(id)) &&
        effectStorageDescription(types,native->type,derived->getBaseType(),seen);
    }
    if(btf_is_ptr(native)) {
      if(!derived || source->getTag()!=dwarf::DW_TAG_pointer_type ||
         source->getSizeInBits()!=m.getDataLayout().getPointerSizeInBits(0))return false;
      std::vector<std::string> tags;
      std::function<bool(unsigned,DIType *)> pointee=[&](unsigned next,DIType *description) {
        if(!next)return !description;
        auto *type=types.image.type(next);if(!type)return false;
        if(btf_is_type_tag(type)) {tags.push_back(types.image.name(next));return pointee(type->type,description);}
        // A tagged void pointee has no DIType. Consume its native tags
        // before checking that absence; the pointer still checks every tag.
        if(!description)return false;
        if(btf_is_typedef(type) || btf_is_const(type) || btf_is_volatile(type) || btf_is_restrict(type)) {
          auto *qualifier=dyn_cast<DIDerivedType>(description);
          unsigned tag=btf_is_typedef(type) ? dwarf::DW_TAG_typedef : btf_is_const(type) ?
            dwarf::DW_TAG_const_type : btf_is_volatile(type) ? dwarf::DW_TAG_volatile_type : dwarf::DW_TAG_restrict_type;
          return qualifier && qualifier->getTag()==tag && (!btf_is_typedef(type) || description->getName()==types.image.name(next)) &&
            pointee(type->type,qualifier->getBaseType());
        }
        // Preserve the distinction between code and data pointers. Prototype
        // differences remain unavailable to target discovery; all matching
        // storage alternatives below retain their own unknown callback writes.
        if(btf_is_func_proto(type))return isa<DISubroutineType>(description);
        if(isa<DISubroutineType>(description))return false;
        if(btf_is_struct(type) || btf_is_union(type) || btf_is_fwd(type)) {
          auto *record=dyn_cast<DICompositeType>(description);
          bool isUnion=btf_is_union(type) || (btf_is_fwd(type) && btf_kflag(type));
          return record && record->getTag()==(isUnion ? dwarf::DW_TAG_union_type : dwarf::DW_TAG_structure_type) &&
            record->getName()==types.image.name(next);
        }
        return types.describes(next,description);
      };
      return pointee(native->type,derived->getBaseType()) && tags==ImageTypes::pointerTags(derived);
    }
    if(btf_is_struct(native) || btf_is_union(native)) {
      auto *record=dyn_cast<DICompositeType>(source);
      if(!record || record->isForwardDecl() || record->getTag()!=(btf_is_union(native) ?
         dwarf::DW_TAG_union_type : dwarf::DW_TAG_structure_type) ||
         record->getName()!=types.image.name(id) || record->getSizeInBits()!=uint64_t(native->size)*8)return false;
      SmallVector<DIDerivedType *,16> members;
      for(auto *element:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(element);
         member && member->getTag()==dwarf::DW_TAG_member && !member->isStaticMember())members.push_back(member);
      if(members.size()!=btf_vlen(native))return false;
      for(unsigned index=0;index<members.size();++index) {
        auto field=btf_members(native)[index];auto *member=members[index];
        auto bytes=btf__resolve_size(types.image.data,field.type);auto bits=btf_member_bitfield_size(native,index);
        if(bytes<0 || member->getName()!=btf__name_by_offset(types.image.data,field.name_off) ||
           member->getOffsetInBits()!=btf_member_bit_offset(native,index) ||
           member->getSizeInBits()!=(bits ? bits : uint64_t(bytes)*8) ||
           !effectStorageDescription(types,field.type,member->getBaseType(),seen))return false;
      }
      return true;
    }
    if(btf_is_array(native)) {
      auto *array=dyn_cast<DICompositeType>(source);
      if(!array || array->getTag()!=dwarf::DW_TAG_array_type || array->getElements().size()!=1)return false;
      auto *range=dyn_cast<DISubrange>(array->getElements()[0]);
      auto *count=range ? range->getCount().dyn_cast<ConstantInt *>() : nullptr;
      bool flexible=count && count->getValue().isAllOnes() && !array->getSizeInBits() && !btf_array(native)->nelems;
      return count && (flexible || (count->getValue().isIntN(32) && count->getZExtValue()==btf_array(native)->nelems)) &&
        effectStorageDescription(types,btf_array(native)->type,array->getBaseType(),seen);
    }
    return types.describes(id,source);
  }
  void indexLocalStorage(ImageTypes &types) {
    // A debug declaration describes this allocation's contents, not a
    // pointer cast or a register ABI. Require the whole native storage
    // graph and LLVM allocation to agree. Fragments, variable/multiple
    // objects and contradictory descriptions cannot supply an object type.
    std::set<AllocaInst *> rejected,effectRejected;std::map<AllocaInst *,unsigned> matched;
    DenseMap<DIType *,SmallVector<unsigned,2>> effectCandidates;
    auto storageCandidates=[&](DIType *source)->const SmallVector<unsigned,2> & {
      auto found=effectCandidates.find(source);
      if(found!=effectCandidates.end())return found->second;
      DIType *recordSource=source;
      while(auto *qualifier=dyn_cast_or_null<DIDerivedType>(recordSource)) {
        auto tag=qualifier->getTag();
        if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
           tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
        recordSource=qualifier->getBaseType();
      }
      SmallVector<unsigned,2> candidates;
      auto *record=dyn_cast_or_null<DICompositeType>(recordSource);
      if(record && !record->isForwardDecl() && record->getSizeInBits() &&
         (record->getTag()==dwarf::DW_TAG_structure_type || record->getTag()==dwarf::DW_TAG_union_type))
        for(auto id:types.image.find(record->getTag()==dwarf::DW_TAG_structure_type ?
            BTF_KIND_STRUCT : BTF_KIND_UNION,record->getName())) {
          std::set<std::pair<unsigned,DIType *>> seen;
          if(!types.declarationTags.count(id) && effectStorageDescription(types,id,recordSource,seen))
            candidates.push_back(id);
        }
      // The allocation may hold a pointer rather than a record. Its native
      // pointee graph can be ambiguous while every matching cell still holds
      // a data-record address. Keep all alternatives for effects without
      // choosing a pointee, callback field or parameter contract.
      if(auto *pointer=dyn_cast_or_null<DIDerivedType>(recordSource);
         pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type) {
        DIType *pointee=pointer->getBaseType();
        while(auto *qualifier=dyn_cast_or_null<DIDerivedType>(pointee)) {
          auto tag=qualifier->getTag();
          if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
             tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
          pointee=qualifier->getBaseType();
        }
        if(auto *target=dyn_cast_or_null<DICompositeType>(pointee);target &&
           (target->getTag()==dwarf::DW_TAG_structure_type || target->getTag()==dwarf::DW_TAG_union_type))
          for(unsigned id:types.pointers) {
            std::set<std::pair<unsigned,DIType *>> seen;
            if(!types.declarationTags.count(id) && effectStorageDescription(types,id,recordSource,seen))
              candidates.push_back(id);
          }
      }
      return effectCandidates.try_emplace(source,std::move(candidates)).first->second;
    };
    for(auto &f:m)for(auto &i:instructions(f)) {
      Value *address=nullptr;DILocalVariable *variable=nullptr;DIExpression *expression=nullptr;bool wholeStorage=false;
      if(auto *decl=dyn_cast<DbgDeclareInst>(&i)) {
        if(decl->getNumVariableLocationOps()!=1)continue;
        address=decl->getAddress();variable=decl->getVariable();expression=decl->getExpression();wholeStorage=expression->getNumElements()==0;
      } else if(auto *assignment=dyn_cast<DbgAssignIntrinsic>(&i)) {
        // Assignment tracking also records the source object at an alloca.
        // A fragment or an address adjustment does not describe its whole
        // storage, just as for a debug declaration.
        if(assignment->getAddressExpression()->getNumElements()!=0)continue;
        address=assignment->getAddress();variable=assignment->getVariable();expression=assignment->getExpression();wholeStorage=expression->getNumElements()==0;
      } else if(auto *value=dyn_cast<DbgValueInst>(&i)) {
        // Optimized debug values describe the allocation's contents only
        // when their complete expression dereferences that exact address.
        // An ordinary pointer value is not a declaration of its pointee.
        if(value->getNumVariableLocationOps()!=1)continue;
        expression=value->getExpression();
        if(expression->getNumElements()==0 || expression->getElement(0)!=dwarf::DW_OP_deref)continue;
        address=value->getValue();variable=value->getVariable();
        wholeStorage=expression->getNumElements()==1;
      } else continue;
      auto *local=address ? dyn_cast<AllocaInst>(address->stripPointerCasts()) : nullptr;
      if(!local)continue;
      auto *count=dyn_cast<ConstantInt>(local->getArraySize());
      auto &records=storageCandidates(variable->getType());
      bool effectValid=wholeStorage && local->getAddressSpace()==0 &&
        count && count->isOne() && !records.empty();
      for(auto record:records)effectValid &= matchesStorage(types,local->getAllocatedType(),record);
      if(!effectValid)effectRejected.insert(local);
      else for(auto record:records) {
        auto &views=localEffectStorage[local];
        if(!llvm::is_contained(views,record))views.push_back(record);
      }
      unsigned candidate=types.debugStorageRecord(variable->getType());
      if(!candidate)candidate=types.fromDebug(variable->getType());
      bool valid=wholeStorage && local->getAddressSpace()==0 &&
        count && count->isOne() && candidate && matchesStorage(types,local->getAllocatedType(),candidate);
      candidate=btf.strip(candidate);
      if(!valid)rejected.insert(local);
      else {
        auto found=matched.find(local);
        if(found!=matched.end() && found->second!=candidate) {
          rejected.insert(local);localConflicts.insert(local);
        }
        matched[local]=candidate;
      }
      localStorage[local]=candidate;
    }
    for(auto *local:rejected)localStorage[local]=0;
    for(auto *local:effectRejected)localEffectStorage.erase(local);
  }
  bool conflictingLocal(Value *address) {
    std::set<Value *> seen;
    while(seen.insert(address).second) {
      address=address->stripPointerCastsAndAliases();
      if(auto *local=dyn_cast<AllocaInst>(address))return localConflicts.count(local);
      auto *gep=dyn_cast<GEPOperator>(address);if(!gep)return false;
      address=gep->getPointerOperand();
    }
    return false;
  }
  int sourceParameter(Argument *arg) {
    auto *parent=arg->getParent();auto *p=btf.type(prototype(parent));
    if(!p || !btf_is_func_proto(p))return -1;
    unsigned parameter=arg->getArgNo();
    if(auto *map=sourceParameterKind!=~0U ? parent->getMetadata(sourceParameterKind) : nullptr) {
      if(map->getNumOperands()!=parent->arg_size())return -1;
      auto *position=mdconst::dyn_extract<ConstantInt>(map->getOperand(parameter));
      if(!position || position->getValue().getActiveBits()>32)return -1;
      parameter=position->getZExtValue();
      return parameter<btf_vlen(p) ? int(parameter) : -1;
    }
    if(arg->getType()->isPointerTy() && !arg->use_empty() && btf_vlen(p)==parent->arg_size()) {
      // Argument promotion can replace a record pointer with a pointer
      // field without changing arity or LLVM's opaque pointer type. An
      // explicitly lost source formal cannot type that physical argument.
      // Retained local declarations still describe their actual SSA values.
      // An unused physical input supplies no object access to misclassify.
      bool described=false,whole=false;
      for(auto &instruction:instructions(parent))if(auto *value=dyn_cast<DbgValueInst>(&instruction))
        if(value->getVariable()->getScope()->getSubprogram()==parent->getSubprogram() &&
           value->getVariable()->getArg()==parameter+1) {
          described=true;
          whole |= value->getExpression()->getNumElements()==0 &&
              value->getNumVariableLocationOps()==1 && value->getVariableLocationOp(0)==arg;
        }
      if(described && !whole)return -1;
    }
    if(btf_vlen(p)!=parent->arg_size()) {
      // Reduced signatures retain the source parameter's debug value mapping.
      // Do not use the reduced IR index to index the original BTF contract.
      std::set<unsigned> sourceParameters;
      for(auto &i:instructions(parent))if(auto *dbg=dyn_cast<DbgValueInst>(&i))
        if(dbg->getVariable()->getScope()->getSubprogram()==parent->getSubprogram() &&
           dbg->getVariable()->getArg() && dbg->getExpression()->getNumElements()==0 &&
           dbg->getNumVariableLocationOps()==1 && dbg->getVariableLocationOp(0)==arg)
          sourceParameters.insert(dbg->getVariable()->getArg()-1);
      if(sourceParameters.size()!=1)return -1;
      parameter=*sourceParameters.begin();
    }
    return parameter<btf_vlen(p) ? int(parameter) : -1;
  }
  unsigned objectType(Value *v,unsigned depth=0) {
    if(depth>24)return 0;
    v=v->stripPointerCasts();
    auto assumed=objectAssumptions.find(v);
    if(assumed!=objectAssumptions.end())return assumed->second;
    if(!objectTypePath.insert(v).second)return 0;
    unsigned result=objectTypeImpl(v,depth);
    objectTypePath.erase(v);return result;
  }
  unsigned sourceCallPrototype(CallBase *call,unsigned depth) {
    if(depth>24 || call->isInlineAsm() || call->hasOperandBundles() ||
       call->getFunctionType()->isVarArg())return 0;
    auto *value=call->getCalledOperand()->stripPointerCastsAndAliases();unsigned id=0;
    if(auto *callee=function(value))id=prototype(callee);
    else if(auto *load=dyn_cast<LoadInst>(value)) {
      auto *pointer=btf.type(btf.strip(addressType(load->getPointerOperand(),depth+1,load)));
      if(pointer && btf_is_ptr(pointer))id=btf.strip(pointer->type);
    } else if(auto *argument=dyn_cast<Argument>(value)) {
      auto *owner=btf.type(prototype(argument->getParent()));int index=sourceParameter(argument);
      auto *pointer=owner && btf_is_func_proto(owner) && index>=0 ?
        btf.type(btf.strip(btf_params(owner)[index].type)) : nullptr;
      if(pointer && btf_is_ptr(pointer))id=btf.strip(pointer->type);
    }
    auto *source=btf.type(id);
    if(!source || !btf_is_func_proto(source) || btf_vlen(source)!=call->arg_size() ||
       !abiType(btf,call->getType(),source->type))return 0;
    for(unsigned index=0;index<call->arg_size();++index)
      if(!abiType(btf,call->getArgOperand(index)->getType(),btf_params(source)[index].type))return 0;
    // This is the source signature, never a callee set or a return capability.
    // Unknown producers and all target compatibility obligations remain.
    return id;
  }
  unsigned embeddedObjectType(GEPOperator *gep,unsigned root) {
    auto *first=dyn_cast<ConstantInt>(gep->idx_begin()->get());
    if(!first || !first->isZero() || gep->getPointerAddressSpace() ||
       !isa<StructType>(gep->getResultElementType()))return 0;
    if(!sourceTypes)sourceTypes=std::make_unique<ImageTypes>(btfPath.c_str(),m.getDataLayout());
    // The native parent comes from the source value, not the LLVM record
    // spelling. With a zero instance index and a constant byte displacement,
    // unrelated representations of preceding members do not select this
    // subobject. Check its full storage below against the actual BTF member.
    APInt offset(m.getDataLayout().getIndexTypeSizeInBits(gep->getType()),0);
    if(!gep->accumulateConstantOffset(m.getDataLayout(),offset) || offset.isNegative() ||
       offset.getActiveBits()>63)return 0;
    std::set<unsigned> candidates,active;bool complete=true;
    std::function<void(unsigned,uint64_t,unsigned)> visit=[&](unsigned id,uint64_t at,unsigned depth) {
      id=btf.strip(id);auto *record=btf.type(id);auto bytes=btf__resolve_size(btf.data,id);
      if(depth>24 || !record || bytes<0){complete=false;return;}
      if(at>=uint64_t(bytes))return;
      if(btf_is_union(record)){complete=false;return;}
      if(!active.insert(id).second){complete=false;return;}
      auto leave=make_scope_exit([&]{active.erase(id);});
      if(!at && btf_is_struct(record) &&
         matchesStorage(*sourceTypes,gep->getResultElementType(),id))candidates.insert(id);
      if(btf_is_array(record)) {
        auto *array=btf_array(record);auto element=btf__resolve_size(btf.data,array->type);
        if(element<=0){complete=false;return;}
        visit(array->type,at%element,depth+1);
      } else if(btf_is_struct(record))
        for(unsigned index=0;index<btf_vlen(record);++index) {
          auto member=btf_members(record)[index];uint64_t bit=btf_member_bit_offset(record,index);
          if(btf_member_bitfield_size(record,index) || bit%8)continue;
          auto extent=btf__resolve_size(btf.data,member.type);
          if(extent<0 || bit/8>uint64_t(bytes) || uint64_t(extent)>uint64_t(bytes)-bit/8) {
            complete=false;return;
          }
          if(at>=bit/8 && at-bit/8<uint64_t(extent))visit(member.type,at-bit/8,depth+1);
        }
    };
    visit(root,offset.getZExtValue(),0);
    // Ambiguous union views cannot select a nominal record from its layout.
    return complete && candidates.size()==1 ? *candidates.begin() : 0;
  }
  unsigned assemblyReadObjectType(CallBase *call,unsigned depth) {
    auto found=assemblyReadAddresses.find(call);
    if(found==assemblyReadAddresses.end()) {
      Value *address=nullptr;
      if(auto text=ebpfos::assemblyMemoryEffectsSource(*call)) {
        auto summary=assemblyReadSources.find(*text);
        if(summary==assemblyReadSources.end())summary=assemblyReadSources.emplace(
          *text,ebpfos::assemblyMemoryEffectsFromSource(*text)).first;
        if(summary->second)address=ebpfos::assemblyPointerReadAddress(*call,*summary->second,
          [&](Value *address){return perCpuAddress(address,depth+1);});
      }
      found=assemblyReadAddresses.emplace(call,address).first;
    }
    auto *pointer=found->second ? btf.type(btf.strip(addressType(found->second,depth+1,call))) : nullptr;
    return pointer && btf_is_ptr(pointer) ? btf.strip(pointer->type) : 0;
  }
  struct CpuSource { GlobalVariable *object; int64_t offset; };
  unsigned cpuTemplateType(GlobalVariable *object) {
    unsigned var=variable(object);bool perCpu=false;
    for(auto section:btf.find(BTF_KIND_DATASEC,".data..percpu"))
      for(unsigned index=0;index<btf_vlen(btf.type(section));++index)
        perCpu |= btf_var_secinfos(btf.type(section))[index].type==var;
    unsigned native=var ? btf.strip(btf.type(var)->type) : 0;
    if(!sourceTypes)sourceTypes=std::make_unique<ImageTypes>(btfPath.c_str(),m.getDataLayout());
    return perCpu && native && btf__resolve_size(btf.data,native)>0 &&
      matchesStorage(*sourceTypes,object->getValueType(),native) ? native : 0;
  }
  std::optional<CpuSource> currentCpuSource(Value *value,unsigned depth=0) {
    if(depth>24 || m.getDataLayout().getPointerSizeInBits(0)!=64)return std::nullopt;
    if(auto *call=dyn_cast<CallBase>(value))if(auto *object=ebpfos::cpuSelectionSource(*call)) {
      // Producer IDs refer to the descriptor image, not this source BTF.
      // Recover the original VAR from the actual symbol and verify its
      // complete physical layout and source per-CPU storage membership.
      if(cpuTemplateType(object))return CpuSource{object,0};
      return std::nullopt;
    }
    auto *cast=dyn_cast<IntToPtrInst>(value);
    if(!cast || cast->getType()->getPointerAddressSpace() ||
       !cast->getOperand(0)->getType()->isIntegerTy(64))return std::nullopt;
    auto *add=dyn_cast<Operator>(cast->getOperand(0));
    if(!add || add->getOpcode()!=Instruction::Add)return std::nullopt;
    for(unsigned i=0;i<2;++i) {
      if(!x86_effects::currentCpuOffset(add->getOperand(i),m,cpuOffsetInstructions))continue;
      auto *bits=dyn_cast<Operator>(add->getOperand(1-i));
      if(!bits || bits->getOpcode()!=Instruction::PtrToInt || !bits->getType()->isIntegerTy(64))continue;
      auto *address=bits->getOperand(0);
      if(!address->getType()->isPointerTy() || address->getType()->getPointerAddressSpace())continue;
      int64_t offset=0;
      auto *object=dyn_cast<GlobalVariable>(GetPointerBaseWithConstantOffset(address,offset,m.getDataLayout()));
      if(!object || object->getAddressSpace() || object->isExternallyInitialized())continue;
      // Exposure preserves the source template in metadata. The same exact
      // current-CPU selector can still name its instance after storage becomes
      // an external symbol. Require both the retained initializer and the
      // original BTF per-CPU VAR/layout; a .ksyms declaration alone proves none.
      bool defined=object->hasDefinitiveInitializer() &&
        object->getSection().starts_with(".data..percpu");
      bool exposed=ebpfos::cpuSelectionInitializer(*object) && cpuTemplateType(object);
      if(!defined && !exposed)continue;
      unsigned native=objectType(object,depth+1);
      if(!sourceTypes)sourceTypes=std::make_unique<ImageTypes>(btfPath.c_str(),m.getDataLayout());
      auto bytes=btf__resolve_size(btf.data,native);
      if(!native || bytes<0 || offset<0 || offset>bytes ||
         !matchesStorage(*sourceTypes,object->getValueType(),native))continue;
      // This is the source object's current CPU instance. The integer load
      // selects that instance; it supplies neither arbitrary pointer trust
      // nor a new prototype. Preserve an interior byte offset separately.
      return CpuSource{object,offset};
    }
    return std::nullopt;
  }
  Value *currentCpuInput(Value *value) {
    // The original input remains the source storage domain. An exact GS
    // selector changes its CPU instance, not its type or access extent.
    if(m.getDataLayout().getPointerSizeInBits(0)!=64)return nullptr;
    auto *cast=dyn_cast<IntToPtrInst>(value);
    if(!cast || cast->getType()->getPointerAddressSpace() ||
       !cast->getOperand(0)->getType()->isIntegerTy(64))return nullptr;
    auto *sum=dyn_cast<Operator>(cast->getOperand(0));
    if(!sum || sum->getOpcode()!=Instruction::Add)return nullptr;
    for(unsigned index=0;index<2;++index) {
      if(!x86_effects::currentCpuOffset(sum->getOperand(index),m,cpuOffsetInstructions))continue;
      auto *bits=dyn_cast<Operator>(sum->getOperand(1-index));
      if(!bits || bits->getOpcode()!=Instruction::PtrToInt || !bits->getType()->isIntegerTy(64))continue;
      auto *input=bits->getOperand(0);
      // Definitions retain the stronger template/layout rule above. Dynamic
      // inputs require the source BTF per-CPU pointer qualifier; unknown
      // integer offsets, unqualified pointers and casts provide no domain.
      if((isa<Argument>(input) || isa<LoadInst>(input)) && perCpuAddress(input))return input;
    }
    return nullptr;
  }
  // A finite address selection may name several native pointer fields with
  // one pointee type. Preserve that type without choosing a field or its
  // callback producers. Check every literal offset; unknown indices, scalar
  // members, changed pointees and incomplete spans retain their uncertainty.
  unsigned finitePointerLoadType(Value *address,unsigned depth) {
    if(depth>24 || !address->getType()->isPointerTy() ||
       address->getType()->getPointerAddressSpace() || m.getDataLayout().isNonIntegralPointerType(address->getType()) ||
       m.getDataLayout().getPointerSizeInBits(0)!=64 ||
       m.getDataLayout().getIndexTypeSizeInBits(address->getType())!=64)return 0;
    int64_t displacement=0;
    auto *base=GetPointerBaseWithConstantOffset(address,displacement,m.getDataLayout());
    auto *gep=dyn_cast<GEPOperator>(base);if(!gep || gep->getPointerAddressSpace())return 0;
    MapVector<Value *,APInt> indices;APInt constant(64,0);
    if(!gep->collectOffset(m.getDataLayout(),64,indices,constant) || indices.size()!=1)return 0;
    std::set<Value *> pending{indices.front().first},seen;std::set<int64_t> values;
    while(!pending.empty()) {
      auto *value=*pending.begin();pending.erase(pending.begin());
      if(!seen.insert(value).second)continue;
      if(seen.size()>512 || !value->getType()->isIntegerTy() || value->getType()->getIntegerBitWidth()>64)return 0;
      if(auto *number=dyn_cast<ConstantInt>(value))values.insert(number->getValue().sextOrTrunc(64).getSExtValue());
      else if(auto *phi=dyn_cast<PHINode>(value))for(auto &input:phi->incoming_values())pending.insert(input);
      else if(auto *select=dyn_cast<SelectInst>(value)) {
        pending.insert(select->getTrueValue());pending.insert(select->getFalseValue());
      } else if(auto *freeze=dyn_cast<FreezeInst>(value)) {
        // A frozen poison/undef integer may be any bit pattern. Its input's
        // finite arms constrain it only when that input is already defined.
        if(!isGuaranteedNotToBeUndefOrPoison(freeze->getOperand(0)))return 0;
        pending.insert(freeze->getOperand(0));
      }
      else return 0;
    }
    unsigned root=objectType(gep->getPointerOperand(),depth+1),result=0;
    auto *native=btf.type(root);auto extent=root ? btf__resolve_size(btf.data,root) : -1;
    if(values.empty() || !native || (!btf_is_struct(native) && !btf_is_array(native)) || extent<0)return 0;
    for(auto value:values) {
      auto at=APInt(64,value).sext(128)*indices.front().second.sext(128)+
        constant.sext(128)+APInt(64,displacement).sext(128);
      if(at.isNegative() || at.ugt(APInt(128,uint64_t(extent))))return 0;
      auto offset=at.getZExtValue();auto width=m.getDataLayout().getPointerSize();
      if(width>uint64_t(extent)-offset)return 0;
      auto *pointer=btf.type(btf.strip(atOffset(root,offset)));
      if(!pointer || !btf_is_ptr(pointer))return 0;
      unsigned child=btf.strip(pointer->type);auto *pointee=btf.type(child);
      if(!pointee || (!btf_is_struct(pointee) && !btf_is_union(pointee)) || (result && result!=child))return 0;
      result=child;
    }
    return result;
  }
  unsigned objectTypeImpl(Value *v,unsigned depth) {
    if(depth>24)return 0;
    v=v->stripPointerCasts();
    if(auto cpu=currentCpuSource(v,depth);cpu && !cpu->offset)
      return objectType(cpu->object,depth+1);
    if(auto *input=currentCpuInput(v))return objectType(input,depth+1);
    if(auto *cast=dyn_cast<IntToPtrInst>(v))
      if(!cast->getType()->getPointerAddressSpace() && cast->getOperand(0)->getType()->isIntegerTy(
           m.getDataLayout().getPointerSizeInBits(0)))
        if(auto *call=dyn_cast<CallBase>(cast->getOperand(0));call && call->isInlineAsm())
          return assemblyReadObjectType(call,depth);
    if(isa<PHINode>(v) || isa<SelectInst>(v) || isa<FreezeInst>(v)) {
      // Pointer merges retain a source object type only when every live
      // input has that same nominal BTF identity. A backedge supplies no
      // additional object; a cycle without a typed seed proves nothing.
      std::set<Value *> pending{v},seen,leaves;unsigned result=0;
      while(!pending.empty()) {
        auto *input=(*pending.begin())->stripPointerCasts();pending.erase(pending.begin());
        if(!seen.insert(input).second)continue;
        if(auto *phi=dyn_cast<PHINode>(input)) {
          for(auto &value:phi->incoming_values())pending.insert(value);
        } else if(auto *select=dyn_cast<SelectInst>(input)) {
          pending.insert(select->getTrueValue());pending.insert(select->getFalseValue());
        } else if(auto *freeze=dyn_cast<FreezeInst>(input)) {
          if(!freezePreservesInputs(freeze,nullptr))return 0;
          pending.insert(freeze->getOperand(0));
        } else leaves.insert(input);
      }
      // A pointer load along a backedge is not a new arbitrary object. Find
      // an independent nominal seed, then check every leaf under that seed.
      // Unknown leaves and a changed pointee type still reject the merge.
      for(auto *input:leaves)if(unsigned type=objectType(input,depth+1)) {
        if(result && result!=type)return 0;
        result=type;
      }
      if(!result)return 0;
      objectAssumptions[v]=result;bool valid=true;
      for(auto *input:leaves) {
        // A query can start at a backedge rather than its merge. Recheck
        // that leaf under the independently established seed; the merge's
        // assumption terminates the cycle and every leaf still must agree.
        bool active=objectTypePath.erase(input);
        valid &= objectType(input,depth+1)==result;
        if(active)objectTypePath.insert(input);
      }
      objectAssumptions.erase(v);
      if(!valid)return 0;
      return result;
    }
    if(auto *g=dyn_cast<GlobalVariable>(v)) {
      auto id=variable(g);if(id)return btf.strip(btf.type(id)->type);
      auto source=sourceStorage.find(g);return source!=sourceStorage.end() ? btf.strip(source->second.object) : 0;
    }
    if(auto *local=dyn_cast<AllocaInst>(v)) {
      if(localConflicts.count(local))return 0;
      auto found=localStorage.find(local);
      return found!=localStorage.end() ? found->second : 0;
    }
    if(auto *gep=dyn_cast<GEPOperator>(v)) {
      // A constant embedded projection follows the source object's BTF graph.
      if(gep->getNumIndices()>1) {
        unsigned root=objectType(gep->getPointerOperand(),depth+1);
        return root ? embeddedObjectType(gep,root) : 0;
      }
      // Advancing a record pointer selects another instance of its native
      // type. Use the actual seed and its complete physical stride.
      if(gep->getNumIndices()!=1 || gep->getPointerAddressSpace()!=0 ||
         !isa<StructType>(gep->getSourceElementType()))return 0;
      unsigned root=objectType(gep->getPointerOperand(),depth+1);
      auto *native=btf.type(root);
      if(!native || (!btf_is_struct(native) && !btf_is_union(native)))return 0;
      if(!sourceTypes)sourceTypes=std::make_unique<ImageTypes>(btfPath.c_str(),m.getDataLayout());
      return matchesStorage(*sourceTypes,gep->getSourceElementType(),root) ? root : 0;
    }
    if(auto *a=dyn_cast<Argument>(v)) {auto id=prototype(a->getParent());auto *p=btf.type(id);
      int parameter=sourceParameter(a);
      if(parameter>=0) {
        auto *t=btf.type(btf.strip(btf_params(p)[parameter].type));
        if(t && btf_is_ptr(t) && btf.strip(t->type))return btf.strip(t->type);
      }
      // An erased private parameter may still receive one nominal object
      // type at every retained source call. Public/address-taken entries,
      // missing actuals and disagreeing objects supply no such fact.
      if(!closedInputs(a->getParent()))return 0;
      unsigned result=0;
      for(auto *call:effectCallers[a->getParent()]) {
        auto *actual=actualArgument(call,a);
        unsigned type=actual ? objectType(actual,depth+1) : 0;
        if(!type || (result && result!=type))return 0;
        result=type;
      }
      return result;
    }
    if(auto *l=dyn_cast<LoadInst>(v)) {
      unsigned slot=btf.strip(addressType(l->getPointerOperand(),depth+1,l));auto *t=btf.type(slot);
      if(t && btf_is_ptr(t))return btf.strip(t->type);
      if(!l->getType()->isPointerTy() || l->getType()->getPointerAddressSpace())return 0;
      if(unsigned pointee=uniformPointerPointee(slot))return pointee;
      return finitePointerLoadType(l->getPointerOperand(),depth+1);
    }
    if(auto *call=dyn_cast<CallBase>(v)) {
      if(call->isInlineAsm()) {
        // Retain the native pointee of the loaded slot, just as for an IR
        // load. This supplies no lifetime, bounds, non-NULL or write authority.
        return call->getType()->isPointerTy() ? assemblyReadObjectType(call,depth) : 0;
      }
      {
      auto *callee=function(call->getCalledOperand());
      auto *p=btf.type(callee ? prototype(callee) : sourceCallPrototype(call,depth));
      auto *t=p && btf_is_func_proto(p) ? btf.type(btf.strip(p->type)) : nullptr;
      return t && btf_is_ptr(t) ? btf.strip(t->type) : 0;
      }
    }
    return 0;
  }
  Field leafField(unsigned type,int64_t offset,unsigned depth=0) {
    if(depth>24 || offset<0)return {0,0};
    type=btf.strip(type);auto *t=btf.type(type);if(!t)return {0,0};
    if(btf_is_array(t)) {
      auto *array=btf_array(t);auto size=btf__resolve_size(btf.data,array->type);
      return size>0 && offset<size*array->nelems ? leafField(array->type,offset%size,depth+1) : Field{0,0};
    }
    if(btf_is_struct(t))for(unsigned i=0;i<btf_vlen(t);++i) {
      auto &member=btf_members(t)[i];auto start=btf_member_bit_offset(t,i)/8;
      auto size=btf__resolve_size(btf.data,member.type);
      if(btf_member_bitfield_size(t,i) || btf_member_bit_offset(t,i)%8 || size<=0 ||
         offset<start || offset>=start+size)continue;
      auto *child=btf.type(btf.strip(member.type));
      if(child && (btf_is_struct(child) || btf_is_array(child)))return leafField(member.type,offset-start,depth+1);
      return {type,offset};
    }
    return {type,offset};
  }
  bool recordAddressSafe(Value *address,const std::function<ConstantRange(Value *)> &range={},
                         uint64_t bytes=8,int64_t displacement=0) {
    int64_t offset=0;auto &layout=m.getDataLayout();
    auto *base=GetPointerBaseWithConstantOffset(address,offset,layout);
    auto *gep=dyn_cast<GEPOperator>(base);
    if(!gep || !isa<StructType>(gep->getSourceElementType()) ||
       isa<ConstantInt>(gep->idx_begin()->get()))return true;
    auto extent=layout.getTypeAllocSize(gep->getSourceElementType());
    if(extent.isScalable() || !extent.getFixedValue() || extent.getFixedValue()>INT64_MAX ||
       layout.getIndexTypeSizeInBits(gep->getType())!=64)return false;
    // Multiplication modulo 2^64 preserves a power-of-two record stride.
    // Other strides can move an apparent member onto a different field.
    if(isPowerOf2_64(extent.getFixedValue()))return true;
    MapVector<Value *,APInt> indices;APInt constant(64,0);
    if(!gep->collectOffset(layout,64,indices,constant) || indices.size()!=1 ||
       indices.front().first!=gep->idx_begin()->get() ||
       indices.front().second!=APInt(64,extent.getFixedValue()))return false;
    auto *index=indices.front().first;
    if(!index->getType()->isIntegerTy() || index->getType()->getIntegerBitWidth()>64)return false;
    // Constant ranges alone can lose the zero/sign extension of a source
    // index. Known bits constrain the same defined value; they grant no
    // allocation bounds or pointer authority.
    auto values=(range ? range(index) : computeConstantRange(index,true)).intersectWith(
      ConstantRange::fromKnownBits(computeKnownBits(index,layout),true));
    // Sign extension correlates the high bits with the sign bit; an
    // unconstrained KnownBits pair cannot encode that finite signed span.
    if(auto *cast=dyn_cast<CastInst>(index);cast &&
       (cast->getOpcode()==Instruction::ZExt || cast->getOpcode()==Instruction::SExt))
      values=values.intersectWith(ConstantRange::getFull(
        cast->getOperand(0)->getType()->getIntegerBitWidth()).castOp(
          cast->getOpcode(),index->getType()->getIntegerBitWidth()));
    values=values.sextOrTrunc(64);
    if(values.isEmptySet())return false;
    auto stride=APInt(128,extent.getFixedValue());
    auto at=constant.sext(128)+APInt(64,offset).sext(128)+APInt(64,displacement).sext(128);
    auto low=values.getSignedMin().sext(128)*stride+at;
    auto high=values.getSignedMax().sext(128)*stride+at+APInt(128,bytes ? bytes-1 : 0);
    return !low.slt(APInt::getSignedMinValue(64).sext(128)) &&
           !high.sgt(APInt::getSignedMaxValue(64).sext(128));
  }
  unsigned zeroStorageRecord(Type *physical,unsigned root) {
    if(!isa<StructType>(physical))return 0;
    if(!sourceTypes)sourceTypes=std::make_unique<ImageTypes>(btfPath.c_str(),m.getDataLayout());
    std::set<unsigned> candidates,active;bool complete=true;
    std::function<void(unsigned,unsigned)> visit=[&](unsigned id,unsigned depth) {
      id=btf.strip(id);auto *record=btf.type(id);
      if(depth>24 || !record){complete=false;return;}
      if(!btf_is_struct(record) && !btf_is_union(record))return;
      if(!active.insert(id).second){complete=false;return;}
      auto leave=make_scope_exit([&]{active.erase(id);});
      if(matchesStorage(*sourceTypes,physical,id))candidates.insert(id);
      for(unsigned index=0;index<btf_vlen(record);++index) {
        auto member=btf_members(record)[index];
        if(btf_member_bitfield_size(record,index) || btf_member_bit_offset(record,index))continue;
        auto size=btf__resolve_size(btf.data,member.type);
        if(size<0 || uint64_t(size)>record->size){complete=false;return;}
        visit(member.type,depth+1);
      }
    };
    visit(root,0);
    return complete && candidates.size()==1 ? *candidates.begin() : 0;
  }
  Field addressField(Value *address,unsigned depth=0,Instruction *use=nullptr) {
    if(depth>24)return {0,0};
    if(conflictingLocal(address))return {0,0};
    if(!recordAddressSafe(address))return {0,0};
    if(auto field=unionCodeStore(address,use))return *field;
    int64_t offset=0;Value *base=GetPointerBaseWithConstantOffset(address,offset,m.getDataLayout());
    if(auto cpu=currentCpuSource(base,depth)) {
      if(__builtin_add_overflow(offset,cpu->offset,&offset))return {0,0};
      unsigned native=objectType(cpu->object,depth+1);
      return native && atOffset(native,offset) ? leafField(native,offset) : Field{0,0};
    }
    unsigned id=objectType(base,depth+1);
    if(id && atOffset(id,offset))return leafField(id,offset);
    // A retained native source view describes this SSA address. Consult it
    // before an LLVM record spelling: LTO merges records with equal layouts,
    // so that spelling can name an unrelated native field.
    std::optional<Field> selected;
    auto found=sourceViews.find(base);
    if(found!=sourceViews.end())for(auto &view:found->second) {
      if(!viewApplies(view,use ? use : dyn_cast<Instruction>(address)))continue;
      int64_t delta;
      if(__builtin_sub_overflow(offset,view.offset,&delta) || !atOffset(view.record,delta))continue;
      auto field=leafField(view.record,delta);
      if(selected && *selected!=field)return {0,0};
      selected=field;
    }
    if(selected)return *selected;
    if(auto *gep=dyn_cast<GEPOperator>(address)) {
      // LTO's record name describes physical storage, not source identity.
      // Follow an indexed aggregate only from its actual native object and
      // check the complete LLVM representation before selecting a member.
      unsigned native=objectType(gep->getPointerOperand(),depth+1);
      if(!native || gep->getPointerAddressSpace())return {0,0};
      if(!sourceTypes)sourceTypes=std::make_unique<ImageTypes>(btfPath.c_str(),m.getDataLayout());
      Type *physical=gep->getSourceElementType();
      if(!matchesStorage(*sourceTypes,physical,native)) {
        // Clang can address a native anonymous record through its containing
        // object (including a union) without an intervening byte GEP. Keep
        // the actual object's BTF graph and require one complete storage
        // projection at offset zero. A changed first stride, equal-layout
        // alternatives or an unrelated LLVM spelling supplies no identity.
        auto *first=dyn_cast<ConstantInt>(gep->idx_begin()->get());
        if(!first || !first->isZero())return {0,0};
        native=zeroStorageRecord(physical,native);
        if(!native)return {0,0};
      }
      bool first=true;
      for(auto &index:gep->indices()) {
        if(first){first=false;continue;}
        native=btf.strip(native);auto *record=btf.type(native);
        if(auto *array=dyn_cast<ArrayType>(physical)) {
          if(!record || !btf_is_array(record) || array->getNumElements()!=btf_array(record)->nelems)return {0,0};
          native=btf_array(record)->type;physical=array->getElementType();
          // The instance index changes neither the element's native fields
          // nor their producer sets. Scalar arrays have no record field.
          if(!isa<StructType>(physical) && !isa<ArrayType>(physical))return {0,0};
        } else if(auto *layout=dyn_cast<StructType>(physical)) {
          auto *member=dyn_cast<ConstantInt>(index);
          if(!record || !btf_is_struct(record) || !member ||
             member->getValue().getActiveBits()>32 || member->getZExtValue()>=layout->getNumElements())return {0,0};
          unsigned number=member->getZExtValue();
          uint64_t bytes=m.getDataLayout().getStructLayout(layout)->getElementOffset(number);
          auto field=leafField(native,bytes);unsigned leaf=0;
          physical=layout->getElementType(number);
          for(unsigned i=0;i<btf_vlen(record);++i) {
            auto &source=btf_members(record)[i];
            if(btf_member_bitfield_size(record,i) || btf_member_bit_offset(record,i)!=bytes*8 ||
               !matchesStorage(*sourceTypes,physical,source.type))continue;
            if(leaf)return {0,0};
            leaf=source.type;
          }
          if(!leaf)return {0,0};
          // A scalar member is the final native field. Further arithmetic
          // cannot be reinterpreted as an aggregate instance selection.
          if(!isa<StructType>(physical) && !isa<ArrayType>(physical))
            return &index==&*std::prev(gep->idx_end()) ? field : Field{0,0};
          native=leaf;
        } else return {0,0};
      }
      return leafField(native,0);
    }
    return {0,0};
  }
  bool unionCodeSlots(unsigned type,int64_t offset,std::map<Field,std::set<unsigned>> &slots,
                      bool overlay=false,unsigned depth=0) {
    if(depth>24 || offset<0)return false;
    type=btf.strip(type);auto *record=btf.type(type);
    auto extent=record ? btf__resolve_size(btf.data,type) : -1;
    if(extent<0 || offset>extent || m.getDataLayout().getPointerSize()>uint64_t(extent-offset))return false;
    if(btf_is_array(record)) {
      auto *array=btf_array(record);auto bytes=btf__resolve_size(btf.data,array->type);
      return bytes>0 && unionCodeSlots(array->type,offset%bytes,slots,overlay,depth+1);
    }
    if(!btf_is_struct(record) && !btf_is_union(record)) {
      // A callback array element has no supported nominal record/member
      // here. Do not ignore it and select another overlapping alternative.
      auto *proto=btf_is_ptr(record) ? btf.type(btf.strip(record->type)) : nullptr;
      return !overlay || !proto || !btf_is_func_proto(proto);
    }
    overlay |= btf_is_union(record);
    for(unsigned i=0;i<btf_vlen(record);++i) {
      auto &member=btf_members(record)[i];
      if(btf_member_bitfield_size(record,i) || btf_member_bit_offset(record,i)%8)continue;
      int64_t start=btf_member_bit_offset(record,i)/8;
      auto bytes=btf__resolve_size(btf.data,member.type);
      if(bytes<0)return false;
      if(!bytes || offset<start || offset-start>=bytes)continue;
      if(m.getDataLayout().getPointerSize()>uint64_t(bytes-(offset-start)))return false;
      auto *pointer=btf.type(btf.strip(member.type));
      auto *proto=pointer && btf_is_ptr(pointer) ? btf.type(btf.strip(pointer->type)) : nullptr;
      if(overlay && offset==start && bytes==m.getDataLayout().getPointerSize() &&
         proto && btf_is_func_proto(proto))
        slots[{type,start}].insert(btf.strip(pointer->type));
      else if(!unionCodeSlots(member.type,offset-start,slots,overlay,depth+1))return false;
    }
    return true;
  }
  std::optional<Field> unionCodeStore(Value *address,Instruction *use) {
    // A code-address store can change a union from an ordinary data view
    // to its callback view. Attribute it to that actual native code slot,
    // rather than making the unrelated data member code storage everywhere.
    Value *value=nullptr,*destination=nullptr;
    if(auto *store=dyn_cast_or_null<StoreInst>(use)) {
      value=store->getValueOperand();destination=store->getPointerOperand();
    } else if(auto *store=dyn_cast_or_null<AtomicRMWInst>(use)) {
      if(store->getOperation()!=AtomicRMWInst::Xchg)return {};
      value=store->getValOperand();destination=store->getPointerOperand();
    } else if(auto *store=dyn_cast_or_null<AtomicCmpXchgInst>(use)) {
      value=store->getNewValOperand();destination=store->getPointerOperand();
    }
    if(destination!=address || !value || !address->getType()->isPointerTy() ||
       address->getType()->getPointerAddressSpace())return {};
    auto *target=function(value);
    if(!target)if(auto *cast=dyn_cast<Operator>(value);
       cast && cast->getOpcode()==Instruction::PtrToInt)target=function(cast->getOperand(0));
    auto width=m.getDataLayout().getTypeStoreSize(value->getType());
    if(!target || width.isScalable() || width.getFixedValue()!=m.getDataLayout().getPointerSize())return {};
    int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(address,offset,m.getDataLayout());
    unsigned root=objectType(base);
    if(!root)return {};
    // A directly typed callback already supplies its own field identity.
    auto *pointer=btf.type(btf.strip(atOffset(root,offset)));
    auto *proto=pointer && btf_is_ptr(pointer) ? btf.type(btf.strip(pointer->type)) : nullptr;
    if(proto && btf_is_func_proto(proto))return {};
    std::map<Field,std::set<unsigned>> slots;
    if(!unionCodeSlots(root,offset,slots))return {};
    for(auto &view:sourceViews[base]) {
      int64_t embedding,delta;
      if(!viewApplies(view,use) || __builtin_sub_overflow(int64_t(0),view.offset,&embedding) ||
         !embeddedRecord(view.record,root,embedding) ||
         __builtin_sub_overflow(offset,view.offset,&delta))continue;
      if(!unionCodeSlots(view.record,delta,slots))return {};
    }
    // Select storage before checking the prototype. Multiple alternatives
    // are ambiguous even if only one happens to fit the stored function.
    if(slots.size()!=1 || slots.begin()->second.size()!=1)return {};
    auto field=slots.begin()->first;auto *record=btf.type(field.first);
    if(!record || !btf_is_struct(record))return {};
    std::set<std::pair<unsigned,unsigned>> seen;
    if(!sameType(btf,*slots.begin()->second.begin(),prototype(target),seen))return {};
    return field;
  }
  bool viewApplies(const SourceView &view,Instruction *use) {
    // The same SSA allocation can be cast differently on separate branches.
    // A known use can rely only on source declarations that dominate it.
    // Without a use location, only entry-block declarations can supply a
    // function-wide view. A branch-local declaration proves no such fact.
    if(!use)return llvm::any_of(view.definitions,[&](auto *definition) {
      return definition->getParent()==&definition->getFunction()->getEntryBlock();
    });
    auto &dominators=sourceDominators[use->getFunction()];
    if(!dominators)dominators=std::make_unique<DominatorTree>(*use->getFunction());
    return llvm::any_of(view.definitions,[&](auto *definition) {
      return definition->getFunction()==use->getFunction() && dominators->dominates(definition,use);
    });
  }
  const SmallVector<unsigned,2> &recordEffectAliases(unsigned id) {
    id=btf.strip(id);
    unsigned count=btf__type_cnt(btf.data);
    if(count!=effectAliasTypeCount) {effectRecordAliases.clear();effectAliasTypeCount=count;}
    auto found=effectRecordAliases.find(id);
    if(found!=effectRecordAliases.end())return found->second;
    SmallVector<unsigned,2> aliases{id};auto *record=btf.type(id);
    if(record && (btf_is_struct(record) || btf_is_union(record)))
      for(unsigned candidate:btf.find(btf_kind(record),btf.name(id))) {
        if(candidate==id)continue;
        std::set<std::pair<unsigned,unsigned>> seen;
        if(btf.sameGraph(id,candidate,seen))aliases.push_back(candidate);
      }
    return effectRecordAliases.emplace(id,std::move(aliases)).first->second;
  }
  bool sameEffectRecord(unsigned left,unsigned right) {
    left=btf.strip(left);right=btf.strip(right);
    auto *record=btf.type(left);
    return record && (btf_is_struct(record) || btf_is_union(record)) &&
      llvm::is_contained(recordEffectAliases(left),right);
  }
  bool embeddedRecord(unsigned parent,unsigned child,int64_t offset,std::set<unsigned> seen={},
                      bool effectAliases=false) {
    parent=btf.strip(parent);child=btf.strip(child);auto *record=btf.type(parent);
    if(offset<0 || !record || (!btf_is_struct(record) && !btf_is_union(record) && !btf_is_array(record)) ||
       !seen.insert(parent).second)return false;
    if(btf_is_array(record)) {
      auto *array=btf_array(record);unsigned element=btf.strip(array->type);
      auto *type=btf.type(element);auto size=btf__resolve_size(btf.data,element);
      if(!type || size<=0 || (!btf_is_struct(type) && !btf_is_union(type) && !btf_is_array(type)) ||
         (array->nelems ? uint64_t(offset/size)>=array->nelems : offset!=0))return false;
      int64_t within=offset%size;
      if(!within && (element==child || (effectAliases && sameEffectRecord(element,child))))return true;
      return embeddedRecord(element,child,within,seen,effectAliases);
    }
    for(unsigned i=0;i<btf_vlen(record);++i) {
      if(btf_member_bitfield_size(record,i) || btf_member_bit_offset(record,i)%8)continue;
      unsigned member=btf.strip(btf_members(record)[i].type);auto *type=btf.type(member);
      int64_t start=btf_member_bit_offset(record,i)/8;
      if(!type || (!btf_is_struct(type) && !btf_is_union(type) && !btf_is_array(type)) || offset<start)continue;
      int64_t delta=offset-start;
      if(!delta && (member==child || (effectAliases && sameEffectRecord(member,child))))return true;
      if(btf_is_array(type)) {
        // A flexible tail's first element can identify its declared
        // container, but supplies no array capacity or allocation bounds.
        // Non-tail zero-length arrays do not establish that relationship.
        if(!btf_array(type)->nelems &&
           (!btf_is_struct(record) || i+1!=btf_vlen(record) || start!=record->size))continue;
        if(embeddedRecord(member,child,delta,seen,effectAliases))return true;
        continue;
      }
      if(delta<int64_t(type->size) && embeddedRecord(member,child,delta,seen,effectAliases))return true;
    }
    return false;
  }
  void indexIdentityEffects() {
    // A PHI whose incoming values are the same SSA pointer is an identity,
    // including LCSSA PHIs introduced between container_of and its source
    // declaration. Preserve that declaration on the actual native child for
    // memory effects only. Distinct inputs, cycles and freeze are not identities.
    decltype(effectSourceViews) pending;
    std::map<Value *,std::set<Value *>> aliases;
    auto retain=[&](const auto &views) {
      for(auto &[value,descriptions]:views) {
        if(!isa<PHINode>(value))continue;
        Value *root=value;int64_t offset=0;std::set<Value *> seen;bool valid=true;
        for(unsigned depth=0;;++depth) {
          int64_t adjustment=0;
          root=GetPointerBaseWithConstantOffset(root,adjustment,m.getDataLayout());
          if(depth>=24 || !root->getType()->isPointerTy() ||
             root->getType()->getPointerAddressSpace() ||
             __builtin_add_overflow(offset,adjustment,&offset) ||
             !seen.insert(root).second){valid=false;break;}
          auto *phi=dyn_cast<PHINode>(root);if(!phi)break;
          Value *input=nullptr;
          for(auto &incoming:phi->incoming_values()) {
            if(input && input!=incoming){valid=false;break;}
            input=incoming;
          }
          if(!valid || !input){valid=false;break;}
          root=input;
        }
        if(!valid || isa<Constant>(root))continue;
        unsigned child=objectType(root);if(!child)continue;
        if(!offset)aliases[root].insert(value);
        for(auto &view:descriptions) {
          int64_t at;
          if(__builtin_add_overflow(offset,view.offset,&at) || at>=0 || at==INT64_MIN ||
             !embeddedRecord(view.record,child,-at))continue;
          auto &result=pending[root];
          auto found=llvm::find_if(result,[&](auto &entry){return entry.record==view.record && entry.offset==at;});
          if(found==result.end())result.push_back({root,at,view.record,view.definitions});
          else for(auto *definition:view.definitions)
            if(!llvm::is_contained(found->definitions,definition))found->definitions.push_back(definition);
        }
      }
    };
    retain(sourceViews);retain(effectSourceViews);
    // An adjacent LCSSA PHI may retain the child's declaration rather than
    // its parent. Both PHIs still name the same SSA address; carry all parent
    // alternatives to that alias too, retaining the declaration's dominance.
    for(auto &entry:aliases) {
      auto *root=entry.first;auto &values=entry.second;
      auto carry=[&](const auto &views) {
        for(auto &view:views)if(view.offset<0 && view.offset!=INT64_MIN &&
            embeddedRecord(view.record,objectType(root),-view.offset))
          for(auto *alias:values)pending[alias].push_back({alias,view.offset,view.record,view.definitions});
      };
      auto existing=effectSourceViews.find(root);if(existing!=effectSourceViews.end())carry(existing->second);
      auto added=pending.find(root);if(added!=pending.end())carry(added->second);
    }
    for(auto &[root,views]:pending)for(auto &view:views) {
      auto &result=effectSourceViews[root];
      auto found=llvm::find_if(result,[&](auto &entry){return entry.record==view.record && entry.offset==view.offset;});
      if(found==result.end())result.push_back(std::move(view));
      else for(auto *definition:view.definitions)
        if(!llvm::is_contained(found->definitions,definition))found->definitions.push_back(definition);
    }
  }
  void indexSourceViews(ImageTypes &types) {
    // Validate against native source anchors before installing any views.
    // A preceding debug cast must not suppress a later conflicting cast by
    // supplying the nominal type used to validate that later description.
    decltype(sourceViews) pending,effectPending,formalPending;
    std::vector<SourceView> deferredContainers;
    std::map<unsigned,SmallVector<unsigned,2>> effectAlternatives;
    for(auto &f:m)for(auto &instruction:instructions(f)) {
      auto *description=dyn_cast<DbgValueInst>(&instruction);
      if(!description || description->getNumVariableLocationOps()!=1)continue;
      bool formalDescription=description->getVariable()->getArg() &&
         (!description->getDebugLoc() || !description->getDebugLoc()->getInlinedAt() ||
          description->getVariable()->getScope()->getSubprogram()==f.getSubprogram());
      auto *value=description->getValue();
      if(!value || !value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace()!=0)continue;
      if(formalDescription) {
        // A complete retained declaration still describes this physical
        // pointer after native optimization removes the FUNC or reduces its
        // signature. Keep every storage alternative, without recovering a
        // source parameter index or pointer identity. Callback readers must
        // still retain every field's producer and prototype obligations.
        auto *argument=dyn_cast<Argument>(value);
        if(!argument || argument->getParent()!=&f || description->getExpression()->getNumElements() ||
           description->getVariable()->getScope()->getSubprogram()!=f.getSubprogram() ||
           objectType(argument))continue;
        unsigned parent=types.enclosingRecord(description->getVariable()->getType());
        if(!parent)continue;
        for(unsigned candidate:types.image.find(BTF_KIND_STRUCT,types.image.name(parent))) {
          std::set<std::pair<unsigned,unsigned>> seen;
          if(!types.sameStorage(parent,candidate,seen))continue;
          auto &views=formalPending[argument];
          auto view=llvm::find_if(views,[&](auto &view){return !view.offset && view.record==candidate;});
          if(view==views.end())views.push_back({argument,0,candidate,{description}});
          else view->definitions.push_back(description);
        }
        continue;
      }
      SmallVector<uint64_t,8> operations(description->getExpression()->getElements());
      if(!operations.empty() && operations.back()==dwarf::DW_OP_stack_value)operations.pop_back();
      auto *expression=DIExpression::get(m.getContext(),operations);int64_t adjustment=0;
      if(!expression->isValid() || !expression->extractIfOffset(adjustment))continue;
      unsigned parent=types.enclosingRecord(description->getVariable()->getType());
      int64_t offset=0;auto *root=GetPointerBaseWithConstantOffset(value,offset,m.getDataLayout());
      if(!parent || isa<Constant>(root) || __builtin_add_overflow(offset,adjustment,&offset) ||
         offset>0 || offset==INT64_MIN)continue;
      unsigned child=objectType(root);
      // An exact duplicate graph can anchor a container's memory effects,
      // but cannot choose its nominal callback field or pointer identity.
      // A redundant child declaration supplies no additional extent.
      if(child && child!=parent && !offset && sameEffectRecord(parent,child))continue;
      if(child && !embeddedRecord(parent,child,-offset) &&
         embeddedRecord(parent,child,-offset,{},true)) {
        auto &views=effectPending[root];
        auto view=llvm::find_if(views,[&](auto &view){return view.offset==offset && view.record==parent;});
        if(view==views.end())views.push_back({root,offset,parent,{description}});
        else view->definitions.push_back(description);
        continue;
      }
      if(offset<0) {
        if(!child) {deferredContainers.push_back({root,offset,parent,{description}});continue;}
        if(!embeddedRecord(parent,child,-offset))continue;
      } else {
        // A retained source record at the same SSA address can describe an
        // erased pointer or its exact native first-member container. As for
        // a negative container_of adjustment, unrelated equal layouts supply
        // no view. This grants no bounds, non-NULL or allocation authority.
        if(child && child!=parent && !embeddedRecord(parent,child,0))continue;
        if(!child) {
          auto found=uniqueRecordViews.find(parent);
          if(found==uniqueRecordViews.end()) {
            bool unique=true;
            for(unsigned candidate:types.image.find(BTF_KIND_STRUCT,types.image.name(parent))) {
              if(candidate==parent)continue;
              std::set<std::pair<unsigned,unsigned>> seen;
              if(types.sameStorage(parent,candidate,seen)){unique=false;break;}
            }
            found=uniqueRecordViews.emplace(parent,unique).first;
          }
          // Equal storage graphs alone cannot pick which nominal field's
          // producers feed an erased pointer. Keep that call unresolved.
          if(!found->second) {
            auto alternatives=effectAlternatives.find(parent);
            if(alternatives==effectAlternatives.end()) {
              SmallVector<unsigned,2> records;
              for(unsigned candidate:types.image.find(BTF_KIND_STRUCT,types.image.name(parent))) {
                std::set<std::pair<unsigned,unsigned>> seen;
                if(types.sameStorage(parent,candidate,seen))records.push_back(candidate);
              }
              alternatives=effectAlternatives.emplace(parent,std::move(records)).first;
            }
            for(unsigned record:alternatives->second) {
              auto &views=effectPending[root];
              auto view=llvm::find_if(views,[&](auto &view){return view.offset==offset && view.record==record;});
              if(view==views.end())views.push_back({root,offset,record,{description}});
              else view->definitions.push_back(description);
            }
            continue;
          }
        }
      }
      auto &views=pending[root];
      auto view=llvm::find_if(views,[&](auto &view){return view.offset==offset && view.record==parent;});
      if(view==views.end())views.push_back({root,offset,parent,{description}});
      else view->definitions.push_back(description);
    }
    // A source child declaration can constrain effects of an erased pointer,
    // but cannot supply a nominal pointer or call-field identity. Retain its
    // exact container only after independent child validation, and only when
    // that declaration dominates the container description.
    for(auto &container:deferredContainers) {
      auto found=pending.find(container.root);if(found==pending.end())continue;
      unsigned child=0;bool valid=true;
      for(auto &view:found->second)if(!view.offset &&
          viewApplies(view,container.definitions.front())) {
        if(child && child!=view.record){valid=false;break;}
        child=view.record;
      }
      if(valid && child && embeddedRecord(container.record,child,-container.offset)) {
        auto &views=effectPending[container.root];
        auto view=llvm::find_if(views,[&](auto &entry) {
          return entry.record==container.record && entry.offset==container.offset;
        });
        if(view==views.end())views.push_back(std::move(container));
        else for(auto *definition:container.definitions)
          if(!llvm::is_contained(view->definitions,definition))view->definitions.push_back(definition);
      }
    }
    // A native child is not its allocation's extent. Do not introduce a
    // redundant child bound over an existing source container. Existing
    // declaration combinations keep their original all-view proof; this
    // recovers only an otherwise absent storage description.
    for(auto &[argument,views]:formalPending)
      if(pending[argument].empty() && effectPending[argument].empty())
        effectPending[argument]=std::move(views);
    sourceViews=std::move(pending);
    effectSourceViews=std::move(effectPending);
    indexIdentityEffects();
  }
  bool perCpuPointerType(unsigned id) {
    auto *pointer=btf.type(btf.strip(id));
    if(!pointer || !btf_is_ptr(pointer))return false;
    id=pointer->type;std::set<unsigned> seen;bool qualified=false;
    while(id && seen.insert(id).second) {
      auto *type=btf.type(id);if(!type)return false;
      if(btf_is_type_tag(type)) {
        qualified |= btf.name(id)=="percpu";id=type->type;
      } else if(btf_is_typedef(type) || btf_is_const(type) ||
                btf_is_volatile(type) || btf_is_restrict(type))id=type->type;
      else return qualified;
    }
    return false;
  }
  bool perCpuAddress(Value *address,unsigned depth=0) {
    if(depth>24)return false;
    // GS selects a CPU instance only for a native per-CPU source address.
    // Pointer arithmetic retains that domain, but does not prove a valid
    // access span. Merges require every independent source to be qualified;
    // a seedless cycle, integer reconstruction or unknown input proves none.
    std::set<Value *> pending{address},seen;bool seed=false;
    while(!pending.empty()) {
      auto *value=*pending.begin();pending.erase(pending.begin());
      if(!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace())return false;
      value=value->stripPointerCasts();
      if(value->getType()->getPointerAddressSpace())return false;
      if(!seen.insert(value).second)continue;
      if(auto *gep=dyn_cast<GEPOperator>(value))pending.insert(gep->getPointerOperand());
      else if(auto *phi=dyn_cast<PHINode>(value)) {
        for(auto &input:phi->incoming_values())pending.insert(input);
      } else if(auto *select=dyn_cast<SelectInst>(value)) {
        pending.insert(select->getTrueValue());pending.insert(select->getFalseValue());
      } else if(auto *freeze=dyn_cast<FreezeInst>(value))pending.insert(freeze->getOperand(0));
      else {
        bool qualified=false;
        if(auto *global=dyn_cast<GlobalVariable>(value))
          qualified=global->getSection().starts_with(".data..percpu") ||
            (ebpfos::cpuSelectionInitializer(*global) && cpuTemplateType(global));
        else if(auto *load=dyn_cast<LoadInst>(value))
          qualified=perCpuPointerType(addressType(load->getPointerOperand(),depth+1,load));
        else if(auto *arg=dyn_cast<Argument>(value)) {
          auto *proto=btf.type(prototype(arg->getParent()));int parameter=sourceParameter(arg);
          qualified=parameter>=0 && perCpuPointerType(btf_params(proto)[parameter].type);
          if(!qualified && closedInputs(arg->getParent())) {
            qualified=!effectCallers[arg->getParent()].empty();
            for(auto *call:effectCallers[arg->getParent()]) {
              auto *actual=actualArgument(call,arg);
              qualified &= actual && perCpuAddress(actual,depth+1);
            }
          }
        } else if(auto *call=dyn_cast<CallBase>(value)) {
          auto *callee=function(call->getCalledOperand());
          auto *proto=callee ? btf.type(prototype(callee)) : nullptr;
          qualified=proto && btf_is_func_proto(proto) && perCpuPointerType(proto->type);
        }
        if(!qualified)return false;
        seed=true;
      }
    }
    return seed;
  }
  unsigned addressType(Value *address,unsigned depth=0,Instruction *use=nullptr) {
    auto field=addressField(address,depth,use);return field.first ? atOffset(field.first,field.second) : 0;
  }
  void indexObject(GlobalVariable *g,unsigned type,int64_t offset,unsigned depth=0) {
    if(depth>24)return;
    type=btf.strip(type);auto *t=btf.type(type);if(!t)return;
    if(btf_is_struct(t) || btf_is_union(t)) {
      fieldObjects[type].push_back({g,offset});
      for(unsigned i=0;i<btf_vlen(t);++i)if(!btf_member_bitfield_size(t,i) && btf_member_bit_offset(t,i)%8==0)
        indexObject(g,btf_members(t)[i].type,offset+btf_member_bit_offset(t,i)/8,depth+1);
    } else if(btf_is_array(t)) {
      auto *array=btf_array(t);auto *element=btf.type(btf.strip(array->type));
      if(!element || (!btf_is_struct(element) && !btf_is_union(element) && !btf_is_array(element)))return;
      auto size=btf__resolve_size(btf.data,array->type);
      if(size>0)for(unsigned i=0;i<array->nelems;++i)indexObject(g,array->type,offset+i*size,depth+1);
    }
  }
  const SmallVector<unsigned,2> &producerRecords(unsigned id) {
    auto found=producerRecordCache.find(id);
    if(found!=producerRecordCache.end())return found->second;
    SmallVector<unsigned,2> records{id};auto *record=btf.type(id);
    if(record && (btf_is_struct(record) || btf_is_union(record))) {
      if(!sourceTypes)sourceTypes=std::make_unique<ImageTypes>(btfPath.c_str(),m.getDataLayout());
      // Duplicate BTF IDs can describe the same complete source storage
      // graph. Retain producers from every such description. This widens
      // effects; it does not choose a field identity or equate prototypes.
      for(unsigned candidate:btf.find(btf_kind(record),btf.name(id)))if(candidate!=id) {
        std::set<std::pair<unsigned,unsigned>> seen;
        if(sourceTypes->sameStorage(id,candidate,seen))records.push_back(candidate);
      }
    }
    return producerRecordCache.emplace(id,std::move(records)).first->second;
  }
  std::set<std::pair<GlobalVariable *,int64_t>> initializerObjects(Value *address,Field field) {
    std::set<std::pair<GlobalVariable *,int64_t>> out;
    for(unsigned record:producerRecords(field.first))
      for(auto object:fieldObjects[record])out.insert({object.object,object.offset+field.second});
    return out;
  }
  std::vector<FieldStore> producerStores(Field field) {
    std::vector<FieldStore> out;
    for(unsigned record:producerRecords(field.first)) {
      auto found=fieldStores.find({record,field.second});
      if(found!=fieldStores.end())out.insert(out.end(),found->second.begin(),found->second.end());
    }
    return out;
  }
  Value *initialAt(GlobalVariable *g,int64_t offset) {
    if(!g->hasInitializer())return nullptr;
    Constant *v=g->getInitializer();Type *t=g->getValueType();
    while(offset>=0) {
      if(auto *s=dyn_cast<StructType>(t)) {
        auto *l=m.getDataLayout().getStructLayout(s);if(uint64_t(offset)>=l->getSizeInBytes())return nullptr;
        unsigned i=l->getElementContainingOffset(offset);offset-=l->getElementOffset(i);v=v->getAggregateElement(i);t=s->getElementType(i);
      } else if(auto *a=dyn_cast<ArrayType>(t)) {
        uint64_t bytes=m.getDataLayout().getTypeAllocSize(a->getElementType());if(!bytes || uint64_t(offset)/bytes>=a->getNumElements())return nullptr;
        unsigned i=offset/bytes;offset%=bytes;v=v->getAggregateElement(i);t=a->getElementType();
      } else return offset==0 ? v : nullptr;
      if(!v)return nullptr;
    }
    return nullptr;
  }
  struct CallContext {
    CallBase *call; const CallContext *parent;
    // A discovery-only partition of one source read. It identifies a
    // possible initialized object, never an actual pointer or a closed input.
    Value *sourceRoot=nullptr; GlobalVariable *sourceObject=nullptr;
    int64_t sourceOffset=0;
  };
  using LoadEffect=std::function<bool(LoadInst *,Flow &,const CallContext *)>;
  Function *sourceCallee(CallBase *call) {
    auto *target=function(call->getCalledOperand());
    return target ? target : ebpfos::protectedCallTarget(*call);
  }
  unsigned sourceCallSize(CallBase *call) {
    return call->arg_size()-(ebpfos::protectedCallTarget(*call) ? 1 : 0);
  }
  Value *sourceCallInput(CallBase *call,unsigned index) {
    return call->getArgOperand(index+(ebpfos::protectedCallTarget(*call) ? 1 : 0));
  }
  void indexSourceInputs(CallBase *call,Function *callee) {
    SmallVector<Value *> actuals(call->args());std::set<Function *> seen;
    if(ebpfos::protectedCallTarget(*call)==callee)actuals.erase(actuals.begin());
    auto openChain=[&](Function *source) {
      std::set<Function *> chain;
      while(source && chain.insert(source).second) {
        incompleteSourceInputs.insert(source);
        sourceInputs.erase({call,source});
        auto *node=sourceInputsKind==~0U ? nullptr : source->getMetadata(sourceInputsKind);
        auto *value=node && node->getNumOperands()==2 ? dyn_cast_or_null<ValueAsMetadata>(node->getOperand(0)) : nullptr;
        source=value ? dyn_cast<Function>(value->getValue()) : nullptr;
      }
    };
    while(true) {
      if(!seen.insert(callee).second){openChain(callee);break;}
      effectCallers[callee].push_back(call);sourceInputs[{call,callee}]=actuals;
      auto *inputs=sourceInputsKind==~0U ? nullptr : callee->getMetadata(sourceInputsKind);if(!inputs)break;
      auto *value=inputs->getNumOperands()==2 ? dyn_cast_or_null<ValueAsMetadata>(inputs->getOperand(0)) : nullptr;
      auto *original=value ? dyn_cast<Function>(value->getValue()) : nullptr;
      auto *mapping=inputs->getNumOperands()==2 ? dyn_cast_or_null<MDNode>(inputs->getOperand(1)) : nullptr;
      SmallVector<Value *> restored;bool complete=original && mapping && mapping->getNumOperands()==original->arg_size();
      if(complete)for(auto &operand:mapping->operands()) {
        auto *entry=dyn_cast_or_null<MDNode>(operand);
        auto *bound=entry && entry->getNumOperands()==2 ? mdconst::dyn_extract<ConstantInt>(entry->getOperand(0)) : nullptr;
        if(!bound || (!bound->isZero() && !bound->isOne())){complete=false;break;}
        if(bound->isOne()) {
          auto *fixed=dyn_cast_or_null<ValueAsMetadata>(entry->getOperand(1));
          if(!fixed){complete=false;break;}restored.push_back(fixed->getValue());
        } else {
          auto *index=mdconst::dyn_extract<ConstantInt>(entry->getOperand(1));
          if(!index || index->getValue().getActiveBits()>32 || index->getZExtValue()>=actuals.size()) {complete=false;break;}
          restored.push_back(actuals[index->getZExtValue()]);
        }
      }
      if(complete)for(unsigned index=0;index<restored.size();++index)
        if(restored[index]->getType()!=original->getArg(index)->getType()){complete=false;break;}
      if(!complete) {openChain(original ? original : callee);break;}
      actuals=std::move(restored);callee=original;
    }
  }
  Value *actualArgument(CallBase *call,Argument *argument) {
    auto found=sourceInputs.find({call,argument->getParent()});
    return found!=sourceInputs.end() && argument->getArgNo()<found->second.size() ?
      found->second[argument->getArgNo()] : nullptr;
  }
  bool constantStorage(GlobalVariable *global) {
    return global->isConstant() && global->hasDefinitiveInitializer() &&
      !global->isExternallyInitialized() && !global->isThreadLocal();
  }
  // Resolve an address only when its actual value is one constant object
  // projection. This does not treat mutable fields as constant definitions.
  std::pair<GlobalVariable *,int64_t> constantAddress(Value *v,const CallContext *context,unsigned depth=0) {
    if(depth>24)return {nullptr,0};
    v=v->stripPointerCastsAndAliases();
    if(auto *global=dyn_cast<GlobalVariable>(v))return {global,0};
    for(auto *frame=context;frame;frame=frame->parent)
      if(v==frame->sourceRoot && frame->sourceObject)
        return {frame->sourceObject,frame->sourceOffset};
    if(auto *arg=dyn_cast<Argument>(v)) {
      if(auto *actual=context ? actualArgument(context->call,arg) : nullptr)
        return constantAddress(actual,context->parent,depth+1);
    } else if(auto *gep=dyn_cast<GEPOperator>(v)) {
      APInt offset(m.getDataLayout().getIndexTypeSizeInBits(gep->getType()),0);
      if(gep->accumulateConstantOffset(m.getDataLayout(),offset)) {
        auto base=constantAddress(gep->getPointerOperand(),context,depth+1);
        if(base.first) {
          bool overflow=false;auto sum=APInt(64,base.second).sadd_ov(offset.sextOrTrunc(64),overflow);
          if(!overflow)return {base.first,sum.getSExtValue()};
        }
      }
    } else if(auto *constant=literal(v,context,depth+1);constant && constant!=v)
      return constantAddress(constant,context,depth+1);
    return {nullptr,0};
  }
  Constant *literal(Value *v,const CallContext *context,unsigned depth=0) {
    if(depth>24)return nullptr;
    if(auto *c=dyn_cast<Constant>(v))return c;
    if(auto *arg=dyn_cast<Argument>(v))if(auto *actual=context ? actualArgument(context->call,arg) : nullptr)
      return literal(actual,context->parent,depth+1);
    if(auto *compare=dyn_cast<ICmpInst>(v)) {
      auto *left=literal(compare->getOperand(0),context,depth+1),*right=literal(compare->getOperand(1),context,depth+1);
      if(left && right)return ConstantFoldCompareInstOperands(compare->getPredicate(),left,right,m.getDataLayout());
    }
    if(auto *select=dyn_cast<SelectInst>(v))if(auto *condition=dyn_cast_or_null<ConstantInt>(literal(select->getCondition(),context,depth+1)))
      return literal(condition->isZero() ? select->getFalseValue() : select->getTrueValue(),context,depth+1);
    if(auto *load=dyn_cast<LoadInst>(v)) {
      if(auto registered=registeredObjects.values(load);registered && registered->complete &&
         registered->objects.size()==1)
        return literal(registered->objects.front(),context,depth+1);
      auto address=constantAddress(load->getPointerOperand(),context,depth+1);
      if(address.first && constantStorage(address.first) && !load->isAtomic() && !load->isVolatile())
        if(auto *initial=initialAt(address.first,address.second))
          if(initial->getType()==load->getType())return literal(initial,context,depth+1);
    }
    if(auto *call=dyn_cast<CallBase>(v))if(auto *callee=function(call->getCalledOperand()))
      if(!callee->isDeclaration() && (callee->hasLocalLinkage() || callee->isDSOLocal())) {
        CallContext frame{call,context};Constant *result=nullptr;
        for(auto &block:*callee)if(auto *ret=dyn_cast<ReturnInst>(block.getTerminator())) {
          auto *value=ret->getReturnValue();auto *candidate=value ? literal(value,&frame,depth+1) : nullptr;
          if(!candidate || (result && result!=candidate))return nullptr;
          result=candidate;
        }
        return result;
      }
    return nullptr;
  }
  bool directCallerUses(Function *f) {
    if(!f->hasAddressTaken(nullptr,false,false,false,false,false))return true;
    // A compiled protected CALL carries its callee as operand zero. That
    // encoding is a direct call, not exposure of the function as data.
    for(auto &use:f->uses()) {
      auto *call=dyn_cast<CallBase>(use.getUser());
      if(!call)return false;
      if(call->isCallee(&use))continue;
      if(ebpfos::protectedCallTarget(*call)==f && &use==&call->getArgOperandUse(0))continue;
      return false;
    }
    return true;
  }
  bool closedInputs(Function *f) {
    return !incompleteSourceInputs.count(f) && !registeredObjects.unindexedAssemblyCallers &&
      f->hasLocalLinkage() && directCallerUses(f) && !effectCallers[f].empty();
  }
  struct ObjectAddresses {
    std::set<std::pair<GlobalVariable *,int64_t>> objects;
    std::set<std::string> unknown;
  };
  // Positive source address producers, not constant folding or pointer
  // authority. A mutable pointer slot retains its uncertainty even when its
  // initializer identifies an object. Keep this out of constantAddress.
  void objectAddresses(Value *value,ObjectAddresses &out,std::set<Value *> &active,
                       unsigned &visits,const CallContext *context,unsigned depth=0) {
    if(depth>24 || ++visits>512 || !active.insert(value).second) {
      out.unknown.insert("cyclic_or_deep_object_flow");return;
    }
    auto leave=make_scope_exit([&]{active.erase(value);});
    auto *bare=value->stripPointerCastsAndAliases();
    auto follow=[&](Value *next,const CallContext *frame) {
      objectAddresses(next,out,active,visits,frame,depth+1);
    };
    if(auto exact=constantAddress(bare,context);exact.first)out.objects.insert(exact);
    else if(auto *freeze=dyn_cast<FreezeInst>(bare);freeze && !freezePreservesInputs(freeze,context)) {
      out.unknown.insert("unbounded_frozen_object");follow(freeze->getOperand(0),context);
    } else if(mergeValue(bare)) {
      SmallVector<Value *,16> leaves;
      if(!mergeInputs(bare,context,leaves))out.unknown.insert("cyclic_or_deep_object_flow");
      for(auto *input:leaves)follow(input,context);
    } else if(auto *argument=dyn_cast<Argument>(bare)) {
      if(auto *actual=context ? actualArgument(context->call,argument) : nullptr)
        follow(actual,context->parent);
      else {
        if(!closedInputs(argument->getParent()))out.unknown.insert("parameter_object_flow");
        for(auto *call:effectCallers[argument->getParent()])
          if(auto *actual=actualArgument(call,argument))follow(actual,nullptr);
      }
    } else if(auto *gep=dyn_cast<GEPOperator>(bare)) {
      APInt offset(m.getDataLayout().getIndexTypeSizeInBits(gep->getType()),0);
      if(!gep->accumulateConstantOffset(m.getDataLayout(),offset) || offset.getBitWidth()>64)
        out.unknown.insert("indexed_object_flow");
      else {
        ObjectAddresses bases;objectAddresses(gep->getPointerOperand(),bases,active,visits,context,depth+1);
        out.unknown.insert(bases.unknown.begin(),bases.unknown.end());
        for(auto [object,at]:bases.objects) {
          int64_t projected;
          if(__builtin_add_overflow(at,offset.getSExtValue(),&projected))
            out.unknown.insert("overflowing_object_flow");
          else out.objects.insert({object,projected});
        }
      }
    } else if(auto *load=dyn_cast<LoadInst>(bare)) {
      if(!load->getType()->isPointerTy() || load->getType()->getPointerAddressSpace() ||
         m.getDataLayout().getTypeStoreSize(load->getType())!=8) {
        out.unknown.insert("partial_object_load");return;
      }
      if(auto registered=registeredObjects.values(load)) {
        if(!registered->complete)out.unknown.insert("unclosed_registration_storage");
        for(auto *value:registered->objects)follow(value,context);
        return;
      }
      ObjectAddresses addresses;objectAddresses(load->getPointerOperand(),addresses,active,visits,context,depth+1);
      out.unknown.insert(addresses.unknown.begin(),addresses.unknown.end());
      if(addresses.objects.empty())out.unknown.insert("unresolved_object_load");
      auto field=addressField(load->getPointerOperand(),0,load);
      for(auto &address:addresses.objects) {
        auto *object=address.first;int64_t at=address.second;
        if(auto *initial=initialAt(object,at);initial && initial->getType()==load->getType())follow(initial,context);
        else out.unknown.insert("missing_object_initializer");
        bool readonly=constantStorage(object) && !load->isAtomic() && !load->isVolatile();
        if(!readonly)out.unknown.insert("mutable_object_memory");
        if(!readonly && (!field.first || !partitionableKeyField(field)))
          out.unknown.insert("unmodeled_object_write");
        if(!readonly && field.first)for(auto stored:producerStores(field)) {
          if(stored.object && object!=stored.object)continue;
          std::set<Function *> path;unsigned count=0;
          contexts(stored.instruction->getFunction(),path,count,[&](const CallContext *frame) {
            auto destination=constantAddress(stored.instruction->getPointerOperand(),frame);
            if(destination.first && (object!=destination.first || at!=destination.second))return;
            follow(stored.instruction->getValueOperand(),frame);
          });
        }
      }
    } else out.unknown.insert("unresolved_object_value");
  }
  ObjectAddresses objectAddresses(Value *value,const CallContext *context=nullptr) {
    ObjectAddresses out;std::set<Value *> active;unsigned visits=0;
    objectAddresses(value,out,active,visits,context);return out;
  }
  void contexts(Function *f,std::set<Function *> &path,unsigned &count,
                const std::function<void(const CallContext *)> &emit) {
    if(++count>4096 || !closedInputs(f) || !path.insert(f).second) {emit(nullptr);return;}
    for(auto *call:effectCallers[f])contexts(call->getFunction(),path,count,[&](const CallContext *outer) {
      CallContext frame{call,outer};emit(&frame);
    });
    path.erase(f);
  }
  Flow effectFlow(Value *v,const CallContext *context,const LoadEffect *loads=nullptr) {
    Flow r;std::set<Value *> path;flow(v,r,path,0,context,loads);return r;
  }
  bool mergeValue(Value *value) {
    return isa<PHINode>(value) || isa<SelectInst>(value) || isa<FreezeInst>(value);
  }
  bool freezePreservesInputs(FreezeInst *freeze,const CallContext *context) {
    auto *input=freeze->getOperand(0);
    // Defined operands keep their value. Poison/undef operands can freeze
    // to any value of their type, including an unrecorded function or key.
    if(isGuaranteedNotToBeUndefOrPoison(input))return true;
    auto *constant=context ? literal(input,context) : nullptr;
    return constant && isGuaranteedNotToBeUndefOrPoison(constant);
  }
  bool mergeInputs(Value *value,const CallContext *context,SmallVectorImpl<Value *> &leaves) {
    // A local SSA backedge carries existing values; it is not another
    // producer. Collect every non-merge input once, then apply the ordinary
    // source rules to those inputs. Memory and interprocedural cycles still
    // go through their own effect/recursion checks.
    SmallVector<Value *,16> pending{value};std::set<Value *> seen;
    while(!pending.empty()) {
      auto *input=pending.pop_back_val()->stripPointerCastsAndAliases();
      if(!seen.insert(input).second)continue;
      if(seen.size()>512)return false;
      if(auto *phi=dyn_cast<PHINode>(input)) {
        for(unsigned i=phi->getNumIncomingValues();i;--i)pending.push_back(phi->getIncomingValue(i-1));
      } else if(auto *select=dyn_cast<SelectInst>(input)) {
        auto *condition=dyn_cast_or_null<ConstantInt>(literal(select->getCondition(),context));
        if(condition)pending.push_back(condition->isZero() ? select->getFalseValue() : select->getTrueValue());
        else {pending.push_back(select->getFalseValue());pending.push_back(select->getTrueValue());}
      } else if(auto *freeze=dyn_cast<FreezeInst>(input)) {
        // Keep an unbounded address freeze visible to the value walker,
        // even when it is nested inside another PHI or select.
        if(freezePreservesInputs(freeze,context))pending.push_back(freeze->getOperand(0));
        else leaves.push_back(freeze);
      }
      else leaves.push_back(input);
    }
    return !leaves.empty();
  }
  void flow(Value *v,Flow &r,std::set<Value *> &active,unsigned depth=0,
            const CallContext *context=nullptr,const LoadEffect *loads=nullptr) {
    if(depth>24 || ++r.visits>512 || !active.insert(v).second){r.unknown.insert("cyclic_or_deep_value_flow");return;}
    Value *bare=v->stripPointerCastsAndAliases();
    if(auto *f=dyn_cast<Function>(bare))r.targets.insert(f);
    else if(isa<ConstantPointerNull>(bare))r.null=true;
    else if(auto *zero=dyn_cast<ConstantInt>(bare);zero && zero->isZero() &&
            zero->getBitWidth()==m.getDataLayout().getPointerSizeInBits())r.null=true;
    else if(auto *freeze=dyn_cast<FreezeInst>(bare);freeze && !freezePreservesInputs(freeze,context)) {
      r.unknown.insert(freeze->getType()->isIntegerTy() ?
        "unbounded_frozen_integer" : "unbounded_frozen_pointer");
      // The literal arms remain possible source producers, but cannot
      // close a callable set after this representation change.
      flow(freeze->getOperand(0),r,active,depth+1,context,loads);
    }
    else if(auto *cast=dyn_cast<Operator>(bare);cast && cast->getOpcode()==Instruction::PtrToInt &&
            cast->getType()->isIntegerTy(m.getDataLayout().getPointerSizeInBits(
              cast->getOperand(0)->getType()->getPointerAddressSpace())))flow(cast->getOperand(0),r,active,depth+1,context,loads);
    else if(mergeValue(bare)) {
      SmallVector<Value *,16> leaves;
      if(!mergeInputs(bare,context,leaves))r.unknown.insert("cyclic_or_deep_value_flow");
      for(auto *input:leaves)flow(input,r,active,depth+1,context,loads);
    }
    else if(auto *a=dyn_cast<Argument>(bare)) {
      if(recordFlows)r.origins.push_back(json::Object{{"kind","argument"},{"function",a->getParent()->getName()},{"argument",a->getArgNo()}});
      if(auto *actual=context ? actualArgument(context->call,a) : nullptr) {
        auto source=site(context->call);source["kind"]="actual_argument";source["argument"]=a->getArgNo();
        source["value"]=operand(actual);if(recordFlows)r.origins.push_back(std::move(source));
        flow(actual,r,active,depth+1,context->parent,loads);
      } else {
        // A private, non-address-taken helper has exactly these direct IR
        // callers. Other entry paths retain an externally supplied value.
        bool closed=closedInputs(a->getParent());if(!closed)r.unknown.insert("parameter_flow");
        for(auto *c:effectCallers[a->getParent()])if(auto *actual=actualArgument(c,a)) {
          auto source=site(c);source["kind"]="actual_argument";source["argument"]=a->getArgNo();
          source["closed_caller_set"]=closed;source["value"]=operand(actual);
          if(recordFlows)r.origins.push_back(std::move(source));flow(actual,r,active,depth+1,nullptr,loads);
        }
      }
    } else if(auto *call=dyn_cast<CallBase>(bare)) {
      auto *callee=function(call->getCalledOperand());
      if(!callee || callee->isDeclaration() || (!callee->hasLocalLinkage() && !callee->isDSOLocal())) {
        r.unknown.insert("unavailable_return_effect");
      } else {
        CallContext frame{call,context};bool returned=false;
        for(auto &block:*callee)if(auto *ret=dyn_cast<ReturnInst>(block.getTerminator()))if(auto *value=ret->getReturnValue()) {
          returned=true;auto source=site(ret);source["kind"]="return_value";source["call"]=site(call);
          source["value"]=operand(value);if(recordFlows)r.origins.push_back(std::move(source));
          flow(value,r,active,depth+1,&frame,loads);
        }
        if(!returned)r.unknown.insert("no_return_effect");
      }
    } else if(auto *l=dyn_cast<LoadInst>(bare)) {
      if(auto type=addressType(l->getPointerOperand(),0,l))r.storageTypes.insert(type);
      if(loads && (*loads)(l,r,context)){active.erase(v);return;}
      if(callbackTableFlow(l,r)){active.erase(v);return;}
      // Erased pointer slots have source values, but no callable field
      // prototype. Retain object-paired producers without turning that
      // erased storage contract into a dispatch or pointer authority.
      bool partitioned=false;
      for(auto *frame=context;frame;frame=frame->parent)partitioned |= bool(frame->sourceObject);
      if(partitioned && l->getType()->isPointerTy() && !l->getType()->getPointerAddressSpace() &&
         !constantAddress(l->getPointerOperand(),context).first) {
        auto field=addressField(l->getPointerOperand(),0,l);
        if(field.first && partitionableKeyField(field)) {
          auto addresses=objectAddresses(l->getPointerOperand(),context);
          bool completeSlots=!addresses.objects.empty() && !addresses.unknown.count("unmodeled_object_write");
          for(auto [object,offset]:addresses.objects) {
            auto *initial=initialAt(object,offset);
            completeSlots &= initial && initial->getType()==l->getType();
          }
          if(completeSlots) {
            r.unknown.insert(addresses.unknown.begin(),addresses.unknown.end());
            for(auto &address:addresses.objects) {
              auto *object=address.first;int64_t offset=address.second;
              if(recordFlows)r.origins.push_back(json::Object{{"kind","field_initializer"},
                {"object",object->getName()},{"record_type",field.first},{"byte_offset",offset}});
              flow(initialAt(object,offset),r,active,depth+1,context,loads);
              if(!constantStorage(object) || l->isAtomic() || l->isVolatile())r.unknown.insert("mutable_memory");
              for(auto stored:producerStores(field)) {
                if(stored.object && object!=stored.object)continue;
                std::set<Function *> path;unsigned count=0;
                contexts(stored.instruction->getFunction(),path,count,[&](const CallContext *frame) {
                  auto destination=constantAddress(stored.instruction->getPointerOperand(),frame);
                  if(destination.first && (object!=destination.first || offset!=destination.second))return;
                  if(recordFlows) {
                    auto source=site(stored.instruction);source["kind"]="field_store";
                    source["address"]=operand(stored.instruction->getPointerOperand());
                    source["value"]=operand(stored.instruction->getValueOperand());
                    source["record_type"]=field.first;source["byte_offset"]=field.second;
                    if(destination.first)source["source_object"]=destination.first->getName();
                    r.origins.push_back(std::move(source));
                  }
                  flow(stored.instruction->getValueOperand(),r,active,depth+1,frame,loads);
                  r.unknown.insert("mutable_memory");
                });
              }
            }
            active.erase(v);return;
          }
        }
      }
      int64_t off=0;auto *base=GetPointerBaseWithConstantOffset(l->getPointerOperand(),off,m.getDataLayout());
      auto exact=constantAddress(l->getPointerOperand(),context);
      if(exact.first) {base=exact.first;off=exact.second;}
      unsigned type=addressType(l->getPointerOperand(),0,l);
      auto source=site(l);source["kind"]="load";source["address"]=operand(l->getPointerOperand());source["base"]=operand(base);source["byte_offset"]=off;source["btf_type"]=type;
      if(recordFlows)r.origins.push_back(std::move(source));
      if(exact.first && constantStorage(exact.first) && !l->isAtomic() && !l->isVolatile())
        if(auto *value=initialAt(exact.first,exact.second);value && value->getType()==l->getType()) {
          flow(value,r,active,depth+1,context,loads);active.erase(v);return;
        }
      if(auto *g=dyn_cast<GlobalVariable>(base)) {
        if(auto *value=initialAt(g,off))flow(value,r,active,depth+1,context,loads);
        if(!constantStorage(g))r.unknown.insert("mutable_memory");
      } else r.unknown.insert("memory_flow");
      auto field=addressField(l->getPointerOperand(),0,l);
      auto *object=dyn_cast<GlobalVariable>(base);
      if(field.first) {
        if(!object)for(auto [g,offset]:initializerObjects(l->getPointerOperand(),field))if(auto *value=initialAt(g,offset)) {
          if(recordFlows)r.origins.push_back(json::Object{{"kind","field_initializer"},{"object",g->getName()},
            {"record_type",field.first},{"byte_offset",offset},{"value",operand(value)}});
          flow(value,r,active,depth+1,context,loads);
        }
        for(auto stored:producerStores(field)) {
          // An unknown source pointer may name this object. A different
          // explicit global cannot name it, even if the storage types agree.
          if(object && stored.object && object!=stored.object)continue;
          auto *s=stored.instruction;std::set<Function *> path;unsigned count=0;
          contexts(s->getFunction(),path,count,[&](const CallContext *frame) {
            auto destination=constantAddress(s->getPointerOperand(),frame);
            if(object && destination.first && object!=destination.first)return;
            auto source=site(s);source["kind"]="field_store";
            source["address"]=operand(s->getPointerOperand());source["value"]=operand(s->getValueOperand());
            source["record_type"]=field.first;source["byte_offset"]=field.second;
            if(destination.first)source["source_object"]=destination.first->getName();
            if(recordFlows)r.origins.push_back(std::move(source));flow(s->getValueOperand(),r,active,depth+1,frame,loads);
            r.unknown.insert("mutable_memory");
          });
        }
      }
    } else {
      auto source=json::Object{{"kind","value"},{"operand",operand(bare)}};
      if(auto *i=dyn_cast<Instruction>(bare)){source["site"]=site(i);source["opcode"]=i->getOpcodeName();}
      if(recordFlows)r.origins.push_back(std::move(source));r.unknown.insert("unresolved_value");
    }
    active.erase(v);
  }
  const Flow &flow(Value *v) {
    auto cached=flows.find(v);if(cached!=flows.end())return cached->second;
    Flow r;std::set<Value *>active;flow(v,r,active);
    return flows.emplace(v,std::move(r)).first->second;
  }
  void merge(Binding &b,const Flow &r) {b.targets.insert(r.targets.begin(),r.targets.end());b.unknown.insert(r.unknown.begin(),r.unknown.end());b.null|=r.null;}
  json::Object flowJSON(Value *v,const Flow &value) {
    auto r=value;std::set<std::string> targets;for(auto *f:r.targets)targets.insert(f->getName().str());
    return json::Object{{"operand",operand(v)},{"constant",isa<Constant>(v)},{"known_functions",strings(targets)},{"allows_null",r.null},{"unknown",strings(r.unknown)},{"origins",std::move(r.origins)}};
  }
  json::Object flowJSON(Value *v) {return flowJSON(v,flow(v));}
  struct KeySet {
    std::set<GlobalVariable *> keys;
    std::set<std::string> unknown;
    std::set<Field> storageFields;
    unsigned visits=0;
  };
  bool privateKeySlot(GlobalVariable *global,std::vector<StoreInst *> &stores) {
    // Enumerate ordinary producers of nonescaping scalar pointer storage.
    // The caller separately retains symbolic assembly writers, which have
    // no LLVM use here. Escaped records need their own effect summary.
    if(!global->hasLocalLinkage() || !global->hasDefinitiveInitializer() ||
       global->isExternallyInitialized() || global->isThreadLocal() ||
       !global->getValueType()->isPointerTy() || global->getAddressSpace()!=0 ||
       global->getValueType()->getPointerAddressSpace()!=0)return false;
    GlobalStatus status;
    if(GlobalStatus::analyzeGlobal(global,status))return false;
    for(auto *user:global->users()) {
      if(auto *load=dyn_cast<LoadInst>(user)) {
        if(load->getPointerOperand()!=global || load->isAtomic() || load->isVolatile() ||
           load->getType()!=global->getValueType())return false;
      } else if(auto *store=dyn_cast<StoreInst>(user)) {
        if(store->getPointerOperand()!=global || store->getValueOperand()->getType()!=global->getValueType())return false;
        stores.push_back(store);
      } else return false;
    }
    return true;
  }
  void keyFlow(Value *v,KeySet &out,std::set<Value *> &active,unsigned depth=0,
               const CallContext *context=nullptr) {
    if(depth>24 || ++out.visits>512 || !active.insert(v).second) {
      out.unknown.insert("cyclic_or_deep_key_flow");return;
    }
    auto *bare=v->stripPointerCastsAndAliases();
    auto follow=[&](Value *value,const CallContext *frame) {keyFlow(value,out,active,depth+1,frame);};
    if(auto *constant=literal(bare,context);constant && constant!=bare)follow(constant,context);
    else if(auto *global=dyn_cast<GlobalVariable>(bare)) {
      if(bindings.count(global))out.keys.insert(global);
      else out.unknown.insert("unresolved_key_global");
    } else if(auto *freeze=dyn_cast<FreezeInst>(bare);freeze && !freezePreservesInputs(freeze,context)) {
      out.unknown.insert("unbounded_frozen_key");follow(freeze->getOperand(0),context);
    } else if(mergeValue(bare)) {
      SmallVector<Value *,16> leaves;
      if(!mergeInputs(bare,context,leaves))out.unknown.insert("cyclic_or_deep_key_flow");
      for(auto *input:leaves)follow(input,context);
    }
    else if(auto *argument=dyn_cast<Argument>(bare)) {
      if(auto *actual=context ? actualArgument(context->call,argument) : nullptr)
        follow(actual,context->parent);
      else {
        if(!closedInputs(argument->getParent()))out.unknown.insert("parameter_key_flow");
        for(auto *call:effectCallers[argument->getParent()])if(auto *actual=actualArgument(call,argument))
          follow(actual,nullptr);
      }
    } else if(auto *call=dyn_cast<CallBase>(bare)) {
      auto *callee=function(call->getCalledOperand());
      if(!callee || callee->isDeclaration() || (!callee->hasLocalLinkage() && !callee->isDSOLocal()))
        out.unknown.insert("unavailable_key_return");
      else {
        CallContext frame{call,context};bool returned=false;
        for(auto &block:*callee)if(auto *ret=dyn_cast<ReturnInst>(block.getTerminator()))
          if(auto *value=ret->getReturnValue()){returned=true;follow(value,&frame);}
        if(!returned)out.unknown.insert("no_key_return");
      }
    } else if(auto *load=dyn_cast<LoadInst>(bare)) {
      if(!load->getType()->isPointerTy() || load->getType()->getPointerAddressSpace()!=0 ||
         m.getDataLayout().getTypeStoreSize(load->getType())!=8)out.unknown.insert("partial_key_load");
      else {
        auto field=addressField(load->getPointerOperand(),0,load);
        if(field.first)out.storageFields.insert(field);
        int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(load->getPointerOperand(),offset,m.getDataLayout());
        auto exact=constantAddress(load->getPointerOperand(),context);
        if(exact.first){base=exact.first;offset=exact.second;}
        auto *object=dyn_cast<GlobalVariable>(base);
        bool readonly=object && constantStorage(object) && !load->isAtomic() && !load->isVolatile();
        std::vector<StoreInst *> stores;
        bool privateSlot=object && !offset && privateKeySlot(object,stores);
        if(object) {
          if(auto *initial=initialAt(object,offset);initial && initial->getType()==load->getType())follow(initial,context);
          else out.unknown.insert("missing_key_initializer");
        }
        if(privateSlot) {
          for(auto *store:stores) {
            std::set<Function *> path;unsigned count=0;
            contexts(store->getFunction(),path,count,[&](const CallContext *frame) {follow(store->getValueOperand(),frame);});
          }
          // The ordinary use graph retains its positive key producers, but
          // assembly may name this private slot without any LLVM operand.
          if(registeredObjects.assemblyWrites)out.unknown.insert("unindexed_assembly_key_write");
        }
        else if(!readonly) {
          out.unknown.insert(object ? "mutable_key_memory" : "key_memory_flow");
          if(field.first) {
            if(!object)for(auto [global,at]:initializerObjects(load->getPointerOperand(),field))
              if(auto *initial=initialAt(global,at);initial && initial->getType()==load->getType())follow(initial,context);
            for(auto stored:producerStores(field)) {
              if(object && stored.object && object!=stored.object)continue;
              std::set<Function *> path;unsigned count=0;
              contexts(stored.instruction->getFunction(),path,count,[&](const CallContext *frame) {
                auto destination=constantAddress(stored.instruction->getPointerOperand(),frame);
                if(object && destination.first && object!=destination.first)return;
                follow(stored.instruction->getValueOperand(),frame);
              });
            }
          }
        }
      }
    } else out.unknown.insert("unresolved_key_value");
    active.erase(v);
  }
  std::map<Field,bool> partitionableKeyFields;
  bool embeddedProducerRecord(unsigned type,unsigned wanted,std::set<unsigned> &seen) {
    type=btf.strip(type);if(!seen.insert(type).second)return false;
    if(llvm::is_contained(producerRecords(wanted),type))return true;
    auto *record=btf.type(type);if(!record)return false;
    if(btf_is_array(record))return embeddedProducerRecord(btf_array(record)->type,wanted,seen);
    if(btf_is_struct(record) || btf_is_union(record))
      for(unsigned i=0;i<btf_vlen(record);++i)
        if(embeddedProducerRecord(btf_members(record)[i].type,wanted,seen))return true;
    return false;
  }
  bool producerKeyOverlap(unsigned type,int64_t offset,std::optional<uint64_t> bytes,
                          Field field,unsigned depth=0) {
    type=btf.strip(type);std::set<unsigned> seen;
    if(!embeddedProducerRecord(type,field.first,seen))return false;
    if(bytes && !*bytes)return false;
    auto extent=btf__resolve_size(btf.data,type);
    // Unknown lengths, overruns and incomplete descriptions retain the
    // original candidate domain. A native field name alone supplies no bound.
    if(depth>24 || !bytes || extent<0 || offset<0 || uint64_t(offset)>uint64_t(extent) ||
       *bytes>uint64_t(extent)-uint64_t(offset))return true;
    if(llvm::is_contained(producerRecords(field.first),type))
      return offset<field.second+8 && field.second<int64_t(uint64_t(offset)+*bytes);
    auto *record=btf.type(type);
    if(btf_is_array(record)) {
      auto *array=btf_array(record);auto stride=btf__resolve_size(btf.data,array->type);
      if(stride<=0)return true;
      uint64_t first=offset/stride,last=(uint64_t(offset)+*bytes-1)/stride;
      if(first!=last && last-first>1)return true;
      for(uint64_t index=first;index<=last;++index) {
        uint64_t begin=std::max<uint64_t>(uint64_t(offset),index*stride);
        uint64_t end=std::min<uint64_t>(uint64_t(offset)+*bytes,(index+1)*stride);
        if(producerKeyOverlap(array->type,begin-index*stride,end-begin,field,depth+1))return true;
      }
    } else if(btf_is_struct(record) || btf_is_union(record)) {
      for(unsigned i=0;i<btf_vlen(record);++i) {
        auto &member=btf_members(record)[i];auto start=btf_member_bit_offset(record,i)/8;
        auto size=btf__resolve_size(btf.data,member.type);
        if(size<0)return true;
        uint64_t begin=std::max<uint64_t>(uint64_t(offset),uint64_t(start));
        uint64_t end=std::min<uint64_t>(uint64_t(offset)+*bytes,uint64_t(start)+size);
        if(begin<end && producerKeyOverlap(member.type,begin-start,end-begin,field,depth+1))return true;
      }
    }
    return false;
  }
  bool partitionableKeyField(Field wanted) {
    auto found=partitionableKeyFields.find(wanted);
    if(found!=partitionableKeyFields.end())return found->second;
    // Pointer stores have a residual key domain below. Copies, clears,
    // partial writes and atomic replacements of this key have no key-value
    // producer summary: retain the ordinary cross-product for them. Stores
    // to other fields of the same record do not modify this key.
    for(auto &owner:m)for(auto &instruction:instructions(owner)) {
      Value *address=nullptr;std::optional<uint64_t> bytes;
      if(auto *memory=dyn_cast<MemIntrinsic>(&instruction)) {
        address=memory->getRawDest();
        if(auto *length=dyn_cast<ConstantInt>(memory->getLength());length && length->getValue().getActiveBits()<=64)
          bytes=length->getZExtValue();
      }
      Type *written=nullptr;
      if(auto *atomic=dyn_cast<AtomicRMWInst>(&instruction))
        {address=atomic->getPointerOperand();written=atomic->getValOperand()->getType();}
      if(auto *atomic=dyn_cast<AtomicCmpXchgInst>(&instruction))
        {address=atomic->getPointerOperand();written=atomic->getNewValOperand()->getType();}
      if(auto *store=dyn_cast<StoreInst>(&instruction);store && !store->getValueOperand()->getType()->isPointerTy())
        {address=store->getPointerOperand();written=store->getValueOperand()->getType();}
      if(!address)continue;
      if(written) {
        auto size=m.getDataLayout().getTypeStoreSize(written);
        if(!size.isScalable())bytes=size.getFixedValue();
      }
      int64_t offset=0;auto *root=GetPointerBaseWithConstantOffset(address,offset,m.getDataLayout());
      auto field=addressField(address,0,&instruction);
      bool overlaps=producerKeyOverlap(objectType(root),offset,bytes,wanted);
      if(!overlaps && llvm::is_contained(producerRecords(wanted.first),field.first))
        overlaps=producerKeyOverlap(field.first,field.second,bytes,wanted);
      if(overlaps){partitionableKeyFields[wanted]=false;return false;}
    }
    partitionableKeyFields[wanted]=true;return true;
  }
  struct UpdateValue { GlobalVariable *key; Flow value; };
  void projectRead(Value *root,GlobalVariable *object,int64_t offset,const CallContext *context,
                   const std::function<void(const CallContext *)> &emit) {
    SmallVector<CallContext,8> projected;
    for(auto *frame=context;frame;frame=frame->parent)projected.push_back(*frame);
    projected.push_back({nullptr,nullptr});
    for(unsigned i=0;i<projected.size();++i)
      projected[i].parent=i+1<projected.size() ? &projected[i+1] : nullptr;
    Value *sourceRoot=root;
    for(auto &frame:projected) {
      frame.sourceRoot=sourceRoot;frame.sourceObject=object;frame.sourceOffset=offset;
      auto *argument=dyn_cast<Argument>(sourceRoot->stripPointerCastsAndAliases());
      auto *actual=argument ? actualArgument(frame.call,argument) : nullptr;
      if(!actual)break;
      sourceRoot=actual->stripPointerCastsAndAliases();
    }
    emit(&projected.front());
  }
  std::vector<UpdateValue> updateValues(CallBase *call,const KeySet &destination,
                                       const CallContext *context,const LoadEffect *loads) {
    auto value=effectFlow(sourceCallInput(call,2),context,loads);
    auto ordinary=[&] {
      std::vector<UpdateValue> out;
      for(auto *key:destination.keys)out.push_back({key,value});
      return out;
    };
    auto *keyLoad=dyn_cast<LoadInst>(sourceCallInput(call,0)->stripPointerCastsAndAliases());
    if(!keyLoad || !keyLoad->getType()->isPointerTy() || keyLoad->isAtomic() ||
       keyLoad->isVolatile() || constantAddress(keyLoad->getPointerOperand(),context).first)
      return ordinary();
    int64_t offset=0;
    auto *root=GetPointerBaseWithConstantOffset(keyLoad->getPointerOperand(),offset,m.getDataLayout());
    auto field=addressField(keyLoad->getPointerOperand(),0,keyLoad);
    // Partition only a projection of the actual native record. An erased
    // address or a different enclosing view does not identify these objects.
    if(!field.first || objectType(root)!=field.first || offset!=field.second ||
       !partitionableKeyField(field))return ordinary();
    auto objects=initializerObjects(keyLoad->getPointerOperand(),field);
    if(objects.empty())return ordinary();
    std::vector<UpdateValue> out;std::set<GlobalVariable *> covered;
    for(auto [object,at]:objects) {
      projectRead(root,object,at-offset,context,[&](const CallContext *frame) {
        std::set<Value *> active;KeySet keys;keyFlow(keyLoad,keys,active,0,frame);
        auto stored=effectFlow(sourceCallInput(call,2),frame,loads);
        for(auto *key:keys.keys){out.push_back({key,stored});covered.insert(key);}
      });
    }
    // A key stored through an arbitrary instance can select a dynamically
    // created object outside the initialized partitions. Retain its entire
    // value domain. Unknown key writers remain unassociated in discover().
    std::set<GlobalVariable *> residual;
    for(auto source:producerStores(field)) {
      std::set<Function *> path;unsigned count=0;
      contexts(source.instruction->getFunction(),path,count,[&](const CallContext *frame) {
        std::set<Value *> active;KeySet keys;
        keyFlow(source.instruction->getValueOperand(),keys,active,0,frame);
        residual.insert(keys.keys.begin(),keys.keys.end());
      });
    }
    for(auto *key:destination.keys)if(!covered.count(key))residual.insert(key);
    for(auto *key:residual)out.push_back({key,value});
    return out;
  }
  struct RegistrationValue {
    GlobalVariable *tracepoint; Flow probe; bool destinationClosed;
    Flow destination; GlobalVariable *sourceObject=nullptr; int64_t sourceOffset=0;
  };
  bool knownTracepoint(GlobalVariable *tracepoint) const {
    for(auto &item:bindings)if(item.second.tracepoint==tracepoint)return true;
    return false;
  }
  void bindingMemoryWrite(Instruction &instruction,const LoadEffect *loads) {
    Value *address=nullptr,*value=nullptr;
    Type *written=nullptr;
    std::optional<uint64_t> bytes;
    bool exactValue=false;
    if(auto *store=dyn_cast<StoreInst>(&instruction)) {
      address=store->getPointerOperand();value=store->getValueOperand();
      written=value->getType();exactValue=true;
    } else if(auto *atomic=dyn_cast<AtomicRMWInst>(&instruction)) {
      address=atomic->getPointerOperand();value=atomic->getValOperand();
      written=value->getType();exactValue=atomic->getOperation()==AtomicRMWInst::Xchg;
    } else if(auto *atomic=dyn_cast<AtomicCmpXchgInst>(&instruction)) {
      address=atomic->getPointerOperand();value=atomic->getNewValOperand();
      written=value->getType();exactValue=true;
    } else if(auto *memory=dyn_cast<MemIntrinsic>(&instruction)) {
      address=memory->getRawDest();value=memory->getArgOperand(1);
      if(auto *length=dyn_cast<ConstantInt>(memory->getLength());
         length && length->getValue().getActiveBits()<=64)bytes=length->getZExtValue();
    }
    if(!address || bindings.empty())return;
    if(written) {
      auto size=m.getDataLayout().getTypeStoreSize(written);
      if(!size.isScalable())bytes=size.getFixedValue();
    }
    if(bytes && !*bytes)return;
    // Reuse complete source storage domains, including every parent view.
    // An erased address is not a key effect when this entire write is proved
    // disjoint from all static-key function cells. No input closes here.
    if(bytes && bindingWriteDisjoint && bindingWriteDisjoint(address,*bytes,&instruction))return;
    auto width=m.getDataLayout().getPointerSize();
    // The modeled update interface already records this exact assignment's
    // value at every source call. Other writes in its body are not exempt.
    auto &owner=*instruction.getFunction();
    int64_t directOffset=0;
    auto *directRoot=GetPointerBaseWithConstantOffset(address,directOffset,m.getDataLayout());
    if(owner.getName()=="__static_call_update" && owner.arg_size()==3 &&
       isa<StoreInst>(instruction) && directRoot==owner.getArg(0) && !directOffset &&
       bytes && *bytes==width && value->stripPointerCasts()==owner.getArg(2))return;
    SmallVector<const Value *,4> roots;
    getUnderlyingObjects(address,roots);
    SmallVector<Value *,4> encodedRoots;
    getUnderlyingObjectsForCodeGen(address,encodedRoots);
    for(auto *root:encodedRoots)if(!llvm::is_contained(roots,root))roots.push_back(root);
    auto field=addressField(address,0,&instruction);
    auto *addressOperator=dyn_cast<Operator>(directRoot);
    bool erasedAddress=addressOperator && addressOperator->getOpcode()==Instruction::IntToPtr;
    bool possible=erasedAddress || bindingRecords.count(field.first);
    for(auto *root:roots) {
      auto *source=const_cast<Value *>(root)->stripPointerCastsAndAliases();
      possible |= isa<GlobalVariable>(source) && bindings.count(cast<GlobalVariable>(source));
      possible |= bindingRecords.count(objectType(source));
    }
    if(!possible)return; // Other opaque destinations stay in the effect ledger.
    std::set<Function *> path;unsigned count=0;
    contexts(&owner,path,count,[&](const CallContext *frame) {
      auto destination=constantAddress(address,frame);
      // A recognized CPU selector names an instance of the original source
      // object, not an arbitrary integer address. Keep this write-only
      // projection separate from constantAddress: a mutable CPU instance is
      // neither the template's current value nor immutable storage. The full
      // access must fit the template before it can exclude other objects.
      if(!destination.first && bytes)if(auto cpu=currentCpuSource(directRoot)) {
        int64_t offset;
        if(!__builtin_add_overflow(directOffset,cpu->offset,&offset) && offset>=0) {
          auto extent=m.getDataLayout().getTypeAllocSize(cpu->object->getValueType());
          if(!extent.isScalable() && uint64_t(offset)<=extent.getFixedValue() &&
             *bytes<=extent.getFixedValue()-uint64_t(offset))
            destination={cpu->object,offset};
        }
      }
      bool residual=false;
      if(destination.first) {
        auto extent=m.getDataLayout().getTypeAllocSize(destination.first->getValueType());
        bool contained=!extent.isScalable() && bytes && destination.second>=0 &&
          uint64_t(destination.second)<=extent.getFixedValue() &&
          *bytes<=extent.getFixedValue()-uint64_t(destination.second);
        // An unbounded or crossing write can reach other objects too.
        // Knowing its starting symbol is not a complete destination domain.
        if(!contained){destination={nullptr,0};residual=true;}
      }
      // A proved different object cannot be one of these binding keys.
      if(destination.first && !bindings.count(destination.first))return;
      std::set<GlobalVariable *> keys;
      if(destination.first)keys.insert(destination.first);
      else {
        for(auto *root:roots)if(auto *key=dyn_cast<GlobalVariable>(
            const_cast<Value *>(root)->stripPointerCastsAndAliases());key && bindings.count(key))
          keys.insert(key);
        bool typed=residual || erasedAddress || bindingRecords.count(field.first);
        for(auto *root:roots)typed |= bindingRecords.count(objectType(const_cast<Value *>(root)));
        if(typed)for(auto &[key,binding]:bindings)keys.insert(key);
      }
      int64_t offset=destination.second;
      bool positioned=bool(destination.first);
      // Only the function cell matters. Metadata-only and zero-byte writes
      // do not add producers; unknown offsets/lengths cannot prove disjointness.
      if(positioned && (offset>=int64_t(width) ||
         (offset<0 && bytes && *bytes<=uint64_t(-(offset+1))+1)))return;
      for(auto *key:keys) {
        auto &binding=bindings.at(key);Flow stored;std::string reason;
        uint64_t prefix=offset<0 ? uint64_t(-(offset+1))+1 : 0;
        bool complete=positioned && bytes && offset<=0 && *bytes>=uint64_t(width)+prefix;
        if(((positioned && !offset) || !positioned) &&
           bytes && *bytes==width && exactValue) {
          stored=effectFlow(value,frame,loads);
          if(!positioned)reason="unassociated_key_memory_write";
        }
        else if(auto *clear=dyn_cast<MemSetInst>(&instruction);clear && complete &&
                isa<ConstantInt>(clear->getValue()) && cast<ConstantInt>(clear->getValue())->isZero())
          stored.null=true;
        else if(auto *copy=dyn_cast<MemTransferInst>(&instruction);copy && complete) {
          auto source=constantAddress(copy->getRawSource(),frame);
          int64_t at;
          Value *initial=nullptr;
          if(source.first && constantStorage(source.first)) {
            auto extent=m.getDataLayout().getTypeAllocSize(source.first->getValueType());
            if(!extent.isScalable() && source.second>=0 &&
               uint64_t(source.second)<=extent.getFixedValue() &&
               *bytes<=extent.getFixedValue()-uint64_t(source.second) &&
               !__builtin_sub_overflow(source.second,offset,&at))initial=initialAt(source.first,at);
          }
          if(initial && initial->getType()->isPointerTy() &&
             m.getDataLayout().getTypeStoreSize(initial->getType())==width)
            stored=effectFlow(initial,frame,loads);
          else reason="unresolved_key_memory_write";
        } else reason=positioned ? "partial_or_unresolved_key_write" : "unassociated_key_memory_write";
        if(!reason.empty())stored.unknown.insert(reason);
        merge(binding,stored);
        if(auto *store=dyn_cast<StoreInst>(&instruction);store && positioned && !offset)
          if(std::find(binding.stores.begin(),binding.stores.end(),store)==binding.stores.end())
            binding.stores.push_back(store);
        if(recordFlows) {
          auto row=site(&instruction);row["kind"]=instruction.getOpcodeName();
          row["address"]=operand(address);row["offset_known"]=positioned;
          row["byte_offset"]=positioned ? json::Value(offset) : json::Value(nullptr);
          row["bytes"]=bytes ? json::Value(*bytes) : json::Value(nullptr);
          row["targets"]=flowJSON(value,stored);
          binding.memoryWrites.push_back(std::move(row));
        }
      }
    });
  }
  std::vector<RegistrationValue> registrationValues(CallBase *call,const CallContext *context,
                                                   const LoadEffect *loads) {
    auto ordinary=[&] {
      auto *literalDestination=literal(sourceCallInput(call,0),context);
      auto *tp=literalDestination ? dyn_cast<GlobalVariable>(literalDestination->stripPointerCastsAndAliases()) : nullptr;
      return std::vector<RegistrationValue>{{tp,effectFlow(sourceCallInput(call,1),context,loads),bool(tp),
        effectFlow(sourceCallInput(call,0),context)}};
    };
    auto *load=dyn_cast<LoadInst>(sourceCallInput(call,0)->stripPointerCastsAndAliases());
    if(!load || !load->getType()->isPointerTy() || load->isAtomic() || load->isVolatile() ||
       constantAddress(load->getPointerOperand(),context).first)return ordinary();
    int64_t offset=0;
    auto *root=GetPointerBaseWithConstantOffset(load->getPointerOperand(),offset,m.getDataLayout());
    auto field=addressField(load->getPointerOperand(),0,load);
    if(!field.first || objectType(root)!=field.first || offset!=field.second ||
       !partitionableKeyField(field))return ordinary();
    auto objects=initializerObjects(load->getPointerOperand(),field);
    if(objects.empty())return ordinary();
    std::vector<RegistrationValue> out;
    auto inputs=objectAddresses(root,context);
    bool unknownInput=inputs.objects.empty() || !inputs.unknown.empty();
    bool uncertain=unknownInput;
    for(auto &address:objects) {
      auto *object=address.first;int64_t at=address.second;
      projectRead(root,object,at-offset,context,[&](const CallContext *frame) {
        auto destinations=objectAddresses(sourceCallInput(call,0),frame);
        auto value=effectFlow(sourceCallInput(call,0),frame);
        auto probe=effectFlow(sourceCallInput(call,1),frame,loads);
        uncertain |= !destinations.unknown.empty() || destinations.objects.empty();
        for(auto [tp,tpOffset]:destinations.objects) {
          bool known=!tpOffset && knownTracepoint(tp);
          if(!known){uncertain=true;continue;}
          out.push_back({tp,probe,!unknownInput && destinations.unknown.empty(),value,object,at});
        }
      });
    }
    // Explicit destination stores can select an instance outside initialized
    // partitions. They retain the complete ordinary callback value domain.
    auto probe=effectFlow(sourceCallInput(call,1),context,loads);
    for(auto stored:producerStores(field)) {
      std::set<Function *> path;unsigned count=0;
      contexts(stored.instruction->getFunction(),path,count,[&](const CallContext *frame) {
        auto destinations=objectAddresses(stored.instruction->getValueOperand(),frame);
        uncertain |= !destinations.unknown.empty() || destinations.objects.empty();
        for(auto [tp,at]:destinations.objects) {
          bool known=!at && knownTracepoint(tp);
          if(!known){uncertain=true;continue;}
          out.push_back({tp,probe,false,effectFlow(stored.instruction->getValueOperand(),frame)});
        }
      });
    }
    if(out.empty())return ordinary();
    if(uncertain) {
      // All positive initialized/store partitions are recorded above. The
      // residual object is unknown, not another Cartesian product of them.
      Flow residual;residual.unknown=probe.unknown;
      residual.unknown.insert("unresolved_registration_object");
      out.push_back({nullptr,std::move(residual),false,effectFlow(sourceCallInput(call,0),context)});
    }
    return out;
  }
  void discover(const LoadEffect *loads=nullptr) {
    // Macro prefixes identify declared Linux symbols; no source/assembly text is parsed.
    for(auto &g:m.globals())if(g.getName().starts_with("__SCK__")) {
      auto var=variable(&g);auto *t=var ? btf.type(btf.strip(btf.type(var)->type)) : nullptr;
      if(!t || !btf_is_struct(t) || std::string(btf__name_by_offset(btf.data,t->name_off))!="static_call_key")continue;
      Binding b;b.key=&g;b.var=var;b.tramp=m.getFunction(("__SCT__"+g.getName().drop_front(7)).str());b.initial=initialAt(&g,0);
      if(b.initial)merge(b,effectFlow(b.initial,nullptr,loads));else b.unknown.insert("missing_initializer");
      bindings.emplace(&g,std::move(b));
      bindingRecords.insert(btf.strip(btf.type(var)->type));
    }
    for(auto &[g,b]:bindings)if(b.tramp)trampolines[b.tramp]=&b;
    // Tracepoint association follows its typed initializer fields, not its name.
    for(auto &g:m.globals()) {auto id=variable(&g);auto *t=id ? btf.type(btf.strip(btf.type(id)->type)) : nullptr;
      if(!t || !btf_is_struct(t) || std::string(btf__name_by_offset(btf.data,t->name_off))!="tracepoint")continue;
      Binding *binding=nullptr;Function *iter=nullptr;
      for(unsigned i=0;i<btf_vlen(t);++i) {
        auto n=StringRef(btf__name_by_offset(btf.data,btf_members(t)[i].name_off));
        auto *v=initialAt(&g,btf_member_bit_offset(t,i)/8);if(!v)continue;
        if(n=="static_call_key")if(auto *key=dyn_cast<GlobalVariable>(v->stripPointerCastsAndAliases()))if(bindings.count(key))binding=&bindings.at(key);
        if(n=="iterator")iter=function(v);
      }
      if(binding){binding->tracepoint=&g;binding->iterator=iter;}
    }
    for(auto &f:m)for(auto &i:instructions(f)) {
      if(auto *c=dyn_cast<CallBase>(&i))if(auto *target=sourceCallee(c)) {
        if(!c->isInlineAsm() && trampolines.count(target))trampolines[target]->calls.push_back(c);
        if(target->getName()=="__static_call_update" && sourceCallSize(c)==3) {
          updateSites.push_back(c);std::set<Function *> path;unsigned count=0;
          contexts(&f,path,count,[&](const CallContext *context) {
            std::set<Value *> active;KeySet destination;keyFlow(sourceCallInput(c,0),destination,active,0,context);
            auto value=effectFlow(sourceCallInput(c,2),context,loads);
            if(destination.keys.empty() || !destination.unknown.empty()) {
              auto r=site(c);r["key"]=flowJSON(sourceCallInput(c,0));r["value"]=flowJSON(sourceCallInput(c,2),value);
              std::set<std::string> names;for(auto *key:destination.keys)names.insert(key->getName().str());
              json::Array fields;
              for(auto [record,offset]:destination.storageFields) {
                std::set<std::string> members;auto *type=btf.type(record);
                if(type && (btf_is_struct(type) || btf_is_union(type)))
                  for(unsigned index=0;index<btf_vlen(type);++index)
                    if(btf_member_bit_offset(type,index)==offset*8)
                      members.insert(btf__name_by_offset(btf.data,btf_members(type)[index].name_off));
                fields.push_back(json::Object{{"record_type",record},{"record_name",btf.name(record)},
                  {"byte_offset",offset},{"members",strings(members)}});
              }
              r["destination"]=json::Object{{"known_keys",strings(names)},{"closed",false},
                {"unknown",strings(destination.unknown)},{"source_fields",std::move(fields)}};
              unassociated.push_back(std::move(r));
            }
            for(auto &update:updateValues(c,destination,context,loads)) {
              auto &b=bindings.at(update.key);
              if(std::find(b.updates.begin(),b.updates.end(),c)==b.updates.end())b.updates.push_back(c);
              b.updateEffects.emplace_back(c,update.value);merge(b,update.value);
            }
          });
        }
        if((target->getName()=="tracepoint_probe_register" || target->getName()=="tracepoint_probe_register_prio" ||
            target->getName()=="tracepoint_probe_register_prio_may_exist" ||
            target->getName()=="tracepoint_probe_unregister") && sourceCallSize(c)>=2) {
          std::set<Function *> path;unsigned count=0;
          contexts(&f,path,count,[&](const CallContext *context) {
            for(auto &registration:registrationValues(c,context,loads)) {
            auto *tp=registration.tracepoint;
            auto &probe=registration.probe;
            unsigned effectIndex=registrationEffects.size();
            if(recordFlows) {
            auto effect=site(c);effect["interface"]=target->getName();
            effect["tracepoint_value"]=flowJSON(sourceCallInput(c,0),registration.destination);
            if(registration.sourceObject) {
              effect["source_object"]=registration.sourceObject->getName();
              effect["source_byte_offset"]=registration.sourceOffset;
            }
            effect["probe"]=flowJSON(sourceCallInput(c,1),probe);
            effect["tracepoint"]=tp ? json::Value(tp->getName()) : json::Value(nullptr);
            effect["destination_closed"]=registration.destinationClosed;effect["effect_ledger_closed"]=false;
            effect["registers"]=target->getName()!="tracepoint_probe_unregister";
            json::Array callers;
            for(auto *frame=context;frame;frame=frame->parent)callers.push_back(site(frame->call));
            effect["callers"]=std::move(callers);
            registrationEffects.push_back(std::move(effect));
            }
            for(auto &[key,b]:bindings)if(b.tracepoint && (!tp || tp==b.tracepoint)) {
              b.registrations.emplace_back(c,effectIndex);
              if(target->getName()!="tracepoint_probe_unregister")merge(b,probe);
              if(!tp)b.unknown.insert("dynamic_tracepoint_registration");
            }
            }
          });
        }
      }
      bindingMemoryWrite(i,loads);
    }
    for(auto &[g,b]:bindings) {
      if(b.tramp)b.proto=prototype(b.tramp);
      if(b.proto)b.protoSource="trampoline_definition";
      if(!b.proto && b.initial)if(auto *f=function(b.initial))if(b.tramp && f->getFunctionType()==b.tramp->getFunctionType()) {b.proto=prototype(f);b.protoSource=f->getName().str();}
      // NULL definitions may derive typeof(func) from a typed ops-table field.
      for(auto *c:b.updates)if(!b.proto) {auto r=effectFlow(sourceCallInput(c,2),nullptr,loads);
        for(auto id:r.storageTypes) {
          auto *t=btf.type(btf.strip(id));if(t && btf_is_ptr(t)){auto type=btf.strip(t->type);auto *p=btf.type(type);
            if(p && btf_is_func_proto(p)){b.proto=type;b.protoSource="update_operand_field";break;}}}
        for(auto *f:r.targets)if(!b.proto && b.tramp && f->getFunctionType()==b.tramp->getFunctionType()){b.proto=prototype(f);b.protoSource=f->getName().str();}
      }
      if(!b.tramp)b.unknown.insert("missing_trampoline_declaration");
      if(!b.proto)b.unknown.insert("missing_btf_prototype");
      if(!unassociated.empty())b.unknown.insert("unassociated_update_sites");
    }
  }
  json::Object protoJSON(unsigned id) {
    auto *p=btf.type(id);json::Array args;
    if(p && btf_is_func_proto(p))for(unsigned i=0;i<btf_vlen(p);++i)
      args.push_back(json::Object{{"name",btf__name_by_offset(btf.data,btf_params(p)[i].name_off)},
        {"type",btf_params(p)[i].type}});
    return json::Object{{"id",id},{"return_type",p ? p->type : 0},{"parameters",std::move(args)}};
  }
  json::Object report() {
    json::Array records,registered;
    for(auto &table:registeredObjects.tables) {
      json::Array slots;
      for(auto *slot:table.slots)slots.push_back(json::Object{
        {"source_slot",slot->getName()},{"value",operand(slot->getInitializer())}});
      registered.push_back(json::Object{{"section",table.section},
        {"source_storage_closed",table.complete},{"slots",std::move(slots)}});
    }
    for(auto &[key,b]:bindings) {
      json::Array calls,updates,stores,regs,targets,definitions,effects;
      SmallVector<DIGlobalVariableExpression *> debug;
      key->getDebugInfo(debug);
      for(auto *expression:debug) {
        auto *variable=expression->getVariable();
        definitions.push_back(json::Object{{"file",variable->getFilename()},
          {"directory",variable->getDirectory()},{"line",variable->getLine()}});
      }
      for(auto *c:b.calls)calls.push_back(site(c));
      for(auto *c:b.updates){auto s=site(c);s["value"]=flowJSON(sourceCallInput(c,2));s["key"]=flowJSON(sourceCallInput(c,0));updates.push_back(std::move(s));}
      for(auto &[c,r]:b.updateEffects){auto s=site(c);s["value"]=flowJSON(sourceCallInput(c,2),r);effects.push_back(std::move(s));}
      for(auto *s:b.stores){auto r=site(s);r["value"]=flowJSON(s->getValueOperand());stores.push_back(std::move(r));}
      for(auto &[c,index]:b.registrations) {
        auto s=site(c);auto *probe=registrationEffects[index].getAsObject()->getObject("probe");
        json::Object summary;
        for(auto field:{"operand","constant","known_functions","allows_null","unknown"})summary[field]=*probe->get(field);
        s["interface"]=sourceCallee(c)->getName();s["probe"]=std::move(summary);
        s["registration_effect"]=index;s["tracepoint_operand"]=operand(sourceCallInput(c,0));regs.push_back(std::move(s));
      }
      for(auto *f:b.targets) {
        std::set<std::pair<unsigned,unsigned>> seen;unsigned targetProto=prototype(f);
        targets.push_back(json::Object{{"function",f->getName()},{"btf_prototype",targetProto},
          {"btf_prototype_matches",b.proto && targetProto && sameType(btf,b.proto,targetProto,seen)},
          {"ir_prototype_matches",b.tramp && f->getFunctionType()==b.tramp->getFunctionType() &&
            f->getCallingConv()==b.tramp->getCallingConv()},{"definition",!f->isDeclaration()}});
      }
      records.push_back(json::Object{{"key",key->getName()},{"btf_variable",b.var},{"definition",key->hasInitializer()},{"definition_sites",std::move(definitions)},{"btf_storage_type",btf.type(b.var)->type},{"trampoline",b.tramp ? b.tramp->getName() : StringRef()},{"ir_prototype",b.tramp ? spelling(b.tramp->getFunctionType()) : ""},{"btf_prototype",b.proto},{"prototype_source",b.protoSource},{"prototype",protoJSON(b.proto)},{"initial",b.initial ? json::Value(flowJSON(b.initial)) : json::Value(nullptr)},{"known_targets",std::move(targets)},{"allows_null",b.null},{"unknown",strings(b.unknown)},{"call_sites",std::move(calls)},{"update_sites",std::move(updates)},{"update_effects",std::move(effects)},{"direct_stores",std::move(stores)},{"memory_writes",std::move(b.memoryWrites)},{"tracepoint",b.tracepoint ? b.tracepoint->getName() : StringRef()},{"iterator",b.iterator ? b.iterator->getName() : StringRef()},{"probe_registration_sites",std::move(regs)}});
    }
    return json::Object{{"schema",1},{"llvm",LLVM_VERSION_STRING},{"bindings",std::move(records)},
      {"registered_object_tables",std::move(registered)},
      {"registration_effects",std::move(registrationEffects)},
      {"update_site_count",updateSites.size()},{"unassociated_updates",std::move(unassociated)}};
  }
};
// BTF ids alone are not a function contract when typedef modifiers differ.
bool sameType(ebpfos::BTF &b,unsigned left,unsigned right,
              std::set<std::pair<unsigned,unsigned>> &seen) {
  left=b.strip(left);right=b.strip(right);if(left==right)return true;
  if(!left || !right || !seen.emplace(left,right).second)return false;
  auto leave=make_scope_exit([&]{seen.erase({left,right});});
  auto *l=b.type(left),*r=b.type(right);if(!l || !r || btf_kind(l)!=btf_kind(r))return false;
  if(btf_is_ptr(l))return sameType(b,l->type,r->type,seen);
  if(btf_is_func_proto(l)) {
    if(btf_vlen(l)!=btf_vlen(r) || !sameType(b,l->type,r->type,seen))return false;
    for(unsigned i=0;i<btf_vlen(l);++i)if(!sameType(b,btf_params(l)[i].type,btf_params(r)[i].type,seen))return false;
    return true;
  }
  // Native LTO BTF can retain duplicate complete nominal record graphs.
  // Layout alone or the record name alone cannot establish this contract.
  if((btf_is_struct(l) || btf_is_union(l)) && !b.name(left).empty()) {
    std::set<std::pair<unsigned,unsigned>> graph;
    return b.sameGraph(left,right,graph);
  }
  return false;
}
bool samePrototype(Analysis &a,Binding &b,Function *f) {
  std::set<std::pair<unsigned,unsigned>> seen;
  return b.tramp && f->getFunctionType()==b.tramp->getFunctionType() &&
    f->getCallingConv()==b.tramp->getCallingConv() && sameType(a.btf,b.proto,a.prototype(f),seen);
}
bool abiType(ebpfos::BTF &b,Type *ir,unsigned id) {
  if(!id)return ir->isVoidTy();auto *t=b.type(b.strip(id));if(!t)return false;
  if(btf_is_ptr(t))return ir->isPointerTy() && ir->getPointerAddressSpace()==0;
  if(btf_is_int(t) || btf_is_enum(t) || btf_is_enum64(t))return ir->isIntegerTy(t->size*8) ||
    (btf_is_int(t) && (btf_int_encoding(t)&BTF_INT_BOOL) && ir->isIntegerTy(1));
  return false;
}
bool abiPrototype(Analysis &a,Binding &b) {
  auto *p=a.btf.type(b.proto);if(!p || !btf_is_func_proto(p) || !b.tramp)return false;
  auto *ft=b.tramp->getFunctionType();
  if(ft->isVarArg() || ft->getNumParams()!=btf_vlen(p) || !abiType(a.btf,ft->getReturnType(),p->type))return false;
  for(unsigned i=0;i<btf_vlen(p);++i)if(!abiType(a.btf,ft->getParamType(i),btf_params(p)[i].type))return false;
  return true;
}
#include "indirect_calls.h"
#include "../indirect_calls/specialize.h"
#include "../indirect_calls/lower.h"
void discoverBindings(Analysis &a) {
  // Updates and probe registrations consume the same typed producer graph
  // as indirect calls, including record copies and object-scoped stores.
  // Analysis is read-only here: callback representations are not rewritten.
  IndirectAnalysis effects(a);effects.discover();
  Analysis::LoadEffect loads=[&](LoadInst *load,Flow &flow,const Analysis::CallContext *frame) {
    auto exact=a.constantAddress(load->getPointerOperand(),frame);
    if(exact.first && a.constantStorage(exact.first) && !load->isAtomic() && !load->isVolatile())
      return false; // The ordinary value flow already reads this exact initializer.
    return effects.loadFlow(load,flow,frame,nullptr,true);
  };
  auto previous=std::move(a.bindingWriteDisjoint);
  auto restore=make_scope_exit([&]{a.bindingWriteDisjoint=std::move(previous);});
  a.bindingWriteDisjoint=[&](Value *address,uint64_t bytes,Instruction *use) {
    return effects.nonBindingSpan(address,bytes,use);
  };
  a.discover(&loads);
  if(effects.unmaterializedBodies)
    for(auto &[key,binding]:a.bindings)binding.unknown.insert("unmaterialized_source_effects");
}
Function *nullBindingTarget(Analysis &a,Binding &b,Function &entry) {
  if(!b.null || !entry.getReturnType()->isVoidTy())return nullptr;
  auto &m=*entry.getParent();auto &c=m.getContext();
  auto *target=Function::Create(entry.getFunctionType(),GlobalValue::ExternalLinkage,
    "__ebpfos_null_"+b.key->getName().drop_front(7),m);
  target->setCallingConv(entry.getCallingConv());target->setAttributes(entry.getAttributes());
  const Function *signature=b.tramp;
  for(auto *candidate:b.targets)if(samePrototype(a,b,candidate) && candidate->getSubprogram())
    {signature=candidate;break;}
  ebpfos::defineNullBindingTarget(*target,*signature);
  a.prototypes[target]=b.proto;
  entry.setMetadata("ebpfos.binding.null",MDNode::get(c,ValueAsMetadata::get(target)));
  return target;
}
struct Lower:PassInfoMixin<Lower> {
  PreservedAnalyses run(Module &m,ModuleAnalysisManager &) {
    const char *path=std::getenv("EBPFOS_STATIC_CALL_BTF");if(!path)report_fatal_error("static-call lowering needs source BTF");
    if(m.getNamedMetadata("ebpfos.bindings"))report_fatal_error("static calls already lowered");
    Analysis a(m,path,false);discoverBindings(a);auto &c=m.getContext();
    auto *entries=m.getOrInsertNamedMetadata("ebpfos.bindings");
    auto *excluded=m.getOrInsertNamedMetadata("ebpfos.static.calls");
    auto integer=[&](unsigned n){return ConstantInt::get(Type::getInt32Ty(c),n);};
    auto mdInt=[&](unsigned n)->Metadata *{return ConstantAsMetadata::get(integer(n));};
    // Each table entry carries a function-typed declaration, the source key,
    // BTF prototype, selected initial target and every candidate dependency.
    // Publication consumes this data; calls do not load or look up the table.
    auto *ptr=PointerType::getUnqual(c);
    ebpfos::StaticTargetReferences targetReferences(m);
    auto *record=StructType::create(c,{targetReferences.type,ptr,ptr,ptr,Type::getInt32Ty(c),Type::getInt32Ty(c),ptr,Type::getInt32Ty(c)},"ebpfos.binding.entry");
    SmallVector<Constant *> table;
    SmallVector<GlobalVariable *> candidateTables;
    unsigned lowered=0,blocked=0;json::Array bindingRows;
    SmallVector<std::pair<Function *,Function *>> references;
    SmallVector<StringRef> metadataKinds;c.getMDKindNames(metadataKinds);
    unsigned nativeEntryKind=~0U;
    for(unsigned kind=0;kind<metadataKinds.size();++kind)
      if(metadataKinds[kind]=="ebpfos.native.entry")nativeEntryKind=kind;
    for(auto &[key,b]:a.bindings) {
      // A declared native trampoline keeps Linux's original mutable binding
      // behind its checked kfunc import. Do not recreate a compiled binding
      // entry over that external call or rewrite its function references.
      // Numeric lookup leaves modules without the native marker unchanged.
      if(b.tramp && b.tramp->isDeclaration() && b.tramp->getSection()==".ksyms" &&
          nativeEntryKind!=~0U && b.tramp->getMetadata(nativeEntryKind))continue;
      if(b.tramp)excluded->addOperand(MDNode::get(c,MDString::get(c,b.tramp->getName())));
      if(!abiPrototype(a,b)){blocked+=b.calls.size();continue;}
      auto *entry=Function::Create(b.tramp->getFunctionType(),GlobalValue::ExternalLinkage,
        "__ebpfos_bound_"+key->getName().drop_front(7),m);
      entry->setCallingConv(b.tramp->getCallingConv());
      SmallVector<AttributeSet> parameters;
      for(unsigned i=0;i<b.tramp->arg_size();++i)
        parameters.push_back(b.tramp->getAttributes().getParamAttrs(i));
      entry->setAttributes(AttributeList::get(c,{},b.tramp->getAttributes().getRetAttrs(),parameters));
      entry->addFnAttr("ebpfos.btf.prototype",std::to_string(b.proto));
      bool complete=b.unknown.empty();SmallVector<Metadata *> targets;SmallVector<Constant *> pointers;
      for(auto *f:b.targets){targets.push_back(ValueAsMetadata::get(f));pointers.push_back(f);complete &= samePrototype(a,b,f);}
      Function *nullTarget=nullBindingTarget(a,b,*entry);
      if(nullTarget) {
        targets.push_back(ValueAsMetadata::get(nullTarget));pointers.push_back(nullTarget);
      }
      // No return value is invented for a non-void NULL/RET0 call. Unknown
      // writers, updates and incompatible targets still block publication.
      complete &= (!b.null || nullTarget) && !targets.empty();
      std::set<std::string> targetNames;for(auto *target:b.targets)targetNames.insert(target->getName().str());
      if(nullTarget)targetNames.insert(nullTarget->getName().str());
      bindingRows.push_back(json::Object{{"key",key->getName()},{"entry",entry->getName()},
        {"prototype",b.proto},{"complete",complete},{"targets",strings(targetNames)},
        {"unknown",strings(b.unknown)},{"nullable",b.null},{"call_sites",b.calls.size()},
        {"null_target",nullTarget ? json::Value(nullTarget->getName()) : json::Value(nullptr)}});
      auto *description=MDNode::get(c,{mdInt(complete),mdInt(b.proto),MDString::get(c,key->getName()),MDNode::get(c,targets)});
      entry->setMetadata("ebpfos.binding",description);
      entries->addOperand(MDNode::get(c,{ValueAsMetadata::get(entry),description}));
      auto *targetType=ArrayType::get(ptr,pointers.size());
      auto *targetTable=new GlobalVariable(m,targetType,true,GlobalValue::InternalLinkage,
        ConstantArray::get(targetType,pointers),"__ebpfos_targets_"+key->getName());
      targetTable->setSection(".ebpfos.binding.targets");
      candidateTables.push_back(targetTable);
      Constant *initial=b.initial && isa<Constant>(b.initial) ? cast<Constant>(b.initial) : ConstantPointerNull::get(ptr);
      // Registry bookkeeping names a code export, not a runtime stored
      // function address. In particular it must not create an initializer
      // obligation for a binding subsequently imported as a native kfunc.
      // Actual source stores/references still name the function itself.
      table.push_back(ConstantStruct::get(record,{targetReferences.reference(*entry,b.proto),key,initial,initial,integer(b.proto),integer(complete),targetTable,integer(pointers.size())}));
      for(auto *call:b.calls) {
        if(call->getFunctionType()!=entry->getFunctionType() || call->getCallingConv()!=entry->getCallingConv())report_fatal_error("static-call site differs from binding prototype");
        call->setCalledFunction(entry);call->setMetadata("ebpfos.binding",description);++lowered;
      }
      references.emplace_back(b.tramp,entry);
    }
    auto *type=ArrayType::get(record,table.size());auto *global=new GlobalVariable(m,type,true,GlobalValue::ExternalLinkage,
      ConstantArray::get(type,table),"__ebpfos_binding_table");global->setSection(".ebpfos.bindings");appendToCompilerUsed(m,{global});
    // Rewrite after all rows exist: an initializer/candidate can itself
    // contain a binding reference, and must follow the same replacement.
    for(auto [trampoline,entry]:references)ebpfos::replaceBindingReferences(*trampoline,*entry);
    // Build dependency references after replacing trampoline values: a
    // candidate can itself denote another binding and must name that entry.
    targetReferences.replaceTargetArrays(candidateTables,[&](Function *target){return a.prototype(target);});
    targetReferences.replaceBindingStates(*global,[&](Function *target){return a.prototype(target);});
    targetReferences.publish();
    if(const char *report=std::getenv("EBPFOS_STATIC_BINDINGS_OUT")) {
      json::Array storage;
      for(auto &g:m.globals())if(!a.variable(&g)) {
        auto found=a.sourceStorage.find(&g);if(found==a.sourceStorage.end())continue;
        storage.push_back(json::Object{{"object",g.getName()},{"record",found->second.object},
          {"type",a.btf.name(a.btf.strip(found->second.object))}});
      }
      std::error_code error;raw_fd_ostream out(report,error);
      if(error)report_fatal_error("cannot write static binding report");
      out<<formatv("{0:2}\n",json::Value(json::Object{{"schema",1},{"target_schema",2},{"bindings",std::move(bindingRows)},
        {"debug_storage_objects",std::move(storage)},{"unassociated_updates",std::move(a.unassociated)}}));
    }
    errs()<<"static_calls_lowered="<<lowered<<" blocked_prototypes="<<blocked<<" binding_entries="<<table.size()<<"\n";
    return PreservedAnalyses::none();
  }
};
// Resolve a publication's direct relocations before BPF code generation.
// This selects code; stock admission must succeed before the runtime publishes
// it at a drained epoch. This pass does not implement that runtime protocol.
struct Bind:PassInfoMixin<Bind> {
  PreservedAnalyses run(Module &m,ModuleAnalysisManager &) {
    const char *path=std::getenv("EBPFOS_STATIC_CALL_SELECTION");if(!path)report_fatal_error("binding publication needs a JSON selection");
    auto buffer=MemoryBuffer::getFile(path);if(!buffer)report_fatal_error("cannot read binding selection");
    auto parsed=json::parse((*buffer)->getBuffer());if(!parsed)report_fatal_error("invalid binding selection JSON");
    auto *selection=parsed->getAsObject();if(!selection)report_fatal_error("binding selection must be a JSON object");
    std::vector<std::pair<Function *,Function *>> chosen;
    for(auto &f:m)if(auto *md=ebpfos::binding(f)) {
      auto key=cast<MDString>(md->getOperand(2))->getString();auto *value=selection->get(key);
      if(!value)continue;
      if(!ebpfos::bindingComplete(*md))report_fatal_error("cannot publish an unresolved static-call target set");
      Function *callee=nullptr;
      if(value->kind()==json::Value::Null) {
        if(auto *state=f.getMetadata("ebpfos.binding.null")) {
          auto *target=dyn_cast<Function>(cast<ValueAsMetadata>(state->getOperand(0))->getValue());
          for(auto *candidate:ebpfos::bindingTargets(*md))if(candidate==target)callee=candidate;
        }
      } else if(auto target=value->getAsString()) {
        for(auto *candidate:ebpfos::bindingTargets(*md))if(candidate->getName()==*target)callee=candidate;
      } else report_fatal_error("binding selection must be a target name or NULL");
      if(!callee || callee->isDeclaration() || callee->getFunctionType()!=f.getFunctionType() ||
         callee->getCallingConv()!=f.getCallingConv())report_fatal_error("binding selection is not a defined permitted target");
      chosen.emplace_back(&f,callee);
    }
    for(auto &[entry,target]:chosen) {
      for(auto &f:m)for(auto &i:instructions(f))if(auto *call=dyn_cast<CallBase>(&i))
        if(function(call->getCalledOperand())==entry ||
           call->getMetadata("ebpfos.binding")==ebpfos::binding(*entry))
          call->setCalledFunction(target);
      entry->addFnAttr("ebpfos.binding.selected",target->getName());
      ebpfos::defineBindingEntry(*entry,*target);
      if(auto *table=m.getGlobalVariable("__ebpfos_binding_table")) {
        auto *array=cast<ConstantArray>(table->getInitializer());SmallVector<Constant *> rows;
        for(auto &row:array->operands()) {
          auto *record=cast<ConstantStruct>(row);SmallVector<Constant *> fields;
          for(auto &field:record->operands())fields.push_back(cast<Constant>(field));
          bool selects=fields[0]==entry; // Previously serialized registries.
          if(auto *reference=dyn_cast<ConstantStruct>(fields[0]))
            selects=reference==ConstantStruct::get(reference->getType(),{
              ConstantInt::get(Type::getInt64Ty(m.getContext()),ebpfos::sourceFunctionIdentity(*entry)),
              fields[4]});
          if(selects) {
            if(auto *type=dyn_cast<StructType>(fields[3]->getType()))
              fields[3]=ebpfos::StaticTargetReferences::publishedReference(m,*target,type);
            else fields[3]=target; // Previously serialized pointer states.
          }
          rows.push_back(ConstantStruct::get(cast<StructType>(record->getType()),fields));
        }
        table->setInitializer(ConstantArray::get(cast<ArrayType>(array->getType()),rows));
      }
    }
    errs()<<"static_binding_selections="<<chosen.size()<<"\n";
    return PreservedAnalyses::none();
  }
};

struct Discovery:PassInfoMixin<Discovery> {
  PreservedAnalyses run(Module &m,ModuleAnalysisManager &) {
    const char *btf=std::getenv("EBPFOS_STATIC_CALL_BTF"),*path=std::getenv("EBPFOS_STATIC_CALL_OUT");
    if(!btf || !path)report_fatal_error("static-call discovery needs BTF and output paths");
    Analysis a(m,btf);discoverBindings(a);std::error_code e;raw_fd_ostream out(path,e);if(e)report_fatal_error("cannot write static-call report");out<<formatv("{0:2}\n",json::Value(a.report()));return PreservedAnalyses::all();
  }
};
#include "../indirect_calls/checked_lower.h"
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"ebpfos-static-calls",LLVM_VERSION_STRING,[](PassBuilder &b){
    b.registerPipelineParsingCallback([](StringRef n,ModulePassManager &p,ArrayRef<PassBuilder::PipelineElement>){
      if(n=="ebpfos-static-call-discovery"){p.addPass(Discovery());return true;}
      if(n=="ebpfos-indirect-discovery"){p.addPass(IndirectDiscovery());return true;}
      if(n=="ebpfos-indirect-lower"){
        p.addPass(IndirectLower());p.addPass(RegisteredCheckedIndirectLower());return true;
      }
      if(n=="ebpfos-checked-indirect-lower"){p.addPass(CheckedIndirectLower());return true;}
      if(n=="ebpfos-checked-indirect-requests"){p.addPass(CheckedIndirectRequests());return true;}
      if(n=="ebpfos-static-call-lower"){p.addPass(Lower());return true;}
      if(n=="ebpfos-static-call-bind"){p.addPass(Bind());return true;}return false;
    });
  }};
}
