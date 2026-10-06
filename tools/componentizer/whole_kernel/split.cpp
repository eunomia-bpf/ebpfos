// SPDX-License-Identifier: GPL-2.0-only
// Inventory one LTO module and clone a direct-call closure for each definition.
#include "llvm/ADT/DenseSet.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/ADT/STLExtras.h"
#include "llvm/ADT/StringExtras.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/GlobalIFunc.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Metadata.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/Signals.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include "llvm/Analysis/ValueTracking.h"

#include <algorithm>
#include <chrono>
#include <cstdlib>
#include <fstream>
#include <functional>
#include <memory>
#include <map>
#include <set>
#include <string>
#include <vector>

using namespace llvm;

static cl::opt<std::string> Input("input", cl::Required);
static cl::opt<std::string> Out("out", cl::Required);
static cl::opt<unsigned> Start("start", cl::init(0));
static cl::opt<unsigned> Count("count", cl::init(0));
static cl::opt<std::string> SelectionFile("selection-file", cl::init(""));
static cl::opt<bool> ConstantCallbacks("constant-callbacks", cl::init(false));
static cl::opt<std::string> NativeAddresses("native-addresses", cl::init(""));
static cl::opt<bool> CutNativeCallees("cut-native-callees", cl::init(false));
// Native imports cannot use BPF's private argument/result frames. Keep an
// available source body so the ABI pass can lower both sides of that edge.
static cl::opt<bool> WideAbiFallback("wide-abi-fallback", cl::init(true));
static cl::opt<std::string> NativeBtfFunctions("native-btf-functions", cl::init(""));
static cl::opt<std::string> ProviderCoverage("provider-coverage", cl::init(""));
static cl::opt<std::string> ProviderTargets("provider-targets", cl::init(""));
static cl::opt<std::string> DeniedNativeImports("denied-native-imports", cl::init(""));
static cl::opt<std::string> DeniedNativeTargets("denied-native-targets", cl::init(""));
static cl::opt<std::string> NativeAuthorityReport("native-authority-report", cl::init(""));
static cl::opt<std::string> NonSleepingFunctions("non-sleeping-functions", cl::init(""));
static cl::opt<std::string> ArgumentWrites("argument-writes", cl::init(""));

// BTF carries types, not sleepability. Restrict non-sleepable native imports
// to matching-image bodies with no visible effects or unknown calls. LLVM's
// memory and side-effect attributes also prove pure value intrinsics safe.
static bool readOnlyBody(const Function &function,
                         SmallPtrSetImpl<const Function *> &callees) {
  if (function.isDeclaration() || function.isVarArg()) return false;
  for (const Instruction &instruction : instructions(function)) {
    if (auto *call = dyn_cast<CallBase>(&instruction)) {
      Function *callee = call->getCalledFunction();
      if (!callee) return false;
      if (!callee->isIntrinsic()) {
        callees.insert(callee);
      } else if (!(callee->getName().starts_with("llvm.dbg.") ||
            callee->getName().starts_with("llvm.lifetime.") ||
            callee->getName() == "llvm.assume" ||
            callee->getName() == "llvm.experimental.noalias.scope.decl" ||
            (call->doesNotAccessMemory() && !call->mayHaveSideEffects())))
        return false;
    }
    if (isa<StoreInst>(instruction) || isa<AtomicRMWInst>(instruction) ||
        isa<AtomicCmpXchgInst>(instruction) || isa<FenceInst>(instruction) ||
        isa<VAArgInst>(instruction))
      return false;
    if (auto *load = dyn_cast<LoadInst>(&instruction))
      if (load->isVolatile() || load->isAtomic()) return false;
  }
  return true;
}

static DenseSet<const Function *> readOnlyBodies(const Module &module) {
  DenseMap<const Function *, unsigned> pending;
  DenseMap<const Function *, SmallVector<const Function *, 4>> callers;
  SmallVector<const Function *, 32> ready;
  for (const Function &function : module) {
    SmallPtrSet<const Function *, 8> callees;
    if (!readOnlyBody(function, callees)) continue;
    pending[&function] = callees.size();
    if (callees.empty()) ready.push_back(&function);
    for (const Function *callee : callees)
      callers[callee].push_back(&function);
  }
  DenseSet<const Function *> proven;
  while (!ready.empty()) {
    const Function *function = ready.pop_back_val();
    proven.insert(function);
    for (const Function *caller : callers[function])
      if (--pending[caller] == 0) ready.push_back(caller);
  }
  // Unknown callees, rejected bodies and recursion never enter the worklist.
  return proven;
}

namespace ebpfos {
struct ArgumentWrite {
  unsigned argument;
  uint64_t offset;
  uint64_t bytes;
};

inline bool argumentWrites(const llvm::Function &function,
                          const llvm::DenseSet<const llvm::Function *> &readOnly,
                          llvm::SmallVectorImpl<ArgumentWrite> &writes) {
  using namespace llvm;
  if (function.isDeclaration() || function.isVarArg()) return false;
  const DataLayout &layout = function.getParent()->getDataLayout();
  for (const Instruction &instruction : instructions(function)) {
    if (isa<PtrToIntInst>(instruction) || isa<IntToPtrInst>(instruction)) return false;
    if (auto *store = dyn_cast<StoreInst>(&instruction)) {
      if (store->isAtomic() || store->isVolatile() ||
          !store->getValueOperand()->getType()->isIntegerTy()) return false;
      int64_t offset = 0;
      const Value *base = GetPointerBaseWithConstantOffset(
          store->getPointerOperand(), offset, layout);
      if (isa<AllocaInst>(base)) continue;
      auto *argument = dyn_cast<Argument>(base);
      if (!argument || offset < 0) return false;
      auto bytes = layout.getTypeStoreSize(store->getValueOperand()->getType());
      if (bytes.isScalable()) return false;
      writes.push_back({argument->getArgNo(), static_cast<uint64_t>(offset),
                        bytes.getFixedValue()});
    } else if (auto *load = dyn_cast<LoadInst>(&instruction)) {
      if (load->isAtomic() || load->isVolatile()) return false;
    } else if (auto *call = dyn_cast<CallBase>(&instruction)) {
      Function *callee = call->getCalledFunction();
      if (!callee || (!readOnly.contains(callee) &&
          !(callee->isIntrinsic() &&
            (callee->getName().starts_with("llvm.dbg.") ||
             callee->getName().starts_with("llvm.lifetime.") ||
             callee->getName() == "llvm.assume" ||
             (call->doesNotAccessMemory() && !call->mayHaveSideEffects())))))
        return false;
    } else if (isa<AtomicRMWInst>(instruction) ||
               isa<AtomicCmpXchgInst>(instruction) || isa<FenceInst>(instruction) ||
               isa<VAArgInst>(instruction)) return false;
  }
  // Local stores alone don't provide an argument mutation contract.
  return !writes.empty();
}
} // namespace ebpfos

