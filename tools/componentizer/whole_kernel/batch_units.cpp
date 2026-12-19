// SPDX-License-Identifier: GPL-2.0-only
#include "../native_import_names.h"
#include "llvm/ADT/StringExtras.h"
// Bounded per-function extraction for the whole-image measurement.
#include "../debug_linkage.h"
#include "../sections/native_sections.h"
#include "../native_import_names.h"
#include "../abi/discarded_result_abi.h"
#include "../linker_data_aliases.h"
#include "../component_link/callsite_contracts.h"
#include "../component_link/code_dependencies.h"
#include "../component_link/value_debug.h"
#include "../component_link/register_results.h"
#include "../idioms/percpu_sources.h"
#include "../idioms/image_nonnull_arguments.h"
#include "../idioms/image_nonnull_assembly.h"
#include "../idioms/image_global_pointer_cells.h"
#include "../idioms/percpu_selection.h"
#include "../idioms/stock_helper_reads.h"
#include "../idioms/address_value_arguments.h"
#include "../idioms/scalar_source_bits.h"
#include "../idioms/checked_pointer_reads.h"
#include "../idioms/constant_pointer_arguments.h"
#include "../idioms/finite_recursion.h"
#include "../idioms/source_callable_abi.h"
#include "../idioms/writable_scalar_arguments.h"
#include "../idioms/integer_result_abi.h"
#include "../idioms/writable_source_record_arguments.h"
#include "../idioms/container_argument_contracts.h"
#include "../idioms/opaque_record_arguments.h"
#include "../idioms/cursor_result_offsets.h"
#include "../idioms/finite_symbol_results.h"
#include "../plan/asm_direction_abi.h"
#include "assembly_declarations.h"
#include "owned_types.h"
#include "field_ranges.h"
#include "unit_debug_types.h"
#include "default_scope.h"
#include "../native_set/extracted_declarations.h"
#include "../native_set/source_declaration_debug.h"
#include "../native_set/call_witness.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/Error.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Support/Process.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/IPO/GlobalDCE.h"
#include "llvm/Transforms/IPO/StripSymbols.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include <set>
#include <fstream>
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>
#include <cerrno>
#include <map>
using namespace llvm;
static cl::opt<std::string> Input("input", cl::Required), Out("out", cl::Required);
static cl::opt<std::string> LinkerMap("linker-map", cl::init(""));
static cl::opt<unsigned> Shard("shard", cl::init(0)), Shards("shards", cl::init(1));
static cl::opt<unsigned> Jobs("jobs", cl::init(1)), SourceModule("source-module-index", cl::init(0));
static cl::opt<std::string> ExistingUnits("existing-units", cl::init(""));
static cl::opt<unsigned> Limit("limit", cl::init(0));
static cl::opt<unsigned> Start("start", cl::init(0)), Count("count", cl::init(0));
static cl::list<unsigned> Select("select", cl::CommaSeparated,
    cl::desc("Extract only these stable inventory IDs"));
static cl::list<std::string> SelectFunctions("select-function", cl::CommaSeparated,
    cl::desc("Extract only these function names from this input module"));
static cl::opt<bool> Inventory("inventory", cl::init(false));
static cl::opt<bool> SourceIdentities("source-identities", cl::init(false));
static cl::opt<bool> Prepare("prepare", cl::init(false));
static cl::opt<bool> NativePointerResults("native-pointer-results", cl::init(false),
    cl::desc("Keep native pointer returns and all their uses before optimization for AOT"));
static cl::opt<bool> DirectCallClosure("direct-call-closure", cl::init(false),
    cl::desc("Retain available direct callees and source contracts on remaining declarations"));
static cl::opt<std::string> NativeSymbols("native-symbols", cl::init(""),
    cl::desc("Retain source callees absent from this native code symbol inventory"));
static cl::opt<bool> PreserveRootInlining("preserve-root-inlining", cl::init(false),
    cl::desc("Keep the source root's actual inlining attributes for source-provider composition"));
static cl::opt<bool> PreserveSourceBodies("preserve-source-bodies", cl::init(false),
    cl::desc("Prepare metadata without interprocedural ABI inlining/specialization; import outside calls per root"));
static cl::opt<bool> LazyInput("lazy-input", cl::init(true),
    cl::desc("Read only selected extraction bodies; preparation stays eager"));
static cl::opt<unsigned> DebugTypeDepth("debug-type-depth", cl::init(2),
    cl::desc("pointers from a unit's own types to a record that keeps its full definition"));
static cl::opt<bool> UnitContext("unit-context", cl::init(true),
    cl::desc("Serialize extracted units with only their own metadata kinds"));

static bool writeUnit(Module &unit, raw_ostream &stream) {
  if (!UnitContext) {
    WriteBitcodeToFile(unit, stream);
    return true;
  }
  // BitcodeWriter emits every metadata-kind name registered in LLVMContext,
  // including names used only by other image bodies. Reparse the complete
  // selected unit in a fresh context so those registrations cannot invalidate
  // unchanged per-function inputs. Keep actual metadata, but let the parser
  // reconstruct use-list order: LLVM cannot parse an opaque-pointer asm
  // constant in a textual uselistorder directive without its function type.
  std::string assembly;
  raw_string_ostream text(assembly);
  unit.print(text, nullptr, /*ShouldPreserveUseListOrder=*/false);
  text.flush();
  LLVMContext context;
  SMDiagnostic diagnostic;
  auto isolated = parseAssemblyString(assembly, diagnostic, context);
  if (!isolated) {
    diagnostic.print("whole-kernel unit context", errs());
    return false;
  }
  isolated->setModuleIdentifier(unit.getModuleIdentifier());
  ebpfos::units::keepUsedDebugTypes(*isolated, DebugTypeDepth);
  
  WriteBitcodeToFile(*isolated, stream, /*ShouldPreserveUseListOrder=*/true);
  return true;
}

