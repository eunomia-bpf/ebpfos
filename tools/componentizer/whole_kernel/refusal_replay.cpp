// SPDX-License-Identifier: GPL-2.0-only
// Compare a pass before/after a refusal deletion on retained whole-image units.
// This is a compiler diagnostic; it does not load or execute any BPF program.
#include "llvm/Bitcode/BitcodeReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/raw_ostream.h"
#include <fstream>
#include <sstream>
#include <zlib.h>
using namespace llvm;

static std::string readUnit(const std::string &path) {
  gzFile file = gzopen(path.c_str(), "rb");
  if (!file) report_fatal_error("cannot open retained unit");
  std::string result;
  char buffer[65536];
  int count;
  while ((count = gzread(file, buffer, sizeof(buffer))) > 0)
    result.append(buffer, count);
  int error = gzclose(file);
  if (count < 0 || error != Z_OK) report_fatal_error("cannot read retained unit");
  return result;
}

static std::string run(StringRef input, PassPlugin &plugin) {
  LLVMContext context;
  auto parsed = parseBitcodeFile(MemoryBufferRef(input, "retained-unit"), context);
  if (!parsed) report_fatal_error(Twine(toString(parsed.takeError())));
  PassBuilder builder;
  plugin.registerPassBuilderCallbacks(builder);
  LoopAnalysisManager loops;
  FunctionAnalysisManager functions;
  CGSCCAnalysisManager calls;
  ModuleAnalysisManager modules;
  builder.registerModuleAnalyses(modules);
  builder.registerCGSCCAnalyses(calls);
  builder.registerFunctionAnalyses(functions);
  builder.registerLoopAnalyses(loops);
  builder.crossRegisterProxies(loops, functions, calls, modules);
  ModulePassManager passes;
  if (auto error = builder.parsePassPipeline(passes, "ebpfos-component-subprograms,verify"))
    report_fatal_error(Twine(toString(std::move(error))));
  passes.run(**parsed, modules);
  std::string output;
  raw_string_ostream stream(output);
  WriteBitcodeToFile(**parsed, stream);
  return output;
}

int main(int argc, char **argv) {
  if (argc != 5) {
    errs() << "refusal-replay BEFORE.so AFTER.so INPUT.tsv OUTPUT.csv\n";
    return 2;
  }
  auto before = PassPlugin::Load(argv[1]), after = PassPlugin::Load(argv[2]);
  if (!before || !after) {
    if (!before) errs() << toString(before.takeError());
    if (!after) errs() << toString(after.takeError());
    return 2;
  }
  std::ifstream input(argv[3]);
  std::ofstream output(argv[4]);
  if (!input || !output) return 2;
  output << "id,function,pass_outputs_equal\n";
  std::string line;
  unsigned units = 0, differences = 0;
  while (std::getline(input, line)) {
    std::istringstream row(line);
    std::string id, name, path;
    if (!std::getline(row, id, '\t') || !std::getline(row, name, '\t') ||
        !std::getline(row, path)) return 2;
    auto bytes = readUnit(path);
    bool equal = run(bytes, *before) == run(bytes, *after);
    differences += !equal;
    output << id << ',' << name << ',' << equal << '\n';
    if (++units % 100 == 0) output.flush();
    if (units % 1000 == 0) outs() << "units=" << units << " differences=" << differences << '\n';
  }
  outs() << "units=" << units << " differences=" << differences << '\n';
  return differences ? 1 : 0;
}