static std::map<std::string, uint64_t> readNativeAddresses() {
  std::map<std::string, uint64_t> addresses;
  const char *environment = std::getenv("EBPFOS_NATIVE_ADDRESSES");
  std::string path = NativeAddresses.empty() && environment ? environment
                                                    : NativeAddresses.getValue();
  if (path.empty()) return addresses;
  std::ifstream input(path);
  if (!input) report_fatal_error("cannot read matching-image native addresses");
  std::string name, hex;
  while (input >> name >> hex) {
    size_t parsed = 0;
    uint64_t address = std::stoull(hex, &parsed, 16);
    if (parsed != hex.size())
      report_fatal_error(Twine("invalid native address for ") + name);
    auto [found, inserted] = addresses.emplace(name, address);
    if (!inserted && found->second != address)
      report_fatal_error(Twine("ambiguous native address for ") + name);
  }
  return addresses;
}

static std::set<std::string> readNativeBtfFunctions() {
  std::set<std::string> names;
  if (NativeBtfFunctions.empty()) return names;
  std::ifstream input(NativeBtfFunctions);
  if (!input) report_fatal_error("cannot read matching-image BTF functions");
  std::string name;
  while (input >> name) names.insert(name);
  return names;
}

static std::set<std::string> readDeniedNativeImports() {
  std::set<std::string> names;
  if (DeniedNativeImports.empty()) return names;
  std::ifstream input(DeniedNativeImports);
  if (!input) report_fatal_error("cannot read stock-verifier denied imports");
  std::string name;
  while (input >> name) names.insert(name);
  return names;
}

static std::set<std::string> readAuthorityPermitted() {
  std::set<std::string> names;
  if (NativeAuthorityReport.empty()) return names;
  std::ifstream input(NativeAuthorityReport);
  if (!input) report_fatal_error("cannot read C++ native authority report");
  std::string line;
  if (!std::getline(input, line)) report_fatal_error("empty native authority report");
  SmallVector<StringRef, 16> header;
  StringRef(line).split(header, '\t');
  auto column = [&](StringRef name) {
    auto found = std::find(header.begin(), header.end(), name);
    if (found == header.end())
      report_fatal_error(Twine("native authority report lacks ") + name);
    return unsigned(found - header.begin());
  };
  unsigned symbol = column("symbol"), status = column("status");
  unsigned columns = header.size();
  while (std::getline(input, line)) {
    SmallVector<StringRef, 16> cells;
    StringRef(line).split(cells, '\t');
    if (cells.size() != columns)
      report_fatal_error("malformed native authority report row");
    if (cells[status] == "eligible") names.insert(cells[symbol].str());
  }
  return names;
}

static std::map<unsigned, std::set<std::string>> readDeniedNativeTargets() {
  std::map<unsigned, std::set<std::string>> targets;
  if (DeniedNativeTargets.empty()) return targets;
  std::ifstream input(DeniedNativeTargets);
  if (!input) report_fatal_error("cannot read denied native targets");
  std::string line;
  if (!std::getline(input, line) || line != "id\tcallee")
    report_fatal_error("denied native targets require id and callee columns");
  while (std::getline(input, line)) {
    SmallVector<StringRef, 2> cells;
    StringRef(line).split(cells, '\t');
    unsigned id;
    if (cells.size() != 2 || cells[0].getAsInteger(10, id) || cells[1].empty())
      report_fatal_error("malformed denied native target");
    targets[id].insert(cells[1].str());
  }
  return targets;
}

static std::set<std::string> readVerifiedProviders() {
  std::set<std::string> names;
  if (ProviderCoverage.empty()) return names;
  std::ifstream input(ProviderCoverage);
  if (!input) report_fatal_error("cannot read provider coverage");
  std::string line;
  if (!std::getline(input, line)) report_fatal_error("empty provider coverage");
  SmallVector<StringRef, 32> header;
  StringRef(line).split(header, '\t');
  auto column = [&](StringRef name) {
    auto found = std::find(header.begin(), header.end(), name);
    if (found == header.end())
      report_fatal_error(Twine("provider coverage lacks ") + name);
    return unsigned(found - header.begin());
  };
  unsigned function = column("function");
  auto verifiedColumn = std::find(header.begin(), header.end(), "verified");
  auto acceptedColumn = std::find(header.begin(), header.end(), "accepted");
  if (verifiedColumn == header.end() && acceptedColumn == header.end())
    report_fatal_error("provider coverage lacks guest verdict");
  unsigned verdict = (verifiedColumn != header.end() ? verifiedColumn :
                      acceptedColumn) - header.begin();
  bool accepted = verifiedColumn == header.end();
  auto compiledColumn = std::find(header.begin(), header.end(), "bpf_codegen");
  unsigned compiled = compiledColumn - header.begin();
  unsigned columns = header.size();
  header.clear();
  while (std::getline(input, line)) {
    SmallVector<StringRef, 32> cells;
    StringRef(line).split(cells, '\t');
    if (cells.size() != columns)
      report_fatal_error("malformed provider coverage row");
    // A successful stock-verifier guest load already implies codegen passed.
    if (cells[verdict] == (accepted ? "1" : "pass") &&
        (compiled == columns || cells[compiled] == "pass"))
      names.insert(cells[function].str());
  }
  return names;
}

