// SPDX-License-Identifier: GPL-2.0-only
// Component discovery joins structured facts produced by the E2/P LLVM passes.
// A candidate is evidence, never exclusive ownership or lifetime authority.
#include "../../ownership/btf_model.h"
#include "llvm/ADT/StringRef.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Support/raw_ostream.h"
#include <algorithm>
#include <filesystem>
#include <fstream>
#include <functional>
#include <tuple>
using namespace llvm;
using e2::Json;
using Strings=std::set<std::string>;
using Mapping=std::map<std::string,Strings>;
using Site=std::tuple<std::string,std::string,int64_t,int64_t,int64_t>;
using Callback=std::tuple<std::string,std::string,int64_t,std::string>;
struct Access { Strings readers,writers; };
struct Table {
  std::string type,resolved,basis;
  Strings slots,stores,callUsers,bindings,retention;
  std::set<std::pair<int64_t,std::string>> slotSites;
  std::set<Site> storeSites,staticSites;
};
static cl::opt<std::string> ownership("ownership",cl::Required),ops("ops",cl::Required);
static cl::opt<std::string> btfPath("btf",cl::Required),elfPath("elf",cl::Required);
static cl::opt<std::string> busybox("busybox",cl::Required),outPath("out",cl::Required);
static void fail(const std::string &text) { report_fatal_error(StringRef(text)); }
static int64_t number(StringRef value) {
  int64_t n=0;if(value.getAsInteger(10,n)) fail("invalid inventory integer: "+value.str());return n;
}
static json::Array array(const Strings &values) {
  json::Array a;for(auto &v:values) a.push_back(v);return a;
}
static Strings both(const Strings &a,const Strings &b) {
  Strings r;std::set_intersection(a.begin(),a.end(),b.begin(),b.end(),std::inserter(r,r.end()));return r;
}
static Strings minus(const Strings &a,const Strings &b) {
  Strings r;std::set_difference(a.begin(),a.end(),b.begin(),b.end(),std::inserter(r,r.end()));return r;
}
static void merge(Strings &a,const Strings &b) { a.insert(b.begin(),b.end()); }
static bool offset(StringRef text,uint64_t &bits) {
  if(!text.consume_front("@bit") || text.empty()) return false;
  return !text.getAsInteger(10,bits);
}
static std::string source(StringRef path) {
  for(auto root:{"kernel-src/","src/"}) {
    if(path.starts_with(root)) return path.drop_front(StringRef(root).size()).str();
    auto token="/"+std::string(root);auto i=path.find(token);
    if(i!=StringRef::npos) return path.drop_front(i+token.size()).str();
  }
  return path.str();
}
// TSV is an analysis interface, not LLVM/source text. Support CSV quoting.
static std::vector<std::string> row(StringRef line) {
  std::vector<std::string> values;std::string field;bool quoted=false;
  for(size_t i=0;i<line.size();i++) {
    char c=line[i];
    if(c=='"') {
      if(quoted && i+1<line.size() && line[i+1]=='"') { field+='"';i++; }
      else if(quoted || field.empty()) quoted=!quoted;
      else field+=c;
    } else if(c=='\t' && !quoted) { values.push_back(field);field.clear(); }
    else field+=c;
  }
  if(quoted) fail("unterminated inventory quote");
  values.push_back(field);return values;
}
static void records(const std::string &directory,StringRef marker,
                    const std::function<void(const std::vector<std::string>&)> &consume) {
  std::vector<std::filesystem::path> paths;
  for(auto &entry:std::filesystem::directory_iterator(directory))
    if(entry.path().extension()==".tsv") paths.push_back(entry.path());
  std::sort(paths.begin(),paths.end());
  if(paths.empty()) fail("no inventory TSV in "+directory);
  for(auto &path:paths) {
    std::ifstream input(path);if(!input) fail("cannot read "+path.string());
    std::string line;while(std::getline(input,line)) {
      auto values=row(line);if(values.size()<3 || values[0]!=marker) continue;
      values.erase(values.begin());consume(values);
    }
  }
}
class Discovery {
  e2::BtfModel &btf;
  Mapping reads,writes,calls,kinds,writers,memberships;
  std::map<std::string,std::map<std::string,Access>> fields;
  std::map<std::pair<std::string,std::string>,Access> outside;
  std::map<std::tuple<std::string,std::string,std::string>,Access> named;
  std::map<std::pair<std::string,std::string>,Strings> ambiguous;
  std::map<std::string,std::string> sources,signatures,assignment;
  std::map<std::string,Table> tables;
  Mapping assigned;
  std::map<Callback,int64_t> callbackSites;
  std::set<std::tuple<std::string,std::string,std::string>> pWrites;
  json::Array bulk,unassigned,components;
  Strings unversioned;
  std::string version(const std::string &name) {
    Strings matches;auto it=btf.layouts.find(name);
    if(it!=btf.layouts.end()) for(auto &l:it->second) matches.insert(l.version);
    return matches.size()==1?*matches.begin():"";
  }
  Json nullable(const std::string &value) { return value.empty()?Json(nullptr):Json(value); }
  std::string functionSource(const std::string &fn) {
    auto it=sources.find(fn);return it==sources.end()?"<unknown>":it->second;
  }
  Strings prototypes(const std::string &fn,bool canonical=false) {
    Strings r;for(auto &f:btf.functions[fn])
      r.insert(f.getString(canonical?"canonical_prototype":"prototype")->str());return r;
  }
  json::Array functionTypes(const std::string &fn) {
    json::Array a;for(auto &f:btf.functions[fn]) a.push_back(json::Object(f));return a;
  }
  Json callable(const std::string &fn) {
    auto it=signatures.find(fn);
    return json::Object{{"symbol",fn},{"btf",functionTypes(fn)},
      {"ir_signature",it==signatures.end()?Json(nullptr):Json(it->second)}};
  }
  Strings writerSources(const Strings &functions) {
    Strings r;for(auto &fn:functions) r.insert(functionSource(fn));return r;
  }
  void mode(Access &a,const std::string &fn,StringRef mode) {
    if(mode.contains('R')) a.readers.insert(fn);if(mode.contains('W')) a.writers.insert(fn);
  }
  std::string namedField(const std::string &type,const std::string &field) {
    uint64_t bits;if(!offset(field,bits)) return field;
    auto matches=btf.atOffset(type,bits);
    if(matches.size()==1) {
      auto &[name,shape,width]=*matches.begin();if(name!="(anon)" && !name.empty() && !width) return name;
    }
    return field;
  }
  static std::string structName(StringRef ir) {
    return ir.consume_front("struct.")?ir.str():"";
  }
  // Use libbpf's member/type graph, never parse a printed type spelling.
  uint32_t pointee(uint32_t member) {
    auto *t=btf.type(btf.resolve(member));return btf_is_ptr(t)?btf.resolve(t->type):0;
  }
  std::string fieldTableType(Table &table,const Site &site) {
    auto &[fn,ir,index,bytes,size]=site;auto object=structName(ir);
    if(table.slotSites.empty() || object.empty() || bytes<0 || size<0 || version(object).empty()) return "";
    Strings matches;
    for(auto &layout:btf.layouts[object]) if(layout.size==size) {
      auto *t=btf.type(layout.root);auto *m=btf_members(t);
      for(unsigned i=0;i<btf_vlen(t);i++) if(btf_member_bit_offset(t,i)==uint64_t(bytes)*8) {
        auto target=pointee(m[i].type);if(!target || !btf_is_struct(btf.type(target))) continue;
        auto name=btf.name(target);if(version(name).empty()) continue;
        bool valid=true;
        for(auto &l:btf.layouts[name]) {
          auto *lt=btf.type(l.root);auto *lm=btf_members(lt);
          for(auto &slot:table.slotSites) if(slot.first<0 || slot.first>=btf_vlen(lt) ||
              !StringRef(btf.shape(lm[slot.first].type)).starts_with("ptr([\"fn\"")) valid=false;
        }
        if(valid) matches.insert(name);
      }
    }
    return matches.size()==1?*matches.begin():"";
  }
  std::string nominalTableType(Table &table) {
    auto name=structName(table.type);if(name.empty() || table.slotSites.empty() || version(name).empty()) return "";
    unsigned exact=0;
    for(auto &l:btf.layouts[name]) {
      auto *t=btf.type(l.root);auto *m=btf_members(t);
      for(auto &[index,fn]:table.slotSites) {
        if(index<0 || index>=btf_vlen(t)) return "";
        auto id=btf.resolve(m[index].type);if(!btf_is_ptr(btf.type(id))) return "";
        if(!btf.type(id)->type) continue;
        auto field=btf.shape(id,true);bool match=false;
        for(auto &prototype:prototypes(fn,true)) if(StringRef(field).contains("ptr("+prototype+")")) match=true;
        if(!match) return "";exact++;
      }
    }
    return exact?name:"";
  }
  Json typedStore(Table &table,const Site &site) {
    auto &[fn,ir,index,bytes,size]=site;auto object=structName(ir);
    if(object.empty() || table.resolved.empty() || index<0 || bytes<0 || size<0 || version(object).empty()) return nullptr;
    std::set<std::pair<std::string,std::string>> matches;
    for(auto &l:btf.layouts[object]) if(l.size==size) {
      auto *t=btf.type(l.root);auto *m=btf_members(t);
      for(unsigned i=0;i<btf_vlen(t);i++) if(btf_member_bit_offset(t,i)==uint64_t(bytes)*8) {
        auto target=pointee(m[i].type);
        if(target && btf_is_struct(btf.type(target)) && btf.name(target)==table.resolved) {
          auto &field=(*l.json.getArray("fields"))[i];
          matches.emplace(l.version,(*field.getAsArray())[0].getAsString()->str());
        }
      }
    }
    if(matches.size()!=1) return nullptr;
    auto &[v,field]=*matches.begin();return json::Object{{"object_type",object},{"type_version",v},{"field",field}};
  }
  std::string callbackOwner(Table &table) {
    if(table.resolved.empty() || table.stores.empty()) return "";
    std::vector<std::string> arguments;
    for(auto &fn:table.slots) for(auto &prototype:prototypes(fn,true)) {
      auto parsed=json::parse(prototype);if(!parsed) fail("invalid canonical prototype");
      auto *signature=parsed->getAsArray();auto *params=(*signature)[2].getAsArray();
      if(!params->empty()) arguments.push_back((*params)[0].getAsString()->str());
    }
    if(arguments.empty()) return "";
    Strings candidates;
    for(auto &[name,functions]:writers) {
      if(!minus(table.stores,functions).empty() || !std::all_of(arguments.begin(),arguments.end(),
          [expected="ptr(struct "+name+")"](auto &a){return a==expected;})) continue;
      for(auto &l:btf.layouts[name]) {
        auto *t=btf.type(l.root);auto *m=btf_members(t);
        for(unsigned i=0;i<btf_vlen(t);i++) {
          auto target=pointee(m[i].type);
          if(target && btf_is_struct(btf.type(target)) && btf.name(target)==table.resolved) candidates.insert(name);
        }
      }
    }
    return candidates.size()==1?*candidates.begin():"";
  }
  Json opsInterface(Table &t) {
    json::Array ids;auto found=btf.layouts.find(t.resolved);
    if(found!=btf.layouts.end()) for(auto &l:found->second) ids.push_back(l.id);
    return json::Object{{"ir_type",t.type},{"btf_type",nullable(t.resolved)},
      {"btf_type_basis",nullable(t.basis)},{"btf_type_version",nullable(version(t.resolved))},
      {"btf_type_ids",std::move(ids)}};
  }
  void reject(const std::string &table,const std::string &reason,const Strings &types={}) {
    json::Object o{{"table",table},{"reason",reason}};
    if(!types.empty()) o["types"]=array(types);unassigned.push_back(std::move(o));
  }
  Json versionSet(const Strings &types) {
    json::Object o;for(auto &name:types) o[name]=nullable(version(name));return o;
  }
public:
  explicit Discovery(e2::BtfModel &btf):btf(btf) {}
  Json run();
};
Json Discovery::run() {
  records(ownership,"E2IR",[&](const auto &r) {
    auto &kind=r[0];
    if(((kind=="access" && r.size()==10) || (kind=="bulk_access" && r.size()==13)) && r[6]=="exact") {
      auto &fn=r[2];auto &object=r[3];auto field=r[4];uint64_t bits;
      if(offset(field,bits)) {
        int64_t maximum=-1;auto found=btf.layouts.find(object);
        if(found!=btf.layouts.end()) for(auto &l:found->second) maximum=std::max(maximum,int64_t(l.size)*8);
        if(maximum>=0 && bits>=uint64_t(maximum)) { mode(outside[{object,field}],fn,r[5]);return; }
        auto resolved=namedField(object,field);
        if(resolved!=field) { mode(named[{object,field,resolved}],fn,r[5]);field=resolved; }
      }
      if(kind=="bulk_access") bulk.push_back(json::Object{{"function",fn},{"object_type",object},
        {"field",field},{"ir_field",r[4]},{"mode",r[5]},{"location",r[7]},
        {"operation",r[8]},{"range_offset",number(r[9])},{"range_bytes",number(r[10])},
        {"field_offset",number(r[11])},{"field_bytes",number(r[12])}});
      mode(fields[object][field],fn,r[5]);
      if(StringRef(r[5]).contains('R')) reads[fn].insert(object);
      if(StringRef(r[5]).contains('W')) writes[fn].insert(object);
    } else if(kind=="call" && r.size()==4) calls[r[2]].insert(r[3]);
    else if(kind=="identity_ambiguous" && r.size()==5)
      ambiguous[{r[3],namedField(r[3],r[4])}].insert(r[2]);
  });
  records(ops,"PPLAN",[&](const auto &r) {
    auto &kind=r[0];
    if(kind=="function_source" && r.size()==4) sources[r[2]]=source(r[3]);
    else if(kind=="signature" && r.size()==5) { signatures[r[2]]=r[3];kinds[r[2]].insert(r[4]); }
    else if(kind=="table" && r.size()==6) {
      auto &t=tables[r[2]];t.type=r[3];t.slots.insert(r[5]);t.slotSites.emplace(number(r[4]),r[5]);
    } else if(kind=="table_use" && r.size()==9) {
      auto &t=tables[r[3]];
      if(r[4]=="store") { t.stores.insert(r[2]);t.storeSites.emplace(r[2],r[5],number(r[6]),number(r[7]),number(r[8])); }
      else if(r[4]=="call_arg") t.callUsers.insert(r[2]);
    } else if(kind=="table_binding" && r.size()==4) {
      auto &t=tables[r[2]];
      if(r[3]=="llvm.used" || r[3]=="llvm.compiler.used") t.retention.insert(r[3]);else t.bindings.insert(r[3]);
    } else if(kind=="table_static_store" && r.size()==8) {
      auto &t=tables[r[2]];
      if(r[7]=="llvm.used" || r[7]=="llvm.compiler.used") t.retention.insert(r[7]);
      else t.staticSites.emplace(r[7],r[3],number(r[4]),number(r[5]),number(r[6]));
    } else if(kind=="callback_arg" && r.size()==6) callbackSites[{r[2],r[3],number(r[4]),r[5]}]++;
  });
  for(auto &[fn,types]:writes) for(auto &name:types) writers[name].insert(fn);
  std::map<std::pair<int64_t,std::string>,Strings> slots;
  for(auto &[name,layouts]:btf.layouts) if(!version(name).empty()) for(auto &l:layouts) {
    auto *a=l.json.getArray("canonical_field_types");
    for(size_t i=0;i<a->size();i++) slots[{i,(*a)[i].getAsString()->str()}].insert(name);
  }
  for(auto &[symbol,t]:tables) {
    std::map<std::string,unsigned> counts;unsigned known=0,best=0;
    for(auto &[index,fn]:t.slotSites) {
      if(btf.functions[fn].empty()) continue;known++;Strings candidates;
      for(auto &prototype:prototypes(fn,true)) merge(candidates,slots[{index,"ptr("+prototype+")"}]);
      for(auto &name:candidates) best=std::max(best,++counts[name]);
    }
    Strings winners;for(auto &[name,count]:counts) if(count==best) winners.insert(name);
    auto nominal=structName(t.type);
    auto winner=winners.count(nominal)?nominal:winners.size()==1?*winners.begin():"";
    Strings fieldTypes;bool all=true;unsigned sites=0;
    for(auto *group:{&t.storeSites,&t.staticSites}) for(auto &site:*group) {
      sites++;auto name=fieldTableType(t,site);if(name.empty()) all=false;else fieldTypes.insert(name);
    }
    auto field=sites && all && fieldTypes.size()==1?*fieldTypes.begin():"";
    auto nominalMatch=nominalTableType(t);
    if(best && best==known) {
      t.resolved=winners.count(field)?field:!nominalMatch.empty()?nominalMatch:winner;
      t.basis=winners.count(field) && t.resolved==field?"callback_and_field":
        !winner.empty() && t.resolved==winner?"callback_slots":
        !nominalMatch.empty() && t.resolved==nominalMatch?"nominal_slots":"";
    } else if(!known) { t.resolved=field;t.basis="binding_field"; }
    else { t.resolved=nominalMatch;t.basis="nominal_slots"; }
    if(t.resolved.empty()) t.basis.clear();
  }
  for(auto it=writers.begin();it!=writers.end();) {
    if(version(it->first).empty()) { unversioned.insert(it->first);it=writers.erase(it); } else ++it;
  }
  for(auto &[symbol,t]:tables) for(auto &site:t.storeSites) {
    auto target=typedStore(t,site);if(auto *o=target.getAsObject()) {
      auto &fn=std::get<0>(site);auto object=o->getString("object_type")->str(),field=o->getString("field")->str();
      writes[fn].insert(object);fields[object][field].writers.insert(fn);writers[object].insert(fn);
      pWrites.emplace(fn,object,field);
    }
  }
  for(auto &[symbol,t]:tables) {
    if(t.stores.empty() && t.bindings.empty() && t.staticSites.empty()) {
      reject(symbol,t.retention.empty()?"no_observed_binding":"compiler_retention_only");continue;
    }
    Strings targets;unsigned sites=0;bool all=true;
    for(auto *group:{&t.storeSites,&t.staticSites}) for(auto &site:*group) {
      sites++;auto target=typedStore(t,site);
      if(auto *o=target.getAsObject()) targets.insert(o->getString("object_type")->str());else all=false;
    }
    if(targets.size()>1) { reject(symbol,"multiple_typed_field_targets",targets);continue; }
    auto assign=[&,symbol=std::string(symbol)](const std::string &owner,const std::string &basis) {
      assigned[owner].insert(symbol);assignment[symbol]=basis;
    };
    if(sites && all) { assign(*targets.begin(),t.storeSites.empty()?"typed_initializer":"typed_store");continue; }
    auto owner=callbackOwner(t);
    if(!owner.empty() && (targets.empty() || targets==Strings{owner})) {
      assign(owner,"callback_field_registration");continue;
    }
    auto participants=t.slots;merge(participants,t.stores);std::map<std::string,unsigned> scores;unsigned best=0;
    for(auto &[name,functions]:writers) {
      auto overlap=both(participants,functions);if(overlap.empty()) continue;
      auto score=overlap.size()+both(t.stores,functions).size();scores[name]=score;best=std::max(best,unsigned(score));
    }
    if(scores.empty()) {
      auto nominal=structName(t.type);
      if(!nominal.empty() && t.resolved==nominal && nominalTableType(t)==nominal &&
          targets.empty() && t.stores.empty() && t.staticSites.empty() && !t.bindings.empty()) assign(nominal,"typed_descriptor");
      else reject(symbol,"no_exact_writer_overlap");continue;
    }
    Strings winners;for(auto &[name,score]:scores) if(score==best) winners.insert(name);
    if(winners.size()!=1) { reject(symbol,"tied_writer_overlap",winners);continue; }
    owner=*winners.begin();
    if(!targets.empty() && !targets.count(owner)) { targets.insert(owner);reject(symbol,"conflicting_typed_target",targets);continue; }
    assign(owner,"writer_overlap");
  }
  Strings declarations,objects;
  for(auto &[fn,kind]:kinds) if(kind==Strings{"import"}) declarations.insert(fn);
  for(auto &[name,unused]:writers) objects.insert(name);for(auto &[name,unused]:assigned) objects.insert(name);
  for(auto &object:objects) {
    auto &writerSet=writers[object];auto writerPaths=writerSources(writerSet),memberSet=writerSet;
    json::Object sourceCounts;std::map<std::string,int64_t> counts;
    for(auto &fn:writerSet) counts[functionSource(fn)]++;for(auto &[path,count]:counts) sourceCounts[path]=count;
    for(auto &symbol:assigned[object]) { merge(memberSet,tables[symbol].slots);merge(memberSet,tables[symbol].stores); }
    auto external=both(memberSet,declarations);memberSet=minus(memberSet,declarations);
    json::Object fieldAccess,offsetAccess;bool ambiguousType=false;
    for(auto &[field,a]:fields[object]) {
      json::Object access{{"readers",array(a.readers)},{"writers",array(a.writers)},
        {"writer_sources",array(writerSources(a.writers))}};
      auto confused=both(ambiguous[{object,field}],a.writers);
      if(!confused.empty()) { access["ambiguous_type_writers"]=array(confused);ambiguousType=true; }
      uint64_t bits;if(offset(field,bits)) offsetAccess[field]=std::move(access);else fieldAccess[field]=std::move(access);
    }
    json::Array opsTables,exports,imports;Strings readTypes,writeTypes,importFns=external;
    for(auto &symbol:assigned[object]) {
      auto &t=tables[symbol];auto interface=opsInterface(t);auto data=std::move(*interface.getAsObject());
      data["symbol"]=symbol;data["assignment_basis"]=assignment[symbol];data["slot_functions"]=array(t.slots);
      data["registration_functions"]=array(t.stores);data["call_argument_users"]=array(t.callUsers);
      data["static_bindings"]=array(t.bindings);data["compiler_retention_references"]=array(t.retention);
      for(bool isStatic:{false,true}) {
        json::Array sites;for(auto &site:isStatic?t.staticSites:t.storeSites) {
          auto &[fn,ir,index,bytes,size]=site;
          sites.push_back(json::Object{{isStatic?"global":"function",fn},{"ir_target_type",ir},
            {"field_index",index},{"field_offset",bytes},{"target_size",size},{"typed_target",typedStore(t,site)}});
        }
        data[isStatic?"initializer_sites":"registration_sites"]=std::move(sites);
      }
      opsTables.push_back(std::move(data));
    }
    for(auto &fn:memberSet) {
      exports.push_back(callable(fn));merge(readTypes,reads[fn]);merge(writeTypes,writes[fn]);merge(importFns,calls[fn]);
      memberships[fn].insert("struct:"+object);
    }
    for(auto &fn:minus(importFns,memberSet)) if(!fn.empty() && !StringRef(fn).starts_with("llvm.")) imports.push_back(callable(fn));
    auto status=writerSet.empty()?"table_only_candidate":writerPaths.size()==1 &&
      !writerPaths.count("<unknown>") && !ambiguousType?"single_source_candidate":"shared_or_unresolved";
    components.push_back(json::Object{{"id","struct:"+object},{"object_type",object},{"ownership",status},
      {"writer_sources",std::move(sourceCounts)},{"owned_type_version",nullable(version(object))},
      {"writer_functions",array(writerSet)},{"member_functions",array(memberSet)},{"external_slot_functions",array(external)},
      {"field_accesses",std::move(fieldAccess)},{"offset_accesses",std::move(offsetAccess)},{"ops_tables",std::move(opsTables)},
      {"read_type_versions",versionSet(readTypes)},{"write_type_versions",versionSet(writeTypes)},
      {"exports",std::move(exports)},{"imports",std::move(imports)}});
  }
  json::Array callbacks;int64_t callbackCount=0,typedCallbacks=0,crossCallbacks=0;
  for(auto &[site,count]:callbackSites) {
    auto &[registrar,api,index,fn]=site;auto callbackTypes=prototypes(fn,true);Strings expected;
    for(auto &prototype:prototypes(api,true)) {
      auto parsed=json::parse(prototype);if(!parsed) fail("invalid API prototype");
      auto *signature=parsed->getAsArray();auto *params=(*signature)[2].getAsArray();
      if(index>=0 && index<int64_t(params->size())) expected.insert((*params)[index].getAsString()->str());
    }
    Strings matched;for(auto &p:callbackTypes) if(expected.count("ptr("+p+")")) matched.insert(p);
    std::string status=btf.functions[api].empty()?"missing_api_btf":callbackTypes.empty()?"missing_callback_btf":
      expected.empty()?"missing_api_argument":expected.size()!=1?"ambiguous_api_btf":
      callbackTypes.size()!=1?"ambiguous_callback_btf":matched.size()==1?"typed":"btf_type_mismatch";
    callbacks.push_back(json::Object{{"registrar",registrar},{"api",api},{"argument_index",index},
      {"callback",fn},{"occurrences",count},{"status",status},
      {"btf_callback_type",matched.size()==1?Json(*matched.begin()):Json(nullptr)},
      {"registrar_components",array(memberships[registrar])},{"callback_components",array(memberships[fn])}});
    callbackCount+=count;if(status=="typed") {
      typedCallbacks+=count;
      if(!memberships[fn].empty() && !minus(memberships[registrar],memberships[fn]).empty()) crossCallbacks+=count;
    }
  }
  using Edge=std::tuple<std::string,std::string,std::string,std::string>;
  std::set<Edge> cross,unresolved;
  for(auto &component:components) {
    auto *c=component.getAsObject();auto id=c->getString("id")->str();
    for(auto &item:*c->getArray("imports")) {
      auto fn=item.getAsObject()->getString("symbol")->str();auto typed=prototypes(fn);
      for(auto &destination:memberships[fn]) if(destination!=id) {
        // One linked symbol has one BTF signature inventory on both ends.
        if(typed.empty()) unresolved.emplace(id,destination,fn,"missing_btf_type");
        else for(auto &prototype:typed) cross.emplace(id,destination,fn,prototype);
      }
    }
  }
  auto edges=[](const std::set<Edge> &set) {
    json::Array a;for(auto &[from,to,fn,type]:set) a.push_back(json::Array{from,to,fn,type});return a;
  };
  json::Array busyRows;int64_t busyAssigned=0,busyMultiple=0;
  std::ifstream input(busybox);if(!input) fail("cannot read BusyBox set");std::string line;
  if(!std::getline(input,line)) fail("empty BusyBox set");auto header=row(line);
  auto column=std::find(header.begin(),header.end(),"function");if(column==header.end()) fail("BusyBox function column missing");
  size_t index=column-header.begin();
  while(std::getline(input,line)) {
    auto values=row(line);if(values.size()<=index) fail("short BusyBox row");auto &fn=values[index];
    auto &membership=memberships[fn];busyAssigned+=!membership.empty();busyMultiple+=membership.size()>1;
    busyRows.push_back(json::Object{{"function",fn},{"components",array(membership)}});
  }
  json::Array excluded,namedOffsets;
  for(auto &[key,a]:outside) {
    auto &[object,field]=key;Strings sizes;std::set<int64_t> numeric;
    for(auto &l:btf.layouts[object]) numeric.insert(int64_t(l.size)*8);
    json::Array sizeArray;for(auto value:numeric) sizeArray.push_back(value);uint64_t bits;offset(field,bits);
    excluded.push_back(json::Object{{"object_type",object},{"bit_offset",bits},{"btf_sizes_bits",std::move(sizeArray)},
      {"readers",array(a.readers)},{"writers",array(a.writers)}});
  }
  for(auto &[key,a]:named) {
    auto &[object,raw,field]=key;uint64_t bits;offset(raw,bits);
    namedOffsets.push_back(json::Object{{"object_type",object},{"bit_offset",bits},{"btf_field",field},
      {"readers",array(a.readers)},{"writers",array(a.writers)}});
  }
  json::Object summary;std::map<std::string,int64_t> totals;
  json::Array shared;json::Object memberCounts;Strings external,bulkFunctions;
  for(auto &item:bulk) bulkFunctions.insert(item.getAsObject()->getString("function")->str());
  unsigned aliases=0;for(auto &[name,layouts]:btf.layouts) for(auto &l:layouts) aliases+=l.json.get("layout_btf_id")!=nullptr;
  for(auto &component:components) {
    auto *c=component.getAsObject();auto id=c->getString("id")->str();memberCounts[id]=int64_t(c->getArray("member_functions")->size());
    auto status=*c->getString("ownership");
    if(status=="shared_or_unresolved") shared.push_back(c->getString("object_type")->str());
    totals["single_source_candidates"]+=status=="single_source_candidate";
    totals["table_only_candidates"]+=status=="table_only_candidate";
    for(auto group:{"field_accesses","offset_accesses"}) for(auto &field:*c->getObject(group))
      totals["fields_with_ambiguous_source_type"]+=field.second.getAsObject()->get("ambiguous_type_writers")!=nullptr;
    for(auto &fn:*c->getArray("external_slot_functions")) external.insert(fn.getAsString()->str());
    totals["external_slot_component_links"]+=c->getArray("external_slot_functions")->size();
  }
  for(auto &[object,group]:assigned) for(auto &symbol:group) {
    auto &t=tables[symbol];
    totals["assigned_tables_with_direct_store"]+=!t.stores.empty();
    totals["assigned_tables_with_static_store"]+=!t.staticSites.empty();
    totals["assigned_tables_with_static_binding"]+=!t.bindings.empty();
    totals["assigned_tables_with_binding_evidence"]+=!t.stores.empty() || !t.bindings.empty();
    totals["assigned_tables_with_typed_store_owner"]+=assignment[symbol]=="typed_store";
    totals["assigned_tables_with_typed_initializer_owner"]+=assignment[symbol]=="typed_initializer";
    totals["assigned_tables_with_callback_field_owner"]+=assignment[symbol]=="callback_field_registration";
    totals["assigned_tables_with_typed_descriptor_owner"]+=assignment[symbol]=="typed_descriptor";
    totals["assigned_tables_with_btf_type"]+=!version(t.resolved).empty();
    totals["assigned_tables_with_nominal_slot_type"]+=t.basis=="nominal_slots";
  }
  for(auto &item:unassigned) {
    auto reason=*item.getAsObject()->getString("reason");
    totals["tables_without_binding_evidence"]+=reason=="no_observed_binding" || reason=="compiler_retention_only";
    totals["tables_with_compiler_retention_only"]+=reason=="compiler_retention_only";
  }
  for(auto &[key,value]:totals) summary[key]=value;
  summary["component_candidates"]=int64_t(components.size());summary["shared_types_no_single_owner"]=std::move(shared);
  summary["unassigned_ops_tables"]=int64_t(unassigned.size());summary["unversioned_ir_writer_types"]=array(unversioned);
  summary["out_of_bounds_offset_accesses"]=int64_t(excluded.size());summary["resolved_named_offset_accesses"]=int64_t(namedOffsets.size());
  summary["typed_direct_store_field_writes"]=int64_t(pWrites.size());summary["bulk_field_access_records"]=int64_t(bulk.size());
  summary["bulk_field_access_functions"]=int64_t(bulkFunctions.size());summary["typedef_struct_aliases"]=aliases;
  summary["cross_component_import_edges"]=int64_t(cross.size());summary["external_slot_functions"]=int64_t(external.size());
  summary["unresolved_cross_component_import_edges"]=int64_t(unresolved.size());summary["callback_registration_sites"]=callbackCount;
  summary["distinct_callback_registrations"]=int64_t(callbacks.size());summary["typed_callback_registration_sites"]=typedCallbacks;
  summary["cross_component_callback_registration_sites"]=crossCallbacks;summary["member_functions_per_component"]=std::move(memberCounts);
  summary["busybox_functions"]=int64_t(busyRows.size());summary["busybox_in_one_or_more_components"]=busyAssigned;
  summary["busybox_in_multiple_components"]=busyMultiple;
  outs()<<e2::canonical(Json(json::Object(summary)))<<'\n';
  return json::Object{{"schema","ebpfos-component-discovery-10"},{"source","pinned linked IR and BTF"},
    {"limitations","Exact IR writes identify candidate ownership; alias, lifetime and synchronization remain unproved. Linked LLVM struct names may be folded across source types; a nominal BTF name is not proof of semantic object identity."},
    {"type_versions",btf.versionsJson()},{"components",std::move(components)},{"callback_registrations",std::move(callbacks)},
    {"bulk_field_accesses",std::move(bulk)},{"out_of_bounds_offset_accesses",std::move(excluded)},
    {"resolved_named_offset_accesses",std::move(namedOffsets)},{"unassigned_ops_tables",std::move(unassigned)},
    {"cross_component_imports",edges(cross)},{"busybox",std::move(busyRows)},
    {"unresolved_cross_component_imports",edges(unresolved)},{"summary",std::move(summary)}};
}
int main(int argc,char **argv) {
  cl::ParseCommandLineOptions(argc,argv);e2::BtfModel btf(btfPath,e2::elfPointerSize(elfPath));
  Discovery discovery(btf);e2::writeJson(outPath,discovery.run());
}
