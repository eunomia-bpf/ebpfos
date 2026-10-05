// SPDX-License-Identifier: GPL-2.0-only
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include "scopes.h"
#include <fstream>
using namespace llvm;
static cl::opt<std::string> Input("input", cl::Required);
static cl::opt<std::string> Members("members", cl::Required);
static cl::opt<std::string> Effects("effects", cl::Required);
static cl::opt<std::string> Pairs("pairs", cl::Required);
static cl::opt<bool> Native("native-preempt-candidates", cl::init(false));
static cl::opt<std::string> NativeAddresses("native-addresses", cl::init(""));
int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  LLVMContext context;
  SMDiagnostic error;
  auto module = parseIRFile(Input, error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  std::ifstream members(Members);
  if (!members) return 1;
  std::error_code ec;
  raw_fd_ostream effects(Effects, ec);
  if (ec) return 1;
  raw_fd_ostream pairs(Pairs, ec);
  if (ec) return 1;
  effects << "function\tstatus\tpreempt_opens\tpreempt_closes\trcu_opens\trcu_closes\n";
  pairs << "entry\tscope\topen_function\topen_site\tclose_function\tclose_site\n";
  std::map<std::string, uint64_t> addresses;
  if (!NativeAddresses.empty()) {
    std::ifstream table(NativeAddresses);
    if (!table) return 1;
    std::string symbol, hex;
    while (table >> symbol >> hex) {
      uint64_t address;
      if (StringRef(hex).getAsInteger(16, address)) return 1;
      addresses[symbol] = address;
    }
    if (!table.eof()) return 1;
  }
  component_scopes::Analysis analysis(*module, Native, &addresses);
  std::string name;
  unsigned joined = 0, unresolved = 0, balanced = 0, split = 0;
  while (members >> name) {
    auto *function = module->getFunction(name);
    if (!function || function->isDeclaration()) return 1;
    auto effect = analysis.function(function);
    effects << name << '\t';
    if (!effect) { effects << "unresolved\t-\t-\t-\t-\n"; ++unresolved; continue; }
    bool complete = effect->balanced();
    effects << (complete ? "balanced-explicit-effects" : "caller-held-explicit-effects");
    for (unsigned kind = 0; kind < 2; ++kind)
      effects << '\t' << effect->opens[kind].size() << '\t' << effect->closes[kind].size();
    effects << '\n';
    if (!complete) { ++split; continue; }
    ++balanced;
    for (const auto &pair : effect->pairs) { pairs << name << '\t' << pair << '\n'; ++joined; }
  }
  outs() << "LK_SCOPE_INVENTORY balanced=" << balanced << " caller_held=" << split
         << " unresolved=" << unresolved << " pair_instances=" << joined
         << " native_candidates=" << Native
         << " limit=placement-candidates-only-native-imports-unmodelled\n";
}