static void materializeBody(Function &function) {
  ExitOnError exit("cannot materialize function " + function.getName().str() + ": ");
  exit(function.materialize());
}

class References : public ValueMaterializer {
  Module &unit;
  ValueToValueMapTy &mapping;
public:
  SmallVector<std::pair<GlobalVariable *, WeakTrackingVH>, 16> globals;
  SmallVector<std::pair<WeakTrackingVH, MDNode *>, 16> constantFormals;
  SmallVector<std::pair<Function *, WeakTrackingVH>, 16> nativeDeclarations;
  References(Module &m, ValueToValueMapTy &values) : unit(m), mapping(values) {}
  Value *materialize(Value *value) override {
    if (auto *f = dyn_cast<Function>(value)) {
      // Source result/prototype descriptions can depend on the real body or
      // its debug attachments, even though the extracted callee is a declaration.
      materializeBody(*f);
      // Retain the original bounded-access requirement while this actual
      // source definition is available. The extracted declaration carries
      // the same checked caller obligation, never an LLVM nonnull promise.
      ebpfos::retainRequiredMemoryArguments(*f);
      auto *copy = Function::Create(f->getFunctionType(), GlobalValue::ExternalLinkage,
          f->getAddressSpace(), f->getName(), &unit);
      copy->copyAttributesFrom(f); copy->setLinkage(f->hasExternalWeakLinkage() ?
          GlobalValue::ExternalWeakLinkage : GlobalValue::ExternalLinkage);
      copy->setComdat(nullptr); copy->setSection("");
      if (ebpfos::native_set::isExtractedNativeDeclaration(*f)) {
        nativeDeclarations.emplace_back(f, copy);
        return copy;
      }
      if (auto *facts=ebpfos::sourceNativeConstantFormals(*f))
        constantFormals.emplace_back(copy,facts);
      // The declaration may have no debug scope below. Transport the source
      // C DF contract before discarding that evidence; fastcc alone is not it.
      if (f->getCallingConv()==CallingConv::Fast && asm_lifter::ordinaryDirectionABI(f))
        copy->addFnAttr("ebpfos.asm.c-direction-abi");
      // A physical scalar ABI still carries the callable's logical source
      // types for component linking. Keep both on extracted declarations.
      auto *original = f->getMetadata("ebpfos.source.value-abi");
      auto *prototype = f->getSubprogram() ? f->getSubprogram()->getType() : nullptr;
      if (!original)
        if (auto *discarded = ebpfos::discardedRegisterResultPrototype(*f))
          original = MDNode::get(unit.getContext(), {discarded});
      if (!original)
        if (auto *logical = ebpfos::sourceScalarRecordABI(*f))
          original = MDNode::get(unit.getContext(), {logical});
      if (!original && prototype && prototype->getTypeArray().size() != f->arg_size() + 1) {
        SmallVector<component_link::FragmentParameterBinding, 8> fragments;
        if (component_link::fragmentParameterBindings(*f, fragments)) {
          original = MDNode::get(unit.getContext(), {prototype});
          SmallVector<Metadata *, 8> types{prototype->getTypeArray()[0]};
          for (const auto &fragment : fragments) types.push_back(fragment.type);
          prototype = DISubroutineType::get(unit.getContext(), prototype->getFlags(),
              prototype->getCC(), MDTuple::get(unit.getContext(), types));
        }
      }
      if (!original && (ebpfos::integerResultBytes(*f) || ebpfos::integerSRetBytes(*f)))
        original = MDNode::get(unit.getContext(), {prototype});
      // A real image body returning address bits keeps its logical result on
      // the declaration. An unavailable extern's pointer spelling is not a
      // compiled scalar-result contract.
      if (!original && !f->isDeclaration() && ebpfos::addressRepresentationResult(*f))
        original=MDNode::get(unit.getContext(),{f->getSubprogram()->getType()});
      // Both definitions and genuine frontend declarations retain their C
      // interface. Erasing an extern's existing debug prototype made a new
      // candidate TU disagree with the identical image-header provider.
      // Keep that evidence; the typed linker's comparison stays unchanged.
      if (!original && prototype)
        original=MDNode::get(unit.getContext(),{prototype});
      // A C variadic declaration carries the real fixed-formal types needed
      // after GP-frame lowering. Keep that source signature even without a
      // local callee body; the native export and stock call checks still apply.
      if (!original && prototype && f->isDeclaration() && f->isVarArg())
        original=MDNode::get(unit.getContext(),{prototype});
      if (original) copy->setMetadata("ebpfos.source.value-abi", original);
      if (auto *containers=f->getMetadata("ebpfos.container.arguments"))
        copy->setMetadata("ebpfos.container.arguments",containers);
      bool readProfile = llvm::any_of(f->args(), [&](Argument &argument) {
        auto profile=f->getAttributes().getParamAttr(argument.getArgNo(),"ebpfos.read.graph");
        return profile.isStringAttribute() && profile.getValueAsString()=="read";
      });
      bool recordWriter=llvm::any_of(f->args(),[&](Argument &argument) {
        return f->getAttributes().hasParamAttr(argument.getArgNo(),"ebpfos.record.writer.extent");
      });
      if (original || readProfile || recordWriter || f->getMetadata("ebpfos.container.arguments") || ebpfos::addressRepresentationResult(*f)) {
        if (auto *scope = f->getSubprogram())
          copy->setSubprogram(DISubprogram::get(unit.getContext(), scope->getScope(),
              scope->getName(), scope->getLinkageName(), scope->getFile(), scope->getLine(),
              prototype, scope->getScopeLine(), scope->getContainingType(),
              scope->getVirtualIndex(), scope->getThisAdjustment(),
              scope->getFlags() & ~DINode::FlagAllCallsDescribed,
              DISubprogram::SPFlagZero, nullptr, scope->getTemplateParams(),
              scope->getDeclaration(), nullptr, scope->getThrownTypes(), scope->getAnnotations(),
              scope->getTargetFuncName()));
      }
      return copy;
    }
    if (auto *g = dyn_cast<GlobalVariable>(value)) {
      auto *copy = new GlobalVariable(unit, g->getValueType(), g->isConstant(),
          GlobalValue::ExternalLinkage,
          nullptr, g->getName(), nullptr, g->getThreadLocalMode(), g->getAddressSpace());
      copy->copyAttributesFrom(g); copy->setComdat(nullptr);
      // Separately compiled translation units can each have a private .str.
      // Its C namespace stays local, and its compiler spelling must also be
      // distinct before a later native-symbol lookup sees it. Source-defined
      // static objects retain their debug declaration identity independently.
      if(g->isConstant() && g->hasLocalLinkage() && g->hasGlobalUnnamedAddr())
        copy->setName("__wk_literal_"+llvm::toHex(g->getParent()->getSourceFileName())+"."+g->getName().str());
      // Mutable Linux state has users in other compilation units. Privatizing
      // it makes O2 fold reads to initial values and remove writes entirely.
      // This is an isolated measurement unit, not the whole kernel's users.
      // These products split one linked source definition. Preserve that
      // one-definition binding in LLVM linkage while keeping external users:
      // mutable state must neither be privatized nor cloned at component link.
      // Unresolved/replaceable definitions retain their ordinary linkage.
      copy->setLinkage(g->hasExternalWeakLinkage() ? GlobalValue::ExternalWeakLinkage :
          g->hasWeakAnyLinkage() ? GlobalValue::WeakAnyLinkage :
          g->hasUniqueInitializer() || g->hasWeakODRLinkage() ||
          g->hasLinkOnceODRLinkage() ? GlobalValue::WeakODRLinkage :
          GlobalValue::ExternalLinkage);
      // Declarations also carry source storage contracts (for example an
      // exposed per-CPU template). Keep them for the same remapping as data
      // initializers; copyAttributesFrom does not copy global metadata.
      globals.emplace_back(g, copy);
      return copy;
    }
    if (auto *a = dyn_cast<GlobalAlias>(value)) {
      // Resolve callable aliases in the selected unit. Keep the source alias
      // alive for its lazy reader instead of materializing unrelated bodies
      // before replacing every source use. MapValue also memoizes the real
      // function, so direct and aliased references share one declaration.
      if (isa<Function>(a->getAliaseeObject()))
        return MapValue(a->getAliasee(), mapping, RF_None, nullptr, this);
      // Function aliases are canonicalized before cloning; data aliases remain
      // genuine unresolved symbols for the existing component linker to bind.
      return new GlobalVariable(unit, a->getValueType(), false,
          GlobalValue::ExternalLinkage, nullptr, a->getName(), nullptr,
          GlobalVariable::NotThreadLocal, a->getAddressSpace());
    }
    return nullptr;
  }
};

