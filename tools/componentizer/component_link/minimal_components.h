// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <vector>

// The existing reader supplies final native owners and transitive inline
// copies. Attach private copies without merging their holders. Constant
// aggregates and global aliases retain address holders; indirect target sets
// remain open native boundaries.
static llvm::json::Object minimalComponents(llvm::Module &module,
 const llvm::json::Array &functions, const llvm::json::Array &entries,
 const std::set<std::string> &assemblyReferences, bool assemblyComplete) {
 using namespace llvm;
 struct Node { std::string name; bool body=false, boot=false, missing=false;
  std::set<std::string> copies, definitions; };
 std::vector<Node> nodes;
 std::map<std::string,unsigned> index;
 std::map<std::string,std::set<unsigned>> owners;
 std::map<std::string,std::string> kinds;
 for (auto &value:entries) if (auto *entry=value.getAsObject())
  kinds[entry->getString("symbol").value_or("").str()]=entry->getString("entry_kind").value_or("").str();
 auto names=[](const json::Object &object,StringRef key) {
  std::set<std::string> result;
  if(auto *values=object.getArray(key))for(auto &value:*values)
   if(auto name=value.getAsString())result.insert(name->str());
  return result;
 };
 for(auto &value:functions) {
  const auto &row=*value.getAsObject();std::string name=row.getString("function")->str();
  auto *function=module.getFunction(name);
  Node node{name,function&&!function->isDeclaration()};
  // Missing debug identity must not conflate all anonymous declarations.
  if(!row.getString("file").value_or("").empty() && row.getInteger("line").value_or(0)) {
   node.copies=names(row,"native_copies");node.definitions=names(row,"native_definitions");
  }
  node.boot=!node.copies.empty();
  for(auto &copy:node.copies)if(kinds[copy]!="discarded_text")node.boot=false;
  node.missing=row.getInteger("unresolved_native_ranges").value_or(0) ||
   row.getInteger("unresolved_inline_records").value_or(0);
  unsigned id=nodes.size();index.emplace(name,id);
  for(auto &symbol:node.definitions)owners[symbol].insert(id);
  nodes.push_back(std::move(node));
 }
 // Edges point from a holder to its private source members. Sharing a
 // member never makes the holders members of one another.
 std::vector<std::set<unsigned>> privateMembers(nodes.size());
 for(unsigned id=0;id<nodes.size();++id)for(auto &copy:nodes[id].copies)
  if(kinds[copy]!="discarded_text")for(auto owner:owners[copy])
   if(owner!=id)privateMembers[owner].insert(id);
 std::vector<std::set<unsigned>> incoming(nodes.size());
 for(auto &function:module)if(!function.isDeclaration()) {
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
      if(global->getName()=="llvm.used"||global->getName()=="llvm.compiler.used")continue;
     pending.push_back(user);
    }
   }
  }
 }
 std::set<unsigned> seeds;
 for(unsigned id=0;id<nodes.size();++id) {
  bool patchable=nodes[id].body&&!nodes[id].definitions.empty(),hasEntry=false;
  for(auto &symbol:nodes[id].definitions) {
   bool available=kinds[symbol]=="ftrace"||kinds[symbol]=="reserved_instruction";
   patchable&=available;hasEntry|=available;
  }
  if(nodes[id].body) {
   if(hasEntry||incoming[id].empty()||assemblyReferences.count(nodes[id].name))
    seeds.insert(id);
   if(!patchable&&!nodes[id].boot)
    for(auto caller:incoming[id])if(!nodes[caller].boot)privateMembers[caller].insert(id);
  } else if(!nodes[id].boot&&!nodes[id].definitions.empty()&&!privateMembers[id].empty()) {
   // A missing native holder constrains its own component, not its peers.
   seeds.insert(id);
  }
 }
 std::map<unsigned,std::set<unsigned>> groups;
 std::set<unsigned> covered;
 auto attach=[&](unsigned seed) {
  auto &ids=groups[seed];std::vector<unsigned> pending{seed};
  while(!pending.empty()) {
   unsigned id=pending.back();pending.pop_back();
   if(!ids.insert(id).second)continue;
   covered.insert(id);
   pending.insert(pending.end(),privateMembers[id].begin(),privateMembers[id].end());
  }
 };
 for(auto seed:seeds)attach(seed);
 // Retain disconnected private cycles as explicit native exceptions.
 for(unsigned id=0;id<nodes.size();++id)if(nodes[id].body&&!covered.count(id))attach(id);
 auto tableAnalysis=Tables(module).run({});
 const auto &tableRows=*tableAnalysis.getAsObject()->getArray("tables");
 json::Array components,assignments;
 for(auto &[group,ids]:groups) {
  std::set<std::string> members,sourceMembers,entryNames,imports,unbound,nativeHolders;
  bool missing=!assemblyComplete,boot=nodes[group].boot;unsigned indirect=0,assembly=0;
  for(auto id:ids) {
   sourceMembers.insert(nodes[id].name);missing|=nodes[id].missing;
   if(!nodes[id].body){if(id==group&&!nodes[id].boot)nativeHolders.insert(nodes[id].definitions.begin(),nodes[id].definitions.end());continue;}
   members.insert(nodes[id].name);boot&=nodes[id].boot;
  }
  for(auto id:ids)if(nodes[id].body) {
   auto *function=module.getFunction(nodes[id].name);
   bool entry=id==group;
   if(entry&&!nodes[id].boot) {
    entryNames.insert(nodes[id].name);
    if(nodes[id].definitions.empty())unbound.insert(nodes[id].name);
    for(auto &symbol:nodes[id].definitions)
     if(kinds[symbol]!="ftrace"&&kinds[symbol]!="reserved_instruction")unbound.insert(symbol);
   }
   for(auto &instruction:instructions(*function))if(auto *call=dyn_cast<CallBase>(&instruction)) {
    if(call->isInlineAsm()){++assembly;continue;}
    auto *target=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
    if(!target){++indirect;continue;}
    if(target->isIntrinsic())continue;
    auto next=index.find(target->getName().str());
    if(next==index.end()||!ids.count(next->second))imports.insert(target->getName().str());
   }
  }
  // A native-only inline holder is still a member and an entry obligation.
  // Keeping it in the object contract makes incomplete BPF packaging fail
  // instead of silently switching only the available copies.
  for(auto &holder:nativeHolders) {
   members.insert(holder);entryNames.insert(holder);
   if(kinds[holder]!="ftrace"&&kinds[holder]!="reserved_instruction")unbound.insert(holder);
  }
  if(members.empty())continue;
  std::string rootName=nodes[group].body?nodes[group].name:*nodes[group].definitions.begin();
  std::string name="function:"+rootName;
  std::set<std::string> privateNames=members;privateNames.erase(rootName);
  for(auto &member:members)assignments.push_back(json::Object{{"function",member},{"component",name}});
  json::Array tables,bindings,tableRefusals,entryBindings;
  for(auto id:ids)if(nodes[id].body&&entryNames.count(nodes[id].name))
   for(auto &target:nodes[id].definitions)if(kinds[target]!="discarded_text")
    entryBindings.push_back(json::Object{{"function",nodes[id].name},{"target",target}});
  for(auto &value:tableRows) {
   const auto &table=*value.getAsObject();json::Array selected;
   for(auto &binding:*table.getArray("bindings"))
    if(members.count(binding.getAsObject()->getString("function")->str()))selected.push_back(binding);
   bool relevant=false;
   for(auto &method:*table.getArray("methods"))relevant|=members.count(method.getAsString()->str());
   if(!relevant)continue;
   if(!table.getBoolean("eligible").value_or(false)||!table.getBoolean("bindings_complete").value_or(false)) {
    tableRefusals.push_back(json::Object{{"symbol",table.getString("symbol")->str()},
     {"barriers",json::Array(*table.getArray("barriers"))},{"bindings_complete",table.getBoolean("bindings_complete").value_or(false)}});
    continue;
   }
   auto symbol=table.getString("native_symbol").value_or(*table.getString("symbol"));
   tables.push_back(json::Object{{"symbol",symbol.str()},{"type",table.getString("type")->str()},{"path",""}});
   for(auto &binding:selected) {
    auto row=*binding.getAsObject();row["table"]=symbol.str();bindings.push_back(std::move(row));
   }
  }
  components.push_back(json::Object{{"id",name},{"kind","function"},
   {"root_function",rootName},{"private_members",strings(privateNames)},
   {"members",strings(members)},{"source_functions",strings(sourceMembers)},
   {"entry_points",strings(entryNames)},{"entry_bindings",std::move(entryBindings)},{"imports",strings(imports)},
   {"unbound_entries",strings(unbound)},{"native_only_holders",strings(nativeHolders)},{"boot_only",boot},
   {"inline_ranges_complete",!missing},{"open_indirect_calls",int64_t(indirect)},
   {"assembly_sites",int64_t(assembly)},{"owned_types",json::Array{}},
   {"owned_types_complete",false},{"operations_tables",std::move(tables)},{"bindings",std::move(bindings)},
   {"operations_table_refusals",std::move(tableRefusals)},
   {"replaceable",!boot&&!missing&&unbound.empty()&&nativeHolders.empty()&&!entryNames.empty()}});
 }
 return json::Object{{"components",std::move(components)},{"component_assignments",std::move(assignments)},
  {"component_rule","one function with private transitive inline, noinstr and unpatchable members; shared updates republish all holders"},
  {"indirect_calls","open; no target-set inference"}};
}
