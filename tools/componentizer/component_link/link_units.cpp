// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Source declarations and their surviving native copies, without BPF admission.
#include "../debug_linkage.h"
#include "../native_import_names.h"
#include "native_entry_slots.h"
#include "../native_set/native_alias.h"
#include "../native_set/native_constant_entry.h"
#include "../native_set/source_static_variables.h"
#include "../plan/asm_module_symbols.h"
#include <llvm/DebugInfo/DWARF/DWARFContext.h>
#include <llvm/DebugInfo/DWARF/DWARFDie.h>
#include <llvm/IR/DebugInfoMetadata.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/Module.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Linker/Linker.h>
#include <llvm/Object/ELFObjectFile.h>
#include <llvm/Object/ObjectFile.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/Path.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/raw_ostream.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Remarks/RemarkParser.h>
#include <llvm/Remarks/Remark.h>
#include <functional>
#include <fstream>
#include <mutex>
#include <asm/unistd.h>
#include <map>
#include <optional>
#include <set>
#include <tuple>
#include <chrono>
#include <sys/resource.h>
using namespace llvm;
using namespace llvm::object;
using namespace ebpfos::component_link;
using SourceIdentity = std::tuple<std::string,unsigned,std::string>;
class Source {
 const SourceIdentity *identity;
 // Interned identities are process-wide and workers only add; the set's
 // insert is not thread-safe, so it takes a lock. Iteration never happens
 // here, so readers only ever see finished nodes.
 static const SourceIdentity *intern(SourceIdentity value) {
  static std::mutex lock;
  static std::set<SourceIdentity> identities;
  std::lock_guard<std::mutex> guard(lock);
  return &*identities.insert(std::move(value)).first;
 }
public:
 Source():identity(intern({"",0,""})) {}
 Source(std::string file,unsigned line,std::string name)
  :identity(intern({std::move(file),line,std::move(name)})) {}
 const SourceIdentity &get() const {return *identity;}
 bool operator<(const Source &other) const {return identity!=other.identity&&get()<other.get();}
 bool operator==(const Source &other) const {return identity==other.identity;}
 bool operator!=(const Source &other) const {return !(*this==other);}
};
// A surviving body belongs to its compilation unit, even when its source
// declaration or inlined member lives in a header. Static spellings alone
// cannot select the configured owner.
// Physical owner identities recur in millions of copy edges. Retain their
// strings once; sets and temporary closures carry only a stable reference.
using OwnerIdentity = std::tuple<std::string, std::string, Source>;
class Owner {
 const OwnerIdentity *identity;
 static const OwnerIdentity *intern(OwnerIdentity value) {
  static std::mutex lock;
  static std::set<OwnerIdentity> identities;
  std::lock_guard<std::mutex> guard(lock);
  return &*identities.insert(std::move(value)).first;
 }
public:
 Owner(std::string symbol,std::string unit,Source source)
  :identity(intern({std::move(symbol),std::move(unit),std::move(source)})) {}
 const OwnerIdentity &get() const {return *identity;}
 bool operator<(const Owner &other) const {return identity!=other.identity&&get()<other.get();}
};
// What the inlining records need of one remark argument, copied out of the YAML parser so a
// slice of the record can be parsed on its own thread.
struct InlineArg {
 std::string value,file;
 unsigned line=0;
 bool hasLoc=false;
};
struct InlineRemark {
 InlineArg callee,caller;
 bool complete=false;
};
struct FunctionBodyFacts {
 std::set<std::string> references,calls;
 std::set<Source> inlineSources;
 unsigned indirect=0,assembly=0;
};
struct FunctionOwners {
 std::string name;
 bool known=false,missing=false;
 std::set<std::string> copies,definitions;
 std::set<Owner> scopedCopies,scopedDefinitions;
};
static Source source(const DISubprogram *scope) {
 if (!scope || !scope->getFile()) return {};
 return {ebpfos::sourceFilePath(scope->getFile()->getDirectory(),scope->getFile()->getFilename()),
  scope->getLine(),scope->getName().str()};
}
static std::string sourceUnitPath(const DISubprogram *scope) {
 auto *unit=scope?scope->getUnit():nullptr;auto *file=unit?unit->getFile():nullptr;
 return file?ebpfos::sourceFilePath(file->getDirectory(),file->getFilename()):std::string{};
}
static Source source(DWARFDie die) {
 // decl_file indexes belong to the declaration's CU, not the inline DIE's
 // CU. Resolve the origin before reading its file table (including LTO CUs).
 std::set<uint64_t> visited;
 while(visited.insert(die.getOffset()).second){
  auto origin=die.getAttributeValueAsReferencedDie(dwarf::DW_AT_abstract_origin);
  if(!origin)origin=die.getAttributeValueAsReferencedDie(dwarf::DW_AT_specification);
  if(!origin)break;
  die=origin;
 }
 const char *name=die.getShortName();
 return {ebpfos::sourceFilePath("",die.getDeclFile(DILineInfoSpecifier::FileLineInfoKind::AbsoluteFilePath)),
  unsigned(die.getDeclLine()),name?name:""};
}
static bool known(const Source &s) {
 return !std::get<0>(s.get()).empty() && std::get<1>(s.get()) && !std::get<2>(s.get()).empty();
}
static json::Array strings(const std::set<std::string> &values) {
 json::Array out;for (auto &value:values)out.push_back(value);return out;
}
static json::Object ownerSource(const Owner &owner) {
 auto &[symbol,unit,key]=owner.get();
 return json::Object{{"native_symbol",symbol},{"unit",unit},{"file",std::get<0>(key.get())},
  {"line",std::get<1>(key.get())},{"source_function",std::get<2>(key.get())}};
}
static json::Array ownerSources(const std::set<Owner> &owners) {
 json::Array out;
 for(auto &owner:owners)out.push_back(ownerSource(owner));
 return out;
}
struct Native {std::string name,section;uint64_t address,size;unsigned binding;};
static bool nativeSymbols(ObjectFile &image,
 std::map<std::string,std::vector<NativeEntryGlobal>> &globals,std::vector<Native> &natives) {
 for(auto &symbol:image.symbols()) {
  auto name=symbol.getName();auto address=symbol.getAddress();auto type=symbol.getType();
  auto section=symbol.getSection();
  if(!name||!address||!type||!section){errs()<<"unreadable ELF symbol\n";return false;}
  if(*section==image.section_end()||!*address)continue;
  auto sectionName=(*section)->getName();if(!sectionName)return false;
  // ELF symbol sizes include cold partitions and aliases, unlike BTF names.
  uint64_t size=ELFSymbolRef(symbol).getSize();
  globals[name->str()].push_back({*address,size});
  if(*type==SymbolRef::ST_Function && (*section)->isText())
   natives.push_back({name->str(),sectionName->str(),*address,size,ELFSymbolRef(symbol).getBinding()});
 }
 return true;
}
static bool nativeRead(ObjectFile &image,uint64_t address,void *out,uint64_t size,NativeEntryRegion region) {
 for(auto &section:image.sections()) {
  if(section.isText()!=(region==NativeEntryRegion::Text))continue;
  uint64_t begin=section.getAddress(),length=section.getSize();
  if(address<begin||address-begin>length||size>length-(address-begin))continue;
  auto contents=section.getContents();if(!contents)return false;
  if(out)memcpy(out,contents->data()+(address-begin),size);return true;
 }return false;
}
#define EBPFOS_OPERATIONS_TABLES_LIBRARY
#include "../operations_tables.cpp"
static std::chrono::steady_clock::time_point componentStageTime=std::chrono::steady_clock::now();
static std::chrono::steady_clock::time_point *componentStageClock() { return &componentStageTime; }
static void stage(const char *name,std::chrono::steady_clock::time_point &last) {
 auto now=std::chrono::steady_clock::now();
 // Peak RSS rides with every stage, so a timing line always says what the
 // stage cost in memory as well as in time.
 rusage usage{};getrusage(RUSAGE_SELF,&usage);
 errs()<<"COMPONENT_STAGE "<<name<<" seconds="
  <<std::chrono::duration<double>(now-last).count()
  <<" max_rss_kib="<<usage.ru_maxrss<<char(10);
 last=now;
 // COMPONENT_STOP_AFTER=<stage> ends the run after that stage, for a profile of the early stages.
 if(const char *stop=std::getenv("COMPONENT_STOP_AFTER"))if(!strcmp(stop,name))exit(0);
}
#include "minimal_components.h"
// One line per stage on stderr, so a profile says where the wall time went
// rather than only how much there was.
int main(int argc,char **argv) {
 struct ResourceProfile {
  std::chrono::steady_clock::time_point start=std::chrono::steady_clock::now();
  ~ResourceProfile() {
   rusage usage{};getrusage(RUSAGE_SELF,&usage);
   errs()<<"COMPONENT_PROFILE wall_seconds="<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()
    <<" max_rss_kib="<<usage.ru_maxrss
    <<" cpu_seconds="<<(usage.ru_utime.tv_sec+usage.ru_utime.tv_usec/1e6+
                        usage.ru_stime.tv_sec+usage.ru_stime.tv_usec/1e6)
    <<" busy_cores="<<(usage.ru_utime.tv_sec+usage.ru_utime.tv_usec/1e6+usage.ru_stime.tv_sec+usage.ru_stime.tv_usec/1e6)/
        std::max(1e-9,std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count())
    <<" cores="<<std::thread::hardware_concurrency()<<char(10);
  }
 } resourceProfile;
 std::chrono::steady_clock::time_point &stageClock=componentStageTime;
 if(argc<3){errs()<<"usage: link-units SOURCE.bc VMLINUX [INLINE_REMARKS.yaml ...] [--inline-input REMARKS.yaml INPUT.bc ...] [--source-module INPUT.bc ...] [--inline-inputs NATIVE_LINK_JSON] [--entry-image LINKED_AOT_ELF] [--native-symbols CALLABLE_NAMES] [--task-view] [--per-view-change MEMBER ...]\n";return 2;}
 std::vector<std::string> recordPaths,sourceModules;std::string entryImage,nativeSymbolsPath,inlineInputs;
 std::map<std::string,std::vector<std::string>> recordInputs;
 std::map<std::pair<std::string,std::string>,std::set<std::string>> inputPrefixes;
 auto addRecord=[&](const std::string &record) {
  if(std::find(recordPaths.begin(),recordPaths.end(),record)==recordPaths.end())recordPaths.push_back(record);
 };
 auto addInput=[&](const std::string &record,const std::string &input) {
  addRecord(record);auto &inputs=recordInputs[record];
  if(std::find(inputs.begin(),inputs.end(),input)==inputs.end())inputs.push_back(input);
 };
 std::string componentReport,componentSource,componentRoot,componentRootsPath;
 std::set<std::string> componentRoots;
 bool afterInitmem=false,components=false,taskView=false,bothScopes=false;std::set<std::string> viewChanges;
 for(int index=3;index<argc;++index) {
  if(StringRef(argv[index])=="--components") {components=true;continue;}
  if(StringRef(argv[index])=="--both-scopes") {bothScopes=true;components=true;continue;}
  if(StringRef(argv[index])=="--component-report") {
   componentReport=argv[++index];components=true;continue;
  }
  if(StringRef(argv[index])=="--component-source") {
   componentSource=argv[++index];continue;
  }
  if(StringRef(argv[index])=="--component-root") {
   componentRoot=argv[++index];continue;
  }
  if(StringRef(argv[index])=="--component-roots") {
   componentRootsPath=argv[++index];continue;
  }
  if(StringRef(argv[index])=="--inline-inputs") {
   if(index+1>=argc){errs()<<"inline inputs requires the owning native link receipt\n";return 2;}
   inlineInputs=argv[++index];continue;
  }
  if(StringRef(argv[index])=="--native-symbols") {
   if(index+1>=argc){errs()<<"native symbols requires a callable-name file\n";return 2;}
   nativeSymbolsPath=argv[++index];continue;
  }
  if(StringRef(argv[index])=="--entry-image") {
   if(index+1>=argc){errs()<<"entry image requires an ELF path\n";return 2;}
   entryImage=argv[++index];continue;
  }
  if(StringRef(argv[index])=="--task-view") {taskView=true;components=true;continue;}
  if(StringRef(argv[index])=="--source-module") {
   if(index+1>=argc){errs()<<"source module requires an input path\n";return 2;}
   sourceModules.emplace_back(argv[++index]);continue;
  }
  if(StringRef(argv[index])=="--per-view-change") {
   if(index+1>=argc){errs()<<"per-view change requires a source member\n";return 2;}
   components=true;viewChanges.insert(argv[++index]);continue;
  }
  if(StringRef(argv[index])=="--after-initmem") {afterInitmem=true;continue;}
  if(StringRef(argv[index])!="--inline-input") {addRecord(argv[index]);continue;}
  if(index+2>=argc){errs()<<"inline input requires a record and its compiler input\n";return 2;}
  std::string record=argv[++index],input=argv[++index];addInput(record,input);
 }
 std::vector<std::string> inlineGaps;
 std::set<std::pair<std::string,std::string>> retainedPairs,consumedPairs;
 size_t expectedFrontend=0,observedFrontend=0;bool observedLTO=false;
 if(!inlineInputs.empty()) {
  auto bytes=MemoryBuffer::getFile(inlineInputs);
  if(!bytes){errs()<<"cannot read native inline-input receipt\n";return 1;}
  auto parsed=json::parse((*bytes)->getBuffer());
  if(!parsed){errs()<<toString(parsed.takeError())<<'\n';return 1;}
  auto *root=parsed->getAsObject();auto *inputs=root?root->getObject("native_inline_inputs"):nullptr;
  if(!inputs)inlineGaps.push_back("missing_native_inline_inputs");
  else {
   if(inputs->getString("source_archive").value_or("").empty())inlineGaps.push_back("missing_native_source_archive");
   auto addPair=[&](json::Object *record,const std::string &owner,bool frontend) {
    auto input=record?record->getString("input"):std::nullopt;
    auto remarks=record?record->getString("remarks"):std::nullopt;
    auto command=record?record->getString("command"):std::nullopt;
    bool valid=true;
    auto available=[&](auto path){return path&&!path->empty()&&sys::fs::is_regular_file(*path);};
    if(!available(input)){inlineGaps.push_back("missing_optimizer_input:"+owner);valid=false;}
    if(!available(remarks)){inlineGaps.push_back("missing_optimizer_remarks:"+owner);valid=false;}
    if(frontend&&!available(command)){inlineGaps.push_back("missing_producer_command:"+owner);valid=false;}
    if(!valid)return false;
    addInput(remarks->str(),input->str());retainedPairs.emplace(remarks->str(),input->str());
    if(frontend) {
     auto prefix=record->getString("symbol_prefix");
     if(prefix)inputPrefixes[{remarks->str(),input->str()}].insert(prefix->str());
     else inlineGaps.push_back("missing_native_symbol_prefix:"+owner);
    } else inputPrefixes[{remarks->str(),input->str()}].insert("");
    return true;
   };
   auto *frontend=inputs->getArray("frontend");
   if(!frontend||frontend->empty())inlineGaps.push_back("missing_frontend_producer_universe");
   else for(auto &value:*frontend) {
    ++expectedFrontend;auto *record=value.getAsObject();
    auto owner=record?record->getString("object").value_or("unknown-object"):StringRef("unknown-object");
    observedFrontend+=addPair(record,owner.str(),true);
   }
   observedLTO=addPair(inputs->getObject("lto"),"lto",false);
  }
 }
 if(!componentRootsPath.empty()) {
  auto bytes=MemoryBuffer::getFile(componentRootsPath);
  if(!bytes){errs()<<"cannot read component roots\n";return 1;}
  auto parsed=json::parse((*bytes)->getBuffer());
  if(!parsed){errs()<<toString(parsed.takeError())<<'\n';return 1;}
  auto *names=parsed->getAsObject();
  if(!names){errs()<<"component roots must be a source-function object\n";return 1;}
  for(auto &name:*names)componentRoots.insert(name.first.str());
 }
 LLVMContext context;SMDiagnostic diagnostic;
 std::set<std::string> callableNames;
 if(!nativeSymbolsPath.empty()) {
  std::ifstream input(nativeSymbolsPath);
  if(!input){errs()<<"cannot read native callable names\n";return 1;}
  callableNames=ebpfos::readNameList(input);
 }
 auto module=componentReport.empty()?parseIRFile(argv[1],diagnostic,context):getLazyIRFileModule(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 1;}
 // The reader analyzes Source; it never emits this merged IR. Independently
 // compiled kernel/startup units have different native code models. Retain
 // the primary model for analysis while LLVM links bodies, globals,
 // source identities and every other module flag normally.
 for(auto &input:sourceModules) {
  auto additional=parseIRFile(input,diagnostic,context);
  if(!additional){diagnostic.print(argv[0],errs());return 1;}
  // Match the analysis value as well as the merge policy. Different
  // native emitter models do not change this catalog's Source graph.
  if(auto *model=module->getModuleFlag("Code Model"))
   additional->setModuleFlag(Module::Override,"Code Model",model);
  if(Linker(*module).linkInModule(std::move(additional)))return 1;
 }

 // A report reads one bitcode body at a time. Only graph facts, source
 // identities, declarations and constant initializers survive that body.
 std::map<std::string,FunctionBodyFacts> bodyFacts;
 std::set<std::string> addressTaken;
 std::map<std::string,Source> roots;
 std::map<std::string,std::string> rootUnits,localUnits;
 std::set<std::string> privateRoots,externalRoots;
 uint64_t missingLocations=0;
 std::set<const GlobalVariable *> readonlyTables;
 auto tableFacts=Tables(*module).run({},nullptr,false);
 for(auto &value:*tableFacts.getAsObject()->getArray("tables")) {
  auto *global=module->getGlobalVariable(*value.getAsObject()->getString("symbol"),true);
  if(global&&global->isConstant())readonlyTables.insert(global);
 }
 for(auto &function:*module)if(!function.isDeclaration()||function.isMaterializable()) {
  if(auto error=function.materialize()){errs()<<toString(std::move(error));return 1;}
  auto name=function.getName().str();roots[name]=source(function.getSubprogram());
  rootUnits[name]=sourceUnitPath(function.getSubprogram());
  if(function.hasLocalLinkage()||function.isWeakForLinker())privateRoots.insert(name);
  if(function.hasExternalLinkage())externalRoots.insert(name);
  if(function.hasLocalLinkage()||(function.getSubprogram()&&function.getSubprogram()->isLocalToUnit()))localUnits[name]=rootUnits[name];
  auto &facts=bodyFacts[name];
  for(auto &instruction:instructions(function)) {
   if(!isa<DbgInfoIntrinsic>(instruction)) {
    auto *location=instruction.getDebugLoc().get();if(!location)++missingLocations;
    while(location&&location->getInlinedAt()) {
     auto key=source(location->getScope()->getSubprogram());if(known(key))facts.inlineSources.insert(key);
     location=location->getInlinedAt();
    }
   }
   if(auto *call=dyn_cast<CallBase>(&instruction)) {
    if(call->isInlineAsm())++facts.assembly;
    else if(auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases())) {
     if(!callee->isIntrinsic())facts.calls.insert(callee->getName().str());
    } else ++facts.indirect;
   }
   std::vector<const Value *> pending;std::set<const Value *> seen;
   for(auto &operand:instruction.operands())pending.push_back(operand.get());
   // A function named by anything but a call's callee has its address taken.
   // A report drops this body below, so record that here for later entry kinds.
   {
    std::vector<const Value *> taken;std::set<const Value *> visited;
    for(auto &use:instruction.operands()) {
     auto *call=dyn_cast<CallBase>(&instruction);
     if(call&&call->isCallee(&use)&&isa<Function>(use.get()))continue;
     taken.push_back(use.get());
    }
    while(!taken.empty()) {
     auto *value=taken.back();taken.pop_back();if(!visited.insert(value).second)continue;
     if(auto *target=dyn_cast<Function>(value)){addressTaken.insert(target->getName().str());continue;}
     if(isa<GlobalVariable>(value))continue;
     if(auto *constant=dyn_cast<Constant>(value))for(auto &operand:constant->operands())taken.push_back(operand.get());
    }
   }
   while(!pending.empty()) {
    auto *value=pending.back();pending.pop_back();if(!seen.insert(value).second)continue;
    if(auto *target=dyn_cast<Function>(value)){facts.references.insert(target->getName().str());continue;}
    if(auto *global=dyn_cast<GlobalVariable>(value))
     if(readonlyTables.count(global)||global->getName()=="llvm.used"||global->getName()=="llvm.compiler.used")continue;
    if(auto *constant=dyn_cast<Constant>(value))for(auto &operand:constant->operands())pending.push_back(operand.get());
   }
  }
  if(!componentReport.empty())function.deleteBody();
 }

 auto binary=ObjectFile::createObjectFile(argv[2]);
 if(!binary){errs()<<toString(binary.takeError());return 1;}
 ObjectFile &image=*binary->getBinary();
 if(!image.isLittleEndian()||image.getBytesInAddress()!=8){errs()<<"requires a 64-bit little-endian image\n";return 1;}
 auto *elf=dyn_cast<ELFObjectFileBase>(&image);
 if(!elf||elf->getEType()!=ELF::ET_EXEC){errs()<<"requires a linked executable ELF\n";return 1;}
 if(taskView&&elf->getEMachine()!=ELF::EM_X86_64){errs()<<"task views require an x86-64 native image\n";return 1;}
 std::map<std::string,std::vector<NativeEntryGlobal>> globals;
 std::vector<Native> natives;
 if(!nativeSymbols(image,globals,natives))return 1;
 // Source/DWARF and entry placement can belong to two stages of the same
 // AOT cohort. Keep the original source owners while reading real linked sites.
 std::optional<OwningBinary<ObjectFile>> placementBinary;
 ObjectFile *placement=&image;
 std::map<std::string,std::vector<NativeEntryGlobal>> placementGlobals;
 std::vector<Native> placementNatives;
 if(!entryImage.empty()) {
  auto loaded=ObjectFile::createObjectFile(entryImage);
  if(!loaded){errs()<<toString(loaded.takeError());return 1;}
  placementBinary.emplace(std::move(*loaded));placement=placementBinary->getBinary();
  auto *physical=dyn_cast<ELFObjectFileBase>(placement);
  if(!physical||physical->getEType()!=ELF::ET_EXEC||!placement->isLittleEndian()||
     placement->getBytesInAddress()!=8||physical->getEMachine()!=elf->getEMachine()) {
   errs()<<"entry placement requires a matching linked ELF architecture\n";return 1;
  }
  if(!nativeSymbols(*placement,placementGlobals,placementNatives))return 1;
 }
 auto &siteGlobals=entryImage.empty()?globals:placementGlobals;
 auto &siteNatives=entryImage.empty()?natives:placementNatives;
 std::map<std::string,std::map<uint64_t,const Native *>> locations;
 for(auto &native:siteNatives)locations[native.name].emplace(native.address,&native);
 bool freedInitText=false;
 if(afterInitmem) {
  auto begin=siteGlobals.find("__init_begin"),end=siteGlobals.find("__init_end");
  if(begin==siteGlobals.end()||end==siteGlobals.end()||begin->second.size()!=1||end->second.size()!=1||
     end->second[0].address<=begin->second[0].address) {
   errs()<<"post-init source units require the actual freed init-memory bounds\n";return 1;
  }
  for(auto &section:placement->sections()) {
   auto name=section.getName();if(!name)return 1;
   if(*name!=".init.text")continue;
   auto start=section.getAddress(),size=section.getSize();
   if(section.isText()&&start>=begin->second[0].address&&start<end->second[0].address&&
      size<=end->second[0].address-start)freedInitText=true;
  }
 }
 auto read=[&](uint64_t address,void *out,uint64_t size,NativeEntryRegion region) {
  return nativeRead(*placement,address,out,size,region);
 };
 // Task views bind actual native syscall-table roots without requiring a
 // patch instruction. Follow views.c task_view_slot: the BPF management
 // syscall stays Native, and repeated physical targets are not distinct slots.
 // This selects publication bindings after Source compilation, never bodies.
 std::map<uint64_t,unsigned> syscallSlots;
 std::set<uint64_t> ambiguousSyscalls,syscallTargets;
 if(taskView||bothScopes||!componentReport.empty()) {
  auto table=siteGlobals.find("sys_call_table");
  if(table!=siteGlobals.end()&&table->second.size()==1) {
   auto address=table->second[0].address,size=table->second[0].size;
   if(size%sizeof(uint64_t)||!read(address,nullptr,size,NativeEntryRegion::Constant)) {
    errs()<<"invalid native syscall-table extent\n";return 1;
   }
   std::vector<uint64_t> targets(size/sizeof(uint64_t));
   if(size&&!read(address,targets.data(),size,NativeEntryRegion::Constant))return 1;
   for(unsigned slot=0;slot<targets.size();++slot) {
    auto target=targets[slot];syscallTargets.insert(target);
    if(slot==__NR_bpf||!syscallSlots.emplace(target,slot).second)
     ambiguousSyscalls.insert(target);
   }
   for(auto target:ambiguousSyscalls)syscallSlots.erase(target);
  }
 }
 std::set<uint64_t> reservations;
 try{reservations=reservedNativeEntries(siteGlobals,read);}
 catch(const std::exception &e){errs()<<e.what()<<'\n';return 1;}
 std::set<uint64_t> ftrace;
 std::vector<std::pair<uint64_t,uint64_t>> ftraceExtents;
 auto begin=siteGlobals.find("__start_mcount_loc"),end=siteGlobals.find("__stop_mcount_loc");
 if(begin!=siteGlobals.end()&&end!=siteGlobals.end()&&begin->second.size()==1&&end->second.size()==1){
  ftraceExtents.emplace_back(begin->second[0].address,end->second[0].address);
 } else for(auto &section:placement->sections()) {
  auto name=section.getName();if(!name){errs()<<toString(name.takeError());return 1;}
  // Modules retain the stock compiler records without the core linker bounds.
  if(*name=="__mcount_loc")
   ftraceExtents.emplace_back(section.getAddress(),section.getAddress()+section.getSize());
 }
 for(auto [first,last]:ftraceExtents) {
  if(last<first||(last-first)%8){errs()<<"invalid ftrace extent\n";return 1;}
  for(uint64_t at=first;at<last;at+=8){uint64_t value;
   if(!read(at,&value,8,NativeEntryRegion::Constant))return 1;ftrace.insert(value);}
 }
 std::map<Source,std::set<std::string>> copies,definitions;
 std::map<Source,std::set<Owner>> copySources,definitionSources;
 std::map<Source,uint64_t> unresolved;
 std::map<std::string,std::set<std::string>> symbols;
 std::map<std::string,std::set<uint64_t>> residentAddresses;
 std::map<uint64_t,std::set<std::string>> addresses;
 std::set<std::string> privateConventions;
 for(auto &n:natives){
  symbols[n.name].insert(n.name);addresses[n.address].insert(n.name);
  if(n.section!=".init.text"&&n.section!=".exit.text")residentAddresses[n.name].insert(n.address);
 }
 stage("ir-intake",stageClock);
 uint64_t inlineDies=0,unresolvedRanges=0;
 auto dwarf=DWARFContext::create(image);
 std::string compilationUnit;
 std::function<void(DWARFDie,const std::set<std::string>&,Source,bool)> visit;
 visit=[&](DWARFDie die,const std::set<std::string> &parent,Source ownerSource,bool incomplete) {
  auto owners=parent;
  bool function=die.getTag()==dwarf::DW_TAG_subprogram;
  bool inlined=die.getTag()==dwarf::DW_TAG_inlined_subroutine;
  if(function||inlined) {
   auto ranges=die.getAddressRanges();
   if(!ranges){errs()<<toString(ranges.takeError());exit(1);}
   if(function){
    owners.clear();incomplete=false;ownerSource=source(die);
    for(auto &range:*ranges){
     if(range.LowPC==range.HighPC)continue;
     std::set<std::string> resolved;
     auto found=addresses.find(range.LowPC);
     if(found==addresses.end()){
      // A split range can begin inside its owner's symbol.
      for(auto &n:natives)if(n.size&&n.address<=range.LowPC&&range.LowPC-n.address<n.size)resolved.insert(n.name);
     }else resolved=found->second;
     if(resolved.empty())incomplete=true;
     owners.insert(resolved.begin(),resolved.end());
    }
   }
   // An emitted private convention is not described by source BTF. Keep
   // that body in its holders, including when the image is the core kernel.
   // This uses the original Native compiler's record, not the changed IR.
   if(function && dwarf::toUnsigned(die.findRecursively({dwarf::DW_AT_calling_convention}),
        dwarf::DW_CC_normal)!=dwarf::DW_CC_normal)
    privateConventions.insert(owners.begin(),owners.end());
   Source key=source(die);
   if(!ranges->empty()){
    if(owners.empty()||incomplete)++unresolvedRanges;
    if(known(key)){
     copies[key].insert(owners.begin(),owners.end());
     if(function)definitions[key].insert(owners.begin(),owners.end());
     if(known(ownerSource)&&!compilationUnit.empty())for(auto &name:owners){
      Owner owner{name,compilationUnit,ownerSource};copySources[key].insert(owner);
      if(function)definitionSources[key].insert(owner);
     }
     // An unresolved containing range must follow its source declaration,
     // including nested inline copies. Knowing another owner is insufficient.
     if(owners.empty()||incomplete)++unresolved[key];
    }
    if(inlined)++inlineDies;
   }
  }
  for(auto child:die.children())visit(child,owners,ownerSource,incomplete);
 };
 for(auto &unit:dwarf->compile_units()){
  const char *name=unit->getUnitDIE(false).getName(DINameKind::ShortName);
  const char *directory=unit->getCompilationDir();
  compilationUnit=name?ebpfos::sourceFilePath(directory?directory:"",name):"";
  visit(unit->getUnitDIE(false),{},{},false);
 }
 // The inventory above owns its names, ranges and source identities. Do not
 // keep the parsed DIE graph while later table-storage analysis opens its
 // independent DWARF context over the same image.
 stage("dwarf-walk",stageClock);
 dwarf.reset();
 // LLVM identities join declarations, never guessed numeric symbol suffixes.
 // Include IR provenance as well: later native optimization may elide ranges.
 std::set<std::string> locatedDefinitions;
 for(auto &[key,owners]:definitions)locatedDefinitions.insert(owners.begin(),owners.end());
 for(auto &[name,key]:roots)if(symbols.count(name)) {
  if(!definitions[key].count(name)&&(privateRoots.count(name)||locatedDefinitions.count(name))) {
   if(!locatedDefinitions.count(name)){++unresolved[key];++unresolvedRanges;}
   continue;
  }
  copies[key].insert(name);definitions[key].insert(name);
 }
 for(auto &[name,facts]:bodyFacts)for(auto &key:facts.inlineSources) {
  auto &owner=definitions[roots[name]];copies[key].insert(owner.begin(),owner.end());
  auto &scoped=definitionSources[roots[name]];copySources[key].insert(scoped.begin(),scoped.end());
 }
 stage("declarations",stageClock);
 // Inlining records precede later optimization that can erase an inline
 // scope from DWARF altogether (observed for tracefs_initialized). Keep
 // actual inliner edges as well as final surviving ranges. Records do not
 // bind native symbols by spelling: IR and DWARF supply their owners. Paths may be
 // relative to the original compilation directory; a unique path suffix
 // joins them without guessing LLVM's promoted numeric symbol suffixes.
 std::set<Source> declarations;
 std::map<Source,uint64_t> recordUnresolved;
 for(auto &[key,owners]:copies)if(known(key))declarations.insert(key);
 for(auto &[name,key]:roots)if(known(key))declarations.insert(key);
 auto compatible=[](StringRef full,StringRef recorded){
  return full==recorded || (!sys::path::is_absolute(recorded)&&
   full.ends_with(("/"+recorded).str()));
 };
 std::map<std::string,std::set<Source>> namedDeclarations;
 for(auto &key:declarations)namedDeclarations[std::get<2>(key.get())].insert(key);
 for(auto &[name,key]:roots)if(known(key))namedDeclarations[name].insert(key);
 for(auto &[key,owners]:definitions)if(known(key))
  for(auto &name:owners)namedDeclarations[name].insert(key);
 uint64_t inlineRecords=0,ambiguousRecords=0;
 json::Array recordFailures;
 std::map<std::string,std::set<Source>> inputDeclarations;
 auto recordSource=[&](const InlineArg &argument)->Source {
  std::set<Source> candidates;
  std::string file=argument.hasLoc?ebpfos::sourceFilePath("",argument.file):"";
  unsigned line=argument.hasLoc?argument.line:0;
  // A compiler record names LLVM globals in its own input module. The
  // definition's actual DISubprogram disambiguates equal C names in other
  // translation units, including records lacking a CalleeLoc. Do not infer
  // a callee's declaration from its caller or from the record filename.
  auto supplied=inputDeclarations.find(argument.value);
  const auto &available=supplied==inputDeclarations.end()?
   namedDeclarations[argument.value]:supplied->second;
  for(auto &key:available)
   if(file.empty()||compatible(std::get<0>(key.get()),file))candidates.insert(key);
  std::set<Source> exactNames;
  for(auto &key:candidates)if(std::get<2>(key.get())==argument.value)exactNames.insert(key);
  if(supplied==inputDeclarations.end()&&!exactNames.empty())candidates=std::move(exactNames);
  // A macro can define unrelated functions at one scope location. A source
  // line alone cannot identify a missing declaration or promoted LLVM name.
  // Keep the remark's own identity until an actual named declaration joins it.
  if(candidates.size()==1)return *candidates.begin();
  if(candidates.size()>1){
   ++ambiguousRecords;
   for(auto &key:candidates)++recordUnresolved[key];
   json::Array alternatives;
   for(auto &key:candidates)alternatives.push_back(json::Object{
    {"file",std::get<0>(key.get())},{"line",std::get<1>(key.get())},
    {"source_name",std::get<2>(key.get())}});
   recordFailures.push_back(json::Object{{"reason","ambiguous_declaration"},
    {"name",argument.value},{"file",file},{"line",line},
    {"candidates",std::move(alternatives)}});
  }
  Source result{file,line,argument.value};
  if(known(result))namedDeclarations[argument.value].insert(result);
  return result;
 };
 // Original compiler inputs retain calls whose result the optimizer can
 // replace with a constant or an argument in their callers. Keep their configured units: equal header
 // declarations can denote different private bodies in different C units.
 using Origin=std::pair<Source,std::string>;
 std::map<Origin,std::set<Origin>> inputInto;
 std::set<Origin> copiedResults;
  struct ModuleResult {
   bool ok=true;
   std::map<std::string,std::set<Source>> declarations;
   std::map<std::string,std::set<Origin>> origins;
   std::map<Origin,std::set<Origin>> into;
   std::map<Source,std::set<std::string>> weak;
   std::set<Source> other;
   std::set<Origin> copied;
  };
 std::map<std::string,std::set<Origin>> inputOrigins;
 std::map<Source,std::set<Source>> inlinedInto;
 std::set<Source> recordNodes;
 std::map<Source,std::set<std::string>> weakInputDefinitions;
 std::set<Source> otherInputDefinitions;
 uint64_t inputModules=0;
 // The remark scan reads each input module independently, and each record
 // carries its own single input, so the pool spans every (record, input)
 // pair rather than one record. Results are held per record and merged in
 // the record loop's own order below.
 std::vector<std::pair<std::string,std::string>> moduleInputs;
 for(auto &record:recordPaths)for(auto &input:recordInputs[record])
  moduleInputs.emplace_back(record,input);
 std::map<std::string,std::vector<ModuleResult>> scanned;
 bool scanDone=false;
 for(auto &record:recordPaths)scanned[record].resize(recordInputs[record].size());
 for(auto &record:recordPaths){
  inputDeclarations.clear();inputOrigins.clear();
  // Each input module is read and walked independently: its own
  // LLVMContext, its own facts. Workers return their own result and the
  // merge below runs in the record's own input order, so the catalogs do
  // not depend on how the pool schedules them.
  auto scanModule=[&](const std::string &record,const std::string &input)->ModuleResult {
   ModuleResult out;
   LLVMContext inputContext;SMDiagnostic inputDiagnostic;
   auto inputModule=componentReport.empty()?parseIRFile(input,inputDiagnostic,inputContext):getLazyIRFileModule(input,inputDiagnostic,inputContext);
   if(!inputModule){inputDiagnostic.print(argv[0],errs());out.ok=false;return out;}
   std::set<const Function *> knownResults,definedInputs,addressTakenInputs;
   std::vector<std::pair<const Function *,Source>> weakInputs;
   std::map<const Function *,Origin> inputFunctionOrigins;
   std::map<const Function *,std::set<const Function *>> inputCalls;
   std::vector<Function *> inputFunctions;
   for(auto &function:*inputModule)if(!function.isDeclaration()||function.isMaterializable()) {
    definedInputs.insert(&function);inputFunctions.push_back(&function);
   }
   // A fully parsed input already has every use. Compute address-taking
   // once per definition, on read-only workers before simplification adds
   // temporary clones. Repeating hasAddressTaken for every instruction
   // operand rescanned the same large intrinsic use lists for hours.
   std::vector<unsigned char> taken(inputFunctions.size());
   std::atomic<size_t> nextInput{0};
   auto addresses=[&] {
    for(size_t at;(at=nextInput.fetch_add(1))<inputFunctions.size();)
     taken[at]=inputFunctions[at]->hasAddressTaken();
   };
   std::vector<std::thread> addressPool;
   size_t addressJobs=componentReport.empty()?componentJobs(inputFunctions.size()/64):1;
   for(size_t worker=1;worker<addressJobs;++worker)addressPool.emplace_back(addresses);
   addresses();for(auto &worker:addressPool)worker.join();
   for(size_t at=0;at<inputFunctions.size();++at)
    if(taken[at])addressTakenInputs.insert(inputFunctions[at]);
   for(auto &function:*inputModule)if(definedInputs.count(&function)) {
    if(auto error=function.materialize()){errs()<<toString(std::move(error));out.ok=false;return out;}
    inputFunctionOrigins[&function]={source(function.getSubprogram()),sourceUnitPath(function.getSubprogram())};
    if(ebpfos::native_set::copiedNativeResult(function,&inputCalls[&function],&definedInputs))knownResults.insert(&function);
    Source declaration=source(function.getSubprogram());
    if(known(declaration)) {
     out.declarations[function.getName().str()].insert(declaration);
     auto unit=sourceUnitPath(function.getSubprogram());
     if(!unit.empty())out.origins[function.getName().str()].insert({declaration,unit});
     // WeakAny definitions cannot be inlined as exact definitions before
     // link resolution. Address-taking can retain a separate body identity;
     // conservatively leave those definitions unresolved.
     if(function.hasWeakAnyLinkage())weakInputs.push_back({&function,declaration});
     else out.other.insert(declaration);
    }
    // Preserve address-taking observations before dropping this body. The
    // remaining lazy bodies will contribute their uses when read in turn.
    // Lazy report inputs learn uses as bodies materialize. Full inputs
    // have complete use lists above; declarations cannot be weak inputs.
    if(!componentReport.empty())for(auto &instruction:instructions(function)) {
     std::vector<const Value *> pending;std::set<const Value *> seen;
     for(auto &operand:instruction.operands())pending.push_back(operand.get());
     while(!pending.empty()) {
      auto *value=pending.back();pending.pop_back();if(!seen.insert(value).second)continue;
      if(auto *target=dyn_cast<Function>(value)) {if(target->hasAddressTaken())addressTakenInputs.insert(target);continue;}
      if(auto *constant=dyn_cast<Constant>(value))for(auto &operand:constant->operands())pending.push_back(operand.get());
     }
    }
    if(!componentReport.empty())function.deleteBody();
   }
   for(auto &[function,declaration]:weakInputs) {
    if(addressTakenInputs.count(function)){out.other.insert(declaration);continue;}
    auto prefixes=inputPrefixes.find({record,input});
    if(prefixes!=inputPrefixes.end())for(auto &prefix:prefixes->second)
     out.weak[declaration].insert(prefix+function->getName().str());
    else if(!retainedPairs.count({record,input}))out.weak[declaration].insert(function->getName().str());
   }
   for(auto &caller:*inputModule)if(definedInputs.count(&caller)) {
    Origin parent=inputFunctionOrigins[&caller];
    if(!known(parent.first)||parent.second.empty())continue;
    for(auto *callee:inputCalls[&caller]) {
     Origin child=inputFunctionOrigins[callee];
     if(!known(child.first)||child.second.empty())continue;
     out.into[child].insert(parent);
     if(knownResults.count(callee))out.copied.insert(child);
    }
   }
   
   if(retainedPairs.count({record,input}))consumedPairs.emplace(record,input);
   return out;
  };
  if(!scanDone) {
   scanDone=true;
   errs()<<"COMPONENT_SCAN modules="<<moduleInputs.size()<<" jobs="<<componentJobs()<<char(10);
   std::chrono::steady_clock::time_point scanClock=std::chrono::steady_clock::now();

   size_t scanJobs=componentJobs(moduleInputs.size()),scanCount=moduleInputs.size();
   ebpfos::parallel::report("remark-scan",scanJobs,scanCount);
   size_t scanChunk=scanCount?std::max<size_t>(1,(scanCount+scanJobs-1)/scanJobs):0;
   std::vector<std::thread> pool;
   auto runScan=[&](size_t begin,size_t finish) {
    for(size_t at=begin;at<finish;++at) {
     auto &[scanRecord,scanInput]=moduleInputs[at];
     size_t position=std::distance(recordInputs[scanRecord].begin(),
       std::find(recordInputs[scanRecord].begin(),recordInputs[scanRecord].end(),scanInput));
     scanned[scanRecord][position]=scanModule(scanRecord,scanInput);
    }
   };
   for(size_t begin=0;begin<scanCount;begin+=scanChunk) {
    size_t finish=std::min(scanCount,begin+scanChunk);
    if(pool.size()+1<scanJobs)pool.emplace_back(runScan,begin,finish);else runScan(begin,finish);
   }
   for(auto &thread:pool)thread.join();
   stage("remark-scan",scanClock);
  }
  auto &modules=scanned[record];
  for(size_t at=0;at<modules.size();++at) {
   auto &result=modules[at];
   if(!result.ok)return 1;
   for(auto &row:result.declarations)inputDeclarations[row.first].insert(row.second.begin(),row.second.end());
   for(auto &row:result.origins)inputOrigins[row.first].insert(row.second.begin(),row.second.end());
   for(auto &row:result.into)inputInto[row.first].insert(row.second.begin(),row.second.end());
   for(auto &row:result.weak)weakInputDefinitions[row.first].insert(row.second.begin(),row.second.end());
   otherInputDefinitions.insert(result.other.begin(),result.other.end());
   copiedResults.insert(result.copied.begin(),result.copied.end());
   ++inputModules;
  }
  stage("remark-parse",stageClock);
  auto buffer=MemoryBuffer::getFile(record);
  if(!buffer){errs()<<"cannot read inlining records: "<<record<<'\n';return 1;}
  if((*buffer)->getBuffer().empty())continue; // Valid empty ThinLTO backend.
  // The record is a sequence of independent YAML documents, each starting at column 0 with
  // "--- ". Slices cut at those starts are parsed on their own threads; the extracted
  // remarks are applied below in the record's own order, and a slice that hit a parse error
  // ends the record there, exactly as the single pass did.
  StringRef text=(*buffer)->getBuffer();
  size_t slices=ebpfos::parallel::jobs(std::max<size_t>(1,text.size()/(4<<20)));
  std::vector<size_t> starts{0};
  for(size_t k=1;k<slices;++k) {
   size_t at=text.find("\n--- ",std::max(starts.back()+1,k*(text.size()/slices)));
   if(at==StringRef::npos)break;
   if(at+1>starts.back())starts.push_back(at+1);
  }
  struct SliceResult {std::vector<InlineRemark> remarks;std::string error;bool failed=false,created=true;};
  std::vector<SliceResult> sliceResults(starts.size());
  auto parseSlice=[&](size_t k) {
   StringRef part=text.slice(starts[k],k+1<starts.size()?starts[k+1]:text.size());
   auto &result=sliceResults[k];
   auto parser=remarks::createRemarkParser(remarks::Format::YAML,part);
   if(!parser){result.failed=true;result.created=false;result.error=toString(parser.takeError());return;}
   while(true){
    auto next=(*parser)->next();
    if(!next){
     auto error=next.takeError();
     if(error.isA<remarks::EndOfFileError>()){consumeError(std::move(error));break;}
     result.failed=true;result.error=toString(std::move(error));break;
    }
    auto &remark=**next;
    if(remark.RemarkType!=remarks::Type::Passed ||
       (remark.RemarkName!="Inlined"&&remark.RemarkName!="AlwaysInline"))continue;
    const remarks::Argument *callee=nullptr,*caller=nullptr;
    for(auto &argument:remark.Args){
     if(argument.Key=="Callee")callee=&argument;
     if(argument.Key=="Caller")caller=&argument;
    }
    InlineRemark row;
    row.complete=callee&&caller&&!callee->Val.empty()&&!caller->Val.empty();
    auto copy=[](const remarks::Argument *argument,InlineArg &to) {
     if(!argument)return;
     to.value=argument->Val.str();
     if(argument->Loc){to.hasLoc=true;to.file=argument->Loc->SourceFilePath.str();to.line=argument->Loc->SourceLine;}
    };
    copy(callee,row.callee);copy(caller,row.caller);
    result.remarks.push_back(std::move(row));
   }
  };
  {
   std::vector<std::thread> pool;
   for(size_t k=1;k<starts.size();++k)pool.emplace_back(parseSlice,k);
   parseSlice(0);
   for(auto &thread:pool)thread.join();
  }
  if(text.size()>(1<<20))stage("remark-yaml",stageClock);
  for(auto &result:sliceResults) {
   for(auto &remark:result.remarks){
    if(!remark.complete){
     errs()<<"inlining record lacks caller/callee\n";return 1;
    }
    Source child=recordSource(remark.callee),parent=recordSource(remark.caller);
    inlinedInto[child].insert(parent);++inlineRecords;
    const auto &children=inputOrigins[remark.callee.value],&parents=inputOrigins[remark.caller.value];
    if(children.size()==1&&parents.size()==1&&children.begin()->first==child&&parents.begin()->first==parent)
     inputInto[*children.begin()].insert(*parents.begin());
    recordNodes.insert(child);recordNodes.insert(parent);
   }
   if(!result.created){errs()<<result.error<<'\n';return 1;}
   if(result.failed){
    // One object the YAML parser cannot re-read does not discard the record: the remarks
    // before it are still evidence, and the failure is reported against the file.
    errs()<<"inlining record object skipped: "<<result.error<<'\n';
    break;
   }
  }
 }
 // A caller can itself have been inlined. Resolve the complete graph before
 // publishing any additions, so counts do not depend on traversal order.
 stage("remark-apply",stageClock);
 std::map<Source,std::set<std::string>> additions;
 std::map<Source,std::set<Owner>> sourceAdditions;
 std::map<Source,uint64_t> unknownAdditions,recordUnknownAdditions;
 for(auto &key:recordNodes){
  std::set<Source> visited;std::vector<Source> pending{key};
  while(!pending.empty()){
   Source current=std::move(pending.back());pending.pop_back();
   if(!visited.insert(current).second)continue;
   additions[key].insert(copies[current].begin(),copies[current].end());
   sourceAdditions[key].insert(copySources[current].begin(),copySources[current].end());
   if(current!=key){
    unknownAdditions[key]+=unresolved[current];
   }
   auto i=inlinedInto.find(current);
   if(i!=inlinedInto.end())pending.insert(pending.end(),i->second.begin(),i->second.end());
  }
 }
 // Without a surviving owner or a recorded path to one, erased debug and
 // symbol information is indistinguishable from a deleted caller. Refuse
 // that source unit rather than publishing a known prefix of its copies.
 stage("record-closure",stageClock);
 uint64_t unresolvedRecordOwners=0;
 json::Array discardedWeakDefinitions;
 for(auto &key:recordNodes)if(copies[key].empty()&&additions[key].empty()){
  bool discarded=false;
  // A stock llvm-link strong definition replaces a WeakAny body. Establish
  // that from the actual input and merged definitions and the final ELF's
  // declaration, rather than interpreting missing DWARF as dead code. Keep
  // any address-taken, inlined, multiply-defined or unresolved body.
  if(!otherInputDefinitions.count(key)&&!unresolved[key]&&inlinedInto[key].empty()) {
   auto weak=weakInputDefinitions.find(key);
   if(weak!=weakInputDefinitions.end()&&weak->second.size()==1) {
    auto name=*weak->second.begin();auto *winner=module->getFunction(name);
    if(winner&&roots.count(name)&&externalRoots.count(name)) {
     Source winningSource=roots[name];
     if(known(winningSource)&&winningSource!=key&&definitions[winningSource].count(name)) {
      discarded=true;
      discardedWeakDefinitions.push_back(json::Object{{"symbol",name},
       {"file",std::get<0>(key.get())},{"line",std::get<1>(key.get())},
       {"winning_file",std::get<0>(winningSource.get())},{"winning_line",std::get<1>(winningSource.get())}});
     }
    }
   }
  }
  if(discarded)continue;
  ++recordUnresolved[key];++unresolvedRecordOwners;
  recordFailures.push_back(json::Object{{"reason","unresolved_owner"},
   {"name",std::get<2>(key.get())},{"file",std::get<0>(key.get())},
   {"line",std::get<1>(key.get())}});
 }
 stage("record-owners",stageClock);
 recordUnknownAdditions.clear();
 for(auto &key:recordNodes){
  std::set<Source> visited;std::vector<Source> pending{key};
  while(!pending.empty()){
   auto current=std::move(pending.back());pending.pop_back();
   if(!visited.insert(current).second)continue;
   if(current!=key)recordUnknownAdditions[key]+=recordUnresolved[current];
   auto i=inlinedInto.find(current);
   if(i!=inlinedInto.end())pending.insert(pending.end(),i->second.begin(),i->second.end());
  }
 }
