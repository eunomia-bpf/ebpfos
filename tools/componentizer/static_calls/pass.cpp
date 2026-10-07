// SPDX-License-Identifier: GPL-2.0-only
// Linux static-call definitions and updates are compiler/runtime bindings.
#include "../btf_image.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/raw_ostream.h"
#include <cstdlib>
#include <map>
#include <set>
using namespace llvm;
namespace {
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
  std::vector<StoreInst *> stores;
  std::vector<std::pair<CallBase *,Flow>> registrations;
};
struct Analysis {
  Module &m;
  ebpfos::BTF btf;
  std::map<GlobalVariable *,Binding> bindings;
  std::map<Function *,Binding *> trampolines;
  std::map<Function *,std::vector<CallBase *>> callers;
  DenseMap<const Instruction *,unsigned> positions;
  std::vector<CallBase *> updateSites;
  json::Array unassociated;
  explicit Analysis(Module &mod,const char *path):m(mod),btf(path) {
    if(!btf.data)report_fatal_error(Twine(btf.error));
    for(auto &f:m) { unsigned index=0;
      for(auto &i:instructions(f)) {positions[&i]=++index;
        if(auto *c=dyn_cast<CallBase>(&i))if(auto *f=function(c->getCalledOperand()))callers[f].push_back(c);
      }
    }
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
  unsigned variable(GlobalVariable *g) {
    auto ids=btf.find(BTF_KIND_VAR,g->getName());return ids.size()==1 ? ids[0] : 0;
  }
  unsigned prototype(Function *f) {
    auto ids=btf.find(BTF_KIND_FUNC,f->getName());
    if(ids.empty() && f->getSubprogram())ids=btf.find(BTF_KIND_FUNC,f->getSubprogram()->getName());
    return ids.size()==1 ? btf.strip(btf.type(ids[0])->type) : 0;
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
  unsigned objectType(Value *v) {
    v=v->stripPointerCasts();
    if(auto *g=dyn_cast<GlobalVariable>(v)){auto id=variable(g);return id ? btf.strip(btf.type(id)->type) : 0;}
    if(auto *a=dyn_cast<Argument>(v)) {auto id=prototype(a->getParent());auto *p=btf.type(id);
      if(p && btf_is_func_proto(p) && a->getArgNo()<btf_vlen(p)) {
        auto *t=btf.type(btf.strip(btf_params(p)[a->getArgNo()].type));return t && btf_is_ptr(t) ? btf.strip(t->type) : 0;}}
    if(auto *l=dyn_cast<LoadInst>(v)){auto *t=btf.type(btf.strip(addressType(l->getPointerOperand())));return t && btf_is_ptr(t) ? btf.strip(t->type) : 0;}
    return 0;
  }
  unsigned addressType(Value *address) {
    int64_t offset=0;Value *base=GetPointerBaseWithConstantOffset(address,offset,m.getDataLayout());
    unsigned id=objectType(base);
    if(!id)if(auto *gep=dyn_cast<GEPOperator>(address))if(auto *s=dyn_cast<StructType>(gep->getSourceElementType())) {
      StringRef n=s->getName();if(n.consume_front("struct.")) {auto ids=btf.find(BTF_KIND_STRUCT,n);if(ids.size()==1)id=ids[0];}
    }
    return id ? atOffset(id,offset) : 0;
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
  void flow(Value *v,Flow &r,std::set<Value *> &active,unsigned depth=0) {
    if(depth>24 || ++r.visits>512 || !active.insert(v).second){r.unknown.insert("cyclic_or_deep_value_flow");return;}
    Value *bare=v->stripPointerCastsAndAliases();
    if(auto *f=dyn_cast<Function>(bare))r.targets.insert(f);
    else if(isa<ConstantPointerNull>(bare))r.null=true;
    else if(auto *s=dyn_cast<SelectInst>(bare)){flow(s->getTrueValue(),r,active,depth+1);flow(s->getFalseValue(),r,active,depth+1);}
    else if(auto *p=dyn_cast<PHINode>(bare))for(auto &in:p->incoming_values())flow(in,r,active,depth+1);
    else if(auto *a=dyn_cast<Argument>(bare)) {
      r.origins.push_back(json::Object{{"kind","argument"},{"function",a->getParent()->getName()},{"argument",a->getArgNo()}});
      // Observed callers do not close an externally supplied parameter.
      r.unknown.insert("parameter_flow");
      for(auto *c:callers[a->getParent()])if(a->getArgNo()<c->arg_size())flow(c->getArgOperand(a->getArgNo()),r,active,depth+1);
    } else if(auto *l=dyn_cast<LoadInst>(bare)) {
      int64_t off=0;auto *base=GetPointerBaseWithConstantOffset(l->getPointerOperand(),off,m.getDataLayout());
      unsigned type=addressType(l->getPointerOperand());
      auto source=site(l);source["kind"]="load";source["address"]=operand(l->getPointerOperand());source["base"]=operand(base);source["byte_offset"]=off;source["btf_type"]=type;
      r.origins.push_back(std::move(source));
      if(auto *g=dyn_cast<GlobalVariable>(base)) {
        if(auto *value=initialAt(g,off))flow(value,r,active,depth+1);
        if(!g->isConstant())r.unknown.insert("mutable_memory");
      } else r.unknown.insert("memory_flow");
    } else {
      auto source=json::Object{{"kind","value"},{"operand",operand(bare)}};
      if(auto *i=dyn_cast<Instruction>(bare)){source["site"]=site(i);source["opcode"]=i->getOpcodeName();}
      r.origins.push_back(std::move(source));r.unknown.insert("unresolved_value");
    }
    active.erase(v);
  }
  Flow flow(Value *v) {Flow r;std::set<Value *>active;flow(v,r,active);return r;}
  void merge(Binding &b,const Flow &r) {b.targets.insert(r.targets.begin(),r.targets.end());b.unknown.insert(r.unknown.begin(),r.unknown.end());b.null|=r.null;}
  json::Object flowJSON(Value *v) {
    auto r=flow(v);std::set<std::string> targets;for(auto *f:r.targets)targets.insert(f->getName().str());
    return json::Object{{"operand",operand(v)},{"constant",isa<Constant>(v)},{"known_functions",strings(targets)},{"allows_null",r.null},{"unknown",strings(r.unknown)},{"origins",std::move(r.origins)}};
  }
  std::set<GlobalVariable *> keyFlow(Value *v,std::set<Value *> &active) {
    std::set<GlobalVariable *> out;v=v->stripPointerCastsAndAliases();if(!active.insert(v).second)return out;
    if(auto *g=dyn_cast<GlobalVariable>(v)){if(bindings.count(g))out.insert(g);}
    else if(auto *p=dyn_cast<PHINode>(v))for(auto &a:p->incoming_values()){auto s=keyFlow(a,active);out.insert(s.begin(),s.end());}
    else if(auto *s=dyn_cast<SelectInst>(v))for(auto *a:{s->getTrueValue(),s->getFalseValue()}){auto keys=keyFlow(a,active);out.insert(keys.begin(),keys.end());}
    else if(auto *a=dyn_cast<Argument>(v)) {for(auto *c:callers[a->getParent()])if(a->getArgNo()<c->arg_size()){auto s=keyFlow(c->getArgOperand(a->getArgNo()),active);out.insert(s.begin(),s.end());}}
    else if(auto *l=dyn_cast<LoadInst>(v)) {
      int64_t off=0;auto *base=GetPointerBaseWithConstantOffset(l->getPointerOperand(),off,m.getDataLayout());
      if(auto *g=dyn_cast<GlobalVariable>(base)){if(auto *init=initialAt(g,off)){auto s=keyFlow(init,active);out.insert(s.begin(),s.end());}}
      else {auto type=objectType(base);auto *gep=dyn_cast<GEPOperator>(l->getPointerOperand());
        // Some source objects have no image VAR record. A GEP still declares
        // their LLVM storage layout; scan every initializer of that layout.
        for(auto &g:m.globals()) {auto id=variable(&g);
          bool sameObject=type && id && btf.strip(btf.type(id)->type)==type;
          sameObject |= gep && gep->getSourceElementType()==g.getValueType();
          if(sameObject)if(auto *init=initialAt(&g,off)){auto s=keyFlow(init,active);out.insert(s.begin(),s.end());}}
      }
    }
    return out;
  }
  void discover() {
    // Macro prefixes identify declared Linux symbols; no source/assembly text is parsed.
    for(auto &g:m.globals())if(g.getName().starts_with("__SCK__")) {
      auto var=variable(&g);auto *t=var ? btf.type(btf.strip(btf.type(var)->type)) : nullptr;
      if(!t || !btf_is_struct(t) || std::string(btf__name_by_offset(btf.data,t->name_off))!="static_call_key")continue;
      Binding b;b.key=&g;b.var=var;b.tramp=m.getFunction(("__SCT__"+g.getName().drop_front(7)).str());b.initial=initialAt(&g,0);
      if(b.initial)merge(b,flow(b.initial));else b.unknown.insert("missing_initializer");
      bindings.emplace(&g,std::move(b));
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
      if(auto *c=dyn_cast<CallBase>(&i))if(auto *target=function(c->getCalledOperand())) {
        if(trampolines.count(target))trampolines[target]->calls.push_back(c);
        if(target->getName()=="__static_call_update" && c->arg_size()==3) {
          updateSites.push_back(c);std::set<Value *> active;auto keys=keyFlow(c->getArgOperand(0),active);
          if(keys.empty()) {auto r=site(c);r["key"]=flowJSON(c->getArgOperand(0));r["value"]=flowJSON(c->getArgOperand(2));unassociated.push_back(std::move(r));}
          for(auto *key:keys){auto &b=bindings.at(key);b.updates.push_back(c);merge(b,flow(c->getArgOperand(2)));}
        }
        if((target->getName()=="tracepoint_probe_register" || target->getName()=="tracepoint_probe_register_prio" || target->getName()=="tracepoint_probe_unregister") && c->arg_size()>=2) {
          auto *tp=dyn_cast<GlobalVariable>(c->getArgOperand(0)->stripPointerCastsAndAliases());
          for(auto &[key,b]:bindings)if(b.tracepoint && (!tp || tp==b.tracepoint)) {
            auto r=flow(c->getArgOperand(1));b.registrations.emplace_back(c,r);
            if(target->getName()!="tracepoint_probe_unregister")merge(b,r);
            if(!tp)b.unknown.insert("dynamic_tracepoint_registration");
          }
        }
      }
      if(auto *s=dyn_cast<StoreInst>(&i)) {int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(s->getPointerOperand(),offset,m.getDataLayout());
        if(auto *g=dyn_cast<GlobalVariable>(base))if(offset==0 && bindings.count(g)){auto &b=bindings.at(g);b.stores.push_back(s);merge(b,flow(s->getValueOperand()));}
      }
    }
    for(auto &[g,b]:bindings) {
      if(b.tramp)b.proto=prototype(b.tramp);
      if(b.proto)b.protoSource="trampoline_definition";
      if(!b.proto && b.initial)if(auto *f=function(b.initial))if(b.tramp && f->getFunctionType()==b.tramp->getFunctionType()) {b.proto=prototype(f);b.protoSource=f->getName().str();}
      // NULL definitions may derive typeof(func) from a typed ops-table field.
      for(auto *c:b.updates)if(!b.proto) {auto r=flow(c->getArgOperand(2));
        for(auto &value:r.origins)if(auto *o=value.getAsObject())if(auto id=o->getInteger("btf_type")) {
          auto *t=btf.type(btf.strip(*id));if(t && btf_is_ptr(t)){auto type=btf.strip(t->type);auto *p=btf.type(type);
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
    json::Array records;
    for(auto &[key,b]:bindings) {
      json::Array calls,updates,stores,regs,targets;
      for(auto *c:b.calls)calls.push_back(site(c));
      for(auto *c:b.updates){auto s=site(c);s["value"]=flowJSON(c->getArgOperand(2));s["key"]=flowJSON(c->getArgOperand(0));updates.push_back(std::move(s));}
      for(auto *s:b.stores){auto r=site(s);r["value"]=flowJSON(s->getValueOperand());stores.push_back(std::move(r));}
      for(auto &[c,r]:b.registrations){auto s=site(c);s["interface"]=function(c->getCalledOperand())->getName();s["probe"]=flowJSON(c->getArgOperand(1));s["tracepoint_operand"]=operand(c->getArgOperand(0));regs.push_back(std::move(s));}
      for(auto *f:b.targets)targets.push_back(json::Object{{"function",f->getName()},{"btf_prototype",prototype(f)},{"ir_prototype_matches",b.tramp && f->getFunctionType()==b.tramp->getFunctionType()},{"definition",!f->isDeclaration()}});
      records.push_back(json::Object{{"key",key->getName()},{"btf_variable",b.var},{"definition",key->hasInitializer()},{"trampoline",b.tramp ? b.tramp->getName() : StringRef()},{"ir_prototype",b.tramp ? spelling(b.tramp->getFunctionType()) : ""},{"btf_prototype",b.proto},{"prototype_source",b.protoSource},{"prototype",protoJSON(b.proto)},{"initial",b.initial ? json::Value(flowJSON(b.initial)) : json::Value(nullptr)},{"known_targets",std::move(targets)},{"allows_null",b.null},{"unknown",strings(b.unknown)},{"call_sites",std::move(calls)},{"update_sites",std::move(updates)},{"direct_stores",std::move(stores)},{"tracepoint",b.tracepoint ? b.tracepoint->getName() : StringRef()},{"iterator",b.iterator ? b.iterator->getName() : StringRef()},{"probe_registration_sites",std::move(regs)}});
    }
    return json::Object{{"schema",1},{"llvm",LLVM_VERSION_STRING},{"bindings",std::move(records)},{"update_site_count",updateSites.size()},{"unassociated_updates",std::move(unassociated)}};
  }
};
struct Discovery:PassInfoMixin<Discovery> {
  PreservedAnalyses run(Module &m,ModuleAnalysisManager &) {
    const char *btf=std::getenv("EBPFOS_STATIC_CALL_BTF"),*path=std::getenv("EBPFOS_STATIC_CALL_OUT");
    if(!btf || !path)report_fatal_error("static-call discovery needs BTF and output paths");
    Analysis a(m,btf);a.discover();std::error_code e;raw_fd_ostream out(path,e);if(e)report_fatal_error("cannot write static-call report");out<<formatv("{0:2}\n",json::Value(a.report()));return PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"ebpfos-static-calls",LLVM_VERSION_STRING,[](PassBuilder &b){
    b.registerPipelineParsingCallback([](StringRef n,ModulePassManager &p,ArrayRef<PassBuilder::PipelineElement>){
      if(n=="ebpfos-static-call-discovery"){p.addPass(Discovery());return true;}
      return false;
    });
  }};
}
