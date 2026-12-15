// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "derived_resource_flow.h"
#include "../discovery/binding_domains.h"
#include <llvm/Support/JSON.h>
#include <functional>
namespace ebpfos::contexts {
namespace J=llvm::json;
inline J::Value scopedResource(const J::Value &v,const std::string &unit) {
 auto *o=v.getAsObject();if(!o)return J::Value(v);J::Object copy(*o);
 if(o->getString("root")=="global" && o->getBoolean("internal").value_or(false) && !o->getString("unit"))copy["unit"]=unit;
 for(auto key:{"base","operand","condition","true_value","false_value"})if(auto *p=o->get(key))copy[key]=scopedResource(*p,unit);
 return std::move(copy);
}
// These are Linux context classes, not lists of functions or objects. An
// unrecognized class grants no blocking or lifetime capability.
inline llvm::StringRef resourceKind(const J::Value &v) {
 auto *o=v.getAsObject();auto *t=o?o->getObject("type"):nullptr;
 // A symbolic borrowed load needs a proved private caller binding.
 // A selected field cannot turn an unbound borrowed pointer load into a
 // proved allocation. A private caller binding resolves the load first.
 std::vector<const J::Object *> pending{o};
 while(!pending.empty()) {
  auto *base=pending.back();pending.pop_back();
  auto root=base->getString("root");
  if(root=="slot_load")return "unresolved";
  if(root=="member") {if(auto *part=base->getObject("base"))pending.push_back(part);}
  else if(root=="unary" && base->getString("operation")=="&") {if(auto *part=base->getObject("operand"))pending.push_back(part);}
  else if(root=="conditional")for(auto key:{"true_value","false_value"})if(auto *part=base->getObject(key))pending.push_back(part);
 }
 if(t && t->getInteger("pointer_depth").value_or(0)>1)return "unresolved";
 auto record=t?t->getString("record").value_or(""):llvm::StringRef{};
 if(record=="raw_spinlock" || record=="spinlock")return "spin";
 if(record=="mutex")return "mutex";
 if(record=="__ctx_lock_RCU" || record=="__ctx_lock_RCU_BH" || record=="__ctx_lock_RCU_SCHED")return "rcu";
 return "unresolved";
}
struct SourceResourceFunction {
 std::string unit,id;
 const J::Object *source;
 unsigned contexts=0;
};
// Resource equality is structural. Display types and locations do not make
// aliases distinct; file-local storage retains its declaration and unit.
inline std::string resourceIdentity(const J::Value &value,const std::string &unit) {
 auto *o=value.getAsObject();if(!o)return {};
 auto root=o->getString("root").value_or("");
 if(root=="argument") {
  // A value argument's local copy is not storage owned by its caller.
  auto *type=o->getObject("type");if(!type || !type->getBoolean("pointer").value_or(false))return {};
  auto n=o->getInteger("index");return n && *n>=0?"arg:"+std::to_string(*n):"";
 }
 if(root=="global") {
  auto name=o->getString("name");if(!name || name->empty())return {};
  auto *type=o->getObject("type");
  if(type && type->getBoolean("pointer").value_or(false) && resourceKind(value)!="rcu")return {};
  return "global:"+(o->getBoolean("internal").value_or(false)?o->getString("unit").value_or(unit).str()+":"+o->getString("source").value_or("").str()+":":"")+name->str();
 }
 auto part=[&](llvm::StringRef key){auto *v=o->get(key);return v?resourceIdentity(*v,unit):std::string{};};
 if(root=="conditional") {
  // A conditional pointer has one identity only when either selected arm
  // already proves that same identity. A copied object is not storage.
  auto *type=o->getObject("type");if(!type || !type->getBoolean("pointer").value_or(false))return {};
  auto yes=part("true_value"),no=part("false_value");return !yes.empty() && yes==no?yes:"";
 }
 if(root=="slot_load") {auto base=part("base");return base.empty()?"":"load("+base+")";}
 if(root=="member") {
  auto *type=o->getObject("type");
  if(type && type->getBoolean("pointer").value_or(false))return {};
  auto base=part("base");auto field=o->getString("field");
  return base.empty() || !field?"":base+(o->getBoolean("arrow").value_or(false)?"->":".")+field->str();
 }
 if(root=="unary" && o->getString("operation")=="&") {
  auto identity=part("operand");auto *operand=o->getObject("operand");
  auto *type=operand?operand->getObject("type"):nullptr;
  // A capability object and its address denote the same source object.
  // The address of a pointer slot is separate storage, not its pointee.
  if(type && !type->getBoolean("pointer").value_or(false))return identity;
  return identity.empty()?"":"&("+identity+")";
 }
 // Casts, loaded pointer aliases, variable indices and arithmetic need a
 // value-flow proof. Never turn their spelling into a new ownership token.
 return {};
}
struct ResourceBindings {
 std::map<int64_t,J::Value> locals;
 std::map<int64_t,J::Value> results;
 std::set<int64_t> stableArguments,readOnlySlots;
 // Proven private pointer slots retain storage separately from their value.
 std::map<int64_t,J::Value> slots;
};
inline ResourceBindings resourceBindings(const J::Object &cfg) {
 ResourceBindings bindings;
 if(auto *parameters=cfg.getArray("parameters"))for(size_t i=0;i<parameters->size();i++)if(auto *p=(*parameters)[i].getAsObject())
  if(p->getBoolean("pointer").value_or(false) && p->getBoolean("stable_pointer").value_or(false))bindings.stableArguments.insert(i);
 if(auto *blocks=cfg.getArray("blocks"))for(auto &v:*blocks)if(auto *b=v.getAsObject())if(auto *events=b->getArray("events"))for(auto &v:*events)
  if(auto *e=v.getAsObject();e && e->getString("operation")=="initialize" && e->getBoolean("stable_pointer").value_or(false))
   if(auto id=e->getInteger("declaration_id"))if(auto *value=e->get("value"))bindings.locals.emplace(*id,J::Value(*value));
 return bindings;
}
inline const J::Value *roundTripOperand(const J::Object &o) {
 if(o.getString("root")!="unary")return nullptr;
 auto *operand=o.getObject("operand");if(!operand || operand->getString("root")!="unary")return nullptr;
 auto operation=o.getString("operation");auto inner=operand->getString("operation");
 return (operation=="&" && inner=="*") || (operation=="*" && inner=="&")?operand->get("operand"):nullptr;
}
// Shared source parameter/local binding. A local ID denotes its Clang
// declaration, so same-line shadowed names cannot merge resource identities.
inline J::Value bindResource(const J::Value &v,const J::Array *actuals=nullptr,
 const ResourceBindings *bindings=nullptr,std::set<int64_t> expanding={},bool address=false) {
 auto *o=v.getAsObject();if(!o)return J::Value(v);
 auto root=o->getString("root");auto operation=o->getString("operation");
 if(auto *value=roundTripOperand(*o))return bindResource(*value,actuals,bindings,std::move(expanding),address);
 if(bindings && root=="call_result")if(auto id=o->getInteger("expression_id")) {
  auto found=bindings->results.find(*id);
  // These values are already bound in the caller's namespace. Substituting
  // its arguments again would confuse caller and callee parameter indices.
  if(found!=bindings->results.end())return J::Value(found->second);
 }
 if(root=="unary")if(auto *operand=o->getObject("operand")) {
  if(operation=="&" && bindings && operand->getString("root")=="local")if(auto id=operand->getInteger("declaration_id")) {
   auto slot=bindings->slots.find(*id);
   if(slot!=bindings->slots.end()) {
    if(!expanding.insert(*id).second)return J::Object{{"root","unknown"}};
    return J::Object{{"root","pointer_slot"},{"type",J::Value(*o->get("type"))},
     {"value",bindResource(slot->second,nullptr,bindings,std::move(expanding))}};
   }
  }
 }
 if(o->getString("root")=="argument") {
  auto n=o->getInteger("index");
  if(!n || *n<0)return J::Object{{"root","unknown"}};
  auto *type=o->getObject("type");
  if(actuals) {
   if(address)return J::Object{{"root","unknown"},{"reason","parameter slot is local copied storage"}};
   if(!type || !type->getBoolean("pointer").value_or(false))
    return J::Object{{"root","unknown"},{"reason","argument copy is not caller resource storage"}};
   if(size_t(*n)>=actuals->size())return J::Object{{"root","unknown"}};
   return J::Value((*actuals)[*n]);
  }
  // Non-pointer parameters are this invocation's copied local storage.
  // They need no stable-pointer proof; actual substitution above and
  // resourceIdentity still forbid treating their values as caller ownership.
  if(bindings && (!type || type->getBoolean("pointer").value_or(false)) && !bindings->stableArguments.count(*n))
   return J::Object{{"root","unknown"},{"reason","source pointer value is not proved stable"}};
 }
 if(bindings && !address && o->getString("root")=="local")if(auto id=o->getInteger("declaration_id")) {
  auto found=bindings->locals.find(*id);
  if(found!=bindings->locals.end()) {
   if(!expanding.insert(*id).second)return J::Object{{"root","unknown"},{"reason","cyclic source alias"}};
   return bindResource(found->second,nullptr,bindings,std::move(expanding));
  }
 }
 J::Object copy(*o);
 for(auto key:{"base","operand","left","right","index_value","condition","true_value","false_value"})if(auto *part=o->get(key))
  copy[key]=bindResource(*part,actuals,bindings,expanding,root=="unary" && operation=="&" && llvm::StringRef(key)=="operand");
 // Builtin pointer subscripting at typed constant zero selects *base.
 // Normalize the already bound operand once; do not substitute caller
 // arguments again or turn an unproved pointer load into an owned object.
 if(root=="element")if(auto *base=copy.getObject("base"))if(auto *index=copy.getObject("index_value")) {
  auto *baseType=base->getObject("type"),*indexType=index->getObject("type"),*elementType=copy.getObject("type");
  if(baseType && baseType->getBoolean("pointer").value_or(false) && indexType &&
     indexType->getBoolean("integer").value_or(false) && index->getString("constant")=="0" && elementType) {
   J::Object dereference{{"root","unary"},{"operation","*"},{"type",J::Object(*elementType)},{"operand",J::Object(*base)}};
   copy=std::move(dereference);root=llvm::StringRef("unary");operation=llvm::StringRef("*");
  }
 }
 // Member access preserves the selected typed subobject: (*p).field is
 // p->field, and (&object)->field is object.field. Normalize after binding
 // so an actual caller address can expose the same object form. Pointer
 // loads, casts and pointer-slot addresses still need their existing proof.
 if(root=="member")if(auto *base=copy.getObject("base");base && base->getString("root")=="unary")
  if(auto *operand=base->getObject("operand"))if(auto *type=operand->getObject("type")) {
   bool arrow=copy.getBoolean("arrow").value_or(false);
   if((arrow && base->getString("operation")=="&" && !type->getBoolean("pointer").value_or(true)) ||
      (!arrow && base->getString("operation")=="*" && type->getBoolean("pointer").value_or(false))) {
    J::Object selected(*operand);copy["base"]=std::move(selected);copy["arrow"]=!arrow;
   }
  }
 if(root=="slot_load")if(auto *base=copy.getObject("base"))if(base->getString("root")=="pointer_slot")
  if(auto *value=base->get("value"))return J::Value(*value);
 if(!address && root=="unary" && operation=="*")if(auto *operand=copy.getObject("operand")) {
  if(operand->getString("root")=="pointer_slot")if(auto *value=operand->get("value"))return J::Value(*value);
  if(bindings && operand->getString("root")=="argument")if(auto index=operand->getInteger("index"))
   if(bindings->readOnlySlots.count(*index))return J::Object{{"root","slot_load"},{"type",J::Value(*o->get("type"))},{"base",J::Object(*operand)}};
 }
 // Builtin address/dereference round trips retain the same source object.
 // A remaining dereference is still a load, not a new ownership token.
 if(auto *value=roundTripOperand(copy))return J::Value(*value);
 return std::move(copy);
}
inline J::Value bindResource(const J::Value &v,const J::Array &actuals) {return bindResource(v,&actuals);}
struct ResourceStorage {std::string root;int64_t offset=0,bits=0;};
inline ResourceStorage resourceStorage(const J::Value &v,const std::string &unit) {
 auto *o=v.getAsObject();if(!o)return {};
 auto root=o->getString("root").value_or("");ResourceStorage result;
 if(root=="argument" || root=="global")result.root=resourceIdentity(v,unit);
 else if(root=="unary" && o->getString("operation")=="&") {
  auto *part=o->get("operand");return part?resourceStorage(*part,unit):ResourceStorage{};
 } else if(root=="conditional") {
  auto *yes=o->get("true_value"),*no=o->get("false_value");if(!yes || !no)return {};
  auto a=resourceStorage(*yes,unit),b=resourceStorage(*no,unit);
  return !a.root.empty() && a.root==b.root && a.offset==b.offset && a.bits==b.bits?a:ResourceStorage{};
 } else if(root=="member") {
  auto *part=o->get("base");auto offset=o->getInteger("offset_bits");
  if(!part || !offset || *offset<0)return {};
  result=resourceStorage(*part,unit);result.offset+=*offset;
 } else return {};
 if(auto *t=o->getObject("type"))result.bits=t->getInteger(t->getBoolean("pointer").value_or(false)?"pointee_bits":"bits").value_or(0);
 return result;
}
inline bool resourceStorageMayOverlap(const ResourceStorage &a,const ResourceStorage &b) {
 if(a.root.empty() || a.root!=b.root)return false;
 if(a.bits<=0 || b.bits<=0 || a.offset<0 || b.offset<0)return true;
 return a.offset<=b.offset?b.offset-a.offset<a.bits:a.offset-b.offset<b.bits;
}
// Scalar cells describe copied integer values, never caller-owned resources.
// Scopes distinguish source invocations while analysis composes their graphs.
inline J::Value scalarExpression(const J::Value &v,const std::string &scope,bool prefix=false,const std::map<std::string,std::string> *aliases=nullptr) {
 if(auto *a=v.getAsArray()){J::Array out;for(auto &x:*a)out.push_back(scalarExpression(x,scope,prefix,aliases));return out;}
 auto *o=v.getAsObject();if(!o)return J::Value(v);J::Object out;
 for(auto &[key,x]:*o)out[key]=scalarExpression(x,scope,prefix,aliases);
 auto root=o->getString("root").value_or("");
 if(root=="argument" || root=="local" || root=="call_result" || root=="scalar_read" || root=="scalar_update" || root=="scalar_return")
  out["scalar_scope"]=prefix?scope+o->getString("scalar_scope").value_or("").str():scope;
 if(prefix && root=="scalar_cell")if(auto cell=o->getString("cell")) {
  auto found=aliases?aliases->find(cell->str()):std::map<std::string,std::string>::const_iterator{};
  out["cell"]=aliases && found!=aliases->end()?found->second:scope+cell->str();
 }
 return std::move(out);
}
inline std::string scalarCell(const J::Value &v) {
 auto *o=v.getAsObject();auto *t=o?o->getObject("type"):nullptr;
 if(!t || !t->getBoolean("integer").value_or(false))return {};
 auto scope=o->getString("scalar_scope");if(!scope)return {};
 auto root=o->getString("root");
 if(root=="local")if(auto id=o->getInteger("declaration_id"))return scope->str()+"/local:"+std::to_string(*id);
 if(root=="argument")if(auto id=o->getInteger("index"))return scope->str()+"/arg:"+std::to_string(*id);
 if(root=="scalar_update")if(auto id=o->getInteger("expression_id"))return scope->str()+"/update:"+std::to_string(*id);
 if(root=="scalar_read")if(auto id=o->getInteger("expression_id"))return scope->str()+"/read:"+std::to_string(*id);
 if(root=="call_result")if(auto id=o->getInteger("expression_id"))return scope->str()+"/call:"+std::to_string(*id);
 if(root=="scalar_return")return scope->str()+"/return";
 return {};
}
struct ScalarType {unsigned bits=0;bool sign=false,boolean=false;unsigned storageBits=0;bool borrowed=false;std::string memoryKind={};unsigned addressSpace=0;};
inline ScalarType scalarType(const J::Object *t) {
 if(!t || !t->getBoolean("integer").value_or(false))return {};
 auto bits=t->getInteger("value_bits");if(!bits)bits=t->getInteger("bits");return {bits && *bits>0?unsigned(*bits):0,t->getBoolean("signed").value_or(false),t->getBoolean("boolean").value_or(false),unsigned(t->getInteger("bits").value_or(0)),false,t->getString("unqualified").value_or("").str(),unsigned(t->getInteger("address_space").value_or(0))};
}
inline ScalarType pointedScalar(const J::Object *type) {
 auto *p=type?type->getObject("scalar_pointee"):nullptr;
 return p && !p->getBoolean("volatile").value_or(false)?scalarType(p):ScalarType{};
}
inline bool sameScalarStorage(ScalarType a,ScalarType b) {
 return a.bits && a.bits==b.bits && a.storageBits && a.storageBits==b.storageBits && a.boolean==b.boolean &&
  !a.memoryKind.empty() && a.memoryKind==b.memoryKind && a.addressSpace==b.addressSpace;
}
inline const J::Object *pointedPointer(const J::Object *type) {
 auto *p=type?type->getObject("pointer_pointee"):nullptr;
 return p && p->getBoolean("pointer").value_or(false) && !p->getBoolean("volatile").value_or(false)?p:nullptr;
}
// The one read-only pointer-parameter rule: a proved private memory slot
// with a non-volatile pointer pointee may be read but never written.
inline void applyReadOnlySlots(ResourceBindings &bindings,const J::Object &cfg,
  const std::set<unsigned> &pointers) {
 if(auto *parameters=cfg.getArray("parameters"))for(auto index:pointers)
  if(index<parameters->size() && pointedPointer((*parameters)[index].getAsObject()))bindings.readOnlySlots.insert(index);
}
inline bool samePointerStorage(const J::Object *a,const J::Object *b) {
 return a && b && a->getBoolean("pointer").value_or(false) && b->getBoolean("pointer").value_or(false) &&
  !a->getBoolean("volatile").value_or(false) && !b->getBoolean("volatile").value_or(false) &&
  a->getInteger("bits").value_or(0)>0 && a->getInteger("bits")==b->getInteger("bits") &&
  a->getString("unqualified") && a->getString("unqualified")==b->getString("unqualified") &&
  a->getInteger("address_space")==b->getInteger("address_space") && a->getString("record_source")==b->getString("record_source");
}
// The one stable-typed-pointer-return rule: a call result or returned value
// keeps the expected pointer type and one nonempty resource identity, and
// every occurrence of it must be that same relation.
inline bool stablePointerRelation(const J::Object *expected,J::Value &bound,
  const std::string &unit,J::Value &candidate) {
 auto *value=bound.getAsObject();
 if(!samePointerStorage(expected,value?value->getObject("type"):nullptr) ||
    resourceIdentity(bound,unit).empty() || (candidate.kind()!=J::Value::Null && candidate!=bound))return false;
 candidate=std::move(bound);return true;
}
inline bool sameMemoryStorage(const J::Object *a,const J::Object *b) {
 return sameScalarStorage(pointedScalar(a),pointedScalar(b)) || samePointerStorage(pointedPointer(a),pointedPointer(b));
}
inline std::string storageOrigin(const J::Value &v) {
 auto *o=v.getAsObject();auto *t=o?o->getObject("type"):nullptr;
 if(!t || (!t->getBoolean("integer").value_or(false) && !t->getBoolean("pointer").value_or(false)))return {};
 if(o->getString("root")=="local")if(auto id=o->getInteger("declaration_id"))return "local:"+std::to_string(*id);
 if(o->getString("root")=="argument")if(auto id=o->getInteger("index"))return "value_arg:"+std::to_string(*id);
 return {};
}
inline std::string directPointerOrigin(const J::Value &v) {
 auto *o=v.getAsObject();auto *t=o?o->getObject("type"):nullptr;if(!t || !t->getBoolean("pointer").value_or(false))return {};
 if(o->getString("root")=="argument")if(auto id=o->getInteger("index"))return "pointer:"+std::to_string(*id);
 if(o->getString("root")=="unary" && o->getString("operation")=="&")if(auto *value=o->get("operand"))return storageOrigin(*value);
 return {};
}
// Captured integer reads/update results carry values, not the address used
// to obtain them. Their load/store CFG events check that address and value.
inline std::set<std::string> pointerOrigins(const J::Value &v) {
 std::set<std::string> found;
 std::function<void(const J::Value &)> visit=[&](const J::Value &value) {
  if(auto *a=value.getAsArray()){for(auto &x:*a)visit(x);return;}
  auto *o=value.getAsObject();if(!o || o->getString("root")=="scalar_read" || o->getString("root")=="scalar_update" || o->getString("root")=="slot_load")return;
  auto origin=directPointerOrigin(value);if(!origin.empty())found.insert(origin);
  for(auto &[key,x]:*o)if(key!="type")visit(x);
 };
 visit(v);return found;
}
inline bool opaquePointerValue(const J::Value &v) {
 if(auto *a=v.getAsArray()){for(auto &x:*a)if(opaquePointerValue(x))return true;return false;}
 auto *o=v.getAsObject();if(!o || o->getString("root")=="scalar_read" || o->getString("root")=="scalar_update" || o->getString("root")=="slot_load")return false;
 if(o->getString("root")=="unknown" && o->getString("expression") && !o->getString("constant"))return true;
 for(auto &[key,x]:*o)if(key!="type" && opaquePointerValue(x))return true;
 return false;
}
struct ScalarAssignment {
 unsigned block;size_t action;std::string target;J::Value value;
};
struct SourceConditionEdge {unsigned successor;bool truth;J::Value predicate;};
struct ResourceSummary {
 unsigned entry=0;
 std::map<std::string,ScalarType> scalarTypes;
 std::vector<ScalarAssignment> scalarAssignments;
 std::map<unsigned,std::vector<SourceConditionEdge>> conditionEdges;
 std::vector<std::string> parameters;
 std::map<unsigned,std::string> memoryParameters;
 std::string returned;
 ResourceFlow flow;
 std::vector<ResourceBlock> blocks;
 std::map<std::string,J::Value> expressions;
 // Union of resources held at original sleep or blocking-lock sites.
 std::set<std::string> blockingHeld;
 std::set<std::string> irqShared;
 // Ordered memory sites share the solver's state immediately before access.
 J::Array accesses;
};
class SourceResources {
 decltype(resourceFlow) &analyze;
 const std::vector<SourceResourceFunction> &functions;
 std::function<std::vector<size_t>(size_t,const J::Object &)> resolve;
 std::vector<unsigned> status;
 std::vector<ResourceSummary> summaries;
 std::vector<std::set<unsigned>> memoryPointers;
 std::vector<std::map<int64_t,J::Value>> callResults;
 std::map<size_t,J::Value> pointerReturns;
 // A source pointer footprint proves only typed direct accesses/forwarding.
 // Integer pointees permit typed access; pointer pointees permit reads only.
 // Unknown calls, writes to pointer slots, casts and publication revoke it.
 // The bindings the escape analysis and the substitution rule share: the
 // ones from the source CFG plus the proved read-only pointer slots.
 ResourceBindings escapeBindings(size_t owner) {
  auto *cfg=functions[owner].source->getObject("derived_cfg");if(!cfg)return {};
  auto bindings=resourceBindings(*cfg);applyReadOnlySlots(bindings,*cfg,memoryPointers[owner]);return bindings;
 }
 std::set<std::string> memoryEscapes(size_t owner,const ResourceBindings &bindings) {
  std::set<std::string> bad;auto *cfg=functions[owner].source->getObject("derived_cfg");
  auto *blocks=cfg?cfg->getArray("blocks"):nullptr;if(!blocks)return bad;
  bool opaque=false;
  auto forbid=[&](const J::Value &v){auto bound=bindResource(v,nullptr,&bindings);opaque |= opaquePointerValue(bound);auto origins=pointerOrigins(bound);bad.insert(origins.begin(),origins.end());};
  auto all=[&] {
   for(auto index:memoryPointers[owner])bad.insert("pointer:"+std::to_string(index));
   for(auto key:{"scalar_variables","pointer_variables"})if(auto *variables=cfg->getArray(key))for(auto &v:*variables)if(auto *o=v.getAsObject())
    if(auto *value=o->get("value")){auto origin=storageOrigin(*value);if(!origin.empty())bad.insert(origin);}
  };
  for(auto &v:*blocks)if(auto *b=v.getAsObject())if(auto *events=b->getArray("events"))for(auto &v:*events)if(auto *e=v.getAsObject()) {
   auto op=e->getString("operation");
   if(op=="load" || op=="store")if(auto *address=e->get("address")) {
    auto bound=bindResource(*address,nullptr,&bindings,{},true);auto *o=bound.getAsObject();bool direct=false;
    auto *rt=o?o->getObject("type"):nullptr;
    bool pointerRead=op=="load" && rt && rt->getBoolean("pointer").value_or(false) &&
      (o->getString("root")=="argument" || o->getString("root")=="local");
    if(o && o->getString("root")=="unary" && o->getString("operation")=="*")if(auto *pointer=o->get("operand")) {
     auto *p=pointer->getAsObject();auto *type=p?p->getObject("type"):nullptr;
     direct=!directPointerOrigin(*pointer).empty() && (sameScalarStorage(pointedScalar(type),scalarType(o->getObject("type"))) ||
       (op=="load" && samePointerStorage(pointedPointer(type),o->getObject("type")))) &&
      !o->getObject("type")->getBoolean("volatile").value_or(false);
    }
    if(!pointerRead && !direct) {
     auto *t=o?o->getObject("type"):nullptr;
     bool directScalar=o && t && t->getBoolean("integer").value_or(false) &&
      (o->getString("root")=="local" || o->getString("root")=="argument" || o->getString("root")=="global");
     if(!directScalar && pointerOrigins(bound).empty())opaque=true;
     forbid(bound);
    }
   }
   if(op=="store") {
    if(auto *value=e->get("value"))forbid(*value);
    if(auto *value=e->get("updated_value"))forbid(*value);
   }
   if(op=="initialize")if(auto *value=e->get("value")) {
    auto *t=e->getObject("type");
    if(!(t && t->getBoolean("pointer").value_or(false) && e->getBoolean("stable_pointer").value_or(false)))forbid(*value);
   }
   if(op=="return")if(auto *value=e->get("value"))forbid(*value);
   if(op=="call")if(auto *actuals=e->getArray("arguments")) {
    auto targets=resolve(owner,*e);
    for(size_t j=0;j<actuals->size();j++) {
     auto bound=bindResource((*actuals)[j],nullptr,&bindings);opaque |= opaquePointerValue(bound);auto origins=pointerOrigins(bound);if(origins.empty())continue;
     auto *a=bound.getAsObject();bool safe=false;
     if(targets.size()==1 && !directPointerOrigin(bound).empty() && memoryPointers[targets[0]].count(j)) {
      auto *target=functions[targets[0]].source->getObject("derived_cfg");auto *parameters=target?target->getArray("parameters"):nullptr;
      auto *p=parameters && j<parameters->size()?(*parameters)[j].getAsObject():nullptr;
      safe=sameMemoryStorage(a?a->getObject("type"):nullptr,p);
     }
     if(!safe)bad.insert(origins.begin(),origins.end());
    }
   }
   if(op=="atomic" || op=="implicit_cleanup" || (op=="assembly" && !e->getBoolean("context_preserved").value_or(false) && !e->getString("irq_effect")))all();
  }
  if(opaque)all();
  return bad;
 }
 void deriveMemoryPointers() {
  memoryPointers.resize(functions.size());
  for(size_t i=0;i<functions.size();i++) {
   auto *cfg=functions[i].source->getObject("derived_cfg");if(!cfg || !cfg->getBoolean("complete").value_or(false))continue;
   if(auto *parameters=cfg->getArray("parameters"))for(size_t j=0;j<parameters->size();j++)if(auto *p=(*parameters)[j].getAsObject())
    if(p->getBoolean("stable_pointer").value_or(false) && (pointedScalar(p).bits || pointedPointer(p)))memoryPointers[i].insert(j);
  }
  bool changed=true;
  while(changed) {
   changed=false;
   for(size_t i=0;i<functions.size();i++) {
    auto bad=memoryEscapes(i,escapeBindings(i));auto before=memoryPointers[i];
    for(auto index:before)if(bad.count("pointer:"+std::to_string(index))){memoryPointers[i].erase(index);changed=true;}
   }
  }
 }
 ResourceBindings bindingsFor(size_t owner) {
  auto *cfg=functions[owner].source->getObject("derived_cfg");if(!cfg)return {};
  auto bindings=escapeBindings(owner);auto bad=memoryEscapes(owner,bindings);
  bindings.results=callResults[owner];
  if(auto *variables=cfg->getArray("pointer_variables"))for(auto &v:*variables)if(auto *o=v.getAsObject())
   if(o->getBoolean("address_trackable").value_or(false))if(auto *value=o->getObject("value"))if(auto id=value->getInteger("declaration_id"))
    if(!bad.count(storageOrigin(J::Object(*value))))if(auto *init=o->get("initializer")) {
     auto *initial=init->getAsObject();
     if(samePointerStorage(value->getObject("type"),initial?initial->getObject("type"):nullptr)) {
      bindings.locals.emplace(*id,J::Value(*init));bindings.slots.emplace(*id,J::Value(*init));
     }
    }
  return bindings;
 }
 // A return supplies only a stable typed address relation. Resource actions
 // and unknown effects still come from the complete existing call graph.
 void derivePointerReturns() {
  bool changed=true;
  while(changed) {
   changed=false;
   for(size_t owner=0;owner<functions.size();owner++) {
    auto *cfg=functions[owner].source->getObject("derived_cfg");
    auto *blocks=cfg?cfg->getArray("blocks"):nullptr;
    if(!blocks || !cfg->getBoolean("complete").value_or(false))continue;
    auto bindings=bindingsFor(owner);
    std::map<int64_t,std::vector<const J::Object *>> calls;
    std::map<int64_t,const J::Object *> graph;
    for(auto &v:*blocks)if(auto *b=v.getAsObject())if(auto id=b->getInteger("id")) {
     graph.emplace(*id,b);
     if(auto *events=b->getArray("events"))for(auto &v:*events)if(auto *e=v.getAsObject();e && e->getString("operation")=="call")
      if(auto *result=e->getObject("result"))if(auto id=result->getInteger("expression_id"))calls[*id].push_back(e);
    }
    for(auto &[id,events]:calls)if(!callResults[owner].count(id)) {
     J::Value candidate=nullptr;bool valid=true;
     for(auto *e:events) {
      auto targets=resolve(owner,*e);auto *arguments=e->getArray("arguments");auto *result=e->getObject("result");
      if(targets.size()!=1 || !arguments || !pointerReturns.count(targets[0])){valid=false;break;}
      J::Array actuals;
      for(auto &v:*arguments)actuals.push_back(scopedResource(bindResource(v,nullptr,&bindings),functions[owner].unit));
      auto bound=bindResource(pointerReturns.at(targets[0]),actuals);
      if(!stablePointerRelation(result->getObject("type"),bound,functions[owner].unit,candidate)) {valid=false;break;}
     }
     if(valid && candidate.kind()!=J::Value::Null) {
      bindings.results.emplace(id,J::Value(candidate));callResults[owner].emplace(id,std::move(candidate));changed=true;
     }
    }
    if(pointerReturns.count(owner))continue;
    auto *type=cfg->getObject("return_type");if(!type || !type->getBoolean("pointer").value_or(false))continue;
    auto entry=cfg->getInteger("entry");if(!entry)continue;
    J::Value candidate=nullptr;bool valid=true;
    std::set<int64_t> seen;std::vector<int64_t> pending{*entry};
    // Every exit path must cross an explicit return. Fallthrough, missing
    // blocks and unavailable values cannot manufacture an address result.
    while(valid && !pending.empty()) {
     auto id=pending.back();pending.pop_back();if(!seen.insert(id).second)continue;
     auto found=graph.find(id);if(found==graph.end()){valid=false;break;}
     auto *b=found->second;bool returned=false;
     if(auto *events=b->getArray("events"))for(auto &v:*events)if(auto *e=v.getAsObject();e && e->getString("operation")=="return") {
      auto *expression=e->get("value");if(!expression){valid=false;break;}
      auto bound=scopedResource(bindResource(*expression,nullptr,&bindings),functions[owner].unit);
      if(!stablePointerRelation(type,bound,functions[owner].unit,candidate)){valid=false;break;}
      returned=true;
     }
     if(!valid || returned)continue;
     auto *edges=b->getArray("successors");if(!edges || edges->empty()){valid=false;break;}
     for(auto &v:*edges)if(auto next=v.getAsInteger())pending.push_back(*next);else valid=false;
    }
    if(valid && candidate.kind()!=J::Value::Null){pointerReturns.emplace(owner,std::move(candidate));changed=true;}
   }
  }
 }
 std::string memoryAddress(size_t owner,const J::Value &address,const ResourceBindings &bindings) {
  auto bound=bindResource(address,nullptr,&bindings);auto direct=scalarCell(scalarExpression(bound,functions[owner].id));
  if(!direct.empty())return direct;
  auto *o=bound.getAsObject();
  if(o && o->getString("root")=="unary" && o->getString("operation")=="*")if(auto *v=o->getObject("operand"))
   if(v->getString("root")=="argument")if(auto index=v->getInteger("index"))
    if(*index>=0 && memoryPointers[owner].count(*index) &&
       sameScalarStorage(pointedScalar(v->getObject("type")),scalarType(o->getObject("type"))))
     return functions[owner].id+"/memory:"+std::to_string(*index);
  return {};
 }
 std::string pointedCell(size_t owner,const J::Value &pointer,const ResourceBindings &bindings) {
  auto bound=bindResource(pointer,nullptr,&bindings);auto *o=bound.getAsObject();if(!o)return {};
  if(o->getString("root")=="unary" && o->getString("operation")=="&")if(auto *value=o->get("operand"))return memoryAddress(owner,*value,bindings);
  if(o->getString("root")=="argument")if(auto index=o->getInteger("index"))
   if(*index>=0 && memoryPointers[owner].count(*index))return functions[owner].id+"/memory:"+std::to_string(*index);
  return {};
 }
 ResourceAction action(ResourceSummary &s,llvm::StringRef operation,const J::Value &resource,
                       const std::string &unit) {
  auto scoped=scopedResource(resource,unit);auto name=resourceIdentity(scoped,unit);
  if(!name.empty())s.expressions.emplace(name,std::move(scoped));
  auto k=operation=="acquire"?ResourceAction::Acquire:operation=="release"?ResourceAction::Release:
   operation=="require"?ResourceAction::Require:operation=="exclude"?ResourceAction::Exclude:ResourceAction::Unknown;
  return {k,name,{}};
 }
 void call(size_t owner,const J::Object &e,ResourceSummary &s,ResourceBlock &block,
           unsigned &nextId,const ResourceBindings &bindings) {
  auto targets=resolve(owner,e);auto *actuals=e.getArray("arguments");J::Array boundActuals;
  if(actuals) {
   for(auto &actual:*actuals)boundActuals.push_back(bindResource(actual,nullptr,&bindings));
   actuals=&boundActuals;
  }
  if(targets.size()==1 && status[targets[0]]!=1 && actuals) {
   const auto &callee=derive(targets[0]);
   if(!callee.flow.complete){block.actions.push_back({ResourceAction::Unknown,{},{}});return;}
   auto bind=[&](const std::string &token) {
    if(token.empty())return std::string{};
    auto found=callee.expressions.find(token);
    if(found==callee.expressions.end())return std::string{};
    auto bound=bindResource(found->second,*actuals);
    return action(s,"require",bound,functions[owner].unit).resource;
   };
   for(auto &t:callee.flow.required)block.actions.push_back({ResourceAction::Require,bind(t),{}});
   for(auto &t:callee.flow.excluded)block.actions.push_back({ResourceAction::Exclude,bind(t),{}});
   // Compose analysis graphs only. Keep all source points and edges, rather
   // than replacing transient IRQ/lock/lifetime states by an entry/exit set.
   // Executable code and the ordinary call path are never cloned or changed.
   std::map<unsigned,unsigned> ids;
   for(auto &b:callee.blocks)if(callee.flow.before.count(b.id))ids[b.id]=nextId++;
   unsigned continuation=nextId++;
   auto prefix=functions[owner].id+"/call:"+std::to_string(continuation)+"/";
   auto assign=[&](const std::string &target,J::Value value) {
    if(!target.empty())s.scalarAssignments.push_back({block.id,block.actions.size(),target,std::move(value)});
   };
   std::map<std::string,std::string> aliases;
   if(auto *args=e.getArray("arguments"))for(auto &[parameter,cell]:callee.memoryParameters)if(parameter<args->size()) {
    auto target=pointedCell(owner,(*args)[parameter],bindings);auto found=s.scalarTypes.find(target);
    if(found!=s.scalarTypes.end() && sameScalarStorage(found->second,callee.scalarTypes.at(cell)))aliases[cell]=target;
   }
   auto renamed=[&](const std::string &cell){auto a=aliases.find(cell);return a==aliases.end()?prefix+cell:a->second;};
   for(auto &[cell,type]:callee.scalarTypes)if(!aliases.count(cell)) {
    s.scalarTypes.emplace(prefix+cell,type);assign(prefix+cell,nullptr);
   }
   auto *scalarActuals=e.getArray("arguments");
   if(scalarActuals)for(size_t i=0;i<callee.parameters.size() && i<scalarActuals->size();i++)
    if(!callee.parameters[i].empty())assign(prefix+callee.parameters[i],scalarExpression((*scalarActuals)[i],functions[owner].id));
   for(auto &a:callee.scalarAssignments)if(ids.count(a.block))
    s.scalarAssignments.push_back({ids.at(a.block),a.action,renamed(a.target),scalarExpression(a.value,prefix,true,&aliases)});
   for(auto &[id,edges]:callee.conditionEdges)if(ids.count(id))for(auto &edge:edges)
    s.conditionEdges[ids.at(id)].push_back({ids.at(edge.successor),edge.truth,scalarExpression(edge.predicate,prefix,true,&aliases)});
   auto successors=std::move(block.successors);
   block.successors={ids.at(callee.entry)};s.blocks.push_back(std::move(block));
   for(auto &b:callee.blocks)if(ids.count(b.id)) {
    ResourceBlock copy{ids.at(b.id),{}, {}};
    for(auto &a:b.actions)copy.actions.push_back({a.kind,bind(a.resource),bind(a.parent)});
    for(auto next:b.successors)copy.successors.push_back(ids.at(next));
    if(b.successors.empty())copy.successors.push_back(continuation);
    s.blocks.push_back(std::move(copy));
   }
   block={continuation,{},std::move(successors)};
   if(auto *result=e.get("result")) {
    auto expression=scalarExpression(*result,functions[owner].id);auto cell=scalarCell(expression);
    auto *object=expression.getAsObject();auto type=scalarType(object?object->getObject("type"):nullptr);
    if(!cell.empty() && type.bits) {
     s.scalarTypes.emplace(cell,type);
     J::Value value=nullptr;
     if(!callee.returned.empty())value=J::Object{{"root","scalar_cell"},{"cell",prefix+callee.returned}};
     s.scalarAssignments.push_back({block.id,0,cell,std::move(value)});
    }
   }
   return;
  }
  if(auto *result=e.get("result")) {
   auto expression=scalarExpression(*result,functions[owner].id);auto cell=scalarCell(expression);
   auto *o=expression.getAsObject();auto type=scalarType(o?o->getObject("type"):nullptr);
   if(!cell.empty() && type.bits) {
    s.scalarTypes.emplace(cell,type);s.scalarAssignments.push_back({block.id,block.actions.size(),cell,nullptr});
   }
  }
  // Only a source declaration's explicit primitive effect may describe an
  // unavailable body. It is retained as a Native trust premise, not proved.
  auto *effects=e.getArray("resource_effects");
  if(!targets.empty() || !effects || effects->empty()) {
   block.actions.push_back({ResourceAction::Unknown,{},{}});return;
  }
  for(auto &v:*effects) {
   auto *effect=v.getAsObject();auto *resource=effect?effect->get("resource"):nullptr;
   if(!resource){block.actions.push_back({ResourceAction::Unknown,{},{}});continue;}
   auto bound=bindResource(*resource,nullptr,&bindings);
   block.actions.push_back(action(s,effect->getString("operation").value_or(""),bound,functions[owner].unit));
  }
 }
public:
 SourceResources(const std::vector<SourceResourceFunction> &f,
  std::function<std::vector<size_t>(size_t,const J::Object &)> r,decltype(resourceFlow) &flow):
  analyze(flow),functions(f),resolve(std::move(r)),status(f.size()),summaries(f.size()),callResults(f.size()){
  deriveMemoryPointers();derivePointerReturns();
 }
 void deriveInterruptSharing() {
  // Context use is independent of a complete effect summary: an unresolved
  // or recursive Native body can still have a known lock access. Close its
  // typed resource bindings without granting any new ownership fact.
  std::vector<std::map<std::string,J::Value>> observed(functions.size());
  auto remember=[&](size_t owner,const J::Value &expression) {
   auto scoped=scopedResource(expression,functions[owner].unit);
   auto name=resourceIdentity(scoped,functions[owner].unit);
   return !name.empty() && observed[owner].emplace(name,std::move(scoped)).second;
  };
  for(size_t i=0;i<functions.size();i++) {
   const auto &summary=derive(i);
   for(auto &block:summary.blocks)for(auto &a:block.actions)if(a.kind!=ResourceAction::Exclude) {
    auto found=summary.expressions.find(a.resource);
    if(found!=summary.expressions.end())remember(i,found->second);
   }
  }
  struct Binding {size_t caller,callee;J::Array actuals;};
  std::vector<Binding> calls;
  for(size_t i=0;i<functions.size();i++) {
   auto *cfg=functions[i].source->getObject("derived_cfg");if(!cfg)continue;
   auto bindings=bindingsFor(i);
   if(auto *blocks=cfg->getArray("blocks"))for(auto &v:*blocks)if(auto *b=v.getAsObject())
    if(auto *events=b->getArray("events"))for(auto &v:*events)if(auto *e=v.getAsObject();e && e->getString("operation")=="call")
     if(auto *actuals=e->getArray("arguments")) {
      J::Array bound;for(auto &a:*actuals)bound.push_back(bindResource(a,nullptr,&bindings));
      auto targets=resolve(i,*e);
      for(auto target:targets)calls.push_back({i,target,J::Array(bound)});
      // An opaque primitive can use any resource in its declared contract.
      // Only a visible body's pure exclusion proves that it does not use it.
      if(targets.empty())if(auto *effects=e->getArray("resource_effects"))for(auto &v:*effects)
       if(auto *effect=v.getAsObject())if(auto *resource=effect->get("resource"))
        remember(i,bindResource(*resource,nullptr,&bindings));
     }
  }
  bool changed=true;
  while(changed) {
   changed=false;
   for(auto &call:calls) {
    // A recursive edge must not visit entries it inserts in the same scan.
    std::map<std::string,J::Value> snapshot;
    const auto *callee=&observed[call.callee];
    if(call.callee==call.caller){snapshot=*callee;callee=&snapshot;}
    for(auto &[token,expression]:*callee) {
     changed |= remember(call.caller,bindResource(expression,call.actuals));
    }
   }
  }
  std::map<std::string,std::vector<ResourceStorage>> interrupts;
  for(size_t i=0;i<functions.size();i++)if(functions[i].contexts&(binding_domains::contextKind("hardirq")|binding_domains::contextKind("nmi")))
   for(auto &[token,expression]:observed[i])if(resourceKind(expression)=="spin") {
    auto storage=resourceStorage(expression,functions[i].unit);
    if(llvm::StringRef(storage.root).starts_with("global:"))interrupts[storage.root].push_back(std::move(storage));
   }
  for(size_t i=0;i<functions.size();i++)for(auto &[token,expression]:summaries[i].expressions)
   if(resourceKind(expression)=="spin") {
    if(functions[i].contexts&(binding_domains::contextKind("hardirq")|binding_domains::contextKind("nmi"))){summaries[i].irqShared.insert(token);continue;}
    auto storage=resourceStorage(expression,functions[i].unit);
    auto found=interrupts.find(storage.root);if(found==interrupts.end())continue;
    for(auto &other:found->second)if(resourceStorageMayOverlap(storage,other)) {
     summaries[i].irqShared.insert(token);break;
    }
   }
 }
 const ResourceSummary &derive(size_t index) {
  if(status[index]==2)return summaries[index];
  status[index]=1;auto &s=summaries[index];const auto &f=functions[index];
  auto *cfg=f.source->getObject("derived_cfg");auto *blocks=cfg?cfg->getArray("blocks"):nullptr;
  if(!blocks || !cfg->getBoolean("complete").value_or(false)) {
   s.flow.complete=false;s.flow.errors.push_back("source CFG unavailable");status[index]=2;return s;
  }
  auto bindings=bindingsFor(index);
  s.entry=cfg->getInteger("entry").value_or(-1);
  auto escaped=memoryEscapes(index,escapeBindings(index));
  if(auto *variables=cfg->getArray("scalar_variables"))for(auto &v:*variables)
   if(auto *o=v.getAsObject())if(auto *value=o->get("value"))
    if(o->getBoolean("trackable").value_or(false) ||
      (o->getBoolean("address_trackable").value_or(false) && !escaped.count(storageOrigin(*value)))) {
    auto expression=scalarExpression(*value,f.id);auto cell=scalarCell(expression);
    auto *e=expression.getAsObject();auto type=scalarType(e?e->getObject("type"):nullptr);
    if(!cell.empty() && type.bits)s.scalarTypes.emplace(cell,type);
   }
  if(auto *parameters=cfg->getArray("parameters"))for(size_t i=0;i<parameters->size();i++) {
   auto cell=f.id+"/arg:"+std::to_string(i);s.parameters.push_back(s.scalarTypes.count(cell)?cell:"");
   if(memoryPointers[index].count(i) && pointedScalar((*parameters)[i].getAsObject()).bits) {
    auto type=pointedScalar((*parameters)[i].getAsObject());type.borrowed=true;
    auto memory=f.id+"/memory:"+std::to_string(i);s.scalarTypes.emplace(memory,type);s.memoryParameters[i]=memory;
   }
  }
  auto returned=scalarType(cfg->getObject("return_type"));
  if(returned.bits){s.returned=f.id+"/return";s.scalarTypes.emplace(s.returned,returned);}
  unsigned nextId=0;
  for(auto &v:*blocks)if(auto *b=v.getAsObject())if(auto id=b->getInteger("id"))
   if(*id>=0)nextId=std::max(nextId,unsigned(*id)+1);
  // A visible body does not erase the source declaration's contract.
  // Preconditions constrain its entry. Acquires/releases must follow from
  // the actual body; copying a promised effect would fabricate ownership.
  std::vector<ResourceAction> preconditions,postconditions;
  if(auto *declared=cfg->getArray("declared_resources"))for(auto &v:*declared) {
   auto *e=v.getAsObject();auto *resource=e?e->get("resource"):nullptr;
   if(!resource){preconditions.push_back({ResourceAction::Unknown,{},{}});continue;}
   auto a=action(s,e->getString("operation").value_or(""),bindResource(*resource,nullptr,&bindings),f.unit);
   if(a.kind==ResourceAction::Acquire || a.kind==ResourceAction::Release)postconditions.push_back(a);
   else preconditions.push_back(a);
  }
  for(auto &v:*blocks) {
   auto *b=v.getAsObject();if(!b)continue;
   auto id=b->getInteger("id");if(!id || *id<0)continue;
   ResourceBlock block{unsigned(*id),{}, {}};
   if(*id==cfg->getInteger("entry").value_or(-1))block.actions=preconditions;
   if(auto *edges=b->getArray("successors"))for(auto &next:*edges)
    if(auto n=next.getAsInteger();n && *n>=0)block.successors.push_back(*n);
   if(auto *events=b->getArray("events"))for(auto &v:*events) {
    auto *e=v.getAsObject();if(!e){block.actions.push_back({ResourceAction::Unknown,{},{}});continue;}
    auto op=e->getString("operation").value_or("");
    auto assign=[&](const std::string &target,J::Value value) {
     if(!target.empty() && s.scalarTypes.count(target))
      s.scalarAssignments.push_back({block.id,block.actions.size(),target,std::move(value)});
    };
    if(op=="end_scalar_lifetime")if(auto id=e->getInteger("declaration_id"))
     assign(f.id+"/local:"+std::to_string(*id),nullptr);
    if(op=="initialize") {
     if(auto id=e->getInteger("declaration_id"))
      assign(f.id+"/local:"+std::to_string(*id),e->get("value")?scalarExpression(*e->get("value"),f.id):J::Value(nullptr));
    }
    if(op=="return")assign(s.returned,e->get("value")?scalarExpression(*e->get("value"),f.id):J::Value(nullptr));
    if(op=="load" && e->get("address") && e->get("result")) {
     auto result=scalarExpression(*e->get("result"),f.id);auto cell=scalarCell(result);
     auto *object=result.getAsObject();auto type=scalarType(object?object->getObject("type"):nullptr);
     if(!cell.empty() && type.bits) {
      s.scalarTypes.emplace(cell,type);
      auto memory=memoryAddress(index,*e->get("address"),bindings);
      assign(cell,s.scalarTypes.count(memory)?J::Value(J::Object{{"root","scalar_cell"},{"cell",memory}}):scalarExpression(*e->get("address"),f.id));
     }
    }
    if(op=="store" && e->get("address")) {
     auto cell=memoryAddress(index,*e->get("address"),bindings);
     auto *stored=e->getString("assignment")=="="?e->get("value"):e->get("updated_value");
     assign(cell,stored?scalarExpression(*stored,f.id):J::Value(nullptr));
     if(auto *value=e->get("result")) {
      auto result=scalarExpression(*value,f.id);auto target=scalarCell(result);
      auto *o=result.getAsObject();auto type=scalarType(o?o->getObject("type"):nullptr);
      if(!target.empty() && type.bits) {
       s.scalarTypes.emplace(target,type);
       // Postfix returns the read captured before the store. Prefix and
       // assignment return the converted stored value, never a later load.
       auto *produced=o->getBoolean("postfix").value_or(false)?e->get("value"):stored;
       assign(target,produced?scalarExpression(*produced,f.id):J::Value(nullptr));
      }
     }
    }
    if(op=="call")call(index,*e,s,block,nextId,bindings);
    else if(op=="context") {
     auto effect=e->getString("effect");
     if((effect=="requires_resource" || effect=="excludes_resource") && e->get("resource"))
      block.actions.push_back(action(s,effect=="requires_resource"?"require":"exclude",
        bindResource(*e->get("resource"),nullptr,&bindings),f.unit));
     else block.actions.push_back({effect=="may_sleep"?ResourceAction::Sleep:
       effect=="requires_irqs_disabled"?ResourceAction::RequireIrqsDisabled:
       effect=="requires_irqs_enabled"?ResourceAction::RequireIrqsEnabled:ResourceAction::Unknown,{},{}});
    }
    else if(op=="assembly" && e->getString("irq_effect")=="read_flags") {
     // MC proved an IRQ-preserving snapshot; its output stores remain events.
    }
    else if(op=="assembly" && e->getString("irq_effect")) {
     auto irq=e->getString("irq_effect");
     block.actions.push_back({irq=="disable_irq"?ResourceAction::DisableIrqs:
       irq=="enable_irq"?ResourceAction::EnableIrqs:ResourceAction::Unknown,{},{}});
    }
    else if((op=="assembly" && !e->getBoolean("context_preserved").value_or(false)) || op=="implicit_cleanup")block.actions.push_back({ResourceAction::Unknown,{},{}});
    else if(op=="load" || op=="store" || op=="atomic") {
     s.accesses.push_back(J::Object{{"block",block.id},{"action",int64_t(block.actions.size())},{"event",J::Object(*e)}});
     auto *address=e->getObject("address");auto *type=address?address->getObject("type"):nullptr;
     if(op=="atomic" || (op=="store" && type && type->getBoolean("pointer").value_or(false)))
      block.actions.push_back({ResourceAction::Unknown,{},{}});
    }
   }
   if(auto *edges=b->getArray("condition_edges")) {
    bool positive=false,negative=false;
    for(auto &v:*edges)if(auto *edge=v.getAsObject())if(auto truth=edge->getBoolean("truth")) {
     positive |= *truth;negative |= !*truth;
    }
    for(auto &v:*edges)if(auto *edge=v.getAsObject())if(auto next=edge->getInteger("successor"))
     if(auto truth=edge->getBoolean("truth")) {
      auto *predicate=edge->get("predicate");
      // Legacy binary edges share complementary condition polarities.
      // Missing multiway predicates are unknown, not the selector's truth.
      if(!predicate && positive && negative)predicate=b->get("condition");
      s.conditionEdges[block.id].push_back({unsigned(*next),*truth,predicate?scalarExpression(*predicate,f.id):J::Value(nullptr)});
     }
   }
   s.blocks.push_back(std::move(block));
  }
  s.flow=analyze(s.blocks,s.entry);
  for(auto &a:postconditions) {
   const auto &actual=a.kind==ResourceAction::Acquire?s.flow.acquired:s.flow.released;
   if(a.resource.empty() || !actual.count(a.resource)) {
    s.flow.complete=false;
    s.flow.errors.push_back("declared resource effect not established by source body: "+a.resource);
   }
  }
  std::set<int64_t> argumentRoots;bool globalRoot=false;
  std::function<void(const J::Value &)> roots=[&](const J::Value &v) {
   auto *o=v.getAsObject();if(!o)return;
   if(o->getString("root")=="argument")if(auto index=o->getInteger("index"))argumentRoots.insert(*index);
   globalRoot |= o->getString("root")=="global";
   for(auto key:{"base","operand"})if(auto *part=o->get(key))roots(*part);
  };
  for(auto &[token,expression]:s.expressions)roots(expression);
  if(argumentRoots.size()>1 || (!argumentRoots.empty() && globalRoot)) {
   s.flow.complete=false;s.flow.errors.push_back("source resource roots may alias");
  }
  std::vector<ResourceStorage> storage;
  for(auto &[token,expression]:s.expressions) {
   auto here=resourceStorage(expression,f.unit);
   for(auto &other:storage)if(here.bits>0 && other.bits>0 && resourceStorageMayOverlap(here,other)) {
    s.flow.complete=false;s.flow.errors.push_back("source resource storage overlaps");
   }
   storage.push_back(std::move(here));
  }
  for(auto &block:s.blocks) {
   auto before=s.flow.before.find(block.id);if(before==s.flow.before.end())continue;
   auto held=before->second;
   for(auto &a:block.actions) {
    auto expression=s.expressions.find(a.resource);
    bool blockingLock=a.kind==ResourceAction::Acquire && expression!=s.expressions.end() &&
      resourceKind(expression->second)=="mutex";
    if(a.kind==ResourceAction::Sleep || blockingLock) {
     s.flow.maySleep=true;s.blockingHeld.insert(held.begin(),held.end());
    }
    transferResource(held,a);
   }
  }
  // Compiled-out diagnostics still need an ordered source point. A bare
  // function-level marker cannot establish the held resources at that point.
  if(auto *effects=f.source->getArray("effects"))for(auto &v:*effects)if(auto *e=v.getAsObject()) {
   auto effect=e->getString("effect").value_or("");
   if(effect=="may_sleep" || effect=="requires_irqs_disabled" || effect=="requires_irqs_enabled" ||
      effect=="requires_resource" || effect=="excludes_resource") {
    if(!cfg->getBoolean("context_markers_complete").value_or(false)) {
     s.flow.complete=false;s.flow.errors.push_back("context obligation has no ordered source point: "+effect.str());
    }
   }
   else if(effect.starts_with("conditional_") || effect.starts_with("requires_")) {
    s.flow.complete=false;s.flow.errors.push_back("source diagnostic requires ordered resource binding: "+effect.str());
   }
  }
  status[index]=2;return s;
 }
};
inline J::Array tokens(const std::set<std::string> &s) {J::Array a;for(auto &t:s)a.push_back(t);return a;}
inline J::Object resourceSummaryJSON(const ResourceSummary &s) {
 J::Array blocks,errors,accesses;J::Object kinds;
 for(auto &[name,expression]:s.expressions)kinds[name]=resourceKind(expression).str();
 for(auto &e:s.flow.errors)errors.push_back(e);
 for(auto &b:s.blocks) {
  J::Array actions,successors;
  for(auto &a:b.actions)actions.push_back(J::Object{{"operation",a.kind==ResourceAction::Acquire?"acquire":a.kind==ResourceAction::Release?"release":
   a.kind==ResourceAction::Require?"require":a.kind==ResourceAction::Exclude?"exclude":a.kind==ResourceAction::Sleep?"sleep":
   a.kind==ResourceAction::RequireIrqsDisabled?"require_irqs_disabled":a.kind==ResourceAction::RequireIrqsEnabled?"require_irqs_enabled":a.kind==ResourceAction::DisableIrqs?"disable_irq":a.kind==ResourceAction::EnableIrqs?"enable_irq":"unresolved"},{"resource",a.resource}});
  for(auto n:b.successors)successors.push_back(n);
  auto before=s.flow.before.find(b.id),after=s.flow.after.find(b.id);
  blocks.push_back(J::Object{{"id",b.id},{"actions",std::move(actions)},{"successors",std::move(successors)},
   {"before",before==s.flow.before.end()?J::Array{}:tokens(before->second)},
   {"after",after==s.flow.after.end()?J::Array{}:tokens(after->second)}});
 }
 for(auto &v:s.accesses) {
  auto site=*v.getAsObject();auto id=site.getInteger("block"),count=site.getInteger("action");
  auto found=id?s.flow.before.find(*id):s.flow.before.end();
  std::set<std::string> held=found==s.flow.before.end()?std::set<std::string>{}:found->second;
  if(id && count)for(auto &b:s.blocks)if(b.id==*id)for(size_t i=0;i<size_t(*count) && i<b.actions.size();i++) {
   auto &a=b.actions[i];
   transferResource(held,a);
  }
  site["held"]=tokens(held);site["complete"]=s.flow.complete && found!=s.flow.before.end();
  accesses.push_back(std::move(site));
 }
 return J::Object{{"complete",s.flow.complete},{"required",tokens(s.flow.required)},{"excluded",tokens(s.flow.excluded)},
  {"acquired",tokens(s.flow.acquired)},{"released",tokens(s.flow.released)},{"invalidated",tokens(s.flow.invalidated)},
  {"may_sleep",s.flow.maySleep},{"requires_irqs_disabled",s.flow.requiresIrqsDisabled},{"requires_irqs_enabled",s.flow.requiresIrqsEnabled},
  {"irq_shared",tokens(s.irqShared)},
  {"blocking_held",tokens(s.blockingHeld)},{"kinds",std::move(kinds)},{"blocks",std::move(blocks)},{"accesses",std::move(accesses)},{"unresolved",std::move(errors)}};
}
} // namespace ebpfos::contexts
