// SPDX-License-Identifier: GPL-2.0-only
// Read-only view/object-flow census. No ownership or admission authority.
#include "../btf_image.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Operator.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <map>
#include <set>
using namespace llvm;
using Names = std::set<std::string>;
static json::Array strings(const Names &items) {
  json::Array a; for (const auto &s : items) a.push_back(s); return a;
}
static const Function *callee(const CallBase &c) {
  return dyn_cast<Function>(c.getCalledOperand()->stripPointerCastsAndAliases());
}
static std::string file(const Function &f) {
  auto *d=f.getSubprogram(); return d ? d->getFile()->getFilename().str() : "";
}
static void references(const Constant *c, Names &functions, Names &globals,
                       std::set<const Constant *> &seen) {
  if (!seen.insert(c).second) return;
  const Value *v=c->stripPointerCastsAndAliases();
  if (auto *f=dyn_cast<Function>(v)) { functions.insert(f->getName().str()); return; }
  if (auto *g=dyn_cast<GlobalVariable>(v)) { globals.insert(g->getName().str()); return; }
  for (const Value *v : c->operands())
    if (auto *child=dyn_cast<Constant>(v)) references(child,functions,globals,seen);
}
struct Census {
  Module &module; ebpfos::BTF &btf; Names members, entries;
  std::map<unsigned,Names> users, globalRoots, allocationUses;
  std::map<unsigned,Names> outsideUsers;
  std::map<std::string,Names> referencedBy;
  unsigned unknownPointerStores=0;
  const btf_type *type(unsigned id) { return btf.type(btf.strip(id)); }
  unsigned unique(unsigned kind, StringRef name) {
    auto ids=btf.find(kind,name); return ids.size()==1 ? ids[0] : 0;
  }
  unsigned record(unsigned id) {
    id=btf.strip(id); auto *t=type(id);
    while (t && btf_is_array(t)) { id=btf.strip(btf_array(t)->type); t=type(id); }
    return t && (btf_is_struct(t)||btf_is_union(t)) ? id : 0;
  }
  unsigned pointee(unsigned id) {
    auto *p=type(id); return p && btf_is_ptr(p) ? btf.strip(p->type) : 0;
  }
  const btf_type *signature(const Function &f) {
    auto *t=type(unique(BTF_KIND_FUNC,f.getName()));
    auto *p=t && btf_is_func(t) ? type(t->type) : nullptr;
    return p && btf_is_func_proto(p) && btf_vlen(p)==f.arg_size() ? p : nullptr;
  }
  unsigned globalType(const GlobalVariable &g) {
    auto *v=type(unique(BTF_KIND_VAR,g.getName())); return v && btf_is_var(v) ? btf.strip(v->type) : 0;
  }
  // Source declarations and exact constant pointer-field loads are nominal
  // hints. Cycles, mixed merges, interior bases and erased returns stay unknown.
  unsigned object(const Value *v,const Function &f,unsigned depth=0) {
    if (depth>12) return 0;
    v=v->stripPointerCastsAndAliases();
    if (auto *a=dyn_cast<Argument>(v)) {
      auto *p=signature(f); return p ? pointee(btf_params(p)[a->getArgNo()].type) : 0;
    }
    if (auto *g=dyn_cast<GlobalVariable>(v)) return globalType(*g);
    if (auto *c=dyn_cast<CallBase>(v)) {
      auto *target=callee(*c); auto *p=target ? signature(*target) : nullptr;
      return p && c->getFunctionType()==target->getFunctionType() ? pointee(p->type) : 0;
    }
    if (auto *l=dyn_cast<LoadInst>(v)) {
      int64_t offset=0; auto *base=GetPointerBaseWithConstantOffset(l->getPointerOperand(),offset,module.getDataLayout());
      unsigned id=object(base,f,depth+1); auto fields=field(id,offset,0);
      return fields.size()==1 ? pointee(fields[0].type) : 0;
    }
    auto same=[&](ArrayRef<const Value *> incoming) -> unsigned {
      unsigned common=0;
      for (auto *value:incoming) {
        unsigned id=object(value,f,depth+1);
        if (!id || (common && common!=id)) return 0;
        common=id;
      }
      return common;
    };
    if (auto *s=dyn_cast<SelectInst>(v)) return same({s->getTrueValue(),s->getFalseValue()});
    if (auto *p=dyn_cast<PHINode>(v)) {
      SmallVector<const Value *,4> values; for (const Value *value:p->incoming_values()) values.push_back(value);
      return same(values);
    }
    return 0;
  }
  struct Field { std::string name; unsigned type; };
  std::vector<Field> field(unsigned id,int64_t offset,unsigned depth) {
    std::vector<Field> result; auto *t=type(id);
    if (offset<0 || depth>12 || !t) return result;
    if (btf_is_array(t)) {
      auto *a=btf_array(t); auto size=btf__resolve_size(btf.data,a->type);
      if (size>0 && uint64_t(offset)/size<a->nelems) return field(a->type,offset%size,depth+1);
      return result;
    }
    if (!btf_is_struct(t) && !btf_is_union(t)) return result;
    for (unsigned i=0;i<btf_vlen(t);++i) {
      auto &m=btf_members(t)[i]; unsigned start=btf_member_bit_offset(t,i)/8;
      auto size=btf__resolve_size(btf.data,m.type);
      if (btf_member_bitfield_size(t,i)||btf_member_bit_offset(t,i)%8 || size<=0 || offset<start || offset-start>=size) continue;
      std::string name=btf.name(btf.strip(id))+"."+btf__name_by_offset(btf.data,m.name_off);
      auto *child=type(m.type);
      if (child && (btf_is_struct(child)||btf_is_union(child)||btf_is_array(child))) {
        for (auto f:field(m.type,offset-start,depth+1)) { f.name=name+"/"+f.name; result.push_back(f); }
      } else if (offset==start && size==module.getDataLayout().getPointerSize()) result.push_back({name,btf.strip(m.type)});
    }
    return result;
  }
  std::vector<unsigned> irRecords(Type *t) {
    auto *s=dyn_cast<StructType>(t); if (!s || !s->hasName() || !s->isSized()) return {};
    StringRef spelling=s->getName(); unsigned kind=0;
    if (spelling.consume_front("struct.")) kind=BTF_KIND_STRUCT;
    else if (spelling.consume_front("union.")) kind=BTF_KIND_UNION;
    else return {};
    spelling=spelling.split('.').first;
    std::vector<unsigned> result;
    for (unsigned id:btf.find(kind,spelling))
      if (btf.type(id)->size==module.getDataLayout().getTypeAllocSize(s).getFixedValue()) result.push_back(id);
    return result; // spelling/size candidates, not a source-type identity proof
  }
  json::Object destination(const Value *p,const Function &f) {
    int64_t offset=0; auto *base=GetPointerBaseWithConstantOffset(p,offset,module.getDataLayout())->stripPointerCastsAndAliases();
    unsigned id=object(base,f); json::Array paths;
    for (auto field: this->field(id,offset,0)) paths.push_back(json::Object{{"field",field.name},{"type",field.type},{"pointee",pointee(field.type)}});
    if (unsigned r=record(id)) users[r].insert(f.getName().str());
    std::string kind=isa<GlobalVariable>(base)?"global":isa<Argument>(base)?"argument":isa<LoadInst>(base)?"load":isa<CallBase>(base)?"call_result":isa<AllocaInst>(base)?"alloca":"unknown";
    return json::Object{{"base_kind",kind},{"base_name",base->getName().str()},
      {"nominal_btf_type",id},{"constant_byte_offset",offset},{"field_candidates",std::move(paths)}};
  }
  bool allocation(const Function &f) {
    StringRef n=f.getName();
    return n.contains("kmalloc")||n.starts_with("kmem_cache_alloc")||n.starts_with("vmalloc")||n.starts_with("kvmalloc")||n.starts_with("alloc_pages");
  }
  json::Object run() {
    json::Array functions, allocations, pointerStores, dispatch, globals;
    unsigned definitions=0, missing=0;
    for (const auto &name:members) {
      auto *f=module.getFunction(name); if (!f || f->isDeclaration()) { ++missing; continue; }
      ++definitions; std::string fn=f->getName().str(); unsigned ordinal=0;
      json::Array args;
      if (auto *p=signature(*f)) {
        for (unsigned i=0;i<f->arg_size();++i) {
          unsigned target=pointee(btf_params(p)[i].type); if (unsigned r=record(target)) users[r].insert(fn);
          if (target) args.push_back(json::Object{{"argument",i},{"pointee",target}});
        }
        if (unsigned r=record(pointee(p->type))) users[r].insert(fn);
      }
      for (const Instruction &instruction:instructions(*f)) {
        ++ordinal;
        for (const Value *v:instruction.operands()) if (auto *c=dyn_cast<Constant>(v)) {
          Names fs,gs; std::set<const Constant *> seen; references(c,fs,gs,seen);
          for (const auto &g:gs) referencedBy[g].insert(fn);
        }
        if (auto *gep=dyn_cast<GetElementPtrInst>(&instruction))
          for (unsigned r:irRecords(gep->getSourceElementType())) users[r].insert(fn);
        if (auto *store=dyn_cast<StoreInst>(&instruction); store && store->getValueOperand()->getType()->isPointerTy()) {
          auto dest=destination(store->getPointerOperand(),*f); if (!*dest.getInteger("nominal_btf_type")) ++unknownPointerStores;
          unsigned source=object(store->getValueOperand(),*f);
          Names fs,gs; std::set<const Constant *> seen;
          if (auto *c=dyn_cast<Constant>(store->getValueOperand())) references(c,fs,gs,seen);
          pointerStores.push_back(json::Object{{"function",fn},{"instruction",ordinal},
            {"source_nominal_type",source},{"source_function_addresses",strings(fs)},
            {"source_global_addresses",strings(gs)},{"destination",std::move(dest)}});
        }
        auto *call=dyn_cast<CallBase>(&instruction); auto *target=call ? callee(*call) : nullptr;
        if (!call || !call->getType()->isPointerTy() || !target || !allocation(*target)) continue;
        std::set<const Value *> seen; std::vector<const Value *> pending{call};
        std::set<unsigned> types; json::Array sinks; unsigned mixed=0;
        while (!pending.empty()) {
          auto *v=pending.back(); pending.pop_back(); if (!seen.insert(v).second) continue;
          for (const User *u:v->users()) {
            if (auto *g=dyn_cast<GetElementPtrInst>(u); g && g->getPointerOperand()==v) {
              for (unsigned r:irRecords(g->getSourceElementType())) types.insert(r);
              pending.push_back(g);
            } else if (auto *cast=dyn_cast<CastInst>(u); cast && cast->getType()->isPointerTy()) pending.push_back(cast);
            else if (isa<PHINode>(u)||isa<SelectInst>(u)) { ++mixed; pending.push_back(u); }
            else if (auto *s=dyn_cast<StoreInst>(u); s && s->getValueOperand()==v) sinks.push_back(json::Object{{"kind","store"},{"destination",destination(s->getPointerOperand(),*f)}});
            else if (isa<ReturnInst>(u)) sinks.push_back(json::Object{{"kind","return"}});
            else if (auto *c=dyn_cast<CallBase>(u)) {
              auto *t=callee(*c); sinks.push_back(json::Object{{"kind","call_argument"},{"callee",t?t->getName().str():"<indirect>"}});
            } else if (auto *i=dyn_cast<Instruction>(u); i && !isa<LoadInst>(i) && !isa<StoreInst>(i) && !isa<ICmpInst>(i)) sinks.push_back(json::Object{{"kind","other_use"},{"opcode",i->getOpcodeName()}});
          }
        }
        json::Array hints; for (unsigned r:types) { hints.push_back(r); allocationUses[r].insert(fn); }
        allocations.push_back(json::Object{{"function",fn},{"instruction",ordinal},{"allocator_family_candidate",target->getName()},
          {"ir_spelling_size_record_candidates",std::move(hints)},{"mixed_phi_select_uses",mixed},{"sinks",std::move(sinks)}});
      }
      functions.push_back(json::Object{{"function",fn},{"file",file(*f)},{"pointer_arguments",std::move(args)}});
    }
    // Binding candidates come from actual initializer slots and switch cases,
    // not syscall number/header parsing or guessed dispatch names.
    for (GlobalVariable &g:module.globals()) {
      if (g.getSection()=="llvm.metadata") continue;
      unsigned id=globalType(g); auto *value=type(id); bool pointer=value && btf_is_ptr(value);
      unsigned r=record(pointer?pointee(id):id);
      if (referencedBy.count(g.getName().str())) {
        if (r) globalRoots[r].insert(g.getName().str());
        globals.push_back(json::Object{{"global",g.getName()},{"constant",g.isConstant()},
          {"btf_type",id},{"record",r},{"pointer_storage",pointer},{"has_initializer",g.hasInitializer()},
          {"users",strings(referencedBy[g.getName().str()])}});
      }
      if (!g.hasInitializer()) continue;
      auto *aggregate=dyn_cast<ConstantAggregate>(g.getInitializer()); if (!aggregate) continue;
      for (unsigned i=0;i<aggregate->getNumOperands();++i) {
        Names fs,gs; std::set<const Constant *> seen; references(aggregate->getAggregateElement(i),fs,gs,seen);
        if (fs.empty()) continue;
        bool selected=false; for (const auto &name:fs) selected |= entries.count(name);
        // A referenced record-shaped operation table contributes every actual
        // callback slot, not just the public seed entries. Arrays retain only
        // the matching slots unless the closure itself references the array.
        selected |= referencedBy.count(g.getName().str());
        if (!selected) continue;
        std::string member; unsigned proto=0;
        auto *irRecord=dyn_cast<StructType>(g.getValueType());
        if (value && btf_is_struct(value) && irRecord && i<btf_vlen(value) &&
            i<irRecord->getNumElements() &&
            module.getDataLayout().getStructLayout(irRecord)->getElementOffset(i)*8==btf_member_bit_offset(value,i)) {
          auto &m=btf_members(value)[i]; member=btf__name_by_offset(btf.data,m.name_off); proto=pointee(m.type);
        }
        if (value && btf_is_array(value) && i<btf_array(value)->nelems) proto=pointee(btf_array(value)->type);
        if (auto *p=type(proto); !p || !btf_is_func_proto(p)) proto=0;
        dispatch.push_back(json::Object{{"kind","initializer_slot"},{"global",g.getName()},
          {"slot",i},{"btf_member_candidate",member},{"prototype_type",proto},{"targets",strings(fs)}});
      }
    }
    for (const Function &f:module) for (const Instruction &i:instructions(f))
      if (auto *s=dyn_cast<SwitchInst>(&i)) for (const auto &c:s->cases()) {
        Names targets;
        for (const Instruction &i:*c.getCaseSuccessor()) if (auto *call=dyn_cast<CallBase>(&i))
          if (auto *target=callee(*call); target && entries.count(target->getName().str())) targets.insert(target->getName().str());
        if (!targets.empty()) dispatch.push_back(json::Object{{"kind","switch_case"},{"function",f.getName()},
          {"file",file(f)},{"slot",c.getCaseValue()->getSExtValue()},{"targets",strings(targets)}});
      }
    json::Array records;
    std::set<unsigned> ids; for (auto &[id,_]:users) ids.insert(id); for (auto &[id,_]:globalRoots) ids.insert(id); for (auto &[id,_]:allocationUses) ids.insert(id);
    // Positive original-IR users outside the selected envelope also matter to
    // layout updates. Their absence would still not establish no escape.
    for (const Function &f:module) {
      if (f.isDeclaration() || members.count(f.getName().str())) continue;
      if (auto *p=signature(f)) {
        for (unsigned i=0;i<f.arg_size();++i)
          if (unsigned r=record(pointee(btf_params(p)[i].type)); ids.count(r)) outsideUsers[r].insert(f.getName().str());
        if (unsigned r=record(pointee(p->type)); ids.count(r)) outsideUsers[r].insert(f.getName().str());
      }
      for (const Instruction &i:instructions(f)) if (auto *g=dyn_cast<GetElementPtrInst>(&i))
        for (unsigned r:irRecords(g->getSourceElementType())) if (ids.count(r)) outsideUsers[r].insert(f.getName().str());
    }
    for (unsigned id:ids) {
      auto *t=type(id); json::Array fields;
      for (unsigned i=0;i<btf_vlen(t);++i) {
        auto &m=btf_members(t)[i]; unsigned memberType=btf.strip(m.type); json::Array dimensions;
        while (auto *child=type(memberType)) {
          if (!btf_is_array(child)) break;
          dimensions.push_back(btf_array(child)->nelems); memberType=btf.strip(btf_array(child)->type);
        }
        unsigned target=pointee(memberType); unsigned embedded=record(m.type);
        fields.push_back(json::Object{{"member",btf__name_by_offset(btf.data,m.name_off)},
          {"bit_offset",btf_member_bit_offset(t,i)},{"type",btf.strip(m.type)},
          {"pointer_target",target},{"pointer_target_name",btf.name(target)},{"array_dimensions",std::move(dimensions)},
          {"embedded_record",embedded}});
      }
      records.push_back(json::Object{{"btf_record",id},{"name",btf.name(id)},{"bytes",t->size},
        {"nominal_users",strings(users[id])},{"outside_selected_user_candidates",strings(outsideUsers[id])},
        {"referenced_global_roots",strings(globalRoots[id])},
        {"allocation_spelling_size_candidates",strings(allocationUses[id])},{"members",std::move(fields)}});
    }
    return json::Object{{"read_only",true},{"selected_functions",members.size()},
      {"definitions_scanned",definitions},{"unavailable_bodies",missing},
      {"unknown_pointer_store_destinations",unknownPointerStores},{"functions",std::move(functions)},
      {"allocation_flow_candidates",std::move(allocations)},{"pointer_stores",std::move(pointerStores)},
      {"referenced_globals",std::move(globals)},{"entry_binding_candidates",std::move(dispatch)},
      {"records",std::move(records)},
      {"scope","Source-declaration nominal pointers, spelling/size record candidates, intraprocedural pointer-use sinks and actual initializer/switch slots. No negative escape conclusion, instance reachability, exclusive ownership, synchronization, complete indirect/assembly closure, code generation, admission or runtime view proof."}};
  }
};
int main(int argc,char **argv) {
  if (argc!=4) { errs()<<"usage: views linked-ir.bc source.btf selection.json\n"; return 1; }
  LLVMContext context; SMDiagnostic error; auto module=parseIRFile(argv[1],error,context);
  if (!module) { error.print(argv[0],errs()); return 1; }
  ebpfos::BTF btf(argv[2]); if (!btf.data) { errs()<<btf.error<<'\n'; return 1; }
  auto buffer=MemoryBuffer::getFile(argv[3]); if (!buffer) return 1;
  auto input=json::parse((*buffer)->getBuffer()); if (!input) { errs()<<toString(input.takeError()); return 1; }
  auto *object=input->getAsObject(); if (!object) return 1;
  Census census{*module,btf,{},{}};
  for (const auto &v:*object->getArray("members")) census.members.insert(v.getAsString()->str());
  for (const auto &v:*object->getArray("entries")) census.entries.insert(v.getAsString()->str());
  outs()<<formatv("{0:2}\n",json::Value(census.run()));
}