static std::map<unsigned, std::set<std::string>> readProviderTargets(
    const std::set<std::string> &verified) {
  std::map<unsigned, std::set<std::string>> targets;
  if (ProviderTargets.empty()) return targets;
  std::ifstream input(ProviderTargets);
  if (!input) report_fatal_error("cannot read provider targets");
  std::string line;
  if (!std::getline(input, line) || line != "id\tcallee")
    report_fatal_error("provider targets require id and callee columns");
  while (std::getline(input, line)) {
    SmallVector<StringRef, 2> cells;
    StringRef(line).split(cells, '\t');
    unsigned id;
    if (cells.size() != 2 || cells[0].getAsInteger(10, id) ||
        !verified.count(cells[1].str()))
      report_fatal_error("provider target is malformed or not admitted");
    targets[id].insert(cells[1].str());
  }
  return targets;
}

static Function *directCallee(const CallBase &call) {
  // The whole-module MC pass has decoded a register-preserving assembly
  // wrapper. Its eventual typed call participates in the same native cut,
  // authority and dependency decisions as a source IR call.
  if (MDNode *record = call.getMetadata("ebpfos.asm.native-call"))
    if (record->getNumOperands() == 2)
      if (auto *reference = dyn_cast<ValueAsMetadata>(record->getOperand(1)))
        if (auto *callee = dyn_cast<Function>(reference->getValue())) return callee;
  Value *target = call.getCalledOperand()->stripPointerCasts();
  while (auto *alias = dyn_cast<GlobalAlias>(target)) {
    // An overridable alias does not identify its eventual callee.
    if (alias->isInterposable()) return nullptr;
    target = alias->getAliasee()->stripPointerCasts();
  }
  return dyn_cast<Function>(target);
}

struct Closure {
  DenseSet<const GlobalValue *> globals;
  DenseSet<const Function *> functions;
  DenseSet<const Function *> nativeImports;
  DenseSet<const Function *> missingBtf;
  DenseSet<const Function *> compiledExports;
  DenseSet<const Function *> providerDependenciesVisited;
  DenseSet<const Function *> deniedFallbacks;
  DenseSet<const Function *> abiFallbacks;
  DenseSet<const Function *> unavailableImports;
  const std::map<std::string, uint64_t> *nativeAddresses = nullptr;
  const std::set<std::string> *nativeBtfFunctions = nullptr;
  const std::set<std::string> *verifiedProviders = nullptr;
  const std::set<std::string> *providerTargets = nullptr;
  const std::set<std::string> *deniedNativeImports = nullptr;
  const std::set<std::string> *authorityPermitted = nullptr;
  unsigned constantCallbackArgs = 0;

  void visitData(Value *value) {
    if (!value) return;
    value = value->stripPointerCasts();
    if (auto *global = dyn_cast<GlobalValue>(value)) {
      if (isa<Function>(global) || !globals.insert(global).second) return;
      if (auto *variable = dyn_cast<GlobalVariable>(global)) {
        if (variable->hasInitializer()) visitData(variable->getInitializer());
      } else if (auto *alias = dyn_cast<GlobalAlias>(global)) {
        visitData(alias->getAliasee());
      }
    } else if (auto *constant = dyn_cast<Constant>(value)) {
      for (Value *operand : constant->operands()) visitData(operand);
    }
  }

  void visitFunction(Function *function, bool root = false,
                     bool providerDependency = false) {
    if (!unavailableImports.empty()) return;
    bool compiledProvider = !root && nativeAddresses &&
        nativeAddresses->count(function->getName().str()) &&
        !function->isDeclaration() && verifiedProviders &&
        verifiedProviders->count(function->getName().str()) &&
        (!providerTargets || providerTargets->count(function->getName().str()) ||
         providerDependency);
    if (compiledProvider) {
      // A selected provider may expose another admitted callee absent from
      // the provisional import manifest. Bind that dependency too. A sibling
      // may already have visited it as native, so promotion must precede the
      // visited check and remove its old binding regardless of traversal order.
      compiledExports.insert(function);
      nativeImports.erase(function);
      missingBtf.erase(function);
      deniedFallbacks.erase(function);
      abiFallbacks.erase(function);
    }
    bool providerDependencies = providerDependency || compiledProvider;
    bool newProviderDependencies = providerDependencies &&
        providerDependenciesVisited.insert(function).second;
    if (functions.contains(function) && !newProviderDependencies) return;
    if (!root && !compiledProvider && nativeAddresses &&
        nativeAddresses->count(function->getName().str())) {
      if (deniedNativeImports->count(function->getName().str()) ||
          (authorityPermitted &&
           nativeBtfFunctions->count(function->getName().str()) &&
           !authorityPermitted->count(function->getName().str()))) {
        if (function->isDeclaration()) {
          unavailableImports.insert(function);
          return;
        }
        deniedFallbacks.insert(function);
      } else if (nativeBtfFunctions->count(function->getName().str()) ||
                 function->hasFnAttribute("ebpfos.asm.wrapper")) {
        // MC established this assembly entry's C ABI. Its absent native BTF
        // remains a normal libbpf/load rejection, not a fabricated kfunc ID.
        bool frameAbi = function->arg_size() > 5 ||
                        function->getReturnType()->isAggregateType();
        if (WideAbiFallback && function->isDeclaration() && frameAbi) {
          unavailableImports.insert(function);
          return;
        }
        if (WideAbiFallback && !function->isDeclaration() && frameAbi) {
          // The BPF ABI uses caller storage for aggregates and excess
          // arguments. A native import has neither private convention;
          // keep the body for typed argument/result lowering together.
          abiFallbacks.insert(function);
        } else {
          nativeImports.insert(function);
          return;
        }
      } else {
        if (function->isDeclaration()) {
          unavailableImports.insert(function);
          return;
        }
        missingBtf.insert(function);
      }
    }
    bool firstVisit = functions.insert(function).second;
    if (function->isDeclaration()) return;
    globals.insert(function);
    for (Instruction &instruction : instructions(function)) {
      if (!unavailableImports.empty()) return;
      if (auto *call = dyn_cast<CallBase>(&instruction)) {
        if (Function *callee = directCallee(*call))
          visitFunction(callee, false, providerDependencies);
        if (nativeAddresses) {
          // Whole-LTO dispatch records names rather than IR operands. Retain
          // an available body when its native import has no BTF contract or
          // cannot use the BPF call ABI. The dispatcher will then call the
          // compiled subprogram, with both sides packed together.
          visitDispatchTargets(function->getParent(),
                               call->getMetadata("ebpfos.indirect.targets"),
                               providerDependencies);
          if (MDNode *adapters = call->getMetadata("ebpfos.static.inventory"))
            for (const MDOperand &operand : adapters->operands()) {
              auto *adapter = cast<MDNode>(operand);
              visitDispatchTargets(function->getParent(),
                                   cast<MDNode>(adapter->getOperand(2)),
                                   providerDependencies);
            }
        }
        // A constant callback passed to a copied helper belongs to this
        // unit too: specializing the helper can turn its indirect call into
        // a direct call without admitting native function pointers to BPF.
        if (ConstantCallbacks)
          for (Use &argument : call->args())
            if (auto *callback = dyn_cast<Function>(
                    argument->stripPointerCasts())) {
              if (firstVisit && !callback->isDeclaration()) ++constantCallbackArgs;
              visitFunction(callback, false, providerDependencies);
            }
      }
      for (Value *operand : instruction.operands()) visitData(operand);
    }
  }

