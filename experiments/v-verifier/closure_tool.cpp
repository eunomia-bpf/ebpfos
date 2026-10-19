// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic source-closure extraction and exact-BTF fixture headers.
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/JSON.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include "../../tools/componentizer/idioms/assembly_dependencies.h"
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdarg>
#include <cstdio>
#include <fstream>
#include <map>
#include <set>
using namespace llvm;
static cl::opt<std::string> Input("input", cl::Required);
static cl::list<std::string> Roots("root", cl::OneOrMore);
static cl::list<std::string> SeedGlobals("global", cl::ZeroOrMore);
static cl::opt<std::string> Output("out", cl::Required);
static cl::opt<std::string> Graph("graph", cl::Required);
static cl::opt<std::string> Btf("btf");
static cl::opt<std::string> Header("header");
static cl::list<std::string> Types("type", cl::ZeroOrMore);
static cl::list<std::string> Enums("enum", cl::ZeroOrMore);
static cl::opt<bool> RetainMembers("retain-members",
    cl::desc("Keep every source member as a named direct-call body for pilot auditing"));
static cl::opt<bool> AllowRootInlining("allow-root-inlining",
    cl::desc("Allow ordinary LLVM component-local inlining of selected roots"));
static cl::opt<bool> LLVMOnly("llvm-only",
    cl::desc("Diagnostic LLVM projection only: do not follow assembly transfers"));
static cl::opt<std::string> Selection("selection",
    cl::desc("Write dependency-selected source names only, before LLVM extraction"));
static cl::opt<std::string> Diagnostics("diagnostics",
    cl::desc("Report all known dependency failures; failed scans emit no selection or bitcode"));

static void printType(void *context, const char *format, va_list args) {
  vfprintf(static_cast<FILE *>(context), format, args);
}