stage("unknown-additions",stageClock);
 // Walk caller and inline ownership transitively for substituted return values. A
 // call can survive while its result does not; DWARF then has no inline DIE.
 // Include ancestors conservatively: propagation can pass through a caller
 // whose original body did not itself return a constant. Only the actual
 // input's unit may contribute physical owners. Recorded
 // inlining edges carry copies into another unit without matching names.
 std::map<Origin,std::set<Owner>> resultCopies;
 std::map<Source,std::set<Origin>> resultOrigins;
 // Each recorded result closes over read-only edge maps independently, so the closures run
 // on workers and merge in key order. The serial walk also created an empty copySources entry for
 // every source it visited; the merge does the same.
 std::vector<Origin> resultKeys(copiedResults.begin(),copiedResults.end());
 for(auto &key:resultKeys) {resultOrigins[key.first].insert(key);copies.try_emplace(key.first);}
 std::vector<std::set<Owner>> resultOwners(resultKeys.size());
 std::vector<std::set<Source>> resultVisited(resultKeys.size());
 {
  std::atomic<size_t> next{0};
  auto closure=[&] {
   for(size_t item;(item=next++)<resultKeys.size();) {
    auto &key=resultKeys[item];
    std::set<Origin> visited;std::vector<Origin> pending{key};
    while(!pending.empty()) {
     auto current=std::move(pending.back());pending.pop_back();
     if(!visited.insert(current).second)continue;
     resultVisited[item].insert(current.first);
     if(auto sources=copySources.find(current.first);sources!=copySources.end())
      for(auto &owner:sources->second)if(std::get<1>(owner.get())==current.second)
       resultOwners[item].insert(owner);
     auto i=inputInto.find(current);
     if(i!=inputInto.end())pending.insert(pending.end(),i->second.begin(),i->second.end());
    }
   }
  };
  std::vector<std::thread> workers;
  for(size_t worker=1;worker<ebpfos::parallel::jobs(resultKeys.size());++worker)workers.emplace_back(closure);
  closure();
  for(auto &worker:workers)worker.join();
 }
 for(size_t item=0;item<resultKeys.size();++item) {
  for(auto &source:resultVisited[item])copySources.try_emplace(source);
  if(!resultOwners[item].empty())resultCopies[resultKeys[item]]=std::move(resultOwners[item]);
 }