  void visitDispatchTargets(Module *module, MDNode *inventory,
                            bool providerDependency) {
    if (!inventory) return;
    for (unsigned i = 1; i < inventory->getNumOperands(); ++i) {
      if (!unavailableImports.empty()) return;
      auto *record = cast<MDNode>(inventory->getOperand(i));
      StringRef name = cast<MDString>(record->getOperand(0))->getString();
      // Lane I expands these static-call trampolines through the key's
      // recorded target inventory. They are not native import candidates.
      if (name.starts_with("__SCT__")) continue;
      Function *target = module->getFunction(name);
      if (!target) continue;
      // An inventory target is callable even when no direct call names it.
      // Feed it through the same cut and authority decision as a direct
      // callee, including declarations and definitions without a native
      // image address. A declaration absent from that image has no binding.
      if (target->isDeclaration() && !nativeAddresses->count(name.str())) {
        unavailableImports.insert(target);
        return;
      }
      visitFunction(target, false, providerDependency);
    }
  }
};

static void collectReferences(const Value *value,
                              DenseSet<const GlobalValue *> &references) {
  if (!value) return;
  value = value->stripPointerCasts();
  if (auto *global = dyn_cast<GlobalValue>(value)) {
    if (!references.insert(global).second) return;
    if (auto *alias = dyn_cast<GlobalAlias>(global))
      collectReferences(alias->getAliasee(), references);
    return;
  }
  if (auto *constant = dyn_cast<Constant>(value))
    for (const Value *operand : constant->operands())
      collectReferences(operand, references);
}

static void collectMetadataReferences(
    const Metadata *metadata, DenseSet<const GlobalValue *> &references,
    DenseSet<const Metadata *> &seen) {
  if (!metadata || !seen.insert(metadata).second || isa<DINode>(metadata)) return;
  if (auto *value = dyn_cast<ValueAsMetadata>(metadata)) {
    collectReferences(value->getValue(), references);
  } else if (auto *node = dyn_cast<MDNode>(metadata)) {
    for (const MDOperand &operand : node->operands())
      collectMetadataReferences(operand.get(), references, seen);
  }
}