// Global type descriptions have no function-local or value identity to remap.
// Cloning their distinct nodes for every root retains those copies in the
// image's LLVMContext. Keep their original nodes; local scopes and metadata
// containing actual IR values still use the ordinary LLVM value mapper.
class SharedTypeMetadata {
  DenseMap<Metadata *, bool> immutable;
  bool shareable(Metadata *root) {
    if (auto found=immutable.find(root);found!=immutable.end()) return found->second;
    SmallVector<Metadata *, 32> pending{root};
    SmallPtrSet<Metadata *, 32> seen;
    while (!pending.empty()) {
      auto *node=pending.pop_back_val();
      if (!node || !seen.insert(node).second) continue;
      if (auto found=immutable.find(node);found!=immutable.end()) {
        if (found->second) continue;
        return immutable[root]=false;
      }
      if (isa<DILocalScope>(node) || isa<DICompileUnit>(node))
        return immutable[root]=false;
      if (auto *value=dyn_cast<ValueAsMetadata>(node)) {
        // Literal offsets (including bitfield storage offsets) have no IR
        // object identity. Arguments, globals and other values still remap.
        if (!isa<ConstantData>(value->getValue())) return immutable[root]=false;
        continue;
      }
      if (auto *tuple=dyn_cast<MDNode>(node)) {
        if (!tuple->isResolved()) return immutable[root]=false;
        for (auto &operand:tuple->operands()) pending.push_back(operand.get());
      }
    }
    // Cache only a completed walk: a cycle's prefix can still reach a local
    // scope or value through another edge.
    for (auto *node:seen) immutable[node]=true;
    return true;
  }
public:
  void retain(GlobalObject &object, ValueToValueMapTy &mapping) {
    SmallVector<Metadata *, 32> pending;
    SmallVector<std::pair<unsigned, MDNode *>, 8> attachments;
    object.getAllMetadata(attachments);
    for (auto &entry:attachments) pending.push_back(entry.second);
    if (auto *function=dyn_cast<Function>(&object))
    for (auto &instruction:instructions(*function)) {
      attachments.clear();instruction.getAllMetadata(attachments);
      for (auto &entry:attachments) pending.push_back(entry.second);
      for (auto &operand:instruction.operands())
        if (auto *metadata=dyn_cast<MetadataAsValue>(operand))
          pending.push_back(metadata->getMetadata());
    }
    SmallPtrSet<Metadata *, 32> seen;
    while (!pending.empty()) {
      auto *node=pending.pop_back_val();
      if (!node || !seen.insert(node).second) continue;
      if (isa<DIType>(node) && shareable(node)) {
        mapping.MD()[node]=TrackingMDRef(node);
        continue;
      }
      if (auto *tuple=dyn_cast<MDNode>(node))
        for (auto &operand:tuple->operands()) pending.push_back(operand.get());
    }
  }
};