stage("result-copies",stageClock);
 for(auto &[key,owners]:additions)copies[key].insert(owners.begin(),owners.end());
 for(auto &[key,owners]:sourceAdditions)copySources[key].insert(owners.begin(),owners.end());
 for(auto &[key,count]:unknownAdditions)unresolved[key]+=count;
 for(auto &[key,count]:recordUnknownAdditions)recordUnresolved[key]+=count;
stage("additions-merge",stageClock);
 // Transitive additions have been incorporated. Release the duplicate edge
 // sets before constructing the component graph and output records.
 additions.clear();sourceAdditions.clear();unknownAdditions.clear();recordUnknownAdditions.clear();
 inputInto.clear();inlinedInto.clear();inputOrigins.clear();copiedResults.clear();
 inputDeclarations.clear();namedDeclarations.clear();declarations.clear();recordNodes.clear();
 auto assemblySymbols=asm_lifter::readModuleSymbols(module->getModuleInlineAsm());
stage("release-and-asm",stageClock);
 auto simpleC=[&](const Function &function) {
  if((function.isDeclaration()&&!bodyFacts.count(function.getName().str()))||function.getCallingConv()!=CallingConv::C||function.isVarArg()||
     function.hasFnAttribute(Attribute::Naked))return false;
  auto scalar=[](Type *type){return type->isPointerTy()||
   (type->isIntegerTy()&&type->getIntegerBitWidth()<=64);};
  if(!function.getReturnType()->isVoidTy()&&!scalar(function.getReturnType()))return false;
  for(auto &argument:function.args()) {
   if(!scalar(argument.getType()))return false;
   for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::StructRet,Attribute::InAlloca,
       Attribute::Preallocated,Attribute::InReg,Attribute::Nest,Attribute::SwiftSelf,
       Attribute::SwiftError,Attribute::SwiftAsync})if(argument.hasAttribute(kind))return false;
  }
  return true;
 };
 auto makeEntries=[&](bool taskView) {
 json::Array entries;
 for(auto &n:natives){
  const Native *physical=entryImage.empty()?&n:nullptr;
  auto found=locations.find(n.name);
  if(!physical&&found!=locations.end()&&found->second.size()==1)physical=found->second.begin()->second;
  uint64_t address=physical?physical->address:0;
  std::string kind="missing_entry";uint64_t site=0;
  if(n.section==".init.text"||n.section==".exit.text")kind="discarded_text";
  else if(n.section==".noinstr.text" ||
    (globals.count("__noinstr_text_start") && globals.count("__noinstr_text_end") &&
     n.address>=globals["__noinstr_text_start"][0].address &&
     n.address<globals["__noinstr_text_end"][0].address))kind="noinstr";
  else if(taskView&&syscallSlots.count(address)){kind="syscall";}
  else if(physical&&reservations.count(address+4)){site=address+4;kind="reserved_instruction";}
  else if(physical&&reservations.count(address)){site=address;kind="reserved_instruction";}
  else if(physical){auto i=ftrace.lower_bound(address);if(i!=ftrace.end()&&*i-address<=4){site=*i;kind="ftrace";}}
  // Without an entry slot, a function whose address never escapes is reached
  // only through direct calls; the live linker rewrites every decoded call
  // site in one transaction. An exported symbol or a taken address keeps its
  // entry-slot requirement, since another caller could hold the address.
  if((kind=="missing_entry"||kind=="noinstr")&&physical) {
   auto *body=module->getFunction(n.name);
   if(body&&bodyFacts.count(n.name)&&!addressTaken.count(n.name)&&!body->hasAddressTaken()&&!globals.count("__ksymtab_"+n.name)&&
      !assemblySymbols.references.count(n.name)){site=address;kind="call_sites";}
  }
  if(kind=="missing_entry"&&taskView&&physical) {
   // Private page copies can replace original instructions without a reservation.
   kind="native_instruction";site=address;
   uint32_t instruction=0;
   nativeRead(*placement,address,&instruction,sizeof(instruction),NativeEntryRegion::Text);
   if(instruction==0xfa1e0ff3)site+=4;
  }
  json::Object entry{{"symbol",n.name},{"address",int64_t(address)},
   {"size",int64_t(physical?physical->size:0)},{"section",n.section},{"site",int64_t(site)},{"entry_kind",kind}};
  // Module lookup can establish the public ABI of global/weak definitions.
  // A private definition can have specialized arguments despite source BTF.
  // Keep its physical entry record, but compile it inside its holders instead
  // of creating a standalone target which the live linker cannot bind.
  // Distinct resident entries with one spelling also need their source-scoped
  // holders: a name-only target cannot identify either physical body.
  if(residentAddresses[n.name].size()>1 || privateConventions.count(n.name) ||
     (globals.count("__this_module") && n.binding!=ELF::STB_GLOBAL && n.binding!=ELF::STB_WEAK))
   entry["private_to_holders"]=true;
  // A real physical instruction and a typed publication target are distinct.
  // Missing kernel callable metadata closes through the existing holders; it
  // does not turn Source into Native or change its original calling convention.
  if(!nativeSymbolsPath.empty())entry["publication_binding_available"]=bool(callableNames.count(n.name));
  if(freedInitText&&n.section==".init.text")entry["retired_after_initmem"]=true;
  Function *target=nullptr;std::string aliasKind;
  if(auto *alias=module->getNamedAlias(n.name)) {
   auto *body=dyn_cast<Function>(alias->getAliasee());
   target=ebpfos::native_set::nativeAliasDefinition(*alias,body&&bodyFacts.count(body->getName().str()));aliasKind="typed_llvm_alias";
  } else if(!assemblySymbols.parseFailed) {
   auto found=assemblySymbols.aliases.find(n.name);
   if(found!=assemblySymbols.aliases.end()) {
    target=module->getFunction(found->second);aliasKind="assembler_assignment";
    // An assembler assignment supplies no new callable prototype. It can
    // identify another name for an already typed physical entry only.
    if(target)if(auto *declared=module->getFunction(n.name))
     if(bodyFacts.count(declared->getName().str())||!declared->isDeclaration()||declared->getFunctionType()!=target->getFunctionType()||
        declared->getCallingConv()!=target->getCallingConv())target=nullptr;
   }
  }
  if(target&&!entryImage.empty()) {
   auto actual=locations.find(target->getName().str());
   if(!physical||actual==locations.end()||actual->second.size()!=1||
      actual->second.begin()->first!=address)target=nullptr;
  }
  if(target&&simpleC(*target)&&globals[n.name].size()==1) {
   auto found=globals.find(target->getName().str());
   if(found!=globals.end()&&found->second.size()==1&&found->second[0].address==n.address&&
      found->second[0].size==n.size) {
    entry["equivalent_entry"]=target->getName().str();entry["alias_kind"]=aliasKind;
   }
  }
  if(kind=="syscall")entry["syscall_slot"]=int64_t(syscallSlots[address]);
  entries.push_back(std::move(entry));
 }
 return entries;
 };
