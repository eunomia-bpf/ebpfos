// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../../../../tools/componentizer/native_set/derived_resource_summary.h"
namespace ebpfos::contexts {
// A conservative complete-user argument for the direct scalar source subset.
// Raw pointer arithmetic, pointer publication and opaque memory effects need
// the shared image pointer-flow analysis. Do not label that gap complete.
inline bool scalarUsersComplete(const std::vector<SourceResourceFunction> &functions,const J::Array &types,const J::Array &globals) {
 for(auto &v:types)if(auto *r=v.getAsObject()) {
  if(r->getBoolean("union").value_or(false))return false;
  if(auto *fields=r->getArray("fields"))for(auto &f:*fields) {
   auto *field=f.getAsObject();auto *type=field?field->getObject("type"):nullptr;
   if(!type || !type->getBoolean("integer").value_or(false) || field->getBoolean("bitfield").value_or(false))return false;
  }
 }
 for(auto &v:globals) {
  auto *g=v.getAsObject();auto *t=g?g->getObject("type"):nullptr;
  if(!t || t->getBoolean("pointer").value_or(false))return false;
 }
 for(auto &f:functions) {
  auto *cfg=f.source->getObject("derived_cfg");auto *blocks=cfg?cfg->getArray("blocks"):nullptr;
  if(!blocks || !cfg->getBoolean("complete").value_or(false))return false;
  for(auto &v:*blocks)if(auto *b=v.getAsObject())if(auto *events=b->getArray("events"))for(auto &v:*events) {
   auto *e=v.getAsObject();if(!e)return false;auto op=e->getString("operation").value_or("");
   if(op=="call" || op=="assembly" || op=="implicit_cleanup" || op=="atomic")return false;
   if(op=="initialize") {
    auto *t=e->getObject("type");if(!t || t->getBoolean("pointer").value_or(false))return false;
   }
   if(auto *value=e->getObject("value"))if(auto *t=value->getObject("type"))
    if(t->getBoolean("pointer").value_or(false))return false;
   if(op!="load" && op!="store")continue;
   auto *a=e->getObject("address");auto *t=a?a->getObject("type"):nullptr;
   if(!a || !t)return false;
   auto root=a->getString("root").value_or("");
   if(root=="argument" && op=="load")continue; // reading the formal's bits
   if(root=="local" || root=="global") {
    if(!t->getBoolean("integer").value_or(false))return false;
    continue;
   }
   auto *base=a->getObject("base");auto *bt=base?base->getObject("type"):nullptr;
   if(root!="member" || !t->getBoolean("integer").value_or(false) || !base || !bt ||
      base->getString("root")!="argument" || a->getString("record")!=bt->getString("record"))return false;
  }
 }
 return true;
}
// Keep the source resource/control projection. Only scalar stores into the
// shared record are delegated to F7's independently checked interval rule.
// Pointer publications, control predicates and local scalar definitions stay.
inline J::Value protocolValue(const J::Value &v,llvm::StringRef record,bool &opaque) {
 if(auto *a=v.getAsArray()) {J::Array out;for(auto &e:*a)out.push_back(protocolValue(e,record,opaque));return out;}
 auto *o=v.getAsObject();if(!o)return J::Value(v);
 if(o->getString("root")=="unknown" && !o->getString("constant"))opaque=true;
 auto op=o->getString("operation").value_or("");
 if(op=="assembly" || op=="implicit_cleanup" || op=="atomic")opaque=true;
 auto *address=o->getObject("address");auto *t=address?address->getObject("type"):nullptr;
 bool scalarStore=op=="store" && address && address->getString("record")==record && t && t->getBoolean("integer").value_or(false);
 J::Object out;
 for(auto &[key,part]:*o) {
  if(key=="source" || key=="offset" || key=="record_source" || key=="declaration_id" || key=="expression_id" || key=="scalar_variables" || key=="pointer_variables")continue;
  if(scalarStore && (key=="value" || key=="updated_value" || key=="assignment" || key=="result"))continue;
  out[key]=protocolValue(part,record,opaque);
 }
 return std::move(out);
}
inline J::Object stateProtocol(llvm::StringRef record,const std::vector<SourceResourceFunction> &functions,
 const std::vector<std::set<size_t>> &callees,const std::set<std::string> &users,SourceResources &resources) {
 std::set<size_t> reached;std::deque<size_t> work;
 for(size_t i=0;i<functions.size();i++)if(users.count(functions[i].id)){reached.insert(i);work.push_back(i);}
 // Every caller that supplies the user's context contributes its protocol.
 // A callee-only footprint would miss moving a writer outside a caller lock.
 std::vector<std::vector<size_t>> callers(functions.size());
 for(size_t i=0;i<callees.size();i++)for(auto target:callees[i])callers[target].push_back(i);
 while(!work.empty()) {auto target=work.front();work.pop_front();for(auto i:callers[target])if(reached.insert(i).second)work.push_back(i);}
 bool complete=!reached.empty();std::set<std::string> encoded,names;J::Array errors;
 for(auto i:reached) {
  const auto &f=functions[i];const auto &s=resources.derive(i);
  if(users.count(f.id))names.insert(f.source->getString("function").value_or("").str());
  if(!s.flow.complete){complete=false;errors.push_back("unresolved resource flow: "+f.id);}
  bool opaque=false;auto *cfg=f.source->get("derived_cfg");
  if(!cfg){complete=false;continue;}
  auto projection=protocolValue(*cfg,record,opaque);
  J::Object row{{"function",f.source->getString("function").value_or("").str()},{"cfg",std::move(projection)}};
  if(opaque) {
   // An opaque source operation is not inferred from its display name.
   // Identical original source can retain its existing mixed-trust premise;
   // changed opaque source cannot acquire a new lifetime/locking proof.
   row["opaque_source_unit"]=f.source->getString("source_unit").value_or("").str();
   complete=false;errors.push_back("opaque source lifetime or value: "+f.id);
  }
  std::string text;llvm::raw_string_ostream out(text);out<<J::Value(std::move(row));encoded.insert(text);
 }
 J::Array protocol,functionNames;for(auto &v:encoded)protocol.push_back(v);for(auto &v:names)functionNames.push_back(v);
 std::string text;llvm::raw_string_ostream out(text);out<<J::Value(std::move(protocol));
 return J::Object{{"complete",complete},{"protocol",text},{"functions",std::move(functionNames)},{"unresolved",std::move(errors)}};
}
} // namespace ebpfos::contexts
