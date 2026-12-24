// SPDX-License-Identifier: GPL-2.0-only
// Shared context closure for configured source and LLVM binding discovery.
#include "discovery/binding_domains.h"
#include "llvm/Support/JSON.h"
#include <deque>
#include <map>
#include <optional>
#include <set>
#include <string>
#include <vector>
namespace ebpfos::binding_domains {
using namespace llvm;
// A source domain is a product of execution kind and recorded sleepability.
// Keeping pairs prevents a join from inventing kind/permission combinations.
inline unsigned sourceContextKinds(unsigned states) {
 unsigned kinds=0;
 for(unsigned k=0;k<sourceKindCount;k++)if(states&(3U<<(2*k)))kinds|=1U<<k;
 return kinds;
}
inline json::Array sourceContextStatesJSON(unsigned states) {
 json::Array result;
 for(unsigned k=0;k<sourceKindCount;k++)for(unsigned sleep=0;sleep<2;sleep++)
  if(states&(1U<<(2*k+sleep)))result.push_back(json::Object{{"kind",sourceKinds[k]},{"sleepable",bool(sleep)}});
 return result;
}
// Both input readers use the same finite closure. The mask interpretation is
// supplied by their input facts; this algorithm grants no entry context.
inline void propagate(std::vector<unsigned> &contexts,const std::vector<std::set<size_t>> &edges) {
 std::deque<size_t> pending;std::vector<bool> queued(contexts.size(),false);
 for(size_t i=0;i<contexts.size();++i)if(contexts[i]){pending.push_back(i);queued[i]=true;}
 while(!pending.empty()) {
  size_t index=pending.front();pending.pop_front();queued[index]=false;
  for(size_t target:edges[index]) {
   unsigned next=contexts[target]|contexts[index];
   if(next==contexts[target])continue;
   contexts[target]=next;
   if(!queued[target]){pending.push_back(target);queued[target]=true;}
  }
 }
}
struct SourceFunction {
 std::string unit,name,id;
 json::Object source;
 unsigned contexts=0;
 std::set<size_t> callees;
 unsigned roots=0,contextStates=0,rootContextStates=0;
};
// Source inputs are the configured pre-inlining facts. Resolution belongs to
// this binding reader, also when resource composition needs the same target.
class SourceDomains {
 std::map<std::string,std::vector<size_t>> external;
 std::map<std::pair<std::string,std::string>,std::vector<size_t>> local;
 json::Array callbackTables;
 struct Cell {const json::Object *global;std::string path;};
 // Project typed direct object storage only. A pointer-valued base, cast,
 // volatile access or unknown subscript is not an immutable callback cell.
 static std::optional<Cell> cell(const json::Object &value) {
  auto *type=value.getObject("type");if(!type || type->getBoolean("volatile").value_or(true))return {};
  auto root=value.getString("root");
  if(root=="global") {
   if(!type->getBoolean("const").value_or(false))return {};
   return Cell{&value,""};
  }
  auto *base=value.getObject("base");auto *baseType=base?base->getObject("type"):nullptr;
  if(!baseType || baseType->getBoolean("pointer").value_or(true))return {};
  std::string suffix;
  if(root=="member" && !value.getBoolean("arrow").value_or(true)) {
   auto field=value.getString("field");if(!field)return {};suffix=field->str();
  } else if(root=="element" && baseType->getBoolean("array").value_or(false)) {
   auto *index=value.getObject("index_value");auto constant=index?index->getString("constant"):std::nullopt;
   uint64_t position;
   if(!constant || constant->getAsInteger(10,position))return {};
   suffix="["+std::to_string(position)+"]";
  } else return {};
  auto parent=cell(*base);if(!parent)return {};
  if(!parent->path.empty() && !suffix.empty() && suffix.front()!='[')parent->path+=".";
  parent->path+=suffix;return parent;
 }
 std::vector<size_t> callbackTargets(size_t caller,const json::Object &call) const {
  auto *target=call.getObject("target");auto *type=target?target->getObject("type"):nullptr;
  auto prototype=type?type->getString("function_prototype"):std::nullopt;
  if(!prototype || !type->getBoolean("pointer").value_or(false))return {};
  auto storage=cell(*target);if(!storage)return {};
  auto &global=*storage->global;auto *globalType=global.getObject("type");
  auto source=functions[caller].source.getString("translation_unit");if(!source)return {};
  const json::Object *table=nullptr;
  for(auto &v:callbackTables)if(auto *row=v.getAsObject())
   if(row->getString("symbol")==global.getString("name") && row->getString("source")==source) {
    if(table)return {};table=row;
   }
  if(!table || !table->getBoolean("constant").value_or(false) ||
     !table->getBoolean("exact_definition").value_or(false) ||
     table->getBoolean("internal")!=global.getBoolean("internal") ||
     table->getInteger("bits")!=globalType->getInteger("bits") ||
     table->getInteger("address_space")!=globalType->getInteger("address_space"))return {};
  auto *bindings=table->getArray("bindings");if(!bindings)return {};
  std::set<std::string> names;
  for(auto &v:*bindings)if(auto *binding=v.getAsObject())if(auto slot=binding->getString("slot")) {
   // Anonymous source members are transparent; shared geometry names them
   // @<ordinal> to distinguish overlapping physical slots.
   std::string path;
   SmallVector<StringRef> fields;slot->split(fields,'.');
   for(auto field:fields) {
    if(field.starts_with("@"))field=field.drop_front().ltrim("0123456789");
    if(field.empty())continue;
    if(!path.empty() && field.front()!='[')path+=".";path+=field.str();
   }
   if(path==storage->path)if(auto name=binding->getString("function"))names.insert(name->str());
  }
  if(names.size()!=1)return {};
  auto *definitions=table->getArray("exact_definitions");bool exact=false;
  if(definitions)for(auto &definition:*definitions)if(definition.getAsString()==*names.begin())exact=true;
  if(!exact)return {};
  // The first supported relation stays within the actual configured C unit.
  // Cross-unit prototypes and same-named definitions need their own binding.
  auto found=targets(functions[caller].unit,*names.begin(),true);
  if(found.size()!=1)return {};
  auto &function=functions[found.front()].source;auto *functionType=function.getObject("function_type");
  if(function.getString("translation_unit")!=source || !functionType ||
     functionType->getString("function_prototype")!=prototype)return {};
  return found;
 }
public:
 std::vector<SourceFunction> functions;
 json::Array unresolved;
 void add(StringRef unit,const json::Object &row) {
  auto name=row.getString("function").value();size_t index=functions.size();
  SourceFunction f{unit.str(),name.str(),unit.str()+"::"+name.str(),json::Object(row),0,{}};
  // A function entry is a binding point regardless of its spelling. Without
  // complete call-site facts no execution kind can be excluded.
  // The shared entry inventory seeds these after every unit is loaded.
  local[{unit.str(),name.str()}].push_back(index);
  if(!row.getBoolean("internal").value_or(false))external[name.str()].push_back(index);
  functions.push_back(std::move(f));
 }
 std::vector<size_t> targets(StringRef unit,StringRef name,bool internal) const {
  if(internal) {
   auto found=local.find({unit.str(),name.str()});return found==local.end()?std::vector<size_t>{}:found->second;
  }
  auto found=external.find(name.str());return found==external.end()?std::vector<size_t>{}:found->second;
 }
 std::vector<size_t> targets(size_t caller,const json::Object &call) const {
  auto name=call.getString("callee").value_or("");
  if(name.empty())return callbackTargets(caller,call);
  return targets(functions[caller].unit,name,call.getBoolean("callee_internal").value_or(false));
 }
 void derive(const json::Array &entries,const json::Object *graph=nullptr) {
  if(graph)if(auto *facts=graph->getObject("callback_tables"))if(auto *tables=facts->getArray("tables"))
   callbackTables=json::Array(*tables);
  for(auto &entry:entries) {
   auto &point=*entry.getAsObject();auto name=point.getString("name").value_or("");bool found=false;
   for(auto &f:functions)if(f.name==name){f.contexts=f.roots=sourceContextKinds(allSourceContextStates);f.contextStates=f.rootContextStates=allSourceContextStates;found=true;}
   if(!found)unresolved.push_back(json::Object{{"function",name.str()},{"reason","binding entry source body unavailable"}});
  }
  // These are the shared binding-domain reader's facts, never the old source
  // producer's named registration hints. A partial fact cannot narrow entry.
  std::set<size_t> narrowed,unknown;
  if(graph)if(auto *nodes=graph->getArray("nodes"))for(auto &v:*nodes) {
   auto *node=v.getAsObject();if(!node)continue;
   auto unit=node->getString("unit"),name=node->getString("function");
   if(!name)continue;
   std::vector<size_t> found;
   if(unit)found=targets(*unit,*name,true);
   else if(auto source=node->getString("source"))for(size_t i=0;i<functions.size();++i) {
    auto &f=functions[i];
    auto sourceName=node->getString("source_name").value_or(*name);
    if(f.source.getString("translation_unit")==source &&
       (f.name==*name || f.source.getString("source_name")==sourceName))found.push_back(i);
   }
   if(found.size()!=1){unknown.insert(found.begin(),found.end());continue;}
   for(size_t target:found) {
    if(!node->getBoolean("context_complete").value_or(false)){unknown.insert(target);continue;}
    unsigned states=0;
    auto *kinds=node->getArray("entry_contexts");if(!kinds){unknown.insert(target);continue;}
    bool valid=true;
    for(auto &kind:*kinds) {
     auto *record=kind.getAsObject();auto label=record?record->getString("kind"):kind.getAsString();
     unsigned value=label?contextKind(*label):0;
     if(!value){valid=false;break;}
     // A kind-only fact does not establish permission to sleep.
     std::optional<bool> sleepable;
     if(record && record->get("sleepable")) {
      sleepable=record->getBoolean("sleepable");if(!sleepable){valid=false;break;}
     }
     for(unsigned k=0;k<sourceKindCount;k++)if(value&(1U<<k))
      states|=sleepable?1U<<(2*k+unsigned(*sleepable)):3U<<(2*k);
    }
    if(!valid){unknown.insert(target);continue;}
    if(narrowed.insert(target).second)functions[target].contextStates=functions[target].rootContextStates=0;
    functions[target].contextStates|=states;functions[target].rootContextStates|=states;
   }
  }
  for(size_t target:unknown)functions[target].contextStates=functions[target].rootContextStates=allSourceContextStates;
  for(size_t i=0;i<functions.size();++i) {
   auto &f=functions[i];auto *cfg=f.source.getObject("derived_cfg");auto *blocks=cfg?cfg->getArray("blocks"):nullptr;
   if(!blocks || !cfg->getBoolean("complete").value_or(false)) {
    unresolved.push_back(json::Object{{"function",f.id},{"reason","source CFG unavailable"}});continue;
   }
   for(auto &b:*blocks)if(auto *block=b.getAsObject())if(auto *events=block->getArray("events"))for(auto &e:*events) {
    auto *event=e.getAsObject();if(!event || event->getString("operation")!="call")continue;
    auto callee=event->getString("callee");
    auto found=targets(i,*event);
    if(!found.empty())f.callees.insert(found.begin(),found.end());
    else unresolved.push_back(json::Object{{"function",f.id},{"callee",callee?callee->str():""},
     {"reason",!callee || callee->empty()?"indirect source call":"source body unavailable"}});
   }
  }
  std::vector<unsigned> contexts;std::vector<std::set<size_t>> edges;
  for(auto &f:functions){contexts.push_back(f.contextStates);edges.push_back(f.callees);}
  propagate(contexts,edges);
  for(size_t i=0;i<functions.size();++i) {
   auto &f=functions[i];f.contextStates=contexts[i];
   f.contexts=sourceContextKinds(f.contextStates);f.roots=sourceContextKinds(f.rootContextStates);
  }
 }
};
} // namespace ebpfos::binding_domains

