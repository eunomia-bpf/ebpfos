// SPDX-License-Identifier: GPL-2.0-only
// Metadata-only check of every original target of one complete C prototype.
#include "checked_dispatch.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=4)return 2;unsigned requested=0;if(StringRef(argv[3]).getAsInteger(10,requested))return 2;
  LLVMContext context;SMDiagnostic error;
  auto module=getLazyIRFileModule(argv[1],error,context,true);if(!module)return 2;
  if(auto e=module->materializeMetadata())return 2;
  ebpfos::ImageTypes types(argv[2],module->getDataLayout());
  json::Array rows;unsigned accepted=0;
  for(unsigned id=1;id<btf__type_cnt(types.image.data);++id) {
    auto *type=types.image.type(id);if(!btf_is_func(type))continue;
    std::set<std::pair<unsigned,unsigned>> graph;
    if(!types.image.sameGraph(requested,type->type,graph))continue;
    auto *function=module->getFunction(types.image.name(id));if(!function || function->isDeclaration())continue;
    if(auto e=function->materialize())return 2;
    auto *scope=function->getSubprogram();std::set<std::pair<unsigned,DIType *>> described;
    bool abi=ebpfos::CheckedDispatch::nativeABI(*function,types,type->type);
    bool source=scope && scope->getType() && types.describes(type->type,scope->getType(),described,true,true);
    json::Object row{{"function",function->getName()},{"prototype",type->type},
      {"physical_arguments",function->arg_size()},{"native_abi",abi},{"complete_source_type",source},
      {"body_materialized",!function->isMaterializable()}};
    if(!source && scope && scope->getType())if(auto mismatch=types.describeMismatch(type->type,scope->getType(),true,true)) {
      auto *expected=types.image.type(mismatch->type);auto *actual=mismatch->description;
      row["mismatch"]=json::Object{{"btf_type",mismatch->type},{"btf_name",types.image.name(mismatch->type)},
        {"btf_kind",expected ? btf_kind(expected) : 0},{"debug_name",actual ? actual->getName() : "void"},
        {"debug_tag",actual ? actual->getTag() : 0},
        {"debug_parameters",scope->getType()->getTypeArray().size()-1}};
    }
    rows.push_back(std::move(row));
    accepted+=abi && source;
  }
  outs()<<formatv("{0:2}\n",json::Value(json::Object{{"targets",std::move(rows)},
    {"abi_and_source_match",accepted},{"admitted",0},{"kvm",false}}));
}