stage("entries-lambda",stageClock);
 json::Array entries=makeEntries(taskView);
stage("entries",stageClock);
 json::Array functions;
 std::vector<FunctionOwners> functionOwners;
 std::set<std::string> syscallSources,nativeSyscalls;
 for(auto &native:natives)if(syscallTargets.count(native.address))nativeSyscalls.insert(native.name);
 stage("record-merge",stageClock);
 auto appendFunction=[&](const std::string &name,const Source &key,const std::string &origin,
  std::set<std::string> defined,std::set<std::string> copied,
  std::set<Owner> scopedDefinitions,std::set<Owner> scopedCopies) {
  bool missing=unresolved[key]||recordUnresolved[key];
  for(auto &definition:defined)if(nativeSyscalls.count(definition))syscallSources.insert(name);
  if(componentReport.empty()&&componentRootsPath.empty())
   functions.push_back(json::Object{{"function",name},{"file",std::get<0>(key.get())},
    {"line",std::get<1>(key.get())},{"source_name",std::get<2>(key.get())},{"origin",origin},
    {"unresolved_native_ranges",int64_t(unresolved[key])},
    {"unresolved_inline_records",int64_t(recordUnresolved[key])},
    {"native_definitions",strings(defined)},{"native_copies",strings(copied)},
    {"native_copy_sources",ownerSources(scopedCopies)},
    {"native_definition_sources",ownerSources(scopedDefinitions)}});
  else functions.push_back(json::Object{{"function",name},{"file",std::get<0>(key.get())}});
  if(components)functionOwners.push_back({name,known(key),missing,std::move(copied),
   std::move(defined),std::move(scopedCopies),std::move(scopedDefinitions)});
 };
 std::set<Source> represented;
 // Header statics can have one declaration location and distinct configured
 // bodies. Keep complete records for missing-unit intake; once another unit's
 // actual IR definition is present, that body belongs to its own instance.
 // Extraction may promote LLVM linkage without changing that source identity.
 std::map<Source,std::set<std::string>> representedUnits;
 for(auto &[name,unit]:localUnits)if(!unit.empty())representedUnits[roots[name]].insert(unit);
 // Each root's four name/owner sets come from read-only maps, so they are built on workers; the
 // rows are appended in map order afterwards. The serial loop also created an empty entry for each
 // root key in these maps; the pre-pass keeps that.
 struct RootRow {std::set<std::string> defined,copied;std::set<Owner> scopedDefinitions,scopedCopies;};
 std::vector<std::map<std::string,Source>::iterator> rootList;
 for(auto it=roots.begin();it!=roots.end();++it) {
  rootList.push_back(it);
  definitionSources.try_emplace(it->second);copySources.try_emplace(it->second);
  definitions.try_emplace(it->second);copies.try_emplace(it->second);representedUnits.try_emplace(it->second);
  resultCopies.try_emplace({it->second,rootUnits[it->first]});
 }
 std::vector<RootRow> rootRows(rootList.size());
 {
  std::atomic<size_t> next{0};
  auto build=[&] {
   for(size_t begin;(begin=next.fetch_add(64))<rootList.size();)
    for(size_t item=begin;item<std::min(rootList.size(),begin+64);++item) {
     const std::string &name=rootList[item]->first;const Source &key=rootList[item]->second;
     auto &row=rootRows[item];
     auto scopedDefinitions=definitionSources.at(key),scopedCopies=copySources.at(key);
     auto defined=definitions.at(key),copied=copies.at(key);
     if(auto unit=localUnits.find(name);unit!=localUnits.end()) {
      const auto &units=representedUnits.at(key);
      auto foreign=[&](const Owner &owner) {
       return std::get<1>(owner.get())!=unit->second&&units.count(std::get<1>(owner.get()));
      };
      for(auto i=scopedDefinitions.begin();i!=scopedDefinitions.end();)
       if(foreign(*i))i=scopedDefinitions.erase(i);else ++i;
      for(auto i=scopedCopies.begin();i!=scopedCopies.end();)
       if(foreign(*i)&&definitionSources.at(key).count(*i))i=scopedCopies.erase(i);else ++i;
      // Unscoped identities remain obligations. Remove only names whose known
      // physical owners all belong to another represented source instance.
      auto namesIn=[](const std::set<Owner> &owners){std::set<std::string> names;
       for(auto &owner:owners)names.insert(std::get<0>(owner.get()));return names;};
      auto ownDefinitions=namesIn(scopedDefinitions),ownCopies=namesIn(scopedCopies);
      for(auto &owner:definitionSources.at(key))if(!ownDefinitions.count(std::get<0>(owner.get())))defined.erase(std::get<0>(owner.get()));
      for(auto &owner:copySources.at(key))if(!ownCopies.count(std::get<0>(owner.get())))copied.erase(std::get<0>(owner.get()));
     }
     if(auto found=resultCopies.find({key,rootUnits.at(name)});found!=resultCopies.end())
      for(auto &owner:found->second) {
       copied.insert(std::get<0>(owner.get()));scopedCopies.insert(owner);
      }
     row={std::move(defined),std::move(copied),std::move(scopedDefinitions),std::move(scopedCopies)};
    }
  };
  std::vector<std::thread> workers;
  for(size_t worker=1;worker<ebpfos::parallel::jobs(rootList.size());++worker)workers.emplace_back(build);
  build();
  for(auto &worker:workers)worker.join();
 }
 for(size_t item=0;item<rootList.size();++item) {
  represented.insert(rootList[item]->second);
  appendFunction(rootList[item]->first,rootList[item]->second,"llvm_definition",std::move(rootRows[item].defined),
   std::move(rootRows[item].copied),std::move(rootRows[item].scopedDefinitions),std::move(rootRows[item].scopedCopies));
 }
 stage("root-functions",stageClock);
 // Optimized IR has already erased many always-inline/static definitions.
 // Their final DWARF ranges still identify every surviving containing body.
 // Keep source-qualified selectors so equal names in different declarations
 // cannot silently select one another. The fixed LLVM census stays separate.
 for(auto &[key,owners]:copies)if(known(key)&&(!owners.empty()||unresolved[key]||resultOrigins.count(key))&&!represented.count(key)){
  std::string selector="source:"+std::get<0>(key.get())+":"+
   std::to_string(std::get<1>(key.get()))+":"+std::get<2>(key.get());
  auto copied=owners;auto scopedCopies=copySources[key];
  for(auto &origin:resultOrigins[key])for(auto &owner:resultCopies[origin]) {
   copied.insert(std::get<0>(owner.get()));scopedCopies.insert(owner);
  }
  appendFunction(selector,key,owners.empty()?"compiler_result_copy":definitions[key].empty()?"dwarf_inline":"dwarf_definition",
   definitions[key],std::move(copied),definitionSources[key],std::move(scopedCopies));
 }