#ifndef EBPFOS_SOURCE_BINDING_DOMAINS_LIBRARY
#define EBPFOS_OPERATIONS_TABLES_LIBRARY
#include "operations_tables.cpp"
#include "llvm/IR/DebugInfo.h"
// Read-only entry-context graph. Unknown callbacks remain possible global entries.
#include "llvm/IR/Constants.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Operator.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/Support/Path.h"
#include <map>
#include <optional>
#include <set>
#include <string>
#include <vector>
using namespace llvm;
namespace {
using Names = std::set<std::string>;
enum Context { Syscall=1, Ops=2, Interrupt=4, Worker=8, Timer=16, Other=32 };
struct Edge { std::string from,to,kind; bool cut=false; };
std::string typeName(Type *type) {
  auto *record=dyn_cast<StructType>(type);
  if(!record || !record->hasName())return "";
  auto name=record->getName(); name.consume_front("struct.");
  auto pieces=name.rsplit('.');
  if(!pieces.second.empty() && llvm::all_of(pieces.second,[](char c){return c>='0'&&c<='9';}))
    name=pieces.first;
  return name.str();
}
std::string signature(FunctionType *type) {
  std::string name;raw_string_ostream out(name);type->print(out);return name;
}
// Linking can fold distinct source records with identical field layouts.
// Check both the initialized object and the access against their source types.
bool matchesRecord(DIType *type,StructType *record,const DataLayout &layout) {
  auto *source=dyn_cast_or_null<DICompositeType>(unqualified(type));
  return source && source->getTag()==dwarf::DW_TAG_structure_type &&
         source->getName()==typeName(record) &&
         source->getSizeInBits()==layout.getTypeAllocSizeInBits(record);
}
bool recordBase(Value *base,StructType *record,const DataLayout &layout) {
  SmallVector<DbgVariableIntrinsic *,4> users;
  findDbgUsers(users,base);
  bool matched=false;
  for(auto *user:users) {
    auto *debug=dyn_cast<DbgValueInst>(user);
    if(!debug || debug->getValue()!=base || !debug->getExpression()->getElements().empty())continue;
    auto *ptr=dyn_cast_or_null<DIDerivedType>(unqualified(debug->getVariable()->getType()));
    if(!ptr || ptr->getTag()!=dwarf::DW_TAG_pointer_type ||
       !matchesRecord(ptr->getBaseType(),record,layout))return false;
    matched=true;
  }
  return matched;
}
using RecordCell = std::pair<StructType *,uint64_t>;
std::string slot(Value *pointer,const DataLayout &layout,RecordCell *cell=nullptr) {
  int64_t offset=0;auto *storage=GetPointerBaseWithConstantOffset(pointer,offset,layout);
  if(auto *global=dyn_cast<GlobalVariable>(storage))if(offset>=0)
    return "storage:"+global->getName().str()+":"+std::to_string(uint64_t(offset)*8);
  pointer=pointer->stripPointerCasts();
  auto *gep=dyn_cast<GEPOperator>(pointer);
  if(!gep)return "";
  Type *type=gep->getSourceElementType();std::string answer;
  auto it=gep->idx_begin();
  if(it==gep->idx_end())return "";
  ++it;
  for(;it!=gep->idx_end();++it) {
    if(auto *structure=dyn_cast<StructType>(type)) {
      auto *index=dyn_cast<ConstantInt>(it->get());
      if(!index || index->getZExtValue()>=structure->getNumElements())return "";
      auto name=typeName(structure);
      if(!name.empty())answer=name+":"+std::to_string(index->getZExtValue());
      type=structure->getElementType(index->getZExtValue());
      if(cell && !name.empty() && type->isPointerTy() && gep->getNumIndices()==2 &&
         std::next(it)==gep->idx_end() && recordBase(gep->getPointerOperand(),structure,layout))
        *cell={structure,layout.getStructLayout(structure)->getElementOffsetInBits(index->getZExtValue())};
    }else if(auto *array=dyn_cast<ArrayType>(type))type=array->getElementType();
    else break;
  }
  return answer;
}
void functions(Value *value,Names &out,std::set<Value *> &seen) {
  if(!seen.insert(value).second)return;
  value=value->stripPointerCastsAndAliases();
  if(auto *function=dyn_cast<Function>(value)) {
    if(!function->isIntrinsic())out.insert(function->getName().str());return;
  }
  if(isa<ConstantExpr>(value) || isa<ConstantAggregate>(value) ||
     isa<SelectInst>(value) || isa<PHINode>(value))
    for(auto &operand:cast<User>(value)->operands())functions(operand.get(),out,seen);
}
Names functions(Value *value) { Names names;std::set<Value *> seen;functions(value,names,seen);return names; }
json::Array strings(const Names &items) { json::Array out;for(auto &s:items)out.push_back(s);return out; }
struct Graph {
  Module &module;std::map<std::string,unsigned> roots;
  Names globalRoots,addressTaken,openSlots;
  json::Value tableFacts=nullptr;
  std::map<std::string,Names> pools,types;
  std::vector<Edge> edges;
  json::Array witnesses;
  std::map<std::string,unsigned> unresolved,assembly;
  std::map<std::string,std::string> definitions;
  Graph(Module &m):module(m){}
  void root(const std::string &name,unsigned context,const std::string &why,bool global) {
    roots[name]|=context;if(global)globalRoots.insert(name);
    witnesses.push_back(json::Object{{"function",name},{"context",context},{"global",global},{"evidence",why}});
  }
  void reference(Value *value,const std::string &field,const std::string &why) {
    auto names=functions(value);
    unsigned context=Other;
    for(auto &name:names) {
      addressTaken.insert(name);
      if(!field.empty())pools[field].insert(name);
      root(name,context,why,true);
    }
  }
  void scan() {
    // Initialized callback paths have one implementation in Tables. Neither
    // eligibility nor the record/global spelling grants an execution kind.
    std::map<RecordCell,Names> initializers;
    tableFacts=Tables(module).run({});
    for(auto &v:*tableFacts.getAsObject()->getArray("tables")) {
      auto &table=*v.getAsObject();auto symbol=table.getString("symbol").value();
      auto *global=module.getNamedGlobal(symbol);
      auto *record=global ? dyn_cast<StructType>(global->getValueType()) : nullptr;
      SmallVector<DIGlobalVariableExpression *,2> debug;
      if(record)global->getDebugInfo(debug);
      if(debug.size()!=1 || !debug.front()->getExpression()->getElements().empty() ||
         !matchesRecord(debug.front()->getVariable()->getType(),record,module.getDataLayout()))record=nullptr;
      for(auto &method:*table.getArray("methods"))if(auto name=method.getAsString())
        if(auto *f=module.getFunction(*name))reference(f,"","initialized callback:"+symbol.str());
      for(auto &binding:*table.getArray("bindings")) {
        auto &cell=*binding.getAsObject();auto name=cell.getString("function");
        auto offset=cell.getInteger("bit_offset");
        if(name && offset)if(auto *f=module.getFunction(*name)) {
          reference(f,"storage:"+symbol.str()+":"+std::to_string(*offset),"initialized callback:"+symbol.str());
          if(record && *offset>=0)initializers[{record,uint64_t(*offset)}].insert(name->str());
        }
      }
    }
    for(auto &alias:module.aliases()) {
      auto *value=alias.getAliaseeObject();
      if(auto *function=dyn_cast_or_null<Function>(value))
        edges.push_back({alias.getName().str(),function->getName().str(),"alias",false});
    }
    for(auto &function:module) {
      if(function.isIntrinsic())continue;
      auto name=function.getName().str();definitions[name]=function.isDeclaration()?"declaration":"definition";
      // Every entry is discovered. Unknown physical entry context is not a
      // name-based permission to sleep or to exclude an interrupt caller.
      root(name,Other,"entry context requires source call-site facts",true);
      for(auto &instruction:instructions(function)) {
        if(auto *store=dyn_cast<StoreInst>(&instruction)) {
          reference(store->getValueOperand(),slot(store->getPointerOperand(),module.getDataLayout()),"store:"+name+":"+slot(store->getPointerOperand(),module.getDataLayout()));
          auto field=slot(store->getPointerOperand(),module.getDataLayout());
          if(!field.empty() && store->getValueOperand()->getType()->isPointerTy() &&
             !isa<ConstantPointerNull>(store->getValueOperand()) && functions(store->getValueOperand()).empty())openSlots.insert(field);
        }
        auto *call=dyn_cast<CallBase>(&instruction);if(!call)continue;
        if(call->isInlineAsm()){++assembly[name];continue;}
        auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
        if(callee) {
          if(!callee->isIntrinsic())edges.push_back({name,callee->getName().str(),"direct",false});
          for(unsigned i=0;i<call->arg_size();++i)
            reference(call->getArgOperand(i),"","callback argument:"+name+":"+std::to_string(i));
        }else {
          {
            std::string field;
            if(auto *load=dyn_cast<LoadInst>(call->getCalledOperand()->stripPointerCasts()))field=slot(load->getPointerOperand(),module.getDataLayout());
            if(!field.empty())edges.push_back({name,"@slot:"+field,"slot",false});
            // Slot closure is checked after all stores and initializers are scanned.
            else edges.push_back({name,"@type:"+signature(call->getFunctionType()),"type",false});
            ++unresolved[name];
          }
        }
      }
    }
    for(auto &function:module)if(!function.isIntrinsic() && function.hasAddressTaken()) {
      auto name=function.getName().str();
      if(!addressTaken.count(name))root(name,Other,"unclassified escaped function address",true);
      addressTaken.insert(name);
    }
    for(auto &name:addressTaken)if(auto *function=module.getFunction(name))types[signature(function->getFunctionType())].insert(name);
    // An empty slot cannot close a target set. Fall back to every escaped target
    // of the call type, using a separate virtual node to avoid a quadratic graph.
    for(auto &function:module)for(auto &instruction:instructions(function)) {
      auto *call=dyn_cast<CallBase>(&instruction);if(!call || call->isInlineAsm())continue;
      auto *load=dyn_cast<LoadInst>(call->getCalledOperand()->stripPointerCasts());if(!load)continue;
      RecordCell cell{};
      auto field=slot(load->getPointerOperand(),module.getDataLayout(),&cell);
      // Physical slots are shared by folded records. Connect only callers
      // with matching source evidence to the initializer candidates, without
      // closing the original field or changing its signature fallback.
      if(auto found=initializers.find(cell);found!=initializers.end()) {
        auto key="initializer:"+field;
        edges.push_back({function.getName().str(),"@slot:"+key,"slot",false});
        pools[key].insert(found->second.begin(),found->second.end());
      }
      if(!field.empty() && (pools[field].empty() || openSlots.count(field)))edges.push_back({"@slot:"+field,"@type:"+signature(call->getFunctionType()),"open-slot",false});
    }
    for(auto &[field,targets]:pools)for(auto &target:targets)
      edges.push_back({"@slot:"+field,target,"slot-target",false});
    for(auto &[type,targets]:types)for(auto &target:targets)edges.push_back({"@type:"+type,target,"type-target",false});
  }
  json::Object report() {
    json::Array nodes,links;
    for(auto &[name,definition]:definitions) {
     std::string source=module.getSourceFileName(),sourceName=name;
     if(auto *f=module.getFunction(name))if(auto *debug=f->getSubprogram()) {
      sourceName=debug->getName().str();
      if(auto *unit=debug->getUnit())if(auto *file=unit->getFile()) {
       SmallString<256> path(file->getFilename());
       if(!sys::path::is_absolute(path)) {
        path=file->getDirectory();sys::path::append(path,file->getFilename());
       }
       source=path.str().str();
      }
     }
     nodes.push_back(json::Object{{"function",name},{"definition",definition},
      {"roots",roots[name]},{"global_root",globalRoots.count(name)!=0},{"address_taken",addressTaken.count(name)!=0},
      {"context_complete",false},{"entry_contexts",json::Array{}},
      {"source",source},{"source_name",sourceName},
      {"indirect_sites",unresolved[name]},{"assembly_sites",assembly[name]}});
    }
    for(auto &edge:edges)links.push_back(json::Object{{"from",edge.from},{"to",edge.to},{"kind",edge.kind},{"binding_cut",edge.cut}});

    return json::Object{{"nodes",std::move(nodes)},{"edges",std::move(links)},{"root_evidence",std::move(witnesses)},
      {"callback_tables",std::move(tableFacts)},
      {"scope","LLVM direct calls plus exact field pools and escaped-function signature candidates; not points-to or object-ownership proof"}};
  }
};
}
int main(int argc,char **argv) {
  if(argc!=2){errs()<<"usage: binding-domains IMAGE.bc\n";return 2;}
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 1;}
  Graph graph(*module);graph.scan();outs()<<json::Value(graph.report())<<'\n';
}

#endif // EBPFOS_SOURCE_BINDING_DOMAINS_LIBRARY