static std::unique_ptr<Module> slice(
    Module &source, Closure &closure,
    const std::map<std::string, uint64_t> &nativeAddresses) {
  DenseSet<const GlobalValue *> references = closure.globals;
  for (const Function *native : closure.nativeImports)
    references.insert(native);
  DenseSet<const GlobalValue *> instructionReferences;
  DenseSet<const Metadata *> metadataSeen;
  SmallVector<std::pair<unsigned, MDNode *>, 8> attachments;
  for (const Function *function : closure.functions) {
    if (function->isDeclaration()) continue;
    attachments.clear();
    function->getAllMetadata(attachments);
    for (auto [kind, node] : attachments)
      collectMetadataReferences(node, references, metadataSeen);
    for (const Instruction &instruction : instructions(function))
    {
      for (const Value *operand : instruction.operands())
        if (auto *metadata = dyn_cast<MetadataAsValue>(operand))
          collectMetadataReferences(metadata->getMetadata(), references,
                                    metadataSeen);
        else {
          collectReferences(operand, references);
          collectReferences(operand, instructionReferences);
        }
      attachments.clear();
      instruction.getAllMetadata(attachments);
      for (auto [kind, node] : attachments)
        collectMetadataReferences(node, references, metadataSeen);
    }
  }
  for (const GlobalValue *global : closure.globals)
    if (auto *variable = dyn_cast<GlobalVariable>(global))
    {
      if (variable->hasInitializer())
        collectReferences(variable->getInitializer(), references);
      attachments.clear();
      variable->getAllMetadata(attachments);
      for (auto [kind, node] : attachments)
        collectMetadataReferences(node, references, metadataSeen);
    }

  SmallVector<const GlobalValue *, 32> orderedReferences;
  SmallVector<const GlobalValue *, 32> orderedClosureGlobals;
  for (const GlobalValue &global : source.global_values()) {
    if (references.contains(&global)) orderedReferences.push_back(&global);
    if (closure.globals.contains(&global)) orderedClosureGlobals.push_back(&global);
  }

  auto result = std::make_unique<Module>(source.getModuleIdentifier() + ".unit",
                                         source.getContext());
  result->setSourceFileName(source.getSourceFileName());
  result->setTargetTriple(source.getTargetTriple());
  result->setDataLayout(source.getDataLayout());
  for (const NamedMDNode &named : source.named_metadata()) {
    if (named.getName() != "llvm.module.flags" && named.getName() != "llvm.ident")
      continue;
    NamedMDNode *copy = result->getOrInsertNamedMetadata(named.getName());
    for (const MDNode *operand : named.operands())
      copy->addOperand(const_cast<MDNode *>(operand));
  }
  NamedMDNode *debugCUs = result->getOrInsertNamedMetadata("llvm.dbg.cu");
  SmallPtrSet<const DICompileUnit *, 8> units;
  for (const Function &function : source) {
    if (!closure.functions.contains(&function)) continue;
    if (const DISubprogram *debug = function.getSubprogram())
      if (const DICompileUnit *cu = debug->getUnit())
        if (units.insert(cu).second)
          debugCUs->addOperand(const_cast<DICompileUnit *>(cu));
  }

  ValueToValueMapTy map;
  for (const GlobalValue *global : orderedReferences) {
    if (auto *function = dyn_cast<Function>(global)) {
      Function *copy = Function::Create(function->getFunctionType(),
                                       function->getLinkage(), function->getName(),
                                       result.get());
      copy->copyAttributesFrom(function);
      if (function->hasComdat())
        copy->setComdat(result->getOrInsertComdat(
            function->getComdat()->getName()));
      if (!closure.globals.contains(function)) {
        // A function reached only by its address is a native identity, not a
        // BPF subprogram. Keep its source prototype so libbpf can resolve a
        // typed ksym address against the matching kernel's BTF FUNC.
        copy->setLinkage(GlobalValue::ExternalLinkage);
        if (const DISubprogram *debug = function->getSubprogram();
            debug && instructionReferences.contains(function)) {
          copy->setSection(".ksyms");
          auto flags = DISubprogram::DISPFlags(
              debug->getSPFlags() & ~(DISubprogram::SPFlagDefinition |
                                      DISubprogram::SPFlagLocalToUnit));
          copy->setSubprogram(DISubprogram::get(
              source.getContext(), debug->getScope(), copy->getName(),
              copy->getName(), debug->getFile(), debug->getLine(),
              debug->getType(), debug->getScopeLine(), nullptr, 0, 0,
              DINode::FlagPrototyped, flags, nullptr));
        }
      }
      map[function] = copy;
    } else if (auto *variable = dyn_cast<GlobalVariable>(global)) {
      auto *copy = new GlobalVariable(
          *result, variable->getValueType(), variable->isConstant(),
          variable->getLinkage(), nullptr, variable->getName(), nullptr,
          variable->getThreadLocalMode(), variable->getAddressSpace());
      copy->copyAttributesFrom(variable);
      copy->copyMetadata(variable, 0);
      if (closure.globals.contains(variable) && variable->hasSection() &&
          (variable->getSection().starts_with(".init.") ||
           variable->getSection().starts_with(".exit.") ||
           variable->getSection().starts_with(".ref.")))
        // Native lifetime sections do not exist in a BPF object's maps.
        copy->setSection(variable->isConstant() ? ".rodata" : ".data");
      if (variable->hasComdat())
        copy->setComdat(result->getOrInsertComdat(
            variable->getComdat()->getName()));
      if (!closure.globals.contains(variable))
        copy->setLinkage(GlobalValue::ExternalLinkage);
      map[variable] = copy;
    } else if (isa<GlobalIFunc>(global)) {
      errs() << "unsupported ifunc " << global->getName() << '\n';
      return nullptr;
    }
  }
  for (const GlobalValue *global : orderedReferences)
    if (auto *alias = dyn_cast<GlobalAlias>(global)) {
      auto *target = dyn_cast<GlobalValue>(
          alias->getAliasee()->stripPointerCastsAndAliases());
      if (!target || !map.count(target)) {
        errs() << "unsupported alias " << alias->getName() << '\n';
        return nullptr;
      }
      map[alias] = map[target];
    }
  for (const GlobalValue *global : orderedClosureGlobals) {
    if (auto *variable = dyn_cast<GlobalVariable>(global)) {
      if (variable->hasInitializer()) {
        ValueToValueMapTy initializerMap;
        for (const auto &entry : map) initializerMap[entry.first] = entry.second;
        // Addresses in a copied table denote native callbacks, not BPF
        // subprograms. Use the exact running image's linker value. The
        // verifier still treats a value loaded from this map as a scalar;
        // it cannot acquire kernel-pointer authority from this conversion.
        for (const GlobalValue *reference : orderedReferences) {
          auto *function = dyn_cast<Function>(reference);
          if (!function) continue;
          auto found = nativeAddresses.find(function->getName().str());
          if (found == nativeAddresses.end()) continue;
          initializerMap[function] = ConstantExpr::getIntToPtr(
              ConstantInt::get(Type::getInt64Ty(source.getContext()),
                               found->second), function->getType());
        }
        cast<GlobalVariable>(map[variable])->setInitializer(
            cast<Constant>(MapValue(variable->getInitializer(), initializerMap)));
      }
    } else if (auto *function = dyn_cast<Function>(global)) {
      if (function->isDeclaration()) continue;
      Function *copy = cast<Function>(map[function]);
      DISubprogram *renamedDebug = nullptr;
      if (const DISubprogram *debug = function->getSubprogram();
          debug && debug->getName() != function->getName() &&
          nativeAddresses.count(function->getName().str())) {
        // LTO gives distinct native functions a suffixed symbol while their
        // source DISubprogram names can coincide with a separate extern.
        // BTF FUNC names must follow the actual symbol in this unit.
        renamedDebug = DISubprogram::getDistinct(
            source.getContext(), debug->getScope(), function->getName(),
            function->getName(), debug->getFile(), debug->getLine(),
            debug->getType(), debug->getScopeLine(), debug->getContainingType(),
            debug->getVirtualIndex(), debug->getThisAdjustment(),
            debug->getFlags(), debug->getSPFlags(), debug->getUnit(),
            debug->getTemplateParams(), debug->getDeclaration(),
            debug->getRetainedNodes(), debug->getThrownTypes(),
            debug->getAnnotations(), debug->getTargetFuncName());
        map.MD()[debug].reset(renamedDebug);
      }
      auto target = copy->arg_begin();
      for (const Argument &argument : function->args())
        map[&argument] = &*target++;
      SmallVector<ReturnInst *, 8> returns;
      CloneFunctionInto(copy, function, map,
                        CloneFunctionChangeType::DifferentModule, returns);
      if (renamedDebug) copy->setSubprogram(renamedDebug);
      // CloneFunctionInto copies the native function section. The body is a
      // BPF subprogram called by the synthetic entry, so use libbpf's text.
      copy->setSection(".text");
    }
  }
  // A function address is native identity even when its body was copied as
  // a private subprogram. If the image has no BTF FUNC for that name, an
  // address-only LLVM use cannot survive as a .ksyms relocation. Materialize
  // the exact-image address at the use; keep direct calls to copied bodies.
  if (closure.nativeBtfFunctions)
    for (const GlobalValue *global : orderedReferences) {
      auto *function = dyn_cast<Function>(global);
      if (!function || closure.nativeBtfFunctions->count(function->getName().str()))
        continue;
      auto address = nativeAddresses.find(function->getName().str());
      if (address == nativeAddresses.end()) continue;
      Function *copy = cast<Function>(map[function]);
      Constant *identity = ConstantExpr::getIntToPtr(
          ConstantInt::get(Type::getInt64Ty(source.getContext()), address->second),
          copy->getType());
      ValueToValueMapTy addresses;
      addresses[copy] = identity;
      SmallPtrSet<const Constant *, 8> seen;
      std::function<void(Constant *)> replaceAddresses = [&](Constant *value) {
        if (!seen.insert(value).second) return;
        for (Use &use : make_early_inc_range(value->uses())) {
          if (auto *expression = dyn_cast<ConstantExpr>(use.getUser())) {
            replaceAddresses(expression);
            continue;
          }
          auto *instruction = dyn_cast<Instruction>(use.getUser());
          if (!instruction) continue;
          if (auto *call = dyn_cast<CallBase>(instruction))
            if (&use == &call->getCalledOperandUse()) continue;
          use.set(cast<Constant>(MapValue(value, addresses,
                                         RF_IgnoreMissingLocals)));
        }
      };
      replaceAddresses(copy);
    }
  // Candidate names in !ebpfos.indirect.targets are metadata, so globaldce
  // cannot see their eventual direct calls. Keep every source-backed target
  // selected for compiled dispatch alive until that dispatch is lowered.
  // This includes BTF-present callees denied a native kfunc contract.
  if (closure.nativeBtfFunctions) {
    SmallVector<GlobalValue *, 8> retained;
    for (const Function *function : closure.functions)
      if (!function->isDeclaration() &&
          (closure.missingBtf.contains(function) ||
           closure.deniedFallbacks.contains(function) ||
           closure.abiFallbacks.contains(function) ||
           closure.compiledExports.contains(function))) {
        Function *copy = cast<Function>(map[function]);
        copy->setMetadata("ebpfos.cut.retain", MDNode::get(source.getContext(), {}));
        retained.push_back(copy);
      }
    if (!retained.empty()) appendToCompilerUsed(*result, retained);
  }
  // Lane I's typed dispatch already implements counted native calls and
  // component-export binding. Describe a cut direct edge as a one-target
  // dispatch before BPF codegen, preserving the source prototype in metadata.
  for (const Function *native : closure.nativeImports) {
    if (!map.count(native)) report_fatal_error("cut import lost declaration");
    auto *declaration = cast<Function>(map[native]);
    auto address = nativeAddresses.find(native->getName().str());
    if (address == nativeAddresses.end()) report_fatal_error("cut import lost native address");
    // An MC-decoded wrapper is still an asm until the late lifter, after
    // paired resource lowering. Give that future call the ordinary cut edge.
    for (Function &function : *result)
      for (Instruction &instruction : instructions(function))
        if (auto *call = dyn_cast<CallInst>(&instruction))
          if (MDNode *effect = call->getMetadata("ebpfos.asm.native-call"))
            if (effect->getNumOperands() == 2)
              if (auto *reference = dyn_cast<ValueAsMetadata>(effect->getOperand(1));
                  reference && reference->getValue() == declaration) {
                auto *record = MDNode::get(source.getContext(), {
                    MDString::get(source.getContext(), native->getName()),
                    native->getSubprogram() ? native->getSubprogram()->getType() : nullptr});
                call->setMetadata("ebpfos.indirect.targets", MDNode::get(source.getContext(), {
                    MDString::get(source.getContext(), "direct-native"), record}));
                call->setMetadata("ebpfos.asm.native-address", MDNode::get(source.getContext(), {
                    ConstantAsMetadata::get(ConstantInt::get(
                        Type::getInt64Ty(source.getContext()), address->second))}));
              }
    for (User *user : make_early_inc_range(declaration->users())) {
      auto *call = dyn_cast<CallInst>(user);
      if (!call || call->getCalledOperand() != declaration) continue;
      auto *record = MDNode::get(source.getContext(), {
          MDString::get(source.getContext(), native->getName()),
          native->getSubprogram() ? native->getSubprogram()->getType() : nullptr});
      call->setMetadata("ebpfos.indirect.targets", MDNode::get(source.getContext(), {
          MDString::get(source.getContext(), "direct-native"), record}));
      call->setCalledOperand(ConstantExpr::getIntToPtr(
          ConstantInt::get(Type::getInt64Ty(source.getContext()), address->second),
          declaration->getType()));
    }
  }
  return result;
}