// All output is complete before successful termination. Reclaiming the
// image's LLVMContext one node at a time can retain gigabytes for minutes;
// the operating system can release this short-lived producer immediately.
[[noreturn]] static void finishOutput(raw_fd_ostream &stream,
    StringRef pending = {}, StringRef output = {}) {
  stream.close();
  // Preserve the I/O error handling normally done by the stream destructor.
  if (stream.has_error())
    report_fatal_error(Twine("IO failure on output stream: ") + stream.error().message());
  if (!pending.empty())
    if (auto error = sys::fs::rename(pending, output))
      report_fatal_error(Twine("cannot publish extraction manifest: ") + error.message());
  outs().flush();
  errs().flush();
  sys::Process::Exit(0, /*NoCleanup=*/true);
}

int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  if (!Shards || Shard >= Shards) return 2;
  if (Prepare && (!Select.empty() || !SelectFunctions.empty() || Limit || Start || Count ||
                  Shard || Shards != 1 || Inventory)) {
    errs() << "--prepare writes the complete prepared module; apply selection/range/shard/inventory options during extraction\n";
    return 2;
  }
  LLVMContext context; SMDiagnostic error;
  // Native extraction needs the actual incoming field loads before callers
  // become declarations. Parse once before forking, then project each root's
  // debug ABI in its worker using the existing source-description analysis.
  bool lazy = LazyInput && !Prepare && !NativePointerResults && !Inventory && LinkerMap.empty();
  auto source = lazy ? getLazyIRFileModule(Input, error, context)
                     : parseIRFile(Input, error, context);
  if (!source) { error.print(argv[0], errs()); return 1; }
  // Attach real source types before extraction removes declaration witnesses.
  ebpfos::native_set::sourceDeclarationDebug(*source);
  ebpfos::rememberNativeSections(*source);
  if (NativePointerResults) ebpfos::useNativePointerResults(*source);
  ebpfos::resolveLinkerDataAliases(*source, LinkerMap);
  if (Prepare)
    errs()<<"OWNED_TYPES types="<<ebpfos::owned_types::analyze(*source)<<'\n';
  if (Prepare)
    errs()<<"FIELD_RANGES fields="<<ebpfos::field_ranges::analyze(*source)<<'\n';
  if (Prepare)
    errs()<<"DEFAULT_SCOPE protocol_functions="<<ebpfos::prepareDefaultScopes(*source)<<'\n';
  // LTO compile units retain hundreds of thousands of unrelated type nodes.
  // Drop only debug inventories; types reachable from signatures, source
  // variables, locations and live globals remain intact.
  if (auto *units = source->getNamedMetadata("llvm.dbg.cu"))
    for (MDNode *node : units->operands()) if (auto *cu = dyn_cast<DICompileUnit>(node)) {
      cu->replaceEnumTypes(nullptr); cu->replaceRetainedTypes(nullptr);
      cu->replaceGlobalVariables(nullptr); cu->replaceImportedEntities(nullptr);
      cu->replaceMacros(nullptr);
    }
  // LTO can promote or remove private inputs, and Clang omits empty source
  // records even on public functions. Describe that actual value ABI
  // while private linkage and complete parameter identities still exist:
  // per-function extraction exports roots and removes the private debug flag.
  // This changes debug descriptions only, not executable values or contracts.
  if (Prepare && !PreserveSourceBodies) {
    unsigned implicitResults=ebpfos::lowerIntegerSRetABI(*source,true);
    errs() << "IMPLICIT_INTEGER_RESULT_ABI functions=" << implicitResults << '\n';
    // Preserve ordinary calls, effects and source scopes while removing
    // private aggregate-return call ABIs before callees become declarations.
    component_link::inlineRegisterResults(*source);
    unsigned projections = 0, fragments = 0;
    component_link::PointerSourceDescriptions pointers(*source);
    for (Function &function : *source)
      if (!function.isIntrinsic()) {
        fragments += component_link::normalizeFragmentParameters(function);
        projections += component_link::normalizePrivateParameters(function, &pointers, true);
      }
    errs() << "FRAGMENT_PARAMETER_PROJECTIONS functions=" << fragments << '\n';
    errs() << "PRIVATE_PARAMETER_PROJECTIONS functions=" << projections << '\n';
    errs() << "OPAQUE_RECORD_ARGUMENTS arguments=" << ebpfos::normalizeOpaqueRecordArguments(*source) << '\n';
    errs() << "CURSOR_RESULT_CONTRACTS functions=" << ebpfos::lowerCursorResultOffsets(*source) << '\n';
    errs() << "FINITE_SYMBOL_RESULT_CONTRACTS functions=" << ebpfos::lowerFiniteSymbolResults(*source) << '\n';
    errs() << "CONSTANT_INDEX_TABLE_SPECIALIZATIONS functions="
           << ebpfos::specializeConstantPointerArguments(*source,ebpfos::ConstantArgumentMode::IndexTable) << '\n';
    errs() << "NUMERIC_GRAPH_CONTRACTS arguments="
           << ebpfos::markNumericGraphContracts(*source) << '\n';
    errs() << "CONSTANT_RECORD_INPUT_SPECIALIZATIONS functions="
           << ebpfos::specializeConstantPointerArguments(*source,ebpfos::ConstantArgumentMode::RecordTable) << '\n';
    errs() << "CONSTANT_RECORD_INPUT_INLINE calls="
           << ebpfos::inlineConstantRecordArguments(*source) << '\n';
    unsigned addresses = 0;
    while (unsigned count = ebpfos::lowerAddressValueArguments(*source, true)) addresses += count;
    unsigned specializations = ebpfos::specializeConstantPointerArguments(*source);
    errs() << "CONSTANT_POINTER_SPECIALIZATIONS functions=" << specializations << '\n';
    while (unsigned count = ebpfos::lowerAddressValueArguments(*source, true)) addresses += count;
    if (component_link::inlineRegisterInputs(*source)) {
      // Inlining changes the source-use graphs, not parameter permissions.
      ebpfos::markNumericGraphContracts(*source);
      while (unsigned count = ebpfos::lowerAddressValueArguments(*source, true)) addresses += count;
    }
    // Specialization also changes call graphs when no register-input inlining
    // occurs. Recheck available bodies before preserving extraction summaries.
    ebpfos::markNumericGraphContracts(*source);
    errs() << "ADDRESS_VALUE_ABI arguments=" << addresses << '\n';
  }
  if (Prepare)
    errs() << "READ_GRAPH_CONTRACTS arguments="
           << ebpfos::markReadGraphContracts(*source) << '\n';
  // Aliases are escaping interfaces for this analysis; retain that evidence
  // until after contracts have been inferred on the original private symbols.
  if (Prepare)
    errs() << "CALLSITE_CONTRACTS nonnull_arguments="
           << component_link::inferCallsiteContracts(*source) << '\n';
  // Close source pointer contracts only while every actual caller is present.
  // A custom parameter fact survives extraction without feeding LLVM's
  // undefined-behaviour optimizations. BTF call checking enforces it later.
  if (Prepare) {
    ebpfos::ImageNonnullOptions options;
    options.completeImage = true;
    auto assembly = ebpfos::collectImageNonnullAssembly(*source);
    options.openCallers = [&](const Function &function) { return assembly.opens(function); };
    ebpfos::ImageGlobalCellOptions cellOptions;
    cellOptions.completeImage = true;
    auto cells = ebpfos::collectImageGlobalPointerCells(*source, cellOptions);
    options.nonnullGlobalLoad = [&](const LoadInst &load) {
      return ebpfos::globalCellNonnullAt(load, cells);
    };
    auto nonnull = ebpfos::inferImageNonnullArguments(*source, options);
    errs() << "IMAGE_NONNULL_ARGUMENTS arguments=" << nonnull.inferred
           << " rounds=" << nonnull.rounds
           << " assembly_open_exports=" << assembly.openExportedScope
           << " closed_global_cell_loads=" << cells.nonnullLoads.size() << '\n';
  }
  // Callee bodies are available here and become declarations in each unit.
  // Retain the compiler's required scalar-object ABI across that boundary.
  // This adds no LLVM nonnull fact and does not replace callee verification.
  if (Prepare)
    errs() << "SCALAR_WRITER_CONTRACTS arguments="
           << ebpfos::markScalarWriterContracts(*source) << '\n';
  if (Prepare)
    errs() << "RECORD_WRITER_CONTRACTS arguments="
           << ebpfos::markRecordWriterContracts(*source) << '\n';
  if (Prepare)
    errs() << "CONTAINER_ARGUMENT_VIEWS arguments="
           << ebpfos::markContainerArguments(*source) << '\n';
  if (!lazy) {
    SmallVector<GlobalAlias *, 16> aliases;
    for (GlobalAlias &a : source->aliases()) if (isa<Function>(a.getAliaseeObject())) aliases.push_back(&a);
    for (GlobalAlias *a : aliases) { a->replaceAllUsesWith(a->getAliasee()); a->eraseFromParent(); }
  }
  std::error_code ec = sys::fs::create_directories(Out);
  if (Prepare) {
    // Same-prototype control-flow simplification preserves the source ABI.
    // Run it before scalar packets hide the literal recursive arguments.
    unsigned count=ebpfos::specializeFiniteRecursion(*source);
    errs()<<"FINITE_RECURSION_SPECIALIZATIONS calls="<<count<<'\n';
    x86_effects::analyzeCpuStorage(*source);
    errs()<<"SOURCE_CALLABLE_REGISTERS functions="
          <<ebpfos::retainSourceCallableRegisters(*source)<<'\n';
    ebpfos::inheritNativeSections(*source);
    source->setModuleInlineAsm("");
    raw_fd_ostream stream(Out + "/linked.bc", ec);
    if (ec) return 1;
    WriteBitcodeToFile(*source, stream); finishOutput(stream);
  }
  // Parse and prepare the module once, then give each worker a COW view.
  // LLVM contexts remain process-local; legacy --shard invocations still work.
  std::map<std::string, std::string> existingUnits;
  if (!ExistingUnits.empty()) {
    auto buffer = MemoryBuffer::getFile(ExistingUnits + "/index.json");
    if (buffer) {
      auto document = json::parse((*buffer)->getBuffer());
      if (!document) { logAllUnhandledErrors(document.takeError(), errs()); return 1; }
      if (auto *rows = document->getAsArray()) for (auto &value : *rows)
        if (auto *row = value.getAsObject())
          if (row->getInteger("module") == SourceModule)
            if (auto name = row->getString("function"))
              if (auto file = row->getString("name"))
                existingUnits[name->str()] = ExistingUnits + "/" + file->str() + ".bc";
    }
  }
  if (Jobs > 1) {
    SmallVector<pid_t> children;
    bool worker = false;
    int result = 0;
    unsigned base = Shard, stride = Shards;
    outs().flush(); errs().flush();
    for (unsigned part = 0; part < Jobs; ++part) {
      pid_t child = fork();
      if (child < 0) { errs() << "cannot fork extraction worker\n"; result = 1; break; }
      if (!child) { Shard = base + part * stride; Shards = stride * Jobs; worker = true; break; }
      children.push_back(child);
    }
    if (!worker) {
      for (pid_t child : children) {
        int status = 0;
        pid_t waited;
        do { waited = waitpid(child, &status, 0); } while (waited < 0 && errno == EINTR);
        if (waited < 0 || !WIFEXITED(status)) result = 1;
        else if (WEXITSTATUS(status)) result = WEXITSTATUS(status);
      }
      outs().flush(); errs().flush();
      sys::Process::Exit(result, /*NoCleanup=*/true);
    }
  }
  std::string manifestPath = Out + "/functions-" + std::to_string(Shard) + ".tsv";
  // The pending name is fixed so a streaming consumer reads each row as soon
  // as its body is ready; the final name appears only when all bodies finish.
  std::string pendingManifest = manifestPath + ".pending";
  int manifestDescriptor;
  ec = sys::fs::openFileForWrite(pendingManifest, manifestDescriptor,
      sys::fs::CD_CreateAlways, sys::fs::OF_None);
  if (ec) { errs() << ec.message(); return 1; }
  // Make consumes the final TSV as the completed extraction target. Keep
  // interrupted progress beside it until every selected body is written.
  raw_fd_ostream manifest(manifestDescriptor, /*shouldClose=*/true);
  manifest << "id\tfunction\tcallees\tindirect\tassembly\tnative_callees\tnative_entry";
  if(SourceIdentities)manifest << "\tsource_unit";
  if (!ExistingUnits.empty()) manifest << "\tunchanged";
  manifest << '\n';
  component_link::CodeDependencies dependencies;
  SharedTypeMetadata sharedTypes;
  whole_kernel::AssemblyDeclarations assemblyDeclarations;
  std::set<std::string> nativeSymbols;
  if (!NativeSymbols.empty()) {
    std::ifstream inventory(NativeSymbols);
    if (!inventory) { errs() << "cannot read native code symbols\n"; return 1; }
    nativeSymbols=ebpfos::readNameList(inventory);
    if (inventory.bad() || nativeSymbols.empty()) {
      errs() << "invalid or empty native code symbols\n"; return 1;
    }
  }
  std::set<std::string> selectedFunctions(SelectFunctions.begin(), SelectFunctions.end());
  component_link::PointerSourceDescriptions pointerDescriptions(*source);
  unsigned id = 0;
  for (Function &root : *source) {
    if (root.isDeclaration() || root.isIntrinsic()) continue;
    unsigned index = id++;
    if ((Limit && index >= Limit) || index < Start || (Count && index - Start >= Count) || index % Shards != Shard) continue;
    if (!Select.empty() && !llvm::is_contained(Select,index)) continue;
    if (!selectedFunctions.empty() && !selectedFunctions.count(root.getName().str())) continue;
    materializeBody(root);
    if (NativePointerResults) {
      component_link::normalizeFragmentParameters(root);
      component_link::normalizePrivateParameters(root, &pointerDescriptions, true);
    }
    std::set<std::string> calls, nativeCalls, ordinaryCalls; unsigned indirect = 0, assembly = 0;
    for (auto *target : dependencies.forFunction(root)) {
      calls.insert(target->getName().str());
    }
    for (Instruction &i : instructions(root)) if (auto *c = dyn_cast<CallBase>(&i)) {
      if (c->isInlineAsm()) { ++assembly; continue; }
      auto *f = dyn_cast<Function>(c->getCalledOperand()->stripPointerCastsAndAliases());
      if (f && !f->isIntrinsic()) calls.insert(f->getName().str());
      else if (!f && !ebpfos::cpuSelectionSource(*c) && !ebpfos::stockScalarHelperRead(*c)) ++indirect;
      // Only an actual direct .ksyms import marked by NativeSet closes this
      // caller's native edge, including its optimizer-preserved call witness.
      // Other references to the same name stay open.
      bool nativeCall=ebpfos::native_set::checkedNativeCall(*c)!=nullptr;
      if(f && !f->isIntrinsic())(nativeCall ? nativeCalls : ordinaryCalls).insert(f->getName().str());

    }
    for(auto &name:ordinaryCalls)nativeCalls.erase(name);
    manifest << index << '\t' << root.getName() << '\t';
    bool first = true;
    for (auto &name : calls) { if (!first) manifest << ','; manifest << name; first = false; }
    manifest << '\t' << indirect << '\t' << assembly << '\t';
    first=true;
    for (auto &name:nativeCalls) {if(!first)manifest << ',';manifest << name;first=false;}
    manifest << '\t';
    if(SourceIdentities) {
      auto *scope=root.getSubprogram();
      auto *unit=scope && scope->getUnit()?scope->getUnit()->getFile():nullptr;
      manifest << '\t' << (unit?ebpfos::debugSourcePath(ebpfos::sourceFilePath(unit)):"");
    }
    if (ExistingUnits.empty() || Inventory) {
      if (!ExistingUnits.empty()) manifest << "\t0";
      manifest << '\n'; manifest.flush();
    }
    if (Inventory) continue;
    auto unit = std::make_unique<Module>(source->getModuleIdentifier(), context);
    unit->setDataLayout(source->getDataLayout()); unit->setTargetTriple(source->getTargetTriple());
    unit->setSourceFileName(source->getSourceFileName());
    if (auto *flags = source->getModuleFlagsMetadata())
      for (MDNode *node : flags->operands()) unit->getOrInsertNamedMetadata("llvm.module.flags")->addOperand(node);
    if (auto *count = source->getNamedMetadata("ebpfos.cpu.instances"))
      for (MDNode *node : count->operands()) unit->getOrInsertNamedMetadata("ebpfos.cpu.instances")->addOperand(node);
    // Both modules use this context. Keep immutable source types and compile
    // units shared, while CloneFunctionInto remaps function scopes and values.
    // Cloning the entire type graph for every root retains those copies in
    // LLVMContext even after the extracted module has been destroyed.
    // Match recursive direct-call extraction while using the same source-aware
    // materializer as individual units. Function values passed as callbacks
    // keep their local definitions and actual source prototypes; externs keep
    // their genuine declarations.
    SmallVector<Function *, 16> bodies{&root};
    SmallPtrSet<Function *, 16> seen{&root};
    // A terminating recursion copy is part of this compiler product, not an
    // unavailable Linux import. Keep its real body even for one-root units.
    // A private register ABI belongs to this source caller even if Native has
    // the same symbol: another optimization can promote/drop its arguments.
    // Preserve the matching body before extraction turns it into an import.
    auto retainLocalFunction = [&](Function *callee, Function *protectedTarget) {
      if (callee && !callee->isDeclaration() && !callee->isIntrinsic() &&
            (protectedTarget || DirectCallClosure || (callee->isVarArg() && callee->hasExactDefinition()) ||
             callee->hasFnAttribute(ebpfos::FiniteRecursionBody) ||
             (!NativeSymbols.empty() &&
              (!nativeSymbols.count(callee->getName().str()) ||
               callee->getCallingConv() != CallingConv::C ||
               callee->hasFnAttribute("ebpfos.asm.register-abi")))) &&
            seen.insert(callee).second)
          bodies.push_back(callee);
    };
    for (size_t n = 0; n < bodies.size(); ++n) {
        materializeBody(*bodies[n]);
        // Function values need the same local definitions as direct calls.
        for (auto &instruction : instructions(*bodies[n]))
          for (auto &operand : instruction.operands()) {
            if (auto *call = dyn_cast<CallBase>(&instruction))
              if (call->isCallee(&operand)) continue;
            auto *callee = dyn_cast<Function>(
                operand->stripPointerCastsAndAliases());
            retainLocalFunction(callee, nullptr);
          }
        for (Instruction &instruction : instructions(*bodies[n]))
          if (auto *call = dyn_cast<CallBase>(&instruction)) {
            auto *protectedTarget=ebpfos::protectedCallTarget(*call);
            auto *callee=protectedTarget ? protectedTarget :
                dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
            retainLocalFunction(callee, protectedTarget);
          }
      }
    ValueToValueMapTy mapping; References references(*unit, mapping);
    for (Function *body : bodies) {
      auto *cloned = cast<Function>(references.materialize(body));
      mapping[body] = cloned;
      // A retained variadic body supplies specialization, not another exported
      // entry. Address uses and unsupported calls still bind the original symbol.
      if (body != &root) cloned->setLinkage(body->isVarArg() && body->hasExactDefinition() ?
          GlobalValue::AvailableExternallyLinkage : body->getLinkage());
      // CloneFunctionInto supplies each definition's scope; References supplies
      // declaration scopes only for callable references outside this closure.
      cloned->setSubprogram(nullptr);
      auto dest = cloned->arg_begin();
      for (const Argument &arg : body->args()) { dest->setName(arg.getName()); mapping[&arg] = &*dest++; }
    }
    for (Function *body : bodies) sharedTypes.retain(*body, mapping);
    for (Function *body : bodies) {
      SmallVector<ReturnInst *, 8> returns;
      CloneFunctionInto(cast<Function>(mapping[body]), body, mapping,
          CloneFunctionChangeType::GlobalChanges, returns, "", nullptr, nullptr, &references);
    }
    auto *copy = cast<Function>(mapping[&root]);
    for (size_t n = 0; n < references.globals.size(); ++n) {
      auto *original = references.globals[n].first;
      auto *global = cast<GlobalVariable>(references.globals[n].second);
      if (original->hasInitializer())
        global->setInitializer(cast<Constant>(MapValue(original->getInitializer(), mapping, RF_None, nullptr, &references)));
    }
    if (!PreserveRootInlining) {
      copy->removeFnAttr(Attribute::AlwaysInline); copy->addFnAttr(Attribute::NoInline);
    }
    // Extraction exports a private root. Project its existing physical ABI
    // while the cloned source scope still records its private origin; clearing
    // that flag first hides promoted scalar inputs behind stale pointer DI.
    component_link::normalizePrivateParameters(*copy);
    ebpfos::normalizeDebugLinkage(*copy);
    ModuleAnalysisManager analyses;
    // GlobalDCE itself needs no registered analyses.
    GlobalDCEPass().run(*unit, analyses);
    for (auto &[original, global] : references.globals)
      if (!global) mapping.erase(original);
    // MC names do not appear in LLVM's use graph. Restore only declarations
    // present in the source module, after cleanup and before assembly lowering.
    // The ordinary lifter still checks convention, relocation and live state;
    // no implementation or prototype is synthesized for an unknown symbol.
    for (Function *body : bodies)
      for (const auto &name:assemblyDeclarations.forFunction(*cast<Function>(mapping[body]))) {
        if (!unit->getNamedValue(name)) {
          if (auto *callee=source->getFunction(name))references.materialize(callee);
          else if (auto *global=source->getGlobalVariable(name,true))
            MapValue(global,mapping,RF_None,nullptr,&references);
        }
        // The original patch loop already established these capture cells.
        // Transport its checked metadata; never synthesize a capture or read
        // a mutable source value in place of the patched immediate.
        if (source->getGlobalVariable(name,true))
          for (StringRef prefix:{"__ebpfos_captured_runtime_ptr_","__ebpfos_captured_runtime_shift_"})
            if (auto *captured=source->getGlobalVariable((prefix+name).str(),true))
              if (!unit->getNamedValue(captured->getName()))
                MapValue(captured,mapping,RF_None,nullptr,&references);
      }
    // GlobalDCE drops constants used only by metadata, even when their
    // referenced functions survive. Attach source contracts after its cleanup
    // so an aggregate initializer cannot silently become null.
    // Constants used only by restored native formals must survive unit DCE.
    // Remap their real source globals before the existing initializer loop.
    for (size_t n=0;n<references.constantFormals.size();++n) {
      auto entry=references.constantFormals[n];
      if (auto *function=dyn_cast_or_null<Function>(entry.first))
        function->setMetadata(ebpfos::nativeConstantFormals,
            MapMetadata(entry.second,mapping,RF_None,nullptr,&references));
    }
    // Native declaration contracts can introduce globals, whose initializers
    // and contracts can introduce more declarations. Close both sets after
    // DCE, remapping every value into this unit rather than retaining pointers
    // into the source module.
    size_t declarationIndex = 0, globalIndex = 0;
    while (declarationIndex < references.nativeDeclarations.size() ||
           globalIndex < references.globals.size()) {
      if (declarationIndex < references.nativeDeclarations.size()) {
        auto entry = references.nativeDeclarations[declarationIndex++];
        if (auto *function = dyn_cast_or_null<Function>(entry.second)) {
          sharedTypes.retain(*entry.first, mapping);
          ebpfos::native_set::preserveExtractedDeclaration(
              *entry.first, *function, mapping, &references);
        }
        continue;
      }
      auto *original = references.globals[globalIndex].first;
      auto *global = dyn_cast_or_null<GlobalVariable>(references.globals[globalIndex++].second);
      if (!global) continue;
      // An attachment can introduce another source object. Materialize its
      // real initializer too; metadata references remain source effects.
      if (original->hasInitializer() && !global->hasInitializer())
        global->setInitializer(cast<Constant>(MapValue(original->getInitializer(), mapping, RF_None, nullptr, &references)));
      // A frontend's private, address-insignificant literal is not shared
      // Linux state. Preserve its existing namespace after materialization;
      // otherwise unrelated per-TU .str names collide during composition.
      if(original->isConstant() && original->hasLocalLinkage() && original->hasGlobalUnnamedAddr())
        global->setLinkage(original->getLinkage());
      SmallVector<std::pair<unsigned, MDNode *>, 4> metadata;
      sharedTypes.retain(*original, mapping);
      original->getAllMetadata(metadata);
      for (auto [kind, node] : metadata)
        global->addMetadata(kind, *MapMetadata(node, mapping, RF_None, nullptr, &references));
    }
    ebpfos::retainUnitInitializerWitnesses(*unit);
    if (auto *facts=source->getNamedMetadata("ebpfos.owned.types"))
      for (MDNode *fact:facts->operands()) {
        auto *name=fact->getNumOperands()==3 ? dyn_cast<MDString>(fact->getOperand(0)):nullptr;
        auto *owner=name ? source->getFunction(name->getString()):nullptr;
        if (owner && llvm::is_contained(bodies,owner))
          unit->getOrInsertNamedMetadata("ebpfos.owned.types")->addOperand(
              MapMetadata(fact,mapping,RF_None,nullptr,&references));
      }
    if(auto *facts=source->getNamedMetadata("ebpfos.field.ranges")) {
      auto types=ebpfos::field_ranges::referencedTypes(*unit);
      for(auto *fact:facts->operands()) {
        auto *record=dyn_cast<DICompositeType>(fact->getOperand(0));bool used=false;
        for(auto *type:types)if(auto *candidate=dyn_cast<DICompositeType>(type)) {
          std::set<std::pair<DIType *,DIType *>> seen;
          if(ebpfos::owned_types::sameLayout(record,candidate,seen)){used=true;break;}
        }
        if(used)unit->getOrInsertNamedMetadata("ebpfos.field.ranges")->addOperand(
          MapMetadata(fact,mapping,RF_None,nullptr,&references));
      }
    }
    DebugInfoFinder descriptions;
    descriptions.processModule(*unit);
    for (DICompileUnit *description : descriptions.compile_units())
      unit->getOrInsertNamedMetadata("llvm.dbg.cu")->addOperand(description);
    StripDeadDebugInfoPass().run(*unit, analyses);
    
    if (ExistingUnits.empty()) {
      raw_fd_ostream stream(Out + "/" + std::to_string(index) + ".bc", ec);
      if (ec) return 1;
      if (!writeUnit(*unit, stream)) return 1;
      stream.close();
    } else {
      SmallVector<char, 0> bytes;
      raw_svector_ostream encoded(bytes);
      if (!writeUnit(*unit, encoded)) return 1;
      bool unchanged = false;
      auto found = existingUnits.find(root.getName().str());
      if (found != existingUnits.end()) {
        auto previous = MemoryBuffer::getFile(found->second);
        unchanged = previous && (*previous)->getBuffer() == StringRef(bytes.data(), bytes.size());
      }
      if (!unchanged) {
        raw_fd_ostream stream(Out + "/" + std::to_string(index) + ".bc", ec);
        if (ec) return 1;
        stream.write(bytes.data(), bytes.size());
        stream.close();
      }
      manifest << '\t' << unsigned(unchanged) << '\n'; manifest.flush();
    }
    outs() << index << '\n'; outs().flush();
  }
  // Deleted native source bodies still have original names in NativeSet's
  // inventory. Retain declaration-only rows, including aliases removed by
  // GlobalDCE, so WK keeps its original source denominator without inventing
  // a compiled unit or an admitted native body.
  if (auto *native=source->getNamedMetadata("ebpfos.native.entries")) {
    std::set<std::string> recorded;
    for (auto *entry:native->operands()) {
      if(entry->getNumOperands()!=4)continue;
      auto *name=dyn_cast<MDString>(entry->getOperand(0));
      auto *symbol=dyn_cast<MDString>(entry->getOperand(1));
      if(!name || !symbol || !recorded.insert(name->getString().str()).second)continue;
      if(auto *function=source->getFunction(name->getString());function && !function->isDeclaration()) {
        errs()<<"native inventory still has a definition: "<<name->getString()<<'\n';return 1;
      }
      unsigned index=id++;
      if ((Limit && index >= Limit) || index < Start || (Count && index - Start >= Count) || index % Shards != Shard) continue;
      if (!Select.empty() && !llvm::is_contained(Select,index)) continue;
      if (!selectedFunctions.empty() && !selectedFunctions.count(name->getString().str())) continue;
      manifest<<index<<'\t'<<name->getString()<<"\t\t0\t0\t\t"<<symbol->getString();
      if (SourceIdentities) manifest << '\t';
      if (!ExistingUnits.empty()) manifest << "\t0";
      manifest << '\n';
    }
  }
  rusage usage{};
  if (!getrusage(RUSAGE_SELF, &usage)) errs() << "WK_EXTRACT_PEAK_KIB " << usage.ru_maxrss << '\n';
  finishOutput(manifest, pendingManifest, manifestPath);
}
