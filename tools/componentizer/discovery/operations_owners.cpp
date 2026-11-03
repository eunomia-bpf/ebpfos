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
#include "llvm/Object/ELFObjectFile.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include "../native_set/native_constant_entry.h"
#include "../native_set/native_table_entry.h"
#include "../plan/asm_object.h"
#include <cctype>
#include <map>
#include <set>
#include <fstream>
#include <sstream>
using namespace llvm;
using Names = std::set<std::string>;
static std::string recordName(StructType *type) {
 if (!type || !type->hasName()) return "";
 StringRef name=type->getName();name.consume_front("struct.");
 auto split=name.rsplit('.');
 if (!split.second.empty() && llvm::all_of(split.second,[](char c){return c>='0' && c<='9';})) name=split.first;
 return name.str();
}
struct Owner {std::string type;Names methods,names;};
using Owners = std::map<std::string,Owner>;
static Owners owners(Module &module) {
 Owners answer;
 for (auto &global:module.globals()) {
  auto *type=dyn_cast<StructType>(global.getValueType());
  auto *record=global.hasInitializer()?dyn_cast<ConstantStruct>(global.getInitializer()):nullptr;
  if (!type || !record) continue;
  Owner owner{recordName(type),{},{global.getName().str()}};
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
static void uses(Function &function,const Owners &tables,Names &found,Names &barriers,std::set<Function *> *callers=nullptr) {
 std::set<Value *> seen;std::vector<Value *> pending{&function};
 while (!pending.empty()) {
  auto *value=pending.back();pending.pop_back();if (!seen.insert(value).second) continue;
  for (auto *user:value->users()) {
   if (auto *global=dyn_cast<GlobalVariable>(user)) {
    if (global->getName()=="llvm.used" || global->getName()=="llvm.compiler.used") continue;
    auto it=tables.find(global->getName().str());
    if (it==tables.end() || !it->second.methods.count(function.getName().str())) barriers.insert("other_global_reference");
    else {found.insert(it->second.names.begin(),it->second.names.end());if (!global->isConstant()) barriers.insert("mutable_owner");}
   } else if (isa<GlobalAlias>(user)) barriers.insert("function_alias");
   else if (auto *call=dyn_cast<CallBase>(user)) {
    bool direct=call->getCalledOperand()->stripPointerCasts()==&function;
    barriers.insert(direct?"direct_call":"function_address_escape");
    if(direct && callers)callers->insert(call->getFunction());
   } else if (isa<ConstantStruct>(user) || isa<ConstantArray>(user)) pending.push_back(cast<Value>(user));
   else if (auto *cast=dyn_cast<ConstantExpr>(user);cast && cast->isCast()) pending.push_back(cast);
   else barriers.insert("function_address_escape");
  }
 }
 if (mentions(function.getParent()->getModuleInlineAsm(),function.getName())) barriers.insert("assembly_symbol_reference");
}
// The native compiler may introduce callers which have no LLVM call edge.
// Read the stock disassembler's decoded instructions, not source templates.
// Resolve decoded transfers by ELF function extents. A displayed nearest
// symbol plus an out-of-range displacement is not a call to that function.
struct NativeCalls {
 bool valid=false;
 std::map<std::string,Names> callers;
 Names addressEscapes;
 struct Extent {uint64_t size=0;Names names;};
 std::map<uint64_t,Extent> functions,alternatives;
 Names at(uint64_t address) {
  auto it=functions.upper_bound(address);
  if(it!=functions.begin()) {--it;if(address-it->first<it->second.size)return it->second.names;}
  auto replacement=alternatives.upper_bound(address);
  if(replacement==alternatives.begin())return {};
  --replacement;return address-replacement->first<replacement->second.size ? replacement->second.names : Names{};
 }
 NativeCalls(const char *path,const object::ObjectFile &image) {
  for(auto symbol:image.symbols()) {
   auto section=symbol.getSection();auto name=symbol.getName();auto address=symbol.getAddress();
   if(!section || !name || !address) {if(!section)consumeError(section.takeError());if(!name)consumeError(name.takeError());if(!address)consumeError(address.takeError());return;}
   if(*section==image.section_end() || !(object::ELFSectionRef(**section).getFlags()&ELF::SHF_EXECINSTR))continue;
   unsigned type=object::ELFSymbolRef(symbol).getELFType();uint64_t size=object::ELFSymbolRef(symbol).getSize();
   if((type!=ELF::STT_FUNC && type!=ELF::STT_NOTYPE) || !size || name->empty())continue;
   auto &range=functions[*address];range.size=std::max(range.size,size);range.names.insert(name->str());
  }
  // An alternative body is copied into its original instruction site.
  // It inherits that site's function owner, including nested alternatives.
  auto records=asm_lifter::readSectionRecords(image);bool changed=true;
  while(changed) {
   changed=false;
   for(auto &record:records)if(record.section==".altinstructions" && record.replacementLength) {
    Names owners=at(record.address);if(owners.empty())continue;
    auto &replacement=alternatives[record.target];replacement.size=std::max<uint64_t>(replacement.size,record.replacementLength);
    auto before=replacement.names.size();replacement.names.insert(owners.begin(),owners.end());
    changed|=replacement.names.size()!=before;
   }
  }
  std::ifstream file(path);if(!file || functions.empty())return;
  valid=true;std::string line;unsigned instructions=0;
  while(std::getline(file,line)) {
   if(line.find("(bad)")!=std::string::npos || line.find("<unknown>")!=std::string::npos || line.find(".byte")!=std::string::npos)valid=false;
   auto colon=line.find(':');if(colon==std::string::npos)continue;
   StringRef address(line.data(),colon);address=address.trim();uint64_t pc;
   if(address.empty() || address.getAsInteger(16,pc))continue;
   std::istringstream instruction(line.substr(colon+1));std::string word;bool branch=false;
   while(instruction>>word) {
    if(StringRef(word).starts_with("call") || word=="lcall" || StringRef(word).starts_with("j") ||
       StringRef(word).starts_with("loop") || word=="xbegin") {branch=true;break;}
    if(word=="bnd" || word=="notrack" || word=="data16" || word=="addr32" || word=="addr16" || word=="rep" || word=="repz" || word=="repnz" || word=="repe" || word=="repne" || word=="cs" || word=="ds" || word=="es" || word=="ss" || word=="fs" || word=="gs" || StringRef(word).starts_with("rex"))continue;
    break;
   }
   ++instructions;
   if(!branch) {
    // objdump resolves RIP-relative operands after '#'; absolute code
    // addresses appear as immediates. Neither is an LLVM use when assembly
    // materializes the address. A native entry address can then escape.
    auto escaped=[&](StringRef value) {
     value=value.trim();value.consume_front("0x");uint64_t destination;
     auto end=value.find_first_not_of("0123456789abcdefABCDEF");
     if(end!=StringRef::npos)value=value.take_front(end);
     if(value.empty() || value.getAsInteger(16,destination))return;
     auto target=functions.find(destination);
     if(target!=functions.end())addressEscapes.insert(target->second.names.begin(),target->second.names.end());
    };
    auto comment=line.find('#',colon);if(comment!=std::string::npos)escaped(StringRef(line).drop_front(comment+1));
    size_t immediate=colon;
    while((immediate=line.find("$0x",immediate))!=std::string::npos) {escaped(StringRef(line).drop_front(immediate+3));immediate+=3;}
    continue;
   }
   if(!(instruction>>word))continue;
   uint64_t destination;StringRef operand(word);operand.consume_front("0x");
   if(operand.empty() || operand.getAsInteger(16,destination))continue;
   Names targets=at(destination);if(targets.empty())continue;
   Names sources=at(pc);if(sources.empty())sources.insert("<unowned native code>");
   for(auto &target:targets)for(auto &source:sources)if(target!=source)callers[target].insert(source);
  }
  valid=valid && !file.bad() && instructions;
 }
};
// All incoming entries must remain within this immutable table's owner
// graph in both IRs and the native image. A private recursive component can
// close; an exported entry, another owner or an escaped address cannot.
enum class CallerScope {Owned,Contradicted,Unresolved};
static CallerScope callersOwned(Function &root,const Owners &tables,const std::string &owner,NativeCalls *machine=nullptr) {
 std::set<Function *> seen;std::vector<Function *> pending{&root};bool unresolved=false;
 while(!pending.empty()) {
  auto *function=pending.back();pending.pop_back();
  if(!seen.insert(function).second)continue;
  if(!function->hasLocalLinkage() || function->isDeclaration())return CallerScope::Contradicted;
  Names found,barriers;std::set<Function *> callers;
  uses(*function,tables,found,barriers,&callers);
  for(auto &table:found)if(table!=owner)return CallerScope::Contradicted;
  for(auto &barrier:barriers)if(barrier!="direct_call")return CallerScope::Contradicted;
  if(machine) {
   if(!machine->valid)return CallerScope::Contradicted;
   if(machine->addressEscapes.count(function->getName().str()))return CallerScope::Contradicted;
   for(auto &name:machine->callers[function->getName().str()]) {
    if(name=="<unowned native code>") {unresolved=true;continue;}
    auto *caller=function->getParent()->getFunction(name);if(!caller)return CallerScope::Contradicted;
    callers.insert(caller);
   }
  }
  pending.insert(pending.end(),callers.begin(),callers.end());
 }
 return unresolved ? CallerScope::Unresolved : CallerScope::Owned;
}
int main(int argc,char **argv) {
 if (argc<4) {errs()<<"usage: operations-owners ORIGINAL.bc OPTIMIZED.bc VMLINUX [--native-calls DISASSEMBLY] [TABLE_TYPE ...]\n";return 2;}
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
 // Source and native names can denote the same exported allocation. Keep
 // every source owner when several names really share that allocation;
 // alias resolution must not erase a second owner or a caller barrier.
 std::map<std::string,Names> corresponding;
 for(auto &[name,owner]:first)
  if(auto *source=original->getGlobalVariable(name,true))
   if(auto *bound=ebpfos::native_set::nativeTableDefinition(*source,*optimized))
    corresponding[bound->getName().str()].insert(name);
 for(auto &[name,names]:corresponding)
  if(auto it=last.find(name);it!=last.end())it->second.names=names;
 Names requested;std::unique_ptr<NativeCalls> machine;
 for(int i=4;i<argc;++i) {
  if(StringRef(argv[i])=="--native-calls" && i+1<argc)machine=std::make_unique<NativeCalls>(argv[++i],*binary->getBinary());
  else requested.insert(argv[i]);
 }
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
   if(machine && (barriers.empty() || barriers==Names{"direct_call"})) {
    auto source=callersOwned(*function,first,table);
    auto nativeCallers=callersOwned(*native,last,table,machine.get());
    if(source==CallerScope::Owned && nativeCallers==CallerScope::Owned)barriers.erase("direct_call");
    else if(barriers.empty() && (source==CallerScope::Contradicted || nativeCallers==CallerScope::Contradicted))
     barriers.insert("native_caller_not_owned");
    // Unclassified auxiliary text cannot justify a new direct-call allowance.
    // Existing IR-only eligibility is retained unless native code contradicts it.
   }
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
