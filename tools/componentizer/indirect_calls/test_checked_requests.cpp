// SPDX-License-Identifier: GPL-2.0-only
// Check the entire selected class in one source module. Generated requests
// must be repeatable and leave source instructions/globals unchanged.
#include "../static_calls/pass.cpp"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/ModuleSlotTracker.h"
#include "llvm/Support/SourceMgr.h"
#include <fstream>
int main(int argc,char **argv) {
  if(argc!=5)return 2;
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=getLazyIRFileModule(argv[1],diagnostic,context,true);if(!module)return 2;
  if(auto error=module->materializeMetadata()){errs()<<toString(std::move(error));return 2;}
  std::ifstream scope(argv[3]);std::string name;SmallVector<Function *> functions;std::set<std::string> names;
  while(std::getline(scope,name)) {
    auto *f=module->getFunction(name);if(!f || !names.insert(name).second)return 2;
    if(auto error=f->materialize()){errs()<<toString(std::move(error));return 2;}
    functions.push_back(f);
  }
  auto bodies=[&] {
    std::string text;raw_string_ostream out(text);ModuleSlotTracker slots(module.get());
    for(auto *f:functions) {
      slots.incorporateFunction(*f);out<<f->getName();f->getFunctionType()->print(out);f->getAttributes().print(out);
      for(auto &i:instructions(f))i.print(out,slots);
    }
    return text;
  };
  auto before=bodies();std::map<GlobalVariable *,Constant *> initializers;
  for(auto &g:module->globals())initializers[&g]=g.hasInitializer()?g.getInitializer():nullptr;
  auto count=module->size();ModuleAnalysisManager analyses;RegisteredCheckedIndirectLower pass;
  unsetenv("EBPFOS_NATIVE_SET");unsetenv("EBPFOS_TYPE_BTF");unsetenv("EBPFOS_CHECKED_REQUESTS_OUT");
  if(!pass.run(*module,analyses).areAllPreserved() || bodies()!=before)return 1;
  setenv("EBPFOS_STATIC_CALL_BTF",argv[2],1);setenv("EBPFOS_CHECKED_REQUESTS_OUT",argv[4],1);
  if(!pass.run(*module,analyses).areAllPreserved() || bodies()!=before || module->size()!=count)return 1;
  for(auto &[g,initializer]:initializers)
    if((g->hasInitializer()?g->getInitializer():nullptr)!=initializer)return 1;
  auto first=MemoryBuffer::getFile(argv[4]);if(!first)return 1;
  PassBuilder builder;llvmGetPassPluginInfo().RegisterPassBuilderCallbacks(builder);
  builder.registerModuleAnalyses(analyses);ModulePassManager pipeline;
  if(auto error=builder.parsePassPipeline(pipeline,"ebpfos-checked-indirect-requests"))return 1;
  pipeline.run(*module,analyses);if(bodies()!=before)return 1;
  auto second=MemoryBuffer::getFile(argv[4]);if(!second || (*first)->getBuffer()!=(*second)->getBuffer())return 1;
  auto parsed=json::parse((*second)->getBuffer());if(!parsed || !parsed->getAsObject())return 1;
  auto *object=parsed->getAsObject();auto *calls=object->getArray("dispatch"),*references=object->getArray("references");
  if(!calls || !references || object->getBoolean("checked_status")!=true)return 1;
  for(auto *f:functions)if(verifyFunction(*f,&errs()))return 1;
  outs()<<json::Value(json::Object{{"functions",int64_t(functions.size())},
    {"dispatch_prototypes",int64_t(calls->size())},{"reference_targets",int64_t(references->size())},
    {"source_unchanged",true},{"repeatable",true},{"explicit_pipeline",true},{"registered",false},{"admitted",0}})<<'\n';
}
