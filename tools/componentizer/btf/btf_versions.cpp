// SPDX-License-Identifier: GPL-2.0-only
#include "btf_model.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/TypeFinder.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include <functional>
#include "llvm/Support/raw_ostream.h"
using namespace llvm;
static cl::opt<std::string> btfPath("btf");
static cl::opt<std::string> elfPath("elf");
static cl::opt<std::string> output("out",cl::Required);
static cl::opt<bool> sourceCache("source-cache",cl::init(false));
static cl::opt<std::string> sourceUnit("source-unit");
static std::string sourceName(StringRef value) {
  return value.split(".llvm.").first.str();
}
static e2::Json unitRoots() {
  LLVMContext context; SMDiagnostic diagnostic;
  auto module=parseIRFile(sourceUnit,diagnostic,context);
  if(!module) { diagnostic.print("btf-versions",errs()); exit(1); }
  std::set<std::string> names;
  SmallPtrSet<Metadata *,32> seen;
  std::function<void(Metadata *)> visit=[&](Metadata *metadata) {
    if(!metadata || !seen.insert(metadata).second || isa<DICompileUnit>(metadata) ||
       isa<DIFile>(metadata))return;
    if(auto *type=dyn_cast<DIType>(metadata);type && type->getTag()!=dwarf::DW_TAG_member)
      names.insert(sourceName(type->getName()));
    if(auto *function=dyn_cast<DISubprogram>(metadata)) {
      names.insert(sourceName(function->getName()));
      names.insert(sourceName(function->getLinkageName()));
    }
    if(auto *node=dyn_cast<MDNode>(metadata))
      for(auto &operand:node->operands())visit(operand.get());
  };
  auto attachments=[&](auto &value) {
    SmallVector<std::pair<unsigned,MDNode *>,8> nodes;
    value.getAllMetadata(nodes);
    for(auto &entry:nodes)visit(entry.second);
  };
  for(auto &global:module->global_values()) {
    names.insert(sourceName(global.getName()));
    if(auto *object=dyn_cast<GlobalObject>(&global))attachments(*object);
    if(auto *function=dyn_cast<Function>(&global))
      for(auto &instruction:instructions(function)) {
        attachments(instruction);
        for(auto &operand:instruction.operands())
          if(auto *metadata=dyn_cast<MetadataAsValue>(operand.get()))visit(metadata->getMetadata());
      }
  }
  for(auto &node:module->named_metadata())
    if(node.getName().starts_with("ebpfos."))
      for(auto *operand:node.operands())visit(operand);
  TypeFinder types; types.run(*module,true);
  for(auto *type:types) {
    auto name=type->getName();
    if(name.consume_front("struct.") || name.consume_front("union.")) {
      auto suffix=name.rsplit('.'); unsigned number;
      if(!suffix.second.empty() && !suffix.second.getAsInteger(10,number))name=suffix.first;
      names.insert(name.str());
    }
  }
  json::Array roots; for(auto &name:names)if(!name.empty())roots.push_back(name);
  return json::Object{{"source_roots",std::move(roots)}};
}
int main(int argc,char **argv) {
  cl::ParseCommandLineOptions(argc,argv);
  if(!sourceUnit.empty()) {
    auto roots=unitRoots();
    if(output=="-")outs()<<e2::canonical(roots)<<'\n';
    else e2::writeJson(output,roots);
    return 0;
  }
  e2::BtfModel model(btfPath,elfPath.empty()?0:e2::elfPointerSize(elfPath));
  e2::Json report(json::Object{{"type_versions",model.versionsJson()},
                             {"functions",model.functionsJson()}});
  if(sourceCache) {
    // Source lowering consumes type/layout/prototype information. Addresses
    // and DATASEC placement are bound by export/link, not Source compilation.
    std::set<std::string> shapes;
    json::Object graph, roots;
    std::map<uint32_t,std::vector<uint32_t>> tags;
    for(uint32_t id=1;id<model.typeCount();++id)
      if(btf_is_decl_tag(model.type(id)))tags[model.type(id)->type].push_back(id);
    for(uint32_t id=1;id<model.typeCount();++id) {
      auto *type=model.type(id);
      if(btf_is_datasec(type))continue;
      std::set<uint32_t> references;
      if(btf_is_composite(type)) {
        for(unsigned i=0;i<btf_vlen(type);++i)references.insert(btf_members(type)[i].type);
      } else if(btf_is_array(type)) {
        references.insert(btf_array(type)->type); references.insert(btf_array(type)->index_type);
      } else if(btf_is_func_proto(type)) {
        references.insert(type->type);
        for(unsigned i=0;i<btf_vlen(type);++i)references.insert(btf_params(type)[i].type);
      } else if(btf_is_ptr(type) || btf_is_mod(type) || btf_is_typedef(type) ||
                btf_is_func(type) || btf_is_var(type) || btf_is_decl_tag(type) ||
                btf_is_type_tag(type))references.insert(type->type);
      for(auto tag:tags[id])references.insert(tag);
      json::Array edges; for(auto reference:references)if(reference)edges.push_back(int64_t(reference));
      auto name=sourceName(model.name(id));
      if(name!="(anon)") {
        auto *ids=roots.getArray(name);
        if(!ids) { roots[name]=json::Array{}; ids=roots.getArray(name); }
        ids->push_back(int64_t(id));
      }
      std::string shape;
      if(btf_is_decl_tag(type)) {
        auto *target=model.type(type->type);
        auto name=model.name(type->type);
        auto suffix=name.find(".llvm.");
        if(suffix!=std::string::npos)name.resize(suffix);
        shape=e2::canonical(json::Array{"declaration_tag",model.name(id),
          btf_decl_tag(type)->component_idx,name,
          model.shape(btf_is_func(target) || btf_is_var(target)?target->type:type->type)});
      } else if(btf_is_func(type) || btf_is_var(type)) {
        auto name=model.name(id);
        auto suffix=name.find(".llvm.");
        if(suffix!=std::string::npos)name.resize(suffix);
        shape=e2::canonical(json::Array{btf_is_func(type)?"function":"variable",
          name, model.shape(type->type),
          btf_is_var(type)?btf_var(type)->linkage:btf_vlen(type)});
      } else shape=model.shape(id);
      shapes.insert(shape);
      graph[std::to_string(id)]=json::Object{{"shape",shape},{"references",std::move(edges)}};
    }
    json::Array values;for(const auto &shape:shapes)values.push_back(shape);
    report=json::Object{{"source_types",std::move(values)},{"roots",std::move(roots)},{"graph",std::move(graph)}};
  }
  if(output=="-") outs()<<e2::canonical(report)<<'\n';
  else e2::writeJson(output,report);
  auto &diagnostics=output=="-"?errs():outs();
  diagnostics<<"BTF_TYPES "<<model.layouts.size()<<" BTF_FUNCTIONS "<<model.functions.size()<<'\n';
}
