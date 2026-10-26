// SPDX-License-Identifier: GPL-2.0-only
// Shared immutable table objects keep their address. Entry binding is local
// to that object only when no other owner or caller can reach the function.
#include "llvm/IR/Constants.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Object/ObjectFile.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include "native_set/native_constant_entry.h"
#include "native_set/native_table_entry.h"
#include <cctype>
#include <map>
#include <set>
using namespace llvm;
using Names = std::set<std::string>;
static std::string recordName(StructType *type) {
 if (!type || !type->hasName()) return "";
 StringRef name=type->getName();name.consume_front("struct.");
 auto split=name.rsplit('.');
 if (!split.second.empty() && llvm::all_of(split.second,[](char c){return c>='0' && c<='9';})) name=split.first;
 return name.str();
}
struct Owner {std::string type;Names methods;};
using Owners = std::map<std::string,Owner>;
static Owners owners(Module &module) {
 Owners answer;
 for (auto &global:module.globals()) {
  auto *type=dyn_cast<StructType>(global.getValueType());
  auto *record=global.hasInitializer()?dyn_cast<ConstantStruct>(global.getInitializer()):nullptr;
  if (!type || !record) continue;
  Owner owner{recordName(type),{}};
  for (auto &field:record->operands())
   if (auto *function=dyn_cast<Function>(field->stripPointerCastsAndAliases())) owner.methods.insert(function->getName().str());
  if (!owner.methods.empty()) answer.emplace(global.getName().str(),std::move(owner));
 }
 return answer;
}
static bool mentions(StringRef text,StringRef name) {
 auto word=[](char c){return std::isalnum(static_cast<unsigned char>(c)) || c=='_' || c=='.' || c=='$';};
 size_t offset=0;
 while ((offset=text.find(name,offset))!=StringRef::npos) {
  auto end=offset+name.size();
  if ((!offset || !word(text[offset-1])) && (end==text.size() || !word(text[end]))) return true;
  offset=end;
 }
 return false;
}
static void uses(Function &function,const Owners &tables,Names &found,Names &barriers) {
 std::set<Value *> seen;std::vector<Value *> pending{&function};
 while (!pending.empty()) {
  auto *value=pending.back();pending.pop_back();if (!seen.insert(value).second) continue;
  for (auto *user:value->users()) {
   if (auto *global=dyn_cast<GlobalVariable>(user)) {
    if (global->getName()=="llvm.used" || global->getName()=="llvm.compiler.used") continue;
    auto it=tables.find(global->getName().str());
    if (it==tables.end() || !it->second.methods.count(function.getName().str())) barriers.insert("other_global_reference");
    else {found.insert(it->first);if (!global->isConstant()) barriers.insert("mutable_owner");}
   } else if (isa<GlobalAlias>(user)) barriers.insert("function_alias");
   else if (auto *call=dyn_cast<CallBase>(user)) {
    barriers.insert(call->getCalledOperand()->stripPointerCasts()==&function?"direct_call":"function_address_escape");
   } else if (isa<ConstantStruct>(user) || isa<ConstantArray>(user)) pending.push_back(cast<Value>(user));
   else if (auto *cast=dyn_cast<ConstantExpr>(user);cast && cast->isCast()) pending.push_back(cast);
   else barriers.insert("function_address_escape");
  }
 }
 if (mentions(function.getParent()->getModuleInlineAsm(),function.getName())) barriers.insert("assembly_symbol_reference");
}
int main(int argc,char **argv) {
 if (argc<4) {errs()<<"usage: operations-owners ORIGINAL.bc OPTIMIZED.bc VMLINUX [TABLE_TYPE ...]\n";return 2;}
 LLVMContext a;SMDiagnostic diagnostic;
 auto original=parseIRFile(argv[1],diagnostic,a),optimized=parseIRFile(argv[2],diagnostic,a);
 if (!original || !optimized) {diagnostic.print(argv[0],errs());return 2;}
 auto binary=object::ObjectFile::createObjectFile(argv[3]);
 if (!binary) {errs()<<toString(binary.takeError())<<'\n';return 2;}
 std::map<std::string,uint64_t> addresses;std::map<uint64_t,Names> aliases;
 for (auto symbol:binary->getBinary()->symbols()) {
  auto kind=symbol.getType();if (!kind) {consumeError(kind.takeError());continue;}
  if (*kind!=object::SymbolRef::ST_Function) continue;
  auto name=symbol.getName();auto address=symbol.getAddress();
  if (!name || !address) {if (!name) consumeError(name.takeError());if (!address) consumeError(address.takeError());continue;}
  addresses[name->str()]=*address;aliases[*address].insert(name->str());
 }
 auto first=owners(*original),last=owners(*optimized);
 Names requested;for (int i=4;i<argc;++i) requested.insert(argv[i]);
 std::map<DISubprogram *,Names> debug;
 for (auto &function:*optimized) if (auto *scope=function.getSubprogram()) debug[scope].insert(function.getName().str());
 Names inlined;
 for (auto &function:*optimized) for (auto &instruction:instructions(function))
  for (auto location=instruction.getDebugLoc().get();location && location->getInlinedAt();location=location->getInlinedAt()) {
   auto *scope=location->getScope()->getSubprogram();
   for (auto &name:debug[scope]) inlined.insert(name);
  }
 json::Array output;
 for (auto &[table,owner]:first) {
  if (!requested.empty() && !requested.count(owner.type)) continue;
  for (auto &name:owner.methods) {
   Names found,after,barriers;
   auto *function=original->getFunction(name),*native=optimized->getFunction(name);
   if (!function || function->isDeclaration()) barriers.insert("source_definition_unavailable");
   else {if (!function->hasLocalLinkage()) barriers.insert("externally_callable");uses(*function,first,found,barriers);}
   if (!native || native->isDeclaration()) barriers.insert("native_definition_unavailable");
   else {uses(*native,last,after,barriers);if (!native->getSubprogram()) barriers.insert("native_inline_scope_unavailable");}
   if (found!=Names{table} || after!=Names{table}) barriers.insert("multiple_or_unresolved_owners");
   if (inlined.count(name)) barriers.insert("inlined_into_callers");
   auto address=addresses.find(name);
   if (address==addresses.end()) barriers.insert("native_symbol_unavailable");
   else if (aliases[address->second]!=Names{name}) barriers.insert("native_address_alias");
   json::Array reasons,all;
   found.insert(after.begin(),after.end());for (auto &item:found) all.push_back(item);
   for (auto &item:barriers) reasons.push_back(item);
   output.push_back(json::Object{{"table",table},{"type",owner.type},{"function",name},
    {"eligible",barriers.empty()},{"source_private",function && function->hasLocalLinkage()},{"source_parameters",function?int64_t(function->arg_size()):int64_t(-1)},{"constant_native_entry",function && ebpfos::native_set::constantNativeEntry(*function,optimized.get())},{"table_native_entry",function && ebpfos::native_set::tableNativeEntry(*function,optimized.get())},{"owners",std::move(all)},{"barriers",std::move(reasons)}});
  }
 }
 outs()<<json::Value(json::Object{{"format",1},{"methods",std::move(output)},
  {"scope","shared object; original table and function addresses stay fixed; complete supplied source/optimized IR and ELF; build correspondence trusted"}})<<'\n';
}
