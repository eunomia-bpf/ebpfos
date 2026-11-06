// SPDX-License-Identifier: GPL-2.0-only
#include "btf_model.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/raw_ostream.h"
using namespace llvm;
static cl::opt<std::string> btfPath("btf",cl::Required);
static cl::opt<std::string> elfPath("elf");
static cl::opt<std::string> output("out",cl::Required);
static cl::opt<bool> sourceCache("source-cache",cl::init(false));
int main(int argc,char **argv) {
  cl::ParseCommandLineOptions(argc,argv);
  e2::BtfModel model(btfPath,elfPath.empty()?0:e2::elfPointerSize(elfPath));
  e2::Json report(json::Object{{"type_versions",model.versionsJson()},
                             {"functions",model.functionsJson()}});
  if(sourceCache) {
    // Source lowering consumes type/layout/prototype information. Addresses
    // and DATASEC placement are bound by export/link, not Source compilation.
    std::set<std::string> shapes;
    for(uint32_t id=1;id<model.typeCount();++id) {
      auto *type=model.type(id);
      if(btf_is_datasec(type))continue;
      if(btf_is_decl_tag(type)) {
        auto *target=model.type(type->type);
        auto name=model.name(type->type);
        auto suffix=name.find(".llvm.");
        if(suffix!=std::string::npos)name.resize(suffix);
        shapes.insert(e2::canonical(json::Array{"declaration_tag",model.name(id),
          btf_decl_tag(type)->component_idx,name,
          model.shape(btf_is_func(target) || btf_is_var(target)?target->type:type->type)}));
      } else if(btf_is_func(type) || btf_is_var(type)) {
        auto name=model.name(id);
        auto suffix=name.find(".llvm.");
        if(suffix!=std::string::npos)name.resize(suffix);
        shapes.insert(e2::canonical(json::Array{btf_is_func(type)?"function":"variable",
          name, model.shape(type->type),
          btf_is_var(type)?btf_var(type)->linkage:btf_vlen(type)}));
      } else shapes.insert(model.shape(id));
    }
    json::Array values;for(const auto &shape:shapes)values.push_back(shape);
    report=json::Object{{"source_types",std::move(values)}};
  }
  if(output=="-") outs()<<e2::canonical(report)<<'\n';
  else e2::writeJson(output,report);
  auto &diagnostics=output=="-"?errs():outs();
  diagnostics<<"BTF_TYPES "<<model.layouts.size()<<" BTF_FUNCTIONS "<<model.functions.size()<<'\n';
}
