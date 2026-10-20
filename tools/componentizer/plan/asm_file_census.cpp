// SPDX-License-Identifier: GPL-2.0-only
// Read-only join of the saved M2 graph and the configured machine image.
#include "asm_object.h"
#include "asm_module_symbols.h"
#include "../idioms/assembly_dependencies.h"
#include "llvm/Support/JSON.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include <algorithm>
using namespace llvm;
using namespace asm_lifter;
namespace {
json::Value readJSON(StringRef path) {
  auto buffer=MemoryBuffer::getFile(path);
  if (!buffer) report_fatal_error("cannot read JSON input");
  auto value=json::parse((*buffer)->getBuffer());
  if (!value) report_fatal_error(Twine(toString(value.takeError())));
  return std::move(*value);
}
using Names=std::set<std::string>;
json::Array names(const Names &items) {
  json::Array out; for (auto &name:items) out.push_back(name); return out;
}
Names ancestors(const std::map<std::string,Names> &parents, StringRef name) {
  Names seen{name.str()}; std::vector<std::string> work{name.str()};
  while (!work.empty()) {
    std::string current=std::move(work.back()); work.pop_back();
    auto found=parents.find(current); if (found==parents.end()) continue;
    for (auto &parent:found->second)
      if (seen.insert(parent).second) work.push_back(parent);
  }
  return seen;
}
struct Candidate {std::string file,object; bool bytesMatch=false;};
}
int main(int argc,char **argv) {
  bool fromIR=argc==9 && StringRef(argv[1])=="--from-ir";
  if (fromIR) {--argc;++argv;}
  if (argc!=8) {
    errs()<<"usage: asm-file-census M2.json IMAGE.elf LINKER.map ASSEMBLY.json OBJECTS.tsv ORIGINAL.bc OUT.json\n";
    errs()<<"   or: asm-file-census --from-ir CATALOG.json IMAGE.elf LINKER.map - OBJECTS.tsv ORIGINAL.bc OUT.json\n";
    return 2;
  }
  LLVMContext irContext; SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[6],diagnostic,irContext);
  if (!module) {diagnostic.print(argv[0],errs());return 1;}
  auto symbols=readLinkerSymbols(argv[3]);
  auto census=readJSON(argv[1]);
  if (fromIR) {
    // Recover the original M2 direct graph from its unchanged IR. The retained
    // catalog supplies missing image names (including zero-sized symbols);
    // exact linker-map extents select image definitions, not assembly text.
    Names image;
    for (auto &value:*census.getAsObject()->getArray("functions"))
      image.insert(value.getAsObject()->getString("function")->str());
    json::Array graph;
    for (auto &function:*module) {
      if (function.isIntrinsic()) continue;
      if (!function.isDeclaration() && symbols.count(function.getName().str()))
        image.insert(function.getName().str());
      Names callees;
      for (auto &instruction:instructions(function))
        if (auto *call=dyn_cast<CallBase>(&instruction))
          if (auto *target=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases()))
            if (!target->isIntrinsic()) callees.insert(target->getName().str());
      graph.push_back(json::Object{{"function",function.getName()},
          {"declaration",function.isDeclaration()},{"callees",names(callees)}});
    }
    census=json::Object{{"image_functions",names(image)},{"call_graph",std::move(graph)}};
  }
  auto &root=*census.getAsObject();
  Names image,defined,missing;
  std::map<std::string,Names> parents;
  for (auto &value:*root.getArray("image_functions")) image.insert(value.getAsString()->str());
  for (auto &value:*root.getArray("call_graph")) {
    auto &node=*value.getAsObject();
    std::string name=node.getString("function")->str();
    if (!*node.getBoolean("declaration")) defined.insert(name);
    for (auto &callee:*node.getArray("callees")) parents[callee.getAsString()->str()].insert(name);
  }
  for (auto &name:image) if (!defined.count(name)) missing.insert(name);
  census=nullptr;
  auto imageBytes=StringRef(argv[2])=="-"?MemoryBuffer::getSTDIN():MemoryBuffer::getFile(argv[2]);
  if (!imageBytes) {errs()<<imageBytes.getError().message();return 1;}
  auto binary=object::ObjectFile::createObjectFile((*imageBytes)->getMemBufferRef());
  if (!binary) {errs()<<toString(binary.takeError());return 1;}
  const auto &file=**binary;
  auto records=readSectionRecords(file);
  ObjectDecoder decoder;
  std::map<std::string,std::vector<json::Object>> constraints;
  json::Value assembly=nullptr;
  if (StringRef(argv[4])=="-") {
    // The same MC dependency decoder used by the M2 census, with the same
    // conservative treatment of unexpanded operands and partial parses.
    assembly_dependencies::Decoder transfers;
    std::map<std::pair<std::string,unsigned>,assembly_dependencies::Decoded> cache;
    json::Array sites;
    for (auto &function:*module) {
      unsigned ordinal=0;
      for (auto &instruction:instructions(function)) {
        ++ordinal;
        auto *call=dyn_cast<CallBase>(&instruction);
        if (!call || !call->isInlineAsm()) continue;
        auto *inlineAsm=cast<InlineAsm>(call->getCalledOperand());
        auto key=std::make_pair(inlineAsm->getAsmString(),unsigned(inlineAsm->getDialect()));
        auto found=cache.find(key);
        if (found==cache.end()) found=cache.emplace(key,transfers.decode(key.first,key.second)).first;
        const auto &decoded=found->second;
        json::Array calls,branches;
        for (const auto &transfer:decoded.transfers) {
          if (!missing.count(transfer.target)) continue;
          (transfer.kind=="call"?calls:branches).push_back(json::Object{
              {"symbol",transfer.target},{"local_label",transfer.local},
              {"temporary_symbol",transfer.temporary}});
        }
        if (calls.empty() && branches.empty()) continue;
        sites.push_back(json::Object{{"function",function.getName()},
            {"instruction",ordinal},{"constraints",inlineAsm->getConstraintString()},
            {"mc_parse_failed",decoded.failed},{"unexpanded_template",StringRef(key.first).contains('$')},
            {"calls",std::move(calls)},{"branches",std::move(branches)}});
      }
    }
    assembly=json::Object{{"inline_sites",std::move(sites)}};
  } else assembly=readJSON(argv[4]);
  for (auto &site:*assembly.getAsObject()->getArray("inline_sites")) {
    auto &s=*site.getAsObject(); Names targets;
    for (StringRef kind:{"calls","branches"})
      for (auto &value:*s.getArray(kind)) {
        auto &t=*value.getAsObject();
        if (!*t.getBoolean("local_label") && !*t.getBoolean("temporary_symbol") &&
            !t.getString("symbol")->empty()) targets.insert(t.getString("symbol")->str());
      }
    for (auto &target:targets) if (missing.count(target))
      constraints[target].push_back(json::Object{{"caller",s.getString("function")->str()},
        {"instruction",*s.getInteger("instruction")},
        {"constraints",s.getString("constraints")->str()},
        {"parse_failed",*s.getBoolean("mc_parse_failed")},
        {"unexpanded_template",*s.getBoolean("unexpanded_template")}});
  }
  assembly=nullptr;
  auto moduleSymbols=readModuleSymbols(module->getModuleInlineAsm());
  std::map<std::string,std::vector<Candidate>> sources;
  std::ifstream objects(argv[5]); std::string line;
  while (std::getline(objects,line)) {
    size_t tab=line.find('\t'); if (tab==std::string::npos) continue;
    std::string path=line.substr(0,tab), source=line.substr(tab+1);
    auto input=object::ObjectFile::createObjectFile(path);
    if (!input) {consumeError(input.takeError());continue;}
    auto &obj=*input->getBinary();
    for (auto symbol:obj.symbols()) {
      auto name=symbol.getName(); if (!name) {consumeError(name.takeError());continue;}
      if (!missing.count(name->str())) continue;
      auto type=symbol.getType(); if (!type) {consumeError(type.takeError());continue;}
      if (*type!=object::SymbolRef::ST_Function) continue;
      uint64_t size=object::ELFSymbolRef(symbol).getSize();
      auto found=symbols.find(name->str()); if (found==symbols.end()) continue;
      auto section=symbol.getSection(); if (!section) {consumeError(section.takeError());continue;}
      if (*section==obj.section_end()) continue;
      auto data=(*section)->getContents(); if (!data) {consumeError(data.takeError());continue;}
      uint64_t offset=cantFail(symbol.getAddress())-(*section)->getAddress();
      auto actual=symbolBytes(file,found->second);
      if (!actual) {consumeError(actual.takeError());continue;}
      bool match=size==actual->size() && offset+size<=data->size();
      // Ignore only relocation fields when comparing an unlinked object.
      std::set<uint64_t> relocated;
      for (auto relocationSection:obj.sections()) {
        auto relocatedSection=relocationSection.getRelocatedSection();
        if (!relocatedSection) {consumeError(relocatedSection.takeError());continue;}
        if (*relocatedSection!=*section) continue;
        for (auto relocation:relocationSection.relocations()) {
          unsigned width=relocation.getType()==1 ? 8 : 4;
          for (unsigned i=0;i<width;++i) relocated.insert(relocation.getOffset()+i);
        }
      }
      if (match) for (size_t i=0;i<size;++i)
        if (!relocated.count(offset+i) && uint8_t((*data)[offset+i])!=(*actual)[i]) {match=false;break;}
      sources[name->str()].push_back({source,path,match});
    }
  }
  struct Row {unsigned blocked;std::string name;json::Object data;};
  std::vector<Row> rows;
  unsigned absent=0,decodeFailed=0,withSources=0;
  for (auto &name:missing) {
    Names reached=ancestors(parents,name), blocked;
    for (auto &parent:reached) if (image.count(parent) && defined.count(parent)) blocked.insert(parent);
    json::Object row{{"function",name},{"closures_blocked",int64_t(blocked.size())},
      {"blocked_roots",names(blocked)},{"direct_ir_callers",names(parents[name])}};
    json::Array bindings;
    Names inlineCallers;
    for (auto &binding:constraints[name]) {
      inlineCallers.insert(binding.getString("caller")->str()); bindings.push_back(json::Object(binding));
    }
    row["inline_callers"]=names(inlineCallers);
    row["caller_constraints"]=std::move(bindings);
    row["calling_convention"]=!inlineCallers.empty() ?
      (parents[name].empty()?"inline-constraint ABI; bindings recorded, not inferred C ABI":
                            "mixed direct C ABI and inline-constraint observations") :
      (!parents[name].empty()?"direct LLVM calls: C ABI to be checked against declaration":
                             "no observed IR caller ABI; entry/address-only/assembly calls unresolved");
    if (auto *function=module->getFunction(name)) {
      std::string signature;raw_string_ostream stream(signature);
      function->getFunctionType()->print(stream);
      row["ir_signature"]=signature;
      row["llvm_calling_convention"]=unsigned(function->getCallingConv());
    }
    if (auto *alias=module->getNamedAlias(name)) {
      if (auto *function=dyn_cast<Function>(alias->getAliaseeObject())) {
        row["ir_alias_target"]=function->getName().str();
        row["ir_alias_target_has_body"]=!function->isDeclaration();
        if (auto *debug=function->getSubprogram())
          row["ir_alias_source"]=debug->getFile()->getFilename().str();
      }
    }
    if (auto found=moduleSymbols.aliases.find(name);found!=moduleSymbols.aliases.end()) {
      row["module_asm_alias_target"]=found->second;
      row["module_asm_alias_weak"]=moduleSymbols.weak.count(name)!=0;
      auto aliasExtent=symbols.find(name),targetExtent=symbols.find(found->second);
      bool same=aliasExtent!=symbols.end() && targetExtent!=symbols.end() &&
        aliasExtent->second.address==targetExtent->second.address &&
        aliasExtent->second.size==targetExtent->second.size;
      row["module_asm_alias_matches_image_extent"]=same;
      if (auto *target=module->getFunction(found->second)) {
        row["module_asm_alias_target_has_body"]=!target->isDeclaration();
        if (same) if (auto *debug=target->getSubprogram())
          row["module_asm_alias_target_source"]=debug->getFile()->getFilename().str();
      }
    }
    row["module_asm_label"]=moduleSymbols.labels.count(name)!=0;
    json::Array attribution;
    bool matched=false;
    for (auto &candidate:sources[name]) {
      attribution.push_back(json::Object{{"source",candidate.file},{"object",candidate.object},
        {"nonrelocated_bytes_match",candidate.bytesMatch}});
      matched|=candidate.bytesMatch;
    }
    if (!sources[name].empty()) ++withSources;
    row["source_candidates"]=std::move(attribution);
    row["source_status"]=matched?"matching assembled function":"unconfirmed; do not infer a .S source from name";
    auto symbol=symbols.find(name);
    if (symbol==symbols.end()) {++absent;row["decode_error"]="no sized linker-map symbol";}
    else {
      auto &sym=symbol->second;
      row["address"]=utohexstr(sym.address);row["size"]=int64_t(sym.size);
      json::Array sections;
      for (auto &record:records) if (record.address>=sym.address && record.address<sym.address+sym.size)
        sections.push_back(json::Object{{"section",record.section},{"offset",int64_t(record.address-sym.address)},
          {"target",utohexstr(record.target)},{"value",record.value},
          {"key",utohexstr(record.key)}, {"original_length",record.originalLength},
          {"replacement_length",record.replacementLength}});
      row["special_sections"]=std::move(sections);
      auto bytes=symbolBytes(file,sym);json::Object histogram;
      unsigned instructions=0;uint64_t offset=0;
      if (!bytes) {row["decode_error"]=toString(bytes.takeError());++decodeFailed;}
      else {
        while (offset<bytes->size()) {
          MCInst inst;uint64_t size=0;
          if (!decoder.decode(bytes->drop_front(offset),sym.address+offset,inst,size)) break;
          std::string opcode=decoder.opcodes->getName(inst.getOpcode()).str();
          auto count=histogram.getInteger(opcode);histogram[opcode]=count.value_or(0)+1;
          offset+=size;++instructions;
        }
        if (offset!=bytes->size()) {++decodeFailed;row["decode_error"]="undecodable bytes; extent retained";}
      }
      row["decoded_bytes"]=int64_t(offset);row["instruction_count"]=instructions;
      row["opcodes"]=std::move(histogram);
    }
    rows.push_back({unsigned(blocked.size()),name,std::move(row)});
  }
  std::sort(rows.begin(),rows.end(),[](auto &a,auto &b){return a.blocked!=b.blocked?a.blocked>b.blocked:a.name<b.name;});
  json::Array functions;for (auto &row:rows) functions.push_back(std::move(row.data));
  json::Object result{{"schema",1},{"read_only",true},{"image_functions",int64_t(image.size())},
    {"graph_source",fromIR?"original IR direct graph reconstructed with retained image catalog and linker map":"saved M2 graph"},
    {"missing_ir_bodies",int64_t(missing.size())},{"missing_map_extents",absent},
    {"decode_failures",decodeFailed},{"functions_with_source_candidates",withSources},
    {"module_asm_parse_failed",moduleSymbols.parseFailed},
    {"module_asm_diagnostics",moduleSymbols.diagnostics},
    {"ranking_graph","original M2 direct graph; MC inline observations are separate"},
    {"functions",std::move(functions)}};
  std::error_code error;raw_fd_ostream output(argv[7],error);
  if (error) {errs()<<error.message();return 1;}
  output<<formatv("{0:2}\n",json::Value(std::move(result)));
}
