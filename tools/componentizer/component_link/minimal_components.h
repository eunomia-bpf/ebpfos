// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
#include <algorithm>
#include <cstdlib>
#include <atomic>
#include <thread>
#include "../pool.h"
#include <vector>
#include <unordered_map>
#include <functional>
#include <optional>

// The pool's worker count and its memory bound are shared with the other
// parallel stages, so one rule sizes every pool (tools/componentizer/pool.h).
static inline size_t componentJobs(size_t units = 1) {
 return ebpfos::parallel::jobs(units);
}

// The existing reader supplies final native owners and transitive inline
// copies. Attach private copies without merging their holders. Constant
// aggregates and global aliases retain address holders; indirect target sets
// remain open native boundaries.
static llvm::json::Object minimalComponents(llvm::Module &module,
 const std::vector<FunctionOwners> &functions, const llvm::json::Array &entries,
 const std::set<std::string> &assemblyReferences, bool assemblyComplete,
 const std::function<std::optional<llvm::json::Object>(llvm::GlobalVariable &)> &nativeStorage,
 const std::set<std::string> &viewChanges,
 const std::function<void(llvm::json::Object)> &emit, bool taskView=false,
 const std::function<bool(const llvm::json::Object &,const std::set<std::string> &,
  const std::set<std::string> &,const std::set<std::string> &,bool)> &observe={},
 const std::map<std::string,FunctionBodyFacts> *bodyFacts=nullptr,
 const std::set<std::string> *selectedRoots=nullptr) {
 using namespace llvm;
 struct Node { std::string name; bool body=false, boot=false, missing=false;
  std::set<std::string> copies, definitions;
  std::set<Owner> scopedCopies,scopedDefinitions; };
 std::vector<Node> nodes;
 std::map<std::string,unsigned> index;
 // Which nodes define a symbol (plain, or by owner identity): built once by shards, read-only
 // afterwards. Each list is ascending and without repeats, as the sets it replaces were.
 using OwnerList=std::vector<unsigned>;
 std::vector<std::unordered_map<std::string,OwnerList>> ownerShards;
 std::vector<std::unordered_map<const void *,OwnerList>> scopedOwnerShards;
 auto plainOwners=[&](const std::string &name)->const OwnerList * {
  if(ownerShards.empty())return nullptr;
  auto &shard=ownerShards[std::hash<std::string>()(name)%ownerShards.size()];
  auto found=shard.find(name);return found==shard.end()?nullptr:&found->second;
 };
 auto scopedOwnersOfIdentity=[&](const Owner &identity)->const OwnerList * {
  if(scopedOwnerShards.empty())return nullptr;
  const void *key=&identity.get();
  auto &shard=scopedOwnerShards[std::hash<const void *>()(key)%scopedOwnerShards.size()];
  auto found=shard.find(key);return found==shard.end()?nullptr:&found->second;
 };
 std::map<std::string,std::string> kinds;
 for (auto &value:entries) if (auto *entry=value.getAsObject()) {
  auto kind=entry->getString("entry_kind").value_or("");
  bool holderPrivate=entry->getBoolean("private_to_holders").value_or(false)||
   !entry->getBoolean("publication_binding_available").value_or(true);
  kinds[entry->getString("symbol").value_or("").str()]=
   holderPrivate&&kind!="discarded_text"?"holder_private":kind.str();
 }
 // Workers must not insert into the shared map: a missing symbol has the empty kind.
 auto kindOf=[&](const std::string &symbol)->const std::string & {
  static const std::string none;
  auto found=kinds.find(symbol);return found==kinds.end()?none:found->second;
 };
 // Node construction reads the rows and the module and writes only its own
 // node, so it runs in the pool; the two ownership maps are collected per
 // node and merged in node order, which is the single-threaded result.
 {
  size_t count=functions.size();
  nodes.resize(count);
  std::vector<std::vector<std::string>> definitionNames(count);
  std::vector<std::vector<Owner>> scopedDefinitionNames(count);
  auto buildNodes=[&](size_t begin,size_t finish) {
   for(size_t at=begin;at<finish;++at) {
    auto &row=functions[at];
    auto *function=module.getFunction(row.name);
    bool body=bodyFacts?bodyFacts->count(row.name):function&&!function->isDeclaration();
    Node node{row.name,body};
    if(row.known) {
     node.copies=std::move(row.copies);node.definitions=std::move(row.definitions);
     node.scopedCopies=std::move(row.scopedCopies);node.scopedDefinitions=std::move(row.scopedDefinitions);
    }
    node.boot=!node.copies.empty();
    for(auto &copy:node.copies)if(kindOf(copy)!="discarded_text")node.boot=false;
    node.missing=row.missing;
    definitionNames[at].assign(node.definitions.begin(),node.definitions.end());
    scopedDefinitionNames[at].assign(node.scopedDefinitions.begin(),node.scopedDefinitions.end());
    nodes[at]=std::move(node);
   }
  };
  {
   size_t jobs=componentJobs(count),chunk=count?std::max<size_t>(1,(count+jobs-1)/jobs):0;
   std::vector<std::thread> pool;
   ebpfos::parallel::report("nodes",jobs,count);
   for(size_t begin=0;begin<count;begin+=chunk) {
    size_t finish=std::min(count,begin+chunk);
    if(pool.size()+1<jobs)pool.emplace_back(buildNodes,begin,finish);else buildNodes(begin,finish);
   }
   for(auto &thread:pool)thread.join();
  }
  for(size_t id=0;id<nodes.size();++id)index.emplace(nodes[id].name,unsigned(id));
  // One shard per worker. A worker reads every node's names in id order and keeps those of
  // its own shard, so every list is ascending and the result does not depend on scheduling.
  size_t shards=componentJobs(count);
  ownerShards.assign(shards,{});scopedOwnerShards.assign(shards,{});
  auto build=[&](size_t shard) {
   auto &plain=ownerShards[shard];auto &scoped=scopedOwnerShards[shard];
   for(size_t id=0;id<count;++id) {
    for(auto &symbol:definitionNames[id])
     if(std::hash<std::string>()(symbol)%shards==shard) {
      auto &list=plain[symbol];if(list.empty()||list.back()!=unsigned(id))list.push_back(unsigned(id));
     }
    for(auto &owner:scopedDefinitionNames[id]) {
     const void *key=&owner.get();
     if(std::hash<const void *>()(key)%shards==shard) {
      auto &list=scoped[key];if(list.empty()||list.back()!=unsigned(id))list.push_back(unsigned(id));
     }
    }
   }
  };
  std::vector<std::thread> pool;
  for(size_t shard=1;shard<shards;++shard)pool.emplace_back(build,shard);
  build(0);
  for(auto &thread:pool)thread.join();
 }
 stage("nodes",*componentStageClock());
 // Edges point from a holder to its private source members. Sharing a
 // member never makes the holders members of one another.
 // Each node's contributions are independent of every other node's: the loop
 // only reads nodes/owners/scopedOwners and writes the owners it names. So the
 // per-node work runs in the pool and the results merge in node order, which
 // gives the same sets whatever order the workers finish in.
 // Each node's scoped lookups are resolved once, outside the pool: the map
 // from an Owner identity to its owning nodes is the expensive lookup here
 // (O(log n) over millions of entries) and every worker was paying it per
 // copy. The resolved lists are read-only inside the pool.
 std::vector<std::vector<std::pair<std::string,std::vector<unsigned>>>> scopedOwnersOf(nodes.size());
 {
  size_t count=nodes.size(),jobs=componentJobs(count);
  // Workers take small ranges as they finish, so a few expensive nodes do not leave the rest idle.
  std::atomic<size_t> next{0};
  auto resolve=[&] {
   for(size_t begin;(begin=next.fetch_add(64))<count;)
    for(size_t id=begin;id<std::min(count,begin+64);++id)
    for(auto &identity:nodes[id].scopedCopies) {
     auto *found=scopedOwnersOfIdentity(identity);
     if(!found)continue;
     std::vector<unsigned> list;
     for(auto owner:*found)if(owner!=unsigned(id))list.push_back(owner);
     scopedOwnersOf[id].emplace_back(std::get<0>(identity.get()),std::move(list));
    }
  };
  std::vector<std::thread> pool;
  for(size_t worker=1;worker<jobs;++worker)pool.emplace_back(resolve);
  resolve();
  for(auto &thread:pool)thread.join();
 }
 stage("private-resolve",*componentStageClock());
 std::vector<std::vector<std::pair<unsigned,unsigned>>> contributions(nodes.size());
 std::atomic<size_t> nextRange{0};
 auto collect=[&] {
  for(size_t begin;(begin=nextRange.fetch_add(64))<nodes.size();)
  for(size_t id=begin;id<std::min(nodes.size(),begin+64);++id) {
   auto &own=contributions[id];
   auto &scoped=scopedOwnersOf[id];
   for(auto &copy:nodes[id].copies)
    if(kindOf(copy)!="discarded_text"){
     bool found=false;
     for(auto &entry:scoped)if(entry.first==copy) {
      found=true;
      for(auto owner:entry.second)own.emplace_back(owner,unsigned(id));
     }
     if(!found) {
      auto *plain=plainOwners(copy);
      if(plain)
       for(auto owner:*plain)if(owner!=unsigned(id))own.emplace_back(owner,unsigned(id));
     }
    }
  }
 };
 {
  size_t jobs=componentJobs(nodes.size()),count=nodes.size();
  ebpfos::parallel::report("private-edges",jobs,count);
  std::vector<std::thread> pool;
  for(size_t worker=1;worker<jobs;++worker)pool.emplace_back(collect);
  collect();
  for(auto &thread:pool)thread.join();
 }
 stage("private-collect",*componentStageClock());
 std::vector<std::set<unsigned>> privateMembers(nodes.size());
 {
  // Each worker fills the sets of the nodes in its own range, reading the rows of every
  // holder in id order; the sets do not depend on who inserts when, so the result is the
  // single-threaded one.
  size_t count=nodes.size(),shards=componentJobs(count);
  size_t per=count?std::max<size_t>(1,(count+shards-1)/shards):0;
  auto fill=[&](size_t begin,size_t finish) {
   for(size_t id=0;id<contributions.size();++id)
    for(auto &row:contributions[id])
     if(row.first>=begin&&row.first<finish)privateMembers[row.first].insert(row.second);
  };
  std::vector<std::thread> pool;
  for(size_t begin=per;begin<count;begin+=per)pool.emplace_back(fill,begin,std::min(count,begin+per));
  if(count)fill(0,std::min(count,per));
  for(auto &thread:pool)thread.join();
 }
 stage("private-edges",*componentStageClock());
 extern std::chrono::steady_clock::time_point *componentStageClock();
 stage("tables-start",*componentStageClock());
 auto tableAnalysis=Tables(module).run({},nullptr,!bodyFacts);
 stage("tables",*componentStageClock());
 auto &tableRows=*tableAnalysis.getAsObject()->getArray("tables");
 // Task-view syscall slots have their own kernel binding and control-entry
 // rules; do not also model that same array as an operations-table copy.
 if(taskView) {
  json::Array viewTables;
  for(auto &value:tableRows)
   if(value.getAsObject()->getString("symbol")!="sys_call_table")
    viewTables.push_back(std::move(value));
  tableRows=std::move(viewTables);
 }
 // A readonly table is a publication holder. Its readers do not own the
 // stored functions; mutable storage still carries state through its users.
 std::set<const GlobalVariable *> storageHolders;
 for(auto &value:tableRows)if(auto *table=value.getAsObject())
  if(auto name=table->getString("symbol"))
   if(auto *global=module.getGlobalVariable(*name,true);global&&global->isConstant())
    storageHolders.insert(global);
 // The syscall table itself is the task binding holder. Its dispatcher is
 // not a private caller of every syscall version.
 if(taskView)if(auto *table=module.getGlobalVariable("sys_call_table",true))storageHolders.insert(table);
stage("storage-holders",*componentStageClock());
 std::vector<std::set<unsigned>> incoming(nodes.size());
 if(bodyFacts) {
  for(auto &[caller,facts]:*bodyFacts)if(auto holder=index.find(caller);holder!=index.end())
   for(auto &reference:facts.references)if(auto target=index.find(reference);target!=index.end())incoming[target->second].insert(holder->second);
 } else for(auto &function:module)if(!function.isDeclaration()) {
  auto target=index.find(function.getName().str());if(target==index.end())continue;
  std::vector<const Value *> pending{&function};std::set<const Value *> seen;
  while(!pending.empty()) {
   auto *value=pending.back();pending.pop_back();if(!seen.insert(value).second)continue;
   for(auto *user:value->users()) {
    if(auto *instruction=dyn_cast<Instruction>(user)) {
     auto holder=index.find(instruction->getFunction()->getName().str());
     if(holder!=index.end())incoming[target->second].insert(holder->second);
    } else if(isa<Constant>(user)) {
     // Retention metadata does not dispatch through the retained addresses.
     if(auto *global=dyn_cast<GlobalVariable>(user))
      if(global->getName()=="llvm.used"||global->getName()=="llvm.compiler.used"||
         storageHolders.count(global))continue;
     pending.push_back(user);
    }
   }
  }
 }
stage("incoming",*componentStageClock());
 for(auto &value:tableRows) {
  auto *table=value.getAsObject();auto source=table->getString("symbol")->str();
  if(auto *global=module.getGlobalVariable(source,true))
   if(auto storage=nativeStorage(*global))for(auto &field:*storage)(*table)[field.first]=std::move(field.second);
 }
stage("incoming-and-storage",*componentStageClock());
 std::set<unsigned> tableMethods;
 for(auto &value:tableRows)for(auto &binding:*value.getAsObject()->getArray("bindings"))
  if(auto found=index.find(binding.getAsObject()->getString("function")->str());found!=index.end())tableMethods.insert(found->second);
stage("table-methods",*componentStageClock());
 // A per-view update owns only paths leading to changed members. Stop at
 // data holders, not at an internal function's otherwise patchable entry.
 // Unchanged callees retain the original cross-boundary call.
 std::set<unsigned> needed;
 if(!viewChanges.empty()) {
  std::vector<std::set<unsigned>> holders=incoming;
  for(unsigned holder=0;holder<privateMembers.size();++holder)
   for(auto member:privateMembers[holder])holders[member].insert(holder);
  std::vector<unsigned> pending;
  for(auto &name:viewChanges)if(auto found=index.find(name);found!=index.end())pending.push_back(found->second);
  while(!pending.empty()) {
   auto member=pending.back();pending.pop_back();if(!needed.insert(member).second)continue;
   pending.insert(pending.end(),holders[member].begin(),holders[member].end());
  }
  for(auto member:needed)for(auto holder:incoming[member])
   if(needed.count(holder))privateMembers[holder].insert(member);
 }
stage("needed-set",*componentStageClock());
 std::vector<bool> patchableFunctions(nodes.size());
 std::set<unsigned> seeds;
 for(unsigned id=0;id<nodes.size();++id) {
  bool patchable=nodes[id].body&&!nodes[id].definitions.empty(),hasEntry=false;
  for(auto &symbol:nodes[id].definitions) {
   bool textAvailable=kindOf(symbol)=="ftrace"||kindOf(symbol)=="reserved_instruction"||kindOf(symbol)=="native_instruction"||kindOf(symbol)=="call_sites";
   // A syscall-table binding does not patch ordinary direct callers or
   // another callback table. Those callers still own their private copies.
   patchable&=textAvailable;
   hasEntry|=textAvailable||(taskView&&kindOf(symbol)=="syscall");
  }
  patchableFunctions[id]=patchable;
  if(nodes[id].body) {
   if(viewChanges.empty() ? hasEntry||(incoming[id].empty()&&!tableMethods.count(id))||assemblyReferences.count(nodes[id].name) :
      needed.count(id)&&((incoming[id].empty()&&!tableMethods.count(id))||assemblyReferences.count(nodes[id].name)))
    seeds.insert(id);
   if(!patchable&&!nodes[id].boot)
    for(auto caller:incoming[id])if(!nodes[caller].boot)privateMembers[caller].insert(id);
  } else if(!nodes[id].boot&&!nodes[id].definitions.empty()&&!privateMembers[id].empty()&&
            (viewChanges.empty()||needed.count(id))) {
   // A missing native holder constrains its own component, not its peers.
   seeds.insert(id);
  }
 }
stage("seeds",*componentStageClock());
 // Retain group roots, not every overlapping transitive closure at once.
 // Global reachability suffices to find disconnected private cycles below.
 std::map<unsigned,std::vector<unsigned>> groups;
 std::set<unsigned> covered;
 auto attach=[&](unsigned group,std::vector<unsigned> pending) {
  auto &starts=groups[group];starts.insert(starts.end(),pending.begin(),pending.end());
  while(!pending.empty()) {
   unsigned id=pending.back();pending.pop_back();
   if(!covered.insert(id).second)continue;
   pending.insert(pending.end(),privateMembers[id].begin(),privateMembers[id].end());
  }
 };
 for(auto seed:seeds)attach(seed,{seed});
stage("attach-seeds",*componentStageClock());
 // Unpatchable callbacks live in their storage holder, while each direct
 // caller still owns its private copy. Publish each original field once.
 std::map<unsigned,const json::Object *> tableGroups;
 std::map<unsigned,std::set<unsigned>> tableEntries;
 unsigned nextGroup=nodes.size();
 for(auto &value:tableRows) {
  const auto &table=*value.getAsObject();std::vector<unsigned> methods;
  for(auto &binding:*table.getArray("bindings"))if(auto found=index.find(binding.getAsObject()->getString("function")->str());
    found!=index.end()&&nodes[found->second].body&&
    (viewChanges.empty()?!patchableFunctions[found->second]:needed.count(found->second)))methods.push_back(found->second);
  if(methods.empty())continue;
  unsigned group=nextGroup++;tableGroups[group]=&table;
  tableEntries[group].insert(methods.begin(),methods.end());attach(group,std::move(methods));
 }
stage("attach-tables",*componentStageClock());
 // Retain disconnected private cycles as explicit native exceptions.
 for(unsigned id=0;id<nodes.size();++id)if(nodes[id].body&&!covered.count(id)&&(viewChanges.empty()||needed.count(id)))attach(id,{id});
 stage("groups",*componentStageClock());
 // Summarize each original body once. Overlapping closures reuse its
 // direct-call edges and instruction counts instead of rescanning the IR.
 struct Calls {std::set<std::string> targets;unsigned indirect=0,assembly=0;};
 std::vector<Calls> calls(nodes.size());
 if(bodyFacts) {
  for(unsigned id=0;id<nodes.size();++id)if(nodes[id].body) {
   auto &facts=bodyFacts->at(nodes[id].name);
   calls[id]={facts.calls,facts.indirect,facts.assembly};
  }
 } else for(unsigned id=0;id<nodes.size();++id)if(nodes[id].body)
  for(auto &instruction:instructions(*module.getFunction(nodes[id].name)))if(auto *call=dyn_cast<CallBase>(&instruction)) {
   auto &facts=calls[id];
   if(call->isInlineAsm()){++facts.assembly;continue;}
   auto *target=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
   if(!target){++facts.indirect;continue;}
   if(!target->isIntrinsic())facts.targets.insert(target->getName().str());
  }
 // Which tables name a given function in a binding, built once: each
 // component otherwise scans every table's every binding. Built before the
 // pool, read-only inside it.
 std::map<std::string,std::set<const json::Object *>> tablesNaming;
 for(auto &value:tableRows) {
  const auto &table=*value.getAsObject();
  for(auto &binding:*table.getArray("bindings"))
   if(auto name=binding.getAsObject()->getString("function"))
    tablesNaming[name->str()].insert(&table);
 }
 stage("body-summary",*componentStageClock());
 // One holder's component, from read-only state only, so holders build in
 // parallel: nothing below mutates the module, the nodes or the tables.
 struct Built { std::optional<json::Object> component;
  std::optional<json::Object> observed;
  std::set<std::string> observedMembers,observedEntries,observedSources;
  bool observedFileOperations=false; };
 auto build=[&](unsigned group, const std::vector<unsigned> &stored)->Built {
  Built result;
  std::set<unsigned> ids;
  auto pending=stored;
  while(!pending.empty()) {
   unsigned id=pending.back();pending.pop_back();
   if(!ids.insert(id).second)continue;
   pending.insert(pending.end(),privateMembers[id].begin(),privateMembers[id].end());
  }
  std::set<std::string> members,sourceMembers,entryNames,imports,unbound,nativeHolders,incompleteMembers;
  const json::Object *ownedTable=tableGroups.count(group)?tableGroups[group]:nullptr;
  bool missing=!assemblyComplete,boot=ownedTable?true:nodes[group].boot;unsigned indirect=0,assembly=0;
  for(auto id:ids) {
   sourceMembers.insert(nodes[id].name);
   if(nodes[id].missing){missing=true;incompleteMembers.insert(nodes[id].name);}
   if(!nodes[id].body){if(id==group&&!nodes[id].boot)nativeHolders.insert(nodes[id].definitions.begin(),nodes[id].definitions.end());continue;}
   members.insert(nodes[id].name);boot&=nodes[id].boot;
  }
  for(auto id:ids)if(nodes[id].body) {
   auto *function=module.getFunction(nodes[id].name);
   bool entry=ownedTable?tableEntries[group].count(id):id==group;
   if(entry&&!nodes[id].boot) {
    entryNames.insert(nodes[id].name);
    if(!ownedTable) {
     if(nodes[id].definitions.empty())unbound.insert(nodes[id].name);
     for(auto &symbol:nodes[id].definitions)
      if(kindOf(symbol)!="ftrace"&&kindOf(symbol)!="reserved_instruction"&&kindOf(symbol)!="native_instruction"&&kindOf(symbol)!="call_sites"&&
         !(taskView&&kindOf(symbol)=="syscall"))unbound.insert(symbol);
    }
   }
   indirect+=calls[id].indirect;assembly+=calls[id].assembly;
   for(auto &target:calls[id].targets) {
    auto next=index.find(target);
    if(next==index.end()||!ids.count(next->second))imports.insert(target);
   }
  }
  // A native-only inline holder is still a member and an entry obligation.
  // Keeping it in the object contract makes incomplete BPF packaging fail
  // instead of silently switching only the available copies.
  for(auto &holder:nativeHolders) {
   members.insert(holder);entryNames.insert(holder);
   if(kindOf(holder)!="ftrace"&&kindOf(holder)!="reserved_instruction"&&kindOf(holder)!="native_instruction"&&kindOf(holder)!="call_sites"&&
      !(taskView&&kindOf(holder)=="syscall"))unbound.insert(holder);
  }
  if(members.empty())return {};
  std::string rootName=ownedTable?ownedTable->getString("symbol")->str():
   nodes[group].body?nodes[group].name:*nodes[group].definitions.begin();
  std::string name=(ownedTable?"operations:":"function:")+rootName;
  json::Array tables,bindings,tableRefusals,entryBindings,callableBindings;
  // Only the tables that can matter to THIS component are visited: the one it
  // owns, or the ones whose bindings name its root. Walking tableRows and
  // skipping inside still cost the full 39,036 iterations per component,
  // which is what kept this stage at 464s with 24 workers.
  std::vector<const json::Object *> candidateTables;
  if(ownedTable) candidateTables.push_back(ownedTable);
  else if(auto named=tablesNaming.find(rootName);named!=tablesNaming.end())
   candidateTables.assign(named->second.begin(),named->second.end());
  for(auto *candidate:candidateTables) {
   const auto &table=*candidate;json::Array selected;
   auto owns=[&](StringRef method) {
    if(!entryNames.count(method.str()))return false;
    if(ownedTable)return true;
    auto source=index.find(method.str());
    return method==rootName&&source!=index.end()&&patchableFunctions[source->second];
   };
   for(auto &binding:*table.getArray("bindings"))
    if(owns(*binding.getAsObject()->getString("function")))selected.push_back(binding);
   bool relevant=false;
   for(auto &method:*table.getArray("methods"))relevant|=owns(*method.getAsString());
   if(!relevant)continue;
   if(!table.getBoolean("eligible").value_or(false)||!table.getBoolean("bindings_complete").value_or(false)) {
    json::Object refusal{{"symbol",table.getString("symbol")->str()},
     {"barriers",json::Array(*table.getArray("barriers"))},{"bindings_complete",table.getBoolean("bindings_complete").value_or(false)}};
    if(bodyFacts)refusal["address_uses_analyzed"]=false;
    tableRefusals.push_back(std::move(refusal));
    // These barriers govern optional table copying. Per-view publication
    // preserves the original storage address and still compiles its methods.
    if(!table.getBoolean("bindings_complete").value_or(false))continue;
   }
   auto symbol=table.getString("native_symbol").value_or(*table.getString("symbol"));
   json::Object storage{{"symbol",symbol.str()},{"type",table.getString("type")->str()},{"path",""}};
   if(table.getString("native_section")) {
    storage["marker"]=table.getString("symbol")->str();
    storage["native_section"]=table.getString("native_section")->str();
    storage["native_offset"]=*table.getInteger("native_offset");
   }
   tables.push_back(json::Object(storage));
   for(auto &binding:selected) {
    auto row=*binding.getAsObject();row["table"]=symbol.str();
    for(auto key:{"marker","native_section","native_offset"})
     if(auto *value=storage.get(key))row[key]=*value;
    auto method=row.getString("function")->str();entryNames.insert(method);
    // A table dispatches to a callable program without requiring an
    // independent native text patch for that method.
    unbound.erase(method);
    if(auto source=index.find(method);source!=index.end())
     for(auto &target:nodes[source->second].definitions)unbound.erase(target);
    bindings.push_back(std::move(row));
   }
  }
  for(auto id:ids)if(nodes[id].body&&entryNames.count(nodes[id].name))
   for(auto &target:nodes[id].definitions) {
    // Callable identity is independent of whether its native body has a
    // text entry. Table-only methods still need their real BTF prototypes.
    callableBindings.push_back(json::Object{{"function",nodes[id].name},{"target",target}});
    if(!ownedTable&&(kindOf(target)=="ftrace"||kindOf(target)=="reserved_instruction"||kindOf(target)=="native_instruction"||kindOf(target)=="call_sites"||
       (taskView&&kindOf(target)=="syscall")))
     entryBindings.push_back(json::Object{{"function",nodes[id].name},{"target",target}});
   }
  if(ownedTable)for(auto &entry:entryNames) {
   bool bound=false;for(auto &binding:bindings)bound|=binding.getAsObject()->getString("function")==entry;
   if(!bound)unbound.insert(entry);
  }
  bool replaceable=!boot&&unbound.empty()&&nativeHolders.empty()&&!entryNames.empty();
  if(observe) {
   json::Object summary{{"id",name},{"kind",ownedTable?"operations":"function"},
    {"root_function",ownedTable?"":rootName},
    {"members",int64_t(members.size())},{"private_members",int64_t(members.size()-(!ownedTable&&members.count(rootName)?1:0))},
    {"entry_points",int64_t(entryNames.size())},{"entry_bindings",int64_t(entryBindings.size())},
    {"operations_tables",int64_t(tables.size())},{"imports",int64_t(imports.size())},
    {"native_only_holders",int64_t(nativeHolders.size())},{"unbound_entries",int64_t(unbound.size())},
    {"replaceable",replaceable},{"boot_only",boot},{"inline_ranges_complete",!missing},
    {"open_indirect_calls",int64_t(indirect)}};
   bool fileOperations=false;
   for(auto &table:tables)fileOperations|=table.getAsObject()->getString("type")=="file_operations";
   result.observed=std::move(summary);
   result.observedMembers=members;result.observedEntries=entryNames;
   result.observedSources=sourceMembers;result.observedFileOperations=fileOperations;
  }
  std::set<std::string> privateNames=members;if(!ownedTable)privateNames.erase(rootName);
  json::Object component{{"id",name},{"kind",ownedTable?"operations":"function"},
   {"root_function",rootName},{"private_members",strings(privateNames)},
   {"members",strings(members)},{"source_functions",strings(sourceMembers)},
   {"entry_points",strings(entryNames)},{"entry_bindings",std::move(entryBindings)},
   {"callable_bindings",std::move(callableBindings)},{"imports",strings(imports)},
   {"unbound_entries",strings(unbound)},{"native_only_holders",strings(nativeHolders)},{"boot_only",boot},
   {"inline_ranges_complete",!missing},{"incomplete_inline_members",strings(incompleteMembers)},{"open_indirect_calls",int64_t(indirect)},
   {"assembly_sites",int64_t(assembly)},{"owned_types",json::Array{}},
   {"owned_types_complete",false},{"operations_tables",std::move(tables)},{"bindings",std::move(bindings)},
   {"operations_table_copy_barriers",std::move(tableRefusals)},
   {"replaceable",replaceable}};
  if(ownedTable)component.erase("root_function");
  result.component=std::move(component);
  return result;
 };
 // The image graph above is shared and read-only; each worker fills its own
 // slot and the catalog's own `groups` order reproduces the single-threaded
 // output byte for byte, whatever order the workers finish in. Holding every
 // built component raises peak memory by the catalog's own size, which the
 // control measures beside the wall time; each slot is released as it emits.
 std::vector<unsigned> order;
 for(auto &entry:groups) {
  unsigned group=entry.first;
  bool selected=!selectedRoots;
  if(selectedRoots) {
   if(tableGroups.count(group)) {
    for(auto id:tableEntries[group])
     selected|=nodes[id].body&&!nodes[id].boot&&selectedRoots->count(nodes[id].name);
   } else {
    selected=selectedRoots->count(nodes[group].name);
    if(!nodes[group].body&&!nodes[group].boot)
     for(auto &name:nodes[group].definitions)selected|=selectedRoots->count(name);
   }
  }
  if(selected)order.push_back(group);
 }
 std::vector<Built> built(order.size());
 auto worker=[&](size_t begin,size_t end) {
  for(size_t at=begin;at<end;++at)built[at]=build(order[at],groups[order[at]]);
 };
 {
  size_t jobs=componentJobs(order.size()),count=order.size();
  ebpfos::parallel::report("emit",jobs,count);
  size_t chunk=count?std::max<size_t>(1,(count+jobs-1)/jobs):0;
  std::vector<std::thread> pool;
  for(size_t begin=0;begin<count;begin+=chunk) {
   size_t finish=std::min(count,begin+chunk);
   if(pool.size()+1<jobs)pool.emplace_back(worker,begin,finish);else worker(begin,finish);
  }
  for(auto &thread:pool)thread.join();
 }
 stage("build-pool",*componentStageClock());
 // The observer writes shared files and counters, so it runs here, serially,
 // in the catalog's own order. Timed apart from the build, because this loop
 // is the stage's serial half.
 std::chrono::steady_clock::time_point observeClock=std::chrono::steady_clock::now();
 std::chrono::steady_clock::time_point emitClock=observeClock;
 double observeSeconds=0,emitSeconds=0;
 for(auto &row:built) {
  auto mark=std::chrono::steady_clock::now();
  if(row.observed&&observe) {
   if(!observe(*row.observed,row.observedMembers,row.observedEntries,
               row.observedSources,row.observedFileOperations))
    row.component.reset();
  }
  auto afterObserve=std::chrono::steady_clock::now();
  observeSeconds+=std::chrono::duration<double>(afterObserve-mark).count();
  if(row.component)emit(std::move(*row.component));
  row.component.reset();
  emitSeconds+=std::chrono::duration<double>(std::chrono::steady_clock::now()-afterObserve).count();
 }
 errs()<<"COMPONENT_EMIT observe_seconds="<<observeSeconds<<" emit_seconds="<<emitSeconds<<char(10);
 stage("observe-emit",observeClock);
 std::set<std::string> sourceUnits;
 if(!module.getSourceFileName().empty()&&module.getSourceFileName()!="llvm-link")
  sourceUnits.insert(module.getSourceFileName());
 for(auto *unit:module.debug_compile_units()) {
  auto *file=unit->getFile();if(!file)continue;
  sourceUnits.insert(ebpfos::sourceFilePath(file->getDirectory(),file->getFilename()));
 }
 std::set<std::string> neededNames;
 for(auto id:needed)neededNames.insert(nodes[id].name);
 return json::Object{{"source_units",strings(sourceUnits)},{"needed_members",strings(neededNames)},
  {"binding_scope",taskView||!viewChanges.empty()?"per-view":"global"},{"changed_members",strings(viewChanges)},
  {"component_rule",viewChanges.empty()?"one function with private transitive inline, noinstr and unpatchable members; shared updates republish all holders":"private needed caller paths to existing per-view holders; unchanged callees retain their Native boundary"},
  {"indirect_calls","open; no target-set inference"}};
}
