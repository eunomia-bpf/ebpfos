// SPDX-License-Identifier: GPL-2.0-only
// Assemble the declared set from existing original BTF and retained headers.
// This emits registration metadata, never function bodies or prototypes.
#include "../btf_image.h"
#include "llvm/Object/ObjectFile.h"
#include "llvm/Object/ELFObjectFile.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/raw_ostream.h"
#include <fstream>
#include <memory>
#include <regex>
#include <sstream>
using namespace llvm;
static std::string read(const char *p) { std::ifstream f(p); if (!f) report_fatal_error("missing input"); return {std::istreambuf_iterator<char>(f), {}}; }
static bool flexible(const ebpfos::BTF &b, unsigned id, std::set<unsigned> &seen) {
 id=b.strip(id); if (!id || !seen.insert(id).second) return false;
 auto *t=b.type(id); if (!t) return true;
 if (btf_is_array(t)) return !btf_array(t)->nelems || flexible(b,btf_array(t)->type,seen);
 if (btf_is_struct(t) || btf_is_union(t)) for (unsigned i=0;i<btf_vlen(t);++i) if (flexible(b,btf_members(t)[i].type,seen)) return true;
 return false;
}
static std::string unsupported(const ebpfos::BTF &b, unsigned id,bool deferPointerContracts=false) {
 auto *p=b.type(id); if (!p || !btf_is_func_proto(p)) return "missing FUNC_PROTO";
 if (btf_vlen(p)>5) return "more than five physical BPF arguments";
 auto *ret=b.type(b.strip(p->type));
 if (p->type && (!ret || (!btf_is_int(ret) && !btf_is_enum(ret) && !btf_is_enum64(ret) && !btf_is_ptr(ret)))) return "non-scalar return ABI";
 if (ret && btf_is_int(ret) && ret->size>8) return "return wider than 64 bits";
 bool scalar=false;
 for (unsigned i=0;i<btf_vlen(p);++i) { auto *t=b.type(b.strip(btf_params(p)[i].type)); if (t && (btf_is_int(t)||btf_is_enum(t)||btf_is_enum64(t))) scalar=true; }
 for (unsigned i=0;i<btf_vlen(p);++i) {
  unsigned id=b.strip(btf_params(p)[i].type); auto *t=b.type(id);
  if (!id) return "variadic prototype";
  if (!t) return "missing argument type";
  if (btf_is_int(t)||btf_is_enum(t)||btf_is_enum64(t)) { if (t->size>8) return "argument wider than 64 bits"; continue; }
  if (!btf_is_ptr(t)) return "non-scalar argument ABI";
  // Registration preserves the original prototype. An opaque pointee does
  // not justify an extent or permission: leave those checks to NativeSet
  // and the ordinary verifier at every actual use of this interface.
  if(deferPointerContracts)continue;
  unsigned leaf=b.strip(t->type); auto *target=b.type(leaf);
  if (!leaf || !target) return "void-pointer extent has no BTF contract";
  if (btf_is_int(target) && (target->size==1 || scalar)) return "variable buffer/string extent has no BTF contract";
  if (!btf_is_int(target) && !btf_is_enum(target) && !btf_is_enum64(target) && !btf_is_struct(target)) return "unsupported pointee contract";
  // A flexible record is an opaque kernel object, not a byte buffer. Stock
  // get_kfunc_ptr_arg_type rejects its plain-memory fallback (zero-length
  // arrays are not scalar structs). The remaining path requires a non-NULL,
  // trusted/referenced BTF object with the matching kernel type identity.
  // Local BPF allocations cannot match that vmlinux identity. Registration
  // grants no tail size, direct access, or untyped-buffer conversion.
 }
 return {};
}
struct StaticBinding { std::string source, native, record, field; };
struct StaticDiscovery {
 std::map<std::string,StaticBinding> bindings;
 std::map<std::string,std::string> failures;
};
// Recover DECLARE_STATIC_CALL's original type witness from the linked key,
// rather than maintaining a per-trampoline list. This is a native call, not
// projection onto the initial target: Linux may still patch the trampoline.
static StaticDiscovery discoverStaticBindings(const ebpfos::BTF &btf,
    const object::ObjectFile &image,const Module &source) {
 struct Symbol { std::string name,section;uint64_t address,size;object::SectionRef storage; };
 std::map<std::string,std::vector<Symbol>> symbols;
 std::map<uint64_t,std::vector<Symbol>> functions;
 auto live=[](StringRef section) {
  return section!=".init" && !section.starts_with(".init.") &&
      section!=".exit" && !section.starts_with(".exit.");
 };
 for(auto symbol:image.symbols()) {
  auto name=symbol.getName();auto address=symbol.getAddress();auto section=symbol.getSection();
  if(!name || !address || !section) {
   if(!name)consumeError(name.takeError());if(!address)consumeError(address.takeError());if(!section)consumeError(section.takeError());continue;
  }
  if(*section==image.section_end())continue;
  auto sectionName=(*section)->getName();if(!sectionName){consumeError(sectionName.takeError());continue;}
  Symbol entry{name->str(),sectionName->str(),*address,object::ELFSymbolRef(symbol).getSize(),**section};
  symbols[entry.name].push_back(entry);
  if((*section)->isText() && entry.size && live(entry.section))functions[entry.address].push_back(entry);
 }
 StaticDiscovery result;
 for(const auto &[name,entries]:symbols) {
  StringRef suffix(name);if(!suffix.consume_front("__SCT__"))continue;
  auto fail=[&](StringRef why){result.failures[name]=why.str();};
  if(image.getBytesInAddress()!=8 || entries.size()!=1 || !entries.front().storage.isText() ||
      !entries.front().size || !live(entries.front().section)) {fail("missing unique live static-call trampoline");continue;}
  auto key=symbols.find(("__SCK__"+suffix).str());
  if(key==symbols.end() || key->second.size()!=1) {fail("missing unique static-call key");continue;}
  const auto &slot=key->second.front();auto contents=slot.storage.getContents();
  if(!contents){consumeError(contents.takeError());fail("unreadable static-call key");continue;}
  uint64_t base=slot.storage.getAddress();
  if(slot.storage.isBSS() && live(slot.section) && slot.size>=8) {
   fail("NULL initial target has no prototype witness");continue;
  }
  if(slot.storage.isText() || !live(slot.section) || slot.size<8 || slot.address<base ||
      slot.address-base>contents->size() || contents->size()-(slot.address-base)<8) {
   fail("invalid live static-call key storage");continue;
  }
  const auto *bytes=reinterpret_cast<const unsigned char *>(contents->data()+slot.address-base);uint64_t target=0;
  for(unsigned i=0;i<8;++i)target|=uint64_t(bytes[i])<<(8*(image.isLittleEndian()?i:7-i));
  if(!target){fail("NULL initial target has no prototype witness");continue;}
  auto *sourceKey=source.getNamedGlobal(slot.name);
  auto *trampoline=source.getFunction(name);
  Constant *initial=sourceKey && sourceKey->hasInitializer() ?
      sourceKey->getInitializer()->getAggregateElement(0U) : nullptr;
  auto *initialFunction=initial ? dyn_cast<Function>(initial->stripPointerCastsAndAliases()) : nullptr;
  // DEFINE_STATIC_CALL_RET0 deliberately installs long(void) behind a
  // different declared interface. The key address alone does not establish
  // the declaration's ABI. Retain the original source relationship as well.
  if(!initialFunction || !trampoline || initialFunction->isVarArg() ||
      initialFunction->getCallingConv()!=CallingConv::C || trampoline->getCallingConv()!=CallingConv::C ||
      initialFunction->getFunctionType()!=trampoline->getFunctionType()) {
   fail("source trampoline and initial target ABI differ or are unavailable");continue;
  }
  auto found=functions.find(target);unsigned prototype=0;std::string witness;bool ambiguous=false;
  if(found!=functions.end())for(const auto &function:found->second) {
   // A duplicate symbol name cannot be used as an unambiguous FUNC witness.
   if(symbols.at(function.name).size()!=1)continue;
   auto ids=btf.find(BTF_KIND_FUNC,function.name);if(ids.size()!=1)continue;
   unsigned id=btf.type(ids.front())->type;auto *type=btf.type(id);
   if(!type || !btf_is_func_proto(type))continue;
   if(prototype && prototype!=id){ambiguous=true;break;}
   prototype=id;if(witness.empty() || function.name<witness)witness=function.name;
  }
  if(ambiguous){fail("initial target has ambiguous original prototypes");continue;}
  if(!prototype){fail("initial target lacks a unique live FUNC prototype");continue;}
  auto initialSymbol=symbols.find(initialFunction->getName().str());
  auto original=btf.find(BTF_KIND_FUNC,initialFunction->getName());
  if(initialSymbol==symbols.end() || initialSymbol->second.size()!=1 ||
      initialSymbol->second.front().address!=target || original.size()!=1 ||
      btf.type(original.front())->type!=prototype) {
   fail("source initial target does not match original ELF and BTF");continue;
  }
  witness=initialFunction->getName().str();
  result.bindings.emplace(name,StaticBinding{("__ebpfos_bound_"+suffix).str(),name,"BTF_FUNC",witness});
 }
 return result;
}
static unsigned memberPrototype(const ebpfos::BTF &image,const StaticBinding &entry) {
 if(entry.record=="BTF_FUNC") {
  auto functions=image.find(BTF_KIND_FUNC,entry.field);
  if(functions.size()!=1)return 0;
  unsigned proto=image.type(functions.front())->type;
  auto *type=image.type(proto);return type && btf_is_func_proto(type) ? proto : 0;
 }
 auto ids=image.find(BTF_KIND_STRUCT,entry.record);if(ids.size()!=1)return 0;
 auto *record=image.type(ids.front());unsigned result=0;
 for(unsigned i=0;i<btf_vlen(record);++i) {
  auto member=btf_members(record)[i];
  if(entry.field!=btf__name_by_offset(image.data,member.name_off))continue;
  auto *pointer=image.type(image.strip(member.type));
  if(result || btf_member_bitfield_size(record,i) || !pointer || !btf_is_ptr(pointer))return 0;
  unsigned proto=image.strip(pointer->type);auto *signature=image.type(proto);
  if(!signature || !btf_is_func_proto(signature))return 0;
  result=proto;
 }
 return result;
}
// Linux DECLARE_STATIC_CALL borrows the initial C target's prototype.
// Require that exact original ELF key relationship before using its FUNC BTF;
// this says nothing about the mutable target set, which stays native here.
static bool originalStaticTarget(const object::ObjectFile &object,
    const StaticBinding &entry) {
 StringRef native(entry.native);if(!native.consume_front("__SCT__") || object.getBytesInAddress()!=8)return false;
 std::string key="__SCK__"+native.str();uint64_t target=0,stored=0;unsigned targets=0,keys=0;
 for(auto symbol:object.symbols()) {
  auto name=symbol.getName();auto address=symbol.getAddress();auto section=symbol.getSection();
  if(!name || !address || !section) {
   if(!name)consumeError(name.takeError());if(!address)consumeError(address.takeError());if(!section)consumeError(section.takeError());continue;
  }
  if(*section==object.section_end())continue;
  if(*name==entry.field){target=*address;++targets;}
  if(*name!=key)continue;
  auto contents=(*section)->getContents();if(!contents){consumeError(contents.takeError());return false;}
  uint64_t base=(*section)->getAddress();
  if(*address<base || *address-base>contents->size() || contents->size()-(*address-base)<8 ||
     object::ELFSymbolRef(symbol).getSize()<8 || (*section)->isText())return false;
  const auto *bytes=reinterpret_cast<const unsigned char *>(contents->data()+*address-base);
  for(unsigned i=0;i<8;++i)stored|=uint64_t(bytes[i])<<(8*(object.isLittleEndian()?i:7-i));
  ++keys;
 }
 return keys==1 && targets==1 && target && stored==target;
}
int main(int argc,char **argv) {
 bool registerStaticPrototypes=false,discoverStaticPrototypes=false;
 const char *staticSourceIR=nullptr,*prototypeBTF=nullptr,*liveTargets=nullptr;
 while(argc>1) {
  if(StringRef(argv[1])=="--register-static-prototypes")registerStaticPrototypes=true;
  else if(StringRef(argv[1])=="--discover-static-prototypes")discoverStaticPrototypes=true;
  else if(StringRef(argv[1])=="--static-source-ir" && argc>2){staticSourceIR=argv[2];--argc;++argv;}
  else if(StringRef(argv[1])=="--prototype-btf" && argc>2){prototypeBTF=argv[2];--argc;++argv;}
  else if(StringRef(argv[1])=="--register-live-prototypes" && argc>2){liveTargets=argv[2];--argc;++argv;}
  else break;
  --argc;++argv;
 }
 if (argc!=8 && argc!=9 && argc!=10) { errs()<<"usage: register-declared [--register-live-prototypes TARGET_NAMES] [--register-static-prototypes] [--discover-static-prototypes --static-source-ir MODULE] [--prototype-btf OUTPUT_BTF] PLAN BASE_DEF INLINE_CAPTURE IMAGE_BTF IMAGE_ELF INLINE_BTF OUTPUT_DEF [SOURCE_PROTO_BTF [STATIC_BINDINGS_TSV]]\n";return 2; }
 if(prototypeBTF && !discoverStaticPrototypes){errs()<<"prototype BTF requires source-checked static discovery\n";return 2;}
 LLVMContext context;SMDiagnostic diagnostic;std::unique_ptr<Module> staticSource;
 if(discoverStaticPrototypes) {
  if(!staticSourceIR){errs()<<"static discovery requires original source IR\n";return 2;}
  staticSource=parseIRFile(staticSourceIR,diagnostic,context);
  if(!staticSource){diagnostic.print(argv[0],errs());return 1;}
 }
 ebpfos::BTF image(argv[4]),inlined(argv[6]); if (!image.data||!inlined.data) { errs()<<image.error<<inlined.error;return 1; }
 std::unique_ptr<ebpfos::BTF> source; if (argc>=9) { source=std::make_unique<ebpfos::BTF>(argv[8]); if (!source->data) { errs()<<source->error; return 1; } }
 auto object=object::ObjectFile::createObjectFile(argv[5]); if (!object) { errs()<<toString(object.takeError());return 1; }
 std::set<std::string> code;
 for (auto symbol:object->getBinary()->symbols()) { auto name=symbol.getName();auto section=symbol.getSection(); if (!name||!section) { if(!name)consumeError(name.takeError());if(!section)consumeError(section.takeError());continue; } if (*section!=object->getBinary()->section_end() && (*section)->isText() && object::ELFSymbolRef(symbol).getSize()) code.insert(name->str()); }
 std::map<std::string,unsigned> liveCode,allCode;
 if(liveTargets)for(auto symbol:object->getBinary()->symbols()) {
  auto name=symbol.getName();auto section=symbol.getSection();
  if(!name || !section){if(!name)consumeError(name.takeError());if(!section)consumeError(section.takeError());continue;}
  if(*section==object->getBinary()->section_end() || !(*section)->isText() ||
      !object::ELFSymbolRef(symbol).getSize())continue;
  ++allCode[name->str()];
  auto kind=symbol.getType();
  if(!kind){consumeError(kind.takeError());continue;}
  if(*kind!=object::SymbolRef::ST_Function)continue;
  auto area=(*section)->getName();if(!area){consumeError(area.takeError());continue;}
  if(*area!=".init" && !area->starts_with(".init.") &&
      *area!=".exit" && !area->starts_with(".exit."))++liveCode[name->str()];
 }
 std::string base=read(argv[2]),plan=read(argv[1]);std::set<std::string> existing,headers,names;
 std::regex entry("NATIVE_(?:FUNCTION|INLINE_FUNCTION|STATIC_CALL)\\(([A-Za-z_0-9]+),\\s*([A-Za-z_0-9]+),");
 for (auto it=std::sregex_iterator(base.begin(),base.end(),entry);it!=std::sregex_iterator();++it) { existing.insert((*it)[1]);existing.insert((*it)[2]); }
 // An existing adapter owns its source name even though the registered
 // prototype belongs to the adapter. Do not append a conflicting direct ABI.
 if(liveTargets) {
  std::regex alias("NATIVE_ALIAS\\(([A-Za-z_0-9]+),");
  for(auto it=std::sregex_iterator(base.begin(),base.end(),alias);it!=std::sregex_iterator();++it)
   existing.insert((*it)[1]);
 }
 std::string capture=read(argv[3]);std::regex retained("RETAIN\\(([A-Za-z_0-9]+)\\);");
 for (auto it=std::sregex_iterator(capture.begin(),capture.end(),retained);it!=std::sregex_iterator();++it) headers.insert((*it)[1]);
 std::istringstream lines(plan);std::string line;bool entries=false;
 while (std::getline(lines,line)) {
  if (line=="## Entries") { entries=true;continue; } if (entries && line.rfind("WK extends",0)==0) break;
  if (!entries || line.rfind("| ",0)!=0) continue;
  auto end=line.find('|',1);auto cell=line.substr(1,end-1);std::regex tick("`([A-Za-z_0-9]+)`");bool found=false;
  for (auto it=std::sregex_iterator(cell.begin(),cell.end(),tick);it!=std::sregex_iterator();++it) { names.insert((*it)[1]);found=true; }
  if (!found && cell.find("APIC read/write")!=std::string::npos) { names.insert("__SCT__apic_call_read");names.insert("__SCT__apic_call_write"); }
 }
 std::set<std::string> requestedLive;
 if(liveTargets) {
  std::istringstream input(read(liveTargets));
  while(std::getline(input,line)) {
   StringRef name=StringRef(line).trim();if(name.empty())continue;
   requestedLive.insert(name.str());names.insert(name.str());
  }
 }
 std::map<std::string,StaticBinding> staticBindings;
 std::map<std::string,std::string> discoveryFailures;
 if(discoverStaticPrototypes) {
  auto discovery=discoverStaticBindings(image,*object->getBinary(),*staticSource);
  staticBindings=std::move(discovery.bindings);discoveryFailures=std::move(discovery.failures);
  for(const auto &[name,binding]:staticBindings)names.insert(name);
  for(const auto &[name,reason]:discoveryFailures)names.insert(name);
 }
 if(argc==10) {
  std::istringstream input(read(argv[9]));std::string header;
  std::set<std::string> supplied;
  std::getline(input,header);
  if(header!="source\tnative\trecord\tfield")report_fatal_error("static binding table needs source/native/record/field");
  while(std::getline(input,line)) {
   if(line.empty())continue;
   std::istringstream row(line);StaticBinding entry;
   std::getline(row,entry.source,'\t');std::getline(row,entry.native,'\t');
   std::getline(row,entry.record,'\t');std::getline(row,entry.field,'\t');
   std::regex identifier("[A-Za-z_][A-Za-z_0-9]*");
   for(const auto &value:{entry.source,entry.native,entry.record,entry.field})
    if(!std::regex_match(value,identifier))report_fatal_error("invalid static binding name");
   if(!supplied.insert(entry.native).second)report_fatal_error("duplicate static binding");
   // A supplied source witness may resolve a NULL initial key, but cannot
   // silently disagree with an automatically recovered original prototype.
   auto found=staticBindings.find(entry.native);
   if(found!=staticBindings.end()) {
    if(found->second.source!=entry.source || memberPrototype(image,found->second)!=memberPrototype(image,entry))
     report_fatal_error("conflicting discovered static binding");
    found->second=entry;
   } else if(!staticBindings.emplace(entry.native,entry).second)report_fatal_error("duplicate static binding");
   discoveryFailures.erase(entry.native);
   names.insert(entry.native);
  }
 }
 json::Array rows;std::ofstream out(argv[7]);out<<base<<"\n/* Remaining declared entries, selected from actual original BTF. */\n";
 unsigned admitted=0,failed=0,appended=0;
 for (const auto &name:names) {
  json::Object row{{"function",name}};if (existing.count(name)) { row["status"]="existing";rows.push_back(std::move(row));continue; }
  if(requestedLive.count(name) && !std::regex_match(name,std::regex("[A-Za-z_][A-Za-z_0-9]*"))) {
   row["status"]="failed";row["reason"]="native name is not a C declaration identifier";
   ++failed;rows.push_back(std::move(row));continue;
  }
  auto discoveryFailure=discoveryFailures.find(name);
  if(discoveryFailure!=discoveryFailures.end()) {
   row["status"]="failed";row["reason"]=discoveryFailure->second;++failed;rows.push_back(std::move(row));continue;
  }
  auto binding=staticBindings.find(name);
  bool livePrototype=requestedLive.count(name);
  // This mode reuses a complete original graph, never a captured header,
  // absent assembly declaration, initial target or expired native body.
  if(livePrototype && (allCode[name]!=1 || liveCode[name]!=1)) {
   row["status"]="failed";row["reason"]="missing unique live executable symbol";
   ++failed;rows.push_back(std::move(row));continue;
  }
  if(binding!=staticBindings.end()) {
   const auto &entry=binding->second;unsigned proto=memberPrototype(image,entry);
   auto originals=image.find(BTF_KIND_FUNC,name);std::string why;
   if(!proto)why="missing unique original callback member prototype";
   else if(!code.count(name))why="missing original executable symbol";
   else if(originals.size()>1 || (originals.size()==1 && image.type(originals.front())->type!=proto))
    why="original FUNC differs from callback member prototype";
   else if(entry.record=="BTF_FUNC" &&
       (!code.count(entry.field) || !originalStaticTarget(*object->getBinary(),entry)))
    why="original static key does not select prototype function";
   else {
    // Registration preserves the original prototype. A missing call contract
    // is still rejected by NativeSet/the verifier, rather than being supplied
    // by this metadata generator. Original key/type/code checks above always
    // apply; this mode grants no pointer extent or callable target inference.
    auto preview=unsupported(image,proto);
    if(registerStaticPrototypes)row["call_abi_preview"]=preview;
    else why=preview;
   }
   row["source"]=entry.source;row["record"]=entry.record;row["field"]=entry.field;
   if(!why.empty()){row["status"]="failed";row["reason"]=why;++failed;}
   else {
    const auto *result=image.type(image.strip(image.type(proto)->type));
    std::string flags="KF_DESTRUCTIVE";
    if(result && btf_is_ptr(result))flags+=" | KF_RET_NULL";
    out<<"NATIVE_STATIC_CALL("<<entry.source<<", "<<name<<", "<<entry.record<<", "<<entry.field<<", "<<flags<<")\n";
    out<<"NATIVE_ALIAS("<<name<<", "<<name<<")\n";
    // Retained-image links intentionally skip native type transformations
    // to preserve existing IDs/contracts. Append only this checked FUNC;
    // reuse its original prototype graph without dedup or new permissions.
    if(prototypeBTF && originals.empty()) {
     int id=btf__add_func(image.data,name.c_str(),BTF_FUNC_GLOBAL,proto);
     if(id<0)report_fatal_error("cannot append checked native prototype");
     row["native_btf_id"]=id;++appended;
    }
    row["status"]="selected";row["prototype_id"]=proto;row["static_call"]=true;++admitted;
   }
   rows.push_back(std::move(row));continue;
  }
  // Prefer an already callable original image function. Retaining another
  // copy of a header body can make pahole's consistent_func omit its FUNC.
  // An ambiguous existing FUNC never falls back to a different header type.
  auto original=image.find(BTF_KIND_FUNC,name);
  bool header=!livePrototype && headers.count(name) && original.empty();
  const ebpfos::BTF *b=header?&inlined:&image;
  auto ids=header?inlined.find(BTF_KIND_FUNC,name):original;std::string why;
  unsigned proto=ids.size()==1 ? b->type(ids.front())->type : 0;bool captured=false,capturedRecord=false;
  // Only an absent FUNC can borrow a configured source declaration. Existing
  // ambiguity is never resolved by selecting another prototype.
  if (!livePrototype && ids.empty() && source) {
   auto variables=source->find(BTF_KIND_VAR,"ebpfos_proto_"+name);
   if (variables.size()==1) {
    auto *variable=source->type(variables.front());auto *pointer=source->type(source->strip(variable->type));
    if (pointer && btf_is_ptr(pointer)) {
     auto *p=source->type(source->strip(pointer->type));
     if (p && btf_is_func_proto(p)) { proto=source->strip(pointer->type);b=source.get();captured=true; }
    }
   }
   // Bulk private-body capture retains the same original __typeof__
   // declaration in its single fn member, including NULL-initialized static
   // calls whose initial key value cannot identify a prototype function.
   if(!proto && variables.empty()) {
    StaticBinding declaration{"", "", "ebpfos_native_proto_"+name, "fn"};
    proto=memberPrototype(*source,declaration);
    if(proto){b=source.get();captured=true;capturedRecord=true;}
   }
  }
  if (!proto) why="missing unique original FUNC prototype";
  else if ((captured || !header) && !code.count(name)) why="missing original executable symbol";
  else {
   why=unsupported(*b,proto,livePrototype);
   if(livePrototype)row["call_abi_preview"]=unsupported(*b,proto);
   // A C array parameter decays to a pointer in FUNC_PROTO. For assembly,
   // even a single primitive pointer cannot establish its accessed extent.
   if (captured && why.empty()) {
    auto *p=b->type(proto);
    if (p->type && btf_is_ptr(b->type(b->strip(p->type)))) why="assembly pointer result has no source contract";
    for (unsigned i=0;i<btf_vlen(p) && why.empty();++i)
     if (btf_is_ptr(b->type(b->strip(btf_params(p)[i].type)))) why="assembly pointer extent has no source contract";
   }
  }
  if (!why.empty()) { row["status"]="failed";row["reason"]=why;++failed; }
  else {
   auto *p=b->type(proto);auto *ret=b->type(b->strip(p->type));std::string flags="KF_DESTRUCTIVE";if (ret && btf_is_ptr(ret)) flags+=" | KF_RET_NULL";
   out<<(!captured && header?"NATIVE_INLINE_FUNCTION(":"NATIVE_FUNCTION(")<<name<<", "<<name<<", "<<flags<<")\n";
   // A retained record already lives in its owning translation unit. A
   // private declaration cannot be recaptured from the shared header unit.
   if (captured && !capturedRecord) out<<"NATIVE_PROTOTYPE("<<name<<")\n";
   json::Array objects;
   for(unsigned i=0;i<btf_vlen(p);++i) {
    auto *pointer=b->type(b->strip(btf_params(p)[i].type));
    std::set<unsigned> seen;
    if(pointer && btf_is_ptr(pointer) && flexible(*b,pointer->type,seen)) objects.push_back(i);
   }
   row["status"]="selected";row["prototype_id"]=proto;row["inline"]=bool(!captured && header);row["source_prototype"]=captured;row["typed_object_arguments"]=std::move(objects);++admitted;
   if(capturedRecord)row["source_prototype_record"]=true;
  }
  rows.push_back(std::move(row));
 }
 if(prototypeBTF) {
  unsigned bytes=0;const void *raw=btf__raw_data(image.data,&bytes);
  std::ofstream types(prototypeBTF,std::ios::binary);
  if(!raw || !types.write(static_cast<const char *>(raw),bytes)){errs()<<"cannot write prototype BTF\n";return 1;}
 }
 outs()<<formatv("{0:2}\n",json::Value(json::Object{{"declared",names.size()},{"additional",admitted},{"failed",failed},{"appended_prototypes",appended},{"entries",std::move(rows)}}));
}
