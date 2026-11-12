// SPDX-License-Identifier: GPL-2.0-only
#include "btf_model.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/raw_ostream.h"
using namespace llvm;
static cl::opt<std::string> btfPath("btf");
static cl::opt<std::string> elfPath("elf");
static cl::opt<std::string> output("out",cl::Required);
static cl::opt<bool> fieldSummary("field-summary",cl::desc("Report shallow BTF field identities without expanding every reachable layout"));
int main(int argc,char **argv) {
  cl::ParseCommandLineOptions(argc,argv);
  e2::BtfModel model(btfPath,elfPath.empty()?0:e2::elfPointerSize(elfPath),fieldSummary);
  e2::Json report(json::Object{{"type_versions",model.versionsJson()},
                             {"functions",model.functionsJson()}});
  if(output=="-") outs()<<e2::canonical(report)<<'\n';
  else e2::writeJson(output,report);
  auto &diagnostics=output=="-"?errs():outs();
  diagnostics<<"BTF_TYPES "<<model.layouts.size()<<" BTF_FUNCTIONS "<<model.functions.size()<<'\n';
}