int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  LLVMContext context;
  SMDiagnostic diagnostic;
  auto source = parseIRFile(Input, diagnostic, context);
  if (!source) { diagnostic.print(argv[0], errs()); return 1; }
  SmallPtrSet<const GlobalValue *, 32> needed;
  SmallVector<const GlobalValue *, 32> work;
  std::set<std::string> roots(Roots.begin(), Roots.end());
  std::unique_ptr<assembly_dependencies::Decoder> decoder;
  std::map<std::pair<std::string, unsigned>, assembly_dependencies::Decoded> assemblyCache;
  SmallPtrSet<const Function *, 16> assemblyTargets;
  json::Array failures;
  auto reject = [&](const Twine &message) {
    if (Diagnostics.empty()) report_fatal_error(message);
    std::string text = message.str();
    errs() << text << '\n';
    failures.push_back(std::move(text));
  };
  auto add = [&](const GlobalValue *value) {
    if (needed.insert(value).second) work.push_back(value);
  };
  for (const auto &name : roots) {
    auto *function = source->getFunction(name);
    if (!function || function->isDeclaration()) {
      reject(Twine("missing source body: ") + name);
      continue;
    }
    add(function);
  }
  for (const auto &name : SeedGlobals) {
    auto *global = source->getGlobalVariable(name, true);
    if (!global || !global->hasInitializer()) {
      reject(Twine("missing source storage: ") + name);
      continue;
    }
    add(global);
  }
  std::ofstream graph(Graph);
  if (!graph) report_fatal_error("cannot write graph");
  graph << "caller\tcallee\tkind\n";
  const GlobalValue *owner = nullptr;
  std::set<std::pair<std::string, std::string>> references;
  std::function<void(const Value *)> dependency = [&](const Value *value) {
    if (auto *global = dyn_cast<GlobalValue>(value)) {
      if (!Diagnostics.empty() && owner) {
        auto edge = std::make_pair(owner->getName().str(), global->getName().str());
        if (references.insert(edge).second)
          graph << edge.first << '\t' << edge.second << "\tsource_reference\n";
      }
      add(global); return;
    }
    if (auto *constant = dyn_cast<Constant>(value))
      for (const Use &operand : constant->operands()) dependency(operand.get());
  };
  while (!work.empty()) {
    const GlobalValue *value = work.pop_back_val();
    owner = value;
    if (auto *function = dyn_cast<Function>(value)) {
      if (function->isIntrinsic()) continue;
      if (function->isDeclaration()) {
        reject(Twine("external source dependency: ") + function->getName());
        continue;
      }
      graph << function->getName().str() << "\t\tdefinition\n";
      for (const Instruction &instruction : instructions(function)) {
        if (auto *call = dyn_cast<CallBase>(&instruction)) {
          if (call->isInlineAsm()) {
            graph << function->getName().str() << "\t\tinline_assembly\n";
            // A named machine transfer is a source dependency even without
            // a corresponding LLVM operand. Keep the source instruction;
            // ABI binding and full decoding still belong to MC lowering.
            auto *assembly = cast<InlineAsm>(call->getCalledOperand());
            if (!LLVMOnly && !StringRef(assembly->getAsmString()).trim().empty()) {
              if (Triple(source->getTargetTriple()).getArch() != Triple::x86_64) {
                reject("assembly dependency selection requires x86_64 source IR");
                for (const Use &operand : instruction.operands()) dependency(operand.get());
                continue;
              }
              if (!decoder) decoder = std::make_unique<assembly_dependencies::Decoder>();
              auto key = std::make_pair(assembly->getAsmString(), unsigned(assembly->getDialect()));
              auto found = assemblyCache.find(key);
              if (found == assemblyCache.end())
                found = assemblyCache.emplace(key, decoder->decode(key.first, key.second)).first;
              for (const auto &name : found->second.runtimeStorage) {
                graph << function->getName().str() << '\t' << name << "\truntime_storage\n";
                auto *storage = source->getGlobalVariable(name, true);
                if (!storage) reject(Twine("missing runtime constant storage: ") + name);
                else add(storage);
              }
              for (const auto &transfer : found->second.transfers) {
                if (transfer.local) continue;
                if (transfer.target.empty()) {
                  graph.flush();
                  reject(Twine("unresolved assembly transfer in ") + function->getName() +
                      ": " + transfer.opcode + " " + transfer.expression);
                  continue;
                }
                // Both C and machine direct calls use the existing edge kind.
                graph << function->getName().str() << '\t' << transfer.target << "\tdirect\n";
                graph.flush();
                auto *target = source->getFunction(transfer.target);
                if (!target || target->isDeclaration()) {
                  reject(Twine("missing assembly callee body: ") + function->getName() +
                      " -> " + transfer.target);
                  continue;
                }
                // C-call convention normalization cannot update registers in
                // a literal assembly caller. Such an ABI needs its own bind.
                if (target->getCallingConv() != CallingConv::C)
                  reject(Twine("assembly callee requires calling-convention binding: ") +
                      transfer.target);
                assemblyTargets.insert(target);
                add(target);
              }
            }
            // Partial decoding never establishes absence of other transfers.
            // Unsupported original assembly remains for the emission pass to
            // reject. Visit explicit operands for their storage dependencies.
          } else {
            auto *callee = dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts());
            if (!callee) reject(Twine("closure needs indirect-call resolution in ") + function->getName());
            if (callee && !callee->isIntrinsic())
              graph << function->getName().str() << '\t' << callee->getName().str()
                    << "\tdirect\n";
          }
        }
        for (const Use &operand : instruction.operands()) dependency(operand.get());
      }
    } else if (auto *global = dyn_cast<GlobalVariable>(value)) {
      if (!global->hasInitializer()) {
        reject(Twine("external storage dependency: ") + global->getName());
        continue;
      }
      dependency(global->getInitializer());
    } else {
      reject(Twine("closure needs alias/ifunc resolution: ") + value->getName());
      // A diagnostic may inventory an alias's known operand without claiming
      // that its linkage or ABI is resolved for extraction.
      if (auto *alias = dyn_cast<GlobalAlias>(value)) dependency(alias->getAliasee());
    }
  }
  graph.flush();
  if (!Diagnostics.empty()) {
    unsigned functions = 0, declarations = 0, globals = 0, externalStorage = 0;
    for (const GlobalValue *value : needed) {
      if (auto *function = dyn_cast<Function>(value)) {
        if (function->isIntrinsic()) continue;
        if (function->isDeclaration()) ++declarations; else ++functions;
      } else if (auto *global = dyn_cast<GlobalVariable>(value)) {
        ++globals;
        externalStorage += !global->hasInitializer();
      }
    }
    bool failed = !failures.empty();
    std::error_code error;
    raw_fd_ostream report(Diagnostics, error, sys::fs::OF_None);
    if (error) report_fatal_error(Twine(error.message()));
    report << formatv("{0:2}\n", json::Value(json::Object{
        {"defined_functions", functions}, {"declared_functions", declarations},
        {"storage_objects", globals}, {"external_storage", externalStorage},
        {"failures", std::move(failures)},
        {"module_assembly_present", !source->getModuleInlineAsm().empty()},
        {"complete_machine_decoding_claimed", false}}));
    report.flush();
    if (report.has_error()) report_fatal_error("cannot write dependency diagnostics");
    // Never turn an incomplete inventory into an extraction/admission input.
    if (failed) return 1;
  }
  if (!Selection.empty()) {
    // Standard recursive llvm-extract only follows LLVM operands. Discover
    // machine callees in the original module before that projection removes
    // otherwise unused definitions. This list selects existing IR, never
    // generates or changes source bodies. File assembly is not decoded here.
    std::set<std::string> functions, globals;
    for (const GlobalValue *value : needed) {
      if (auto *function = dyn_cast<Function>(value)) {
        if (!function->isIntrinsic()) functions.insert(function->getName().str());
      } else if (isa<GlobalVariable>(value)) globals.insert(value->getName().str());
    }
    json::Array functionNames, globalNames;
    for (const auto &name : functions) functionNames.push_back(name);
    for (const auto &name : globals) globalNames.push_back(name);
    std::error_code error;
    raw_fd_ostream selected(Selection, error, sys::fs::OF_None);
    if (error) report_fatal_error(Twine(error.message()));
    selected << formatv("{0:2}\n", json::Value(json::Object{
        {"functions", std::move(functionNames)}, {"globals", std::move(globalNames)},
        {"module_assembly_present", !source->getModuleInlineAsm().empty()},
        {"complete_machine_decoding_claimed", false}}));
    selected.flush();
    if (selected.has_error()) report_fatal_error("cannot write source selection");
    return 0;
  }
  ValueToValueMapTy mapping;
  auto result = CloneModule(*source, mapping,
      [&](const GlobalValue *value) { return needed.contains(value); });
  // Unrelated file assembly is not silently discarded by this extractor.
  if (!result->getModuleInlineAsm().empty())
    report_fatal_error("source module needs file-assembly componentization");
  for (auto it = result->global_begin(); it != result->global_end();) {
    auto &global = *it++;
    if (global.use_empty() && !global.hasInitializer()) global.eraseFromParent();
  }
  for (auto it = result->begin(); it != result->end();) {
    auto &function = *it++;
    if (function.isDeclaration()) {
      if (function.use_empty()) function.eraseFromParent();
      continue;
    }
    function.setLinkage(roots.count(function.getName().str())
        ? GlobalValue::ExternalLinkage : GlobalValue::InternalLinkage);
    function.setVisibility(GlobalValue::DefaultVisibility);
    function.setCallingConv(CallingConv::C);
    function.setSection(".text");
    function.removeFnAttr("target-cpu");
    function.removeFnAttr("target-features");
    function.removeFnAttr("tune-cpu");
    // Native profiling entry instrumentation is outside the tested source
    // closure and has no BPF form. Remove it at the LLVM origin in both arms.
    function.removeFnAttr("fentry-call");
    function.removeFnAttr("fentry-record");
    function.removeFnAttr("patchable-function-entry");
    function.removeFnAttr("patchable-function-prefix");
    function.removeFnAttr(Attribute::OptimizeForSize);
    function.removeFnAttr(Attribute::MinSize);
    if ((RetainMembers || roots.count(function.getName().str())) &&
        !(AllowRootInlining && roots.count(function.getName().str()))) {
      function.removeFnAttr(Attribute::AlwaysInline);
      function.addFnAttr(Attribute::NoInline);
    }
    for (auto &instruction : instructions(function))
      if (auto *call = dyn_cast<CallBase>(&instruction))
        if (auto *callee = dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts()))
          if (!callee->isIntrinsic()) call->setCallingConv(CallingConv::C);
  }
  // LLVM cannot see a literal assembly symbol as a function use. Retain its
  // original body and ABI through native optimization; never fabricate a C
  // call or convert its instructions here. The BPF arm must still lower it.
  SmallVector<GlobalValue *, 16> retainedAssembly;
  SmallVector<const Function *, 16> orderedTargets(assemblyTargets.begin(), assemblyTargets.end());
  llvm::sort(orderedTargets, [](const Function *left, const Function *right) {
    return left->getName() < right->getName();
  });
  for (const Function *target : orderedTargets)
    retainedAssembly.push_back(cast<GlobalValue>(mapping.lookup(target)));
  if (!retainedAssembly.empty()) appendToCompilerUsed(*result, retainedAssembly);
  if (verifyModule(*result, &errs())) return 1;
  std::error_code error;
  raw_fd_ostream output(Output, error, sys::fs::OF_None);
  if (error) report_fatal_error(Twine(error.message()));
  WriteBitcodeToFile(*result, output);
  if (!Header.empty()) {
    auto *btf = btf__parse(Btf.c_str(), nullptr);
    if (!btf || libbpf_get_error(btf)) report_fatal_error("cannot parse fixture BTF");
    FILE *header = fopen(Header.c_str(), "w");
    if (!header) report_fatal_error("cannot write fixture header");
    auto *dump = btf_dump__new(btf, printType, header, nullptr);
    if (!dump || libbpf_get_error(dump)) report_fatal_error("cannot create BTF dumper");
    fputs("/* Generated from the exact source image's BTF. */\n", header);
    for (const auto &name : Types) {
      int id = btf__find_by_name_kind(btf, name.c_str(), BTF_KIND_STRUCT);
      if (id <= 0 || btf_dump__dump_type(dump, id))
        report_fatal_error(Twine("missing fixture struct: ") + name);
      outs() << name << '\t' << btf__resolve_size(btf, id) << '\n';
    }
    for (const auto &name : Enums) {
      int id = btf__find_by_name_kind(btf, name.c_str(), BTF_KIND_ENUM);
      if (id <= 0)
        id = btf__find_by_name_kind(btf, name.c_str(), BTF_KIND_ENUM64);
      if (id <= 0 || btf_dump__dump_type(dump, id))
        report_fatal_error(Twine("missing fixture enum: ") + name);
      outs() << name << '\t' << btf__resolve_size(btf, id) << '\n';
    }
    btf_dump__free(dump); fclose(header); btf__free(btf);
  }
}