stage("copy-functions",stageClock);
 if(!componentReport.empty()) {
  copies.clear();definitions.clear();copySources.clear();definitionSources.clear();
  resultCopies.clear();resultOrigins.clear();
 }
 std::map<std::string,std::string> reportFiles;
 std::set<std::string> reportSources;
 if(!componentReport.empty())for(auto &value:functions) {
  auto &row=*value.getAsObject();auto file=row.getString("file").value_or("");
  reportFiles[row.getString("function")->str()]=file.str();
  if(!componentSource.empty()&&("/"+file).str().find(componentSource)!=std::string::npos)
   reportSources.insert(row.getString("function")->str());
 }
stage("report-files",stageClock);
 std::string reportBase=componentReport;
 std::vector<bool> scopes=bothScopes?std::vector<bool>{false,true}:std::vector<bool>{taskView};
 for(bool scope:scopes) {
  taskView=scope;entries=makeEntries(scope);
  if(bothScopes) {
   componentReport=reportBase+(scope?"/components-view":"/components");
   if(auto error=sys::fs::create_directories(componentReport)){errs()<<error.message();return 1;}
  }
 // Counts retain unions of names, never complete overlapping catalogs.
 struct ComponentCounts {
  uint64_t count=0,empty=0,multiple=0,multiEntry=0,replaceable=0;
  // The three unions are only ever read for their size, so they accumulate
  // and deduplicate once at the end. Inserting into a std::set per component
  // was the catalog stage's whole cost: 21,471 components' members re-inserted
  // into one tree.
  std::vector<std::string> membersList,entriesList,replaceableList;
  std::set<std::string> members,entries,replaceableMembers;
 };
 std::map<std::string,ComponentCounts> counts;
 std::ofstream detail;
 std::set<std::string> sourceMembers=reportSources;
 std::optional<json::Object> selected;
 std::tuple<bool,size_t,size_t,std::string> selectionKey;
 if(!componentReport.empty()) {
  detail.open(componentReport+"/components.csv");
  detail<<"id,kind,members,private_members,entry_points,entry_bindings,operations_tables,imports,native_only_holders,unbound_entries,replaceable,boot_only,inline_ranges_complete,open_indirect_calls,root_function,holder_functions\n";
  std::ofstream files(componentReport+"/function-sources.csv");
  files<<"function,file,syscall"<<char(10);
  std::string fileBuffer;
  auto quoteFile=[&](StringRef text) {
   fileBuffer.assign(1,'"');
   for(char c:text){if(c=='"')fileBuffer.push_back('"');fileBuffer.push_back(c);}
   fileBuffer.push_back('"');
   files.write(fileBuffer.data(),std::streamsize(fileBuffer.size()));
  };
  for(auto &[name,file]:reportFiles){quoteFile(name);files<<',';quoteFile(file);files<<','<<syscallSources.count(name)<<char(10);}
  for(auto &value:functions) {
   auto &row=*value.getAsObject();auto file=row.getString("file").value_or("");
   if(!componentSource.empty()&&("/"+file).str().find(componentSource)!=std::string::npos)
    sourceMembers.insert(row.getString("function")->str());
  }
  functions.clear();
 }
 std::function<bool(const json::Object &,const std::set<std::string> &,
  const std::set<std::string> &,const std::set<std::string> &,bool)> observe;
 if(!componentReport.empty())observe=[&](const json::Object &component,const std::set<std::string> &members,
  const std::set<std::string> &entries,const std::set<std::string> &sources,bool fileOperations) {
  auto kind=component.getString("kind")->str();auto &totals=counts[kind];
  bool replaceable=component.getBoolean("replaceable").value_or(false);
  ++totals.count;totals.empty+=members.empty();totals.multiple+=members.size()>1;
  totals.multiEntry+=entries.size()>1;totals.replaceable+=replaceable;
  totals.membersList.insert(totals.membersList.end(),members.begin(),members.end());
  totals.entriesList.insert(totals.entriesList.end(),entries.begin(),entries.end());
  if(replaceable)totals.replaceableList.insert(totals.replaceableList.end(),members.begin(),members.end());
  // One buffered write per value. Writing a character at a time through
  // operator<< costs a streambuf call per byte, which dominated the catalog
  // stage: 21,471 components x ~10 fields.
  std::string quotedBuffer;quotedBuffer.reserve(256);
  auto quoted=[&](StringRef value) {
   quotedBuffer.assign(1,'"');
   for(char c:value) {if(c=='"')quotedBuffer.push_back('"');quotedBuffer.push_back(c);}
   quotedBuffer.push_back('"');
   detail.write(quotedBuffer.data(),std::streamsize(quotedBuffer.size()));
  };
  quoted(*component.getString("id"));detail<<',';quoted(kind);
  for(auto key:{"members","private_members","entry_points","entry_bindings","operations_tables","imports","native_only_holders","unbound_entries"})
   detail<<','<<(*component.getInteger(key));
  for(auto key:{"replaceable","boot_only","inline_ranges_complete"})detail<<','<<(component.getBoolean(key).value_or(false)?"True":"False");
  detail<<','<<component.getInteger("open_indirect_calls").value_or(0)<<',';
  quoted(component.getString("root_function").value_or(""));detail<<',';
  // The holder list is written directly: building a json::Array and running
  // it through a raw_string_ostream per component dominated this stage at
  // 21,471 components. quoted() emits the same JSON string it always did,
  // so the column's bytes are unchanged: ["a","b"].
  // CSV-quoted once around the whole JSON array, whose inner quotes are
  // doubled: byte-identical to what the json::Array through
  // raw_string_ostream produced, without building either per component.
  std::string holderField;
  holderField.reserve(64);
  holderField.push_back('[');
  bool firstHolder=true;
  for(auto &name:entries) {
   if(!firstHolder)holderField.push_back(',');
   firstHolder=false;
   holderField.push_back('"');
   for(char c:name) {if(c=='"')holderField.push_back('"');holderField.push_back(c);}
   holderField.push_back('"');
  }
  holderField.push_back(']');
  quoted(holderField);
  detail<<char(10);
  bool matches=false;for(auto &name:sources)matches|=sourceMembers.count(name);
  if(!componentRoot.empty())matches=component.getString("root_function").value_or("")==componentRoot;
  auto key=std::make_tuple(fileOperations,members.size(),entries.size(),component.getString("id")->str());
  if(!matches||(componentRoot.empty()&&members.size()<=1)||entries.empty()||(selected&&key<=selectionKey))return false;
  selectionKey=std::move(key);return true;
 };

 json::Object catalog;
 json::OStream output(outs());
 output.objectBegin();
 if(components) {
  output.attributeBegin("components");
  output.arrayBegin();
  // Static table names can change independently of their C declarations.
  // Reuse original-storage recovery; this is a binding hint, not a storage
  // layout, ownership, lifetime or compilation decision.
  ebpfos::native_set::StaticDataIdentities allocations(argv[2]);
  ebpfos::native_set::SourceStaticVariables storage(argv[2],allocations);
  stage("before-source-static",componentStageTime);
  storage.prepare(*module);
  stage("source-static-load",componentStageTime);
  catalog=minimalComponents(*module,functionOwners,entries,assemblySymbols.references,!assemblySymbols.parseFailed,
   [&](GlobalVariable &global)->std::optional<json::Object> {
    std::optional<ebpfos::native_set::StaticAllocation> object;
    // Promoted table definitions still need their source-local coordinates.
    if(global.hasLocalLinkage()||
       ebpfos::native_set::SourceStaticVariables::sourceKey(global,true,true)) {
     storage.find(global,/*matchExtent=*/false,&object);
     if(!object) {
      if(auto name=storage.find(global,/*matchExtent=*/false))return json::Object{{"native_symbol",*name}};
     }
    } else object=allocations.externalAllocation(global.getName());
    if(!object)return {};
    return json::Object{{"native_symbol",object->name},{"native_section",object->section},
     {"native_offset",int64_t(object->offset)}};
   },viewChanges,[&](json::Object component) {
    if(componentReport.empty())output.value(std::move(component));else selected=std::move(component);
   },taskView,observe,componentReport.empty()?nullptr:&bodyFacts,
     componentRootsPath.empty()?nullptr:&componentRoots);
  if(!componentReport.empty()&&selected)output.value(std::move(*selected));
  output.arrayEnd();
  output.attributeEnd();
 }
 if(!componentReport.empty()) {
  detail.close();std::ofstream summary(componentReport+"/coverage.csv");
  summary<<"kind,components,empty_components,multi_member_components,multi_entry_components,functions,entry_points,replaceable_components,replaceable_functions\n";
  auto distinct=[](std::vector<std::string> &values) {
   std::sort(values.begin(),values.end());
   values.erase(std::unique(values.begin(),values.end()),values.end());
   return values.size();
  };
  for(auto &[kind,row]:counts)summary<<kind<<','<<row.count<<','<<row.empty<<','<<row.multiple<<','<<row.multiEntry<<','
   <<distinct(row.membersList)<<','<<distinct(row.entriesList)<<','<<row.replaceable<<','
   <<distinct(row.replaceableList)<<'\n';
 }
 stage("catalog",stageClock);
 json::Object result{{"schema",3},
  {"llvm_definitions",int64_t(roots.size())},
  {"functions",std::move(functions)},{"entries",std::move(entries)},
  {"inline_ranges",int64_t(inlineDies)},{"unresolved_native_ranges",int64_t(unresolvedRanges)},
  {"optimization_inline_records",int64_t(inlineRecords)},
  {"inline_record_input_modules",int64_t(inputModules)},
  {"discarded_weak_inline_owners",std::move(discardedWeakDefinitions)},
  {"module_assembly_parse_failed",assemblySymbols.parseFailed},
  {"requires_system_running",afterInitmem},
  {"ambiguous_inline_record_locations",int64_t(ambiguousRecords)},
  {"unresolved_inline_record_owners",int64_t(unresolvedRecordOwners)},
  {"inline_record_failures",std::move(recordFailures)},
  {"ir_instructions_without_location",int64_t(missingLocations)},
  {"scope","Source-derived preparation inventory; observed provenance is not a complete live-frame or source-dependency proof."}};
 if(!inlineInputs.empty()) {
  json::Array gaps;for(auto &gap:inlineGaps)gaps.push_back(gap);
  result["inline_input_coverage"]=json::Object{{"producer",inlineInputs},
   {"expected_frontend",int64_t(expectedFrontend)},{"observed_frontend",int64_t(observedFrontend)},
   {"expected_lto",int64_t(1)},{"observed_lto",int64_t(observedLTO)},
   {"consumed_pairs",int64_t(consumedPairs.size())},{"gaps",std::move(gaps)}};
 }
 if(!componentReport.empty()) {
  // The complete closure already carries its binding/provenance outcomes.
  // Retain scalar diagnostics, not whole-image ownership/failure row lists.
  for(auto key:{"entries","functions","discarded_weak_inline_owners","inline_record_failures"})result.erase(key);
 }
 if(!componentRootsPath.empty())result.erase("functions");
 if(!entryImage.empty())result["entry_image"]=entryImage;
 if(!nativeSymbolsPath.empty())result["native_symbols"]=nativeSymbolsPath;
 for(auto &field:catalog)result[field.first]=std::move(field.second);
 for(auto &field:result)output.attribute(field.first,field.second);
 output.objectEnd();
 outs()<<"\n";
 }
}
