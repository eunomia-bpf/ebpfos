// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <numeric>
#include <vector>

// The existing reader supplies final native owners and transitive inline
// copies. Partition them once; indirect calls remain open native boundaries.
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
 std::vector<unsigned> parent(nodes.size());std::iota(parent.begin(),parent.end(),0);
 auto root=[&](unsigned id) {while(parent[id]!=id){parent[id]=parent[parent[id]];id=parent[id];}return id;};
 auto join=[&](unsigned a,unsigned b) {a=root(a);b=root(b);if(a!=b)parent[std::max(a,b)]=std::min(a,b);};
 // A native holder and every source body copied into it are one version.
 // Freed init copies do not constrain a post-boot replacement.
 for(unsigned id=0;id<nodes.size();++id)for(auto &copy:nodes[id].copies)
  if(kinds[copy]!="discarded_text")for(auto owner:owners[copy])join(id,owner);
 std::vector<std::set<unsigned>> incoming(nodes.size());
 for(auto &function:module)if(!function.isDeclaration()) {
  auto found=index.find(function.getName().str());if(found==index.end())continue;
  for(auto &instruction:instructions(function))if(auto *call=dyn_cast<CallBase>(&instruction)) {
   if(call->isInlineAsm())continue;
   auto *target=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
   if(!target||target->isDeclaration())continue;
   auto next=index.find(target->getName().str());if(next==index.end())continue;
   incoming[next->second].insert(found->second);
  }
 }
 for(unsigned id=0;id<nodes.size();++id)if(nodes[id].body&&!nodes[id].boot) {
  bool patchable=!nodes[id].definitions.empty();
  for(auto &symbol:nodes[id].definitions)
   patchable&=kinds[symbol]=="ftrace"||kinds[symbol]=="reserved_instruction";
  if(!patchable)for(auto caller:incoming[id])if(!nodes[caller].boot)join(id,caller);
 }
 std::map<unsigned,std::set<unsigned>> groups;
 for(unsigned id=0;id<nodes.size();++id)groups[root(id)].insert(id);
 json::Array components,assignments;
 for(auto &[group,ids]:groups) {
  std::set<std::string> members,sourceMembers,entryNames,imports,unbound,nativeHolders;
  bool missing=!assemblyComplete,boot=true;unsigned indirect=0,assembly=0;
  for(auto id:ids) {
   sourceMembers.insert(nodes[id].name);missing|=nodes[id].missing;
   if(!nodes[id].body){if(!nodes[id].boot)nativeHolders.insert(nodes[id].definitions.begin(),nodes[id].definitions.end());continue;}
   members.insert(nodes[id].name);boot&=nodes[id].boot;
  }
  if(members.empty())continue; // Native-only DWARF declarations are not BPF bodies.
  for(auto id:ids)if(nodes[id].body) {
   auto *function=module.getFunction(nodes[id].name);
   bool entry=incoming[id].empty()||function->hasAddressTaken()||assemblyReferences.count(nodes[id].name);
   for(auto caller:incoming[id])entry|=root(caller)!=group;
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
    if(next==index.end()||root(next->second)!=group)imports.insert(target->getName().str());
   }
  }
  // A native-only inline holder is still a member and an entry obligation.
  // Keeping it in the object contract makes incomplete BPF packaging fail
  // instead of silently switching only the available copies.
  for(auto &holder:nativeHolders) {
   members.insert(holder);entryNames.insert(holder);
   if(kinds[holder]!="ftrace"&&kinds[holder]!="reserved_instruction")unbound.insert(holder);
  }
  std::string name="function:"+*members.begin();
  for(auto &member:members)assignments.push_back(json::Object{{"function",member},{"component",name}});
  components.push_back(json::Object{{"id",name},{"kind","function"},
   {"members",strings(members)},{"source_functions",strings(sourceMembers)},
   {"entry_points",strings(entryNames)},{"imports",strings(imports)},
   {"unbound_entries",strings(unbound)},{"native_only_holders",strings(nativeHolders)},{"boot_only",boot},
   {"inline_ranges_complete",!missing},{"open_indirect_calls",int64_t(indirect)},
   {"assembly_sites",int64_t(assembly)},{"owned_types",json::Array{}},
   {"owned_types_complete",false},{"operations_tables",json::Array{}},{"bindings",json::Array{}},
   {"replaceable",!boot&&!missing&&unbound.empty()&&nativeHolders.empty()&&!entryNames.empty()}});
 }
 return json::Object{{"components",std::move(components)},{"component_assignments",std::move(assignments)},
  {"component_rule","one function, joined transitively with inline holders and callers of unpatchable entries"},
  {"indirect_calls","open; no target-set inference"}};
}