int main(int argc, char **argv) {
  sys::PrintStackTraceOnErrorSignal(argv[0]);
  cl::ParseCommandLineOptions(argc, argv);
  auto startTime = std::chrono::steady_clock::now();
  LLVMContext context;
  SMDiagnostic error;
  std::unique_ptr<Module> source = parseIRFile(Input, error, context);
  if (!source) { error.print(argv[0], errs()); return 1; }
  auto nativeAddresses = readNativeAddresses();
  auto nativeBtfFunctions = readNativeBtfFunctions();
  auto verifiedProviders = readVerifiedProviders();
  auto providerTargets = readProviderTargets(verifiedProviders);
  auto deniedNativeImports = readDeniedNativeImports();
  auto authorityPermitted = readAuthorityPermitted();
  auto deniedNativeTargets = readDeniedNativeTargets();
  if (CutNativeCallees && nativeAddresses.empty())
    report_fatal_error("cut-native-callees requires matching-image native addresses");
  if (CutNativeCallees && NativeBtfFunctions.empty())
    report_fatal_error("cut-native-callees requires matching-image BTF functions");
  if (WideAbiFallback.getNumOccurrences() && WideAbiFallback && !CutNativeCallees)
    report_fatal_error("wide-abi-fallback requires cut-native-callees");
  if (!CutNativeCallees && !ProviderCoverage.empty())
    report_fatal_error("provider-coverage requires cut-native-callees");
  if (!ProviderTargets.empty() && ProviderCoverage.empty())
    report_fatal_error("provider-targets requires provider-coverage");
  if (!CutNativeCallees && !DeniedNativeImports.empty())
    report_fatal_error("denied-native-imports requires cut-native-callees");
  if (!CutNativeCallees && !DeniedNativeTargets.empty())
    report_fatal_error("denied-native-targets requires cut-native-callees");
  if (!DeniedNativeImports.empty() && !DeniedNativeTargets.empty())
    report_fatal_error("use either global or per-root denied native imports");
  if (!NativeAuthorityReport.empty() &&
      (!DeniedNativeImports.empty() || !DeniedNativeTargets.empty()))
    report_fatal_error("native authority report conflicts with explicit denied imports");
  errs() << "parse_seconds=" << std::chrono::duration<double>(
      std::chrono::steady_clock::now() - startTime).count() << '\n';
  for (StringRef name : {"llvm.used", "llvm.compiler.used"})
    if (GlobalVariable *used = source->getGlobalVariable(name, true))
      used->eraseFromParent();
  // Module-level x86 assembler has no owner in a function unit. Calls to its
  // symbols remain declarations and are counted as donor edges below.
  source->setModuleInlineAsm("");
  std::vector<Function *> functions;
  for (Function &function : *source)
    if (!function.isDeclaration() && !function.isIntrinsic())
      functions.push_back(&function);
  if (!NonSleepingFunctions.empty() || !ArgumentWrites.empty()) {
    auto readOnly = readOnlyBodies(*source);
    if (!ArgumentWrites.empty()) {
      std::error_code error;
      raw_fd_ostream out(ArgumentWrites, error);
      if (error) report_fatal_error(Twine("cannot write argument effects: ") + error.message());
      out << "symbol\targument\toffset\tbytes\n";
      for (Function *function : functions) {
        if (!nativeAddresses.count(function->getName().str()) ||
            !nativeBtfFunctions.count(function->getName().str())) continue;
        SmallVector<ebpfos::ArgumentWrite, 4> writes;
        if (!ebpfos::argumentWrites(*function, readOnly, writes)) continue;
        for (const auto &write : writes)
          out << function->getName() << '\t' << write.argument << '\t'
              << write.offset << '\t' << write.bytes << '\n';
      }
      if (out.has_error()) report_fatal_error("cannot finish argument effect table");
    }
    if (!NonSleepingFunctions.empty()) {
      std::error_code error;
      raw_fd_ostream out(NonSleepingFunctions, error);
      if (error) report_fatal_error(Twine("cannot write non-sleeping import set: ") +
                                    error.message());
      for (Function *function : functions)
        if (nativeAddresses.count(function->getName().str()) &&
            nativeBtfFunctions.count(function->getName().str()) &&
            readOnly.contains(function))
          out << function->getName() << '\n';
      if (out.has_error()) report_fatal_error("cannot finish non-sleeping import set");
    }
  }
  DenseMap<const Function *, unsigned> indices;
  for (unsigned index = 0; index < functions.size(); ++index)
    indices[functions[index]] = index;
  DenseSet<unsigned> requested;
  if (!SelectionFile.empty()) {
    std::ifstream selections(SelectionFile);
    if (!selections) { errs() << "cannot read selection file\n"; return 1; }
    unsigned index;
    while (selections >> index) requested.insert(index);
  }
  sys::fs::create_directories(Out + "/units");
  std::error_code ec;
  raw_fd_ostream manifest(Out + "/functions.tsv", ec);
  if (ec) { errs() << ec.message() << '\n'; return 1; }
  raw_fd_ostream bindings(Out + "/bindings.tsv", ec);
  if (ec) { errs() << ec.message() << '\n'; return 1; }
  bindings << "id\tcallee\tbinding\tnative_address\n";
  manifest << "id\tfunction\tsource\tinternal_calls\tinternal_callees\tdonor_calls\tindirect_calls\tasm_sites\tclosure_defs\tnative_imports\tmissing_btf_fallbacks\tcompiled_exports\tconstant_callback_args\tunavailable_native_imports\tunit\n";
  for (unsigned index = 0; index < functions.size(); ++index) {
    Function *function = functions[index];
    const auto &rootProviders = ProviderTargets.empty() ? verifiedProviders :
        providerTargets[index];
    const auto &rootDenied = DeniedNativeTargets.empty() ? deniedNativeImports :
        deniedNativeTargets[index];
    unsigned internalCalls = 0, donorCalls = 0, indirectCalls = 0, asmSites = 0;
    std::vector<unsigned> calleeIds;
    for (Instruction &instruction : instructions(function))
      if (auto *call = dyn_cast<CallBase>(&instruction)) {
        if (Function *callee = directCallee(*call)) {
          if (!callee->isIntrinsic()) {
            if (callee->isDeclaration()) ++donorCalls;
            else { ++internalCalls; calleeIds.push_back(indices.lookup(callee)); }
          }
        } else if (isa<InlineAsm>(call->getCalledOperand())) {
          asmSites++;
        } else {
          indirectCalls++;
        }
        if (ConstantCallbacks)
          for (const Use &argument : call->args())
            if (auto *callback = dyn_cast<Function>(
                    argument->stripPointerCasts()))
              if (!callback->isDeclaration())
                calleeIds.push_back(indices.lookup(callback));
      }
    std::sort(calleeIds.begin(), calleeIds.end());
    calleeIds.erase(std::unique(calleeIds.begin(), calleeIds.end()),
                    calleeIds.end());
    if (CutNativeCallees)
      calleeIds.erase(std::remove_if(calleeIds.begin(), calleeIds.end(),
          [&](unsigned callee) {
            StringRef name = functions[callee]->getName();
            return nativeAddresses.count(name.str()) &&
                   nativeBtfFunctions.count(name.str()) &&
                   (!WideAbiFallback || functions[callee]->arg_size() <= 5) &&
                   !rootProviders.count(name.str()) &&
                   !rootDenied.count(name.str()) &&
                   (NativeAuthorityReport.empty() ||
                    authorityPermitted.count(name.str()));
          }), calleeIds.end());
    std::string edges;
    for (unsigned callee : calleeIds) {
      if (!edges.empty()) edges += ',';
      edges += std::to_string(callee);
    }
    Closure closure;
    if (CutNativeCallees) {
      closure.nativeAddresses = &nativeAddresses;
      closure.nativeBtfFunctions = &nativeBtfFunctions;
      closure.verifiedProviders = &verifiedProviders;
      if (!ProviderTargets.empty()) closure.providerTargets = &rootProviders;
      closure.deniedNativeImports = &rootDenied;
      if (!NativeAuthorityReport.empty())
        closure.authorityPermitted = &authorityPermitted;
    }
    bool selected = SelectionFile.empty()
                        ? (Count && index >= Start && index - Start < Count)
                        : requested.contains(index);
    if (selected) closure.visitFunction(function, true);
    std::string file = "";
    if (DISubprogram *debug = function->getSubprogram())
      file = debug->getFilename().str();
    std::string unit = "";
    if (selected) {
      if (closure.unavailableImports.empty()) {
        auto unitStart = std::chrono::steady_clock::now();
        unit = Out + "/units/" + std::to_string(index) + ".bc";
        auto clone = slice(*source, closure, nativeAddresses);
        if (!clone || verifyModule(*clone, &errs())) {
          errs() << "invalid unit " << index << ' ' << function->getName() << '\n';
          unit.clear();
        } else {
          raw_fd_ostream output(unit, ec, sys::fs::OF_None);
          if (ec) { errs() << ec.message() << '\n'; return 1; }
          WriteBitcodeToFile(*clone, output);
        }
        errs() << "unit " << index << " seconds=" << std::chrono::duration<double>(
            std::chrono::steady_clock::now() - unitStart).count() << '\n';
      } else {
        errs() << "unavailable native import for unit " << index << ' '
               << function->getName() << '\n';
      }
      std::vector<std::string> imports;
      for (const Function *callee : closure.nativeImports)
        imports.push_back(callee->getName().str());
      std::sort(imports.begin(), imports.end());
      for (const std::string &name : imports)
        bindings << index << '\t' << name << "\tnative_candidate\t"
                 << utohexstr(nativeAddresses.at(name)) << '\n';
      imports.clear();
      for (const Function *callee : closure.missingBtf)
        imports.push_back(callee->getName().str());
      std::sort(imports.begin(), imports.end());
      for (const std::string &name : imports)
        bindings << index << '\t' << name << "\tcompiled_missing_btf\t"
                 << utohexstr(nativeAddresses.at(name)) << '\n';
      imports.clear();
      for (const Function *callee : closure.compiledExports)
        imports.push_back(callee->getName().str());
      std::sort(imports.begin(), imports.end());
      for (const std::string &name : imports)
        bindings << index << '\t' << name << "\tcompiled_export\t"
                 << utohexstr(nativeAddresses.at(name)) << '\n';
      imports.clear();
      for (const Function *callee : closure.deniedFallbacks)
        imports.push_back(callee->getName().str());
      std::sort(imports.begin(), imports.end());
      for (const std::string &name : imports)
        bindings << index << '\t' << name << "\tcompiled_denied_kfunc\t"
                 << utohexstr(nativeAddresses.at(name)) << '\n';
      imports.clear();
      for (const Function *callee : closure.abiFallbacks)
        imports.push_back(callee->getName().str());
      std::sort(imports.begin(), imports.end());
      for (const std::string &name : imports)
        bindings << index << '\t' << name << "\tcompiled_abi_fallback\t"
                 << utohexstr(nativeAddresses.at(name)) << '\n';
      imports.clear();
      for (const Function *callee : closure.unavailableImports)
        imports.push_back(callee->getName().str());
      std::sort(imports.begin(), imports.end());
      for (const std::string &name : imports)
        bindings << index << '\t' << name << "\tunavailable_native_import\t"
                 << utohexstr(nativeAddresses.at(name)) << '\n';
    }
    manifest << index << '\t' << function->getName() << '\t' << file << '\t'
             << internalCalls << '\t' << edges << '\t' << donorCalls << '\t'
             << indirectCalls << '\t' << asmSites << '\t'
             << closure.globals.size() << '\t'
             << closure.nativeImports.size() << '\t'
             << closure.missingBtf.size() << '\t'
             << closure.compiledExports.size() << '\t'
             << closure.constantCallbackArgs << '\t'
             << closure.unavailableImports.size() << '\t'
             << unit << '\n';
    if (selected) {
      manifest.flush();
      outs() << "READY\t" << index << '\t' << unit << '\n';
      outs().flush();
    }
    if (index % 1000 == 0)
      errs() << "inventory " << index << '/' << functions.size() << '\n';
  }
  outs() << "functions=" << functions.size() << " requested="
         << (SelectionFile.empty() ? Count : requested.size()) << '\n';
}
