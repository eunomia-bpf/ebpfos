// SPDX-License-Identifier: GPL-2.0-only
// Measurement only: inspect the native IR; never change it or grant authority.
#include "../static_calls/binding.h"
#include "stock_helper_reads.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/ScalarEvolutionExpressions.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/GetElementPtrTypeIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Operator.h"
#include "llvm/Object/ObjectFile.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/raw_ostream.h"
#include <cstdlib>
#include <fstream>
#include <map>
#include <set>
#include <string>
#include <vector>

using namespace llvm;
namespace {
using Names = std::set<std::string>;

Function *directCallee(CallBase &call) {
  return dyn_cast<Function>(call.getCalledOperand()->stripPointerCastsAndAliases());
}

bool starts(StringRef name, std::initializer_list<StringRef> prefixes) {
  for (StringRef prefix : prefixes)
    if (name.starts_with(prefix)) return true;
  return false;
}

Names apiIdioms(StringRef name) {
  Names ids;
  bool lock = starts(name, {"spin_lock", "raw_spin_lock", "_raw_spin_lock",
      "__raw_spin_lock", "do_raw_spin_lock", "queued_spin_lock", "arch_spin_lock",
      "spin_trylock", "raw_spin_trylock", "_raw_spin_trylock", "arch_spin_trylock",
      "mutex_lock", "mutex_trylock", "ww_mutex_lock", "rt_mutex_lock",
      "read_lock", "write_lock", "read_trylock", "write_trylock",
      "_raw_read_lock", "_raw_write_lock", "_raw_read_trylock", "_raw_write_trylock",
      "down_read", "down_write", "down_trylock", "down_interruptible", "down_killable"}) || name == "down";
  bool unlock = starts(name, {"spin_unlock", "raw_spin_unlock", "_raw_spin_unlock",
      "__raw_spin_unlock", "do_raw_spin_unlock", "queued_spin_unlock",
      "arch_spin_unlock", "mutex_unlock", "ww_mutex_unlock", "rt_mutex_unlock",
      "read_unlock", "write_unlock", "_raw_read_unlock", "_raw_write_unlock",
      "up_read", "up_write"}) || name == "up";
  if (lock) ids.insert("lock_acquire");
  if (unlock) ids.insert("lock_release");
  if ((lock || unlock) && name.contains("irq")) ids.insert("lock_interrupt_state");
  if ((lock || unlock) && name.contains("_bh")) ids.insert("lock_bottom_half");
  if (starts(name, {"local_irq_", "raw_local_irq_", "arch_local_irq_"}))
    ids.insert("interrupt_state");
  if (starts(name, {"kmalloc", "__kmalloc", "kzalloc", "kcalloc", "krealloc",
      "kmem_cache_alloc", "__kmem_cache_alloc", "alloc_pages", "__alloc_pages",
      "__alloc_frozen_pages", "alloc_frozen_pages", "__slab_alloc", "___slab_alloc", "vmalloc", "vzalloc",
      "kvmalloc", "kvzalloc", "mempool_alloc", "folio_alloc", "alloc_skb"}))
    ids.insert("allocation");
  if (starts(name, {"kfree", "kvfree", "vfree", "kmem_cache_free", "free_pages",
      "__free_pages", "___free_pages", "free_unref", "mempool_free", "folio_put"}))
    ids.insert("free");
  if (starts(name, {"refcount_", "__refcount_", "kref_", "percpu_ref_",
      "file_ref_", "__file_ref_", "page_ref_", "__page_ref_", "folio_ref_",
      "ns_ref_", "__ns_ref_", "get_page", "put_page", "folio_get", "folio_put",
      "folio_try_get"}) || name == "page_count" || name == "set_page_count" ||
      name == "init_page_count" || name == "folio_set_count")
    ids.insert("reference_count");
  if (starts(name, {"this_cpu_", "__this_cpu_", "raw_cpu_", "per_cpu_",
      "__percpu_", "percpu_", "get_cpu_ptr", "put_cpu_ptr"}))
    ids.insert("per_cpu");
  if (starts(name, {"rcu_read_", "__rcu_read_", "rcu_dereference",
      "rcu_access_pointer", "call_rcu", "kfree_rcu", "synchronize_rcu", "srcu_read_"}))
    ids.insert("rcu");
  if (starts(name, {"copy_from_user", "copy_to_user", "_copy_from_user",
      "_copy_to_user", "__copy_from_user", "__copy_to_user", "raw_copy_",
      "strncpy_from_user", "strnlen_user", "get_user", "__get_user",
      "put_user", "__put_user", "clear_user", "__clear_user"}))
    ids.insert("user_copy");
  if (starts(name, {"list_", "hlist_", "llist_", "rb_next", "rb_prev",
      "rb_first", "rb_last"})) ids.insert("list_or_tree");
  return ids;
}

Names functionIdioms(Function &function) {
  Names ids = apiIdioms(function.getName());
  if (function.hasFnAttribute(Attribute::AllocSize)) ids.insert("allocation");
  return ids;
}

bool rcuRead(StringRef name) {
  return starts(name, {"rcu_read_", "__rcu_read_", "rcu_dereference", "srcu_read_"});
}

Names scopeIdioms(const Instruction &instruction) {
  Names result;
  for (const DILocation *location = instruction.getDebugLoc().get(); location;
       location = location->getInlinedAt())
    if (auto *scope = location->getScope())
      if (auto *function = scope->getSubprogram()) {
        Names ids = apiIdioms(function->getName());
        result.insert(ids.begin(), ids.end());
      }
  return result;
}

std::string typeText(Type *type) {
  if (auto *structure = dyn_cast<StructType>(type))
    if (structure->hasName()) return structure->getName().str();
  std::string text;
  raw_string_ostream stream(text);
  type->print(stream);
  return text;
}

const GEPOperator *fieldGEP(Value *value) {
  std::set<Value *> seen;
  while (seen.insert(value).second) {
    if (auto *gep = dyn_cast<GEPOperator>(value)) {
      if (gep->getSourceElementType()->isStructTy()) return gep;
      value = gep->getPointerOperand();
    } else if (auto *cast = dyn_cast<CastInst>(value)) value = cast->getOperand(0);
    else break;
  }
  return nullptr;
}

std::string destination(Value *pointer) {
  Value *base = getUnderlyingObject(pointer);
  if (isa<AllocaInst>(base)) return "stack";
  if (const GEPOperator *field = fieldGEP(pointer)) {
    std::string path = "field:" + typeText(field->getSourceElementType()) + "[";
    bool first = true;
    for (Value *index : field->indices()) {
      if (!first) path += ',';
      first = false;
      if (auto *constant = dyn_cast<ConstantInt>(index)) path += std::to_string(constant->getSExtValue());
      else path += '*';
    }
    return path + ']';
  }
  if (auto *global = dyn_cast<GlobalVariable>(base)) return "global:" + global->getName().str();
  if (isa<Argument>(base)) return "argument_memory";
  return "unresolved_memory";
}

json::Array strings(const Names &values) {
  json::Array result;
  for (const auto &value : values) result.push_back(value);
  return result;
}

// Distinguish pointer masking from ordinary integer flags by SSA ancestry.
bool pointerInteger(Value *value) {
  std::vector<Value *> work{value};
  std::set<Value *> visited;
  while (!work.empty()) {
    Value *v = work.back(); work.pop_back();
    if (!visited.insert(v).second) continue;
    if (isa<PtrToIntOperator>(v)) return true;
    if (auto *select = dyn_cast<SelectInst>(v)) {
      work.push_back(select->getTrueValue());
      work.push_back(select->getFalseValue());
    } else if (auto *op = dyn_cast<Operator>(v))
      if (isa<BinaryOperator>(v) || isa<CastInst>(v) || isa<PHINode>(v))
        for (Value *operand : op->operands()) work.push_back(operand);
  }
  return false;
}

// Stored addresses need not originate in ptrtoint. Follow only the integer
// values that become addresses, excluding select predicates and GEP indexes.
std::set<Value *> addressIntegers(Function &function) {
  std::vector<Value *> work;
  std::set<Value *> values;
  for (Instruction &i : instructions(function))
    if (auto *cast = dyn_cast<IntToPtrInst>(&i)) work.push_back(cast->getOperand(0));
  while (!work.empty()) {
    Value *value = work.back(); work.pop_back();
    if (isa<Constant>(value)) continue;
    if (!values.insert(value).second) continue;
    if (auto *select = dyn_cast<SelectInst>(value)) {
      work.push_back(select->getTrueValue());
      work.push_back(select->getFalseValue());
    } else if (auto *i = dyn_cast<Instruction>(value)) {
      if (isa<BinaryOperator>(i) || isa<PHINode>(i) ||
          (isa<CastInst>(i) && !isa<PtrToIntInst>(i)))
        for (Value *operand : i->operands())
          if (operand->getType()->isIntegerTy()) work.push_back(operand);
    }
  }
  return values;
}

Names nativeEffects(Function &function) {
  Names result = functionIdioms(function);
  bool read = false, write = false, unresolved = false;
  for (Instruction &i : instructions(function)) {
    Names inlined = scopeIdioms(i);
    result.insert(inlined.begin(), inlined.end());
    read |= i.mayReadFromMemory();
    write |= i.mayWriteToMemory();
    if (auto *call = dyn_cast<CallBase>(&i)) {
      Function *callee = directCallee(*call);
      if (callee) {
        Names ids = functionIdioms(*callee);
        result.insert(ids.begin(), ids.end());
      } else if (!call->isInlineAsm()) unresolved = true;
    }
  }
  if (function.isDeclaration()) {
    read = !function.doesNotAccessMemory();
    write = read && !function.onlyReadsMemory();
    unresolved = write;
  }
  result.insert(write ? "may_write" : read ? "read_only" : "no_memory");
  if (unresolved) result.insert("unknown");
  return result;
}

struct Record {
  Names idioms;
  json::Array sites, allocations, nativeCalls, loops;
  std::map<const Instruction *, unsigned> positions;
  void site(StringRef idiom, const Instruction &i, StringRef evidence) {
    idioms.insert(idiom.str());
    json::Object item{{"idiom", idiom.str()}, {"instruction", int64_t(positions.at(&i))},
                      {"opcode", i.getOpcodeName()}, {"evidence", evidence.str()}};
    if (const DILocation *location = i.getDebugLoc().get()) {
      item["file"] = location->getFilename();
      item["line"] = int64_t(location->getLine());
    }
    sites.push_back(std::move(item));
  }
};

void recordWrite(Value *pointer, const Instruction &instruction, Record &record,
                 StringRef origin) {
  Value *base = getUnderlyingObject(pointer);
  if (isa<AllocaInst>(base)) return;
  if (fieldGEP(pointer))
    record.site("kernel_field_write", instruction, origin.str() + ": " + destination(pointer));
  else if (isa<GlobalVariable>(base))
    record.site("kernel_global_write", instruction, origin.str() + ": " + destination(pointer));
}

void assemblyWrites(CallBase &call, InlineAsm &assembly, Record &record) {
  unsigned argument = 0;
  for (const auto &constraint : assembly.ParseConstraints()) {
    if (!constraint.hasArg()) continue;
    Value *operand = call.getArgOperand(argument++);
    if (constraint.Type == InlineAsm::isOutput && constraint.isIndirect)
      recordWrite(operand, call, record, "inline-asm indirect output");
  }
}

void allocationUses(CallBase &allocation, Record &record) {
  Names sinks;
  std::vector<Value *> work{&allocation};
  std::set<Value *> visited;
  while (!work.empty()) {
    Value *value = work.back(); work.pop_back();
    if (!visited.insert(value).second) continue;
    for (User *user : value->users()) {
      if (auto *store = dyn_cast<StoreInst>(user)) {
        if (store->getValueOperand() == value) {
          std::string target = destination(store->getPointerOperand());
          sinks.insert(target);
          if (target != "stack") record.site("allocation_escape", *store, target);
        }
      } else if (isa<ReturnInst>(user)) sinks.insert("return");
      else if (auto *call = dyn_cast<CallBase>(user)) {
        if (auto *intrinsic = dyn_cast<IntrinsicInst>(call))
          if (intrinsic->isDebugOrPseudoInst()) continue;
        sinks.insert("call:" + (call->getCalledFunction() ?
                     call->getCalledFunction()->getName().str() : "indirect"));
      } else if (auto *select = dyn_cast<SelectInst>(user)) {
        if (select->getTrueValue() == value || select->getFalseValue() == value)
          work.push_back(select);
      } else if (auto *gep = dyn_cast<GetElementPtrInst>(user)) {
        if (gep->getPointerOperand() == value) work.push_back(gep);
      } else if (isa<CastInst>(user) || isa<PHINode>(user))
        work.push_back(cast<Value>(user));
    }
  }
  record.allocations.push_back(json::Object{{"callee", directCallee(allocation)->getName()},
                                          {"sinks", strings(sinks)}});
}

struct Census : PassInfoMixin<Census> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &manager) {
    const char *selection = std::getenv("EBPFOS_IDIOM_COHORT");
    const char *output = std::getenv("EBPFOS_IDIOM_OUT");
    const char *symbols = std::getenv("EBPFOS_IDIOM_NATIVE_SYMBOLS");
    const bool wholeKernel = std::getenv("EBPFOS_IDIOM_WHOLE_KERNEL");
    if (!selection || !output || !symbols) report_fatal_error("idiom census requires cohort/output/native-symbols paths");
    Names selected, native;
    std::string line;
    std::ifstream names(selection), addresses(symbols);
    if (!names || !addresses) report_fatal_error("cannot read idiom census inputs");
    while (std::getline(names, line)) if (!line.empty()) selected.insert(line);
    while (std::getline(addresses, line)) native.insert(line.substr(0, line.find('\t')));
    auto &functions = manager.getResult<FunctionAnalysisManagerModuleProxy>(module).getManager();
    std::map<std::string, Names> effects;
    for (Function &f : module) effects[f.getName().str()] = nativeEffects(f);
    json::Array rows, graph, imageFunctions;
    if (const char *image = std::getenv("EBPFOS_IDIOM_ELF")) {
      auto object = object::ObjectFile::createObjectFile(image);
      if (!object) report_fatal_error(Twine(toString(object.takeError())));
      for (auto symbol : object->getBinary()->symbols()) {
        auto type = symbol.getType();
        auto name = symbol.getName();
        auto flags = symbol.getFlags();
        if (!type || !name || !flags) report_fatal_error("cannot read ELF symbol");
        if (*type == object::SymbolRef::ST_Function &&
            !(*flags & object::SymbolRef::SF_Undefined))
          imageFunctions.push_back(name->str());
      }
    }
    Names found;
    for (Function &f : module) {
      if (f.isIntrinsic()) continue;
      Names direct, intrinsic;
      unsigned indirect = 0, assembly = 0;
      for (Instruction &i : instructions(f))
        if (auto *call = dyn_cast<CallBase>(&i)) {
          // Aliases and pointer casts do not introduce an indirect target.
          auto *callee = directCallee(*call);
          if (callee) {
            if (callee->isIntrinsic()) intrinsic.insert(callee->getName().str());
            else direct.insert(callee->getName().str());
            // Publication selects a direct callee, but the source binding
            // retains its complete target closure for later permitted updates.
            if (!ebpfos::binding(*callee))
              if (auto *record = call->getMetadata("ebpfos.binding")) {
                for (auto *target : ebpfos::bindingTargets(*record)) direct.insert(target->getName().str());
                indirect += !ebpfos::bindingComplete(*record);
              }
          } else if (call->isInlineAsm()) ++assembly;
          else if (!ebpfos::stockScalarHelperRead(*call)) ++indirect;
        }
      auto *binding = ebpfos::binding(f);
      if (binding) {
        for (auto *target : ebpfos::bindingTargets(*binding)) direct.insert(target->getName().str());
        indirect += !ebpfos::bindingComplete(*binding);
      }
      graph.push_back(json::Object{{"function", f.getName()},
          // A closed candidate set is not an executable entry. Publication
          // must provide the body, and its admission needs its own evidence.
          {"declaration", f.isDeclaration()}, {"binding", binding != nullptr}, {"callees", strings(direct)},
          {"intrinsics", strings(intrinsic)}, {"indirect_sites", indirect},
          {"assembly_sites", assembly}});
      if (!selected.count(f.getName().str()) && !(wholeKernel && !f.isDeclaration())) continue;
      if (selected.count(f.getName().str())) found.insert(f.getName().str());
      Record record;
      unsigned position = 0;
      for (Instruction &i : instructions(f)) record.positions[&i] = ++position;
      const auto storedAddresses = addressIntegers(f);
      bool rcuContext = rcuRead(f.getName());
      for (Instruction &i : instructions(f)) {
        for (const DILocation *location = i.getDebugLoc().get(); location;
             location = location->getInlinedAt())
          if (auto *scope = location->getScope())
            if (auto *subprogram = scope->getSubprogram()) rcuContext |= rcuRead(subprogram->getName());
        if (auto *call = dyn_cast<CallBase>(&i))
          if (auto *callee = directCallee(*call)) rcuContext |= rcuRead(callee->getName());
      }
      for (Instruction &i : instructions(f)) {
        for (const auto &id : scopeIdioms(i)) record.site(id, i, "inlined debug scope");
        if (auto *call = dyn_cast<CallBase>(&i)) {
          if (Function *callee = directCallee(*call)) {
            Names ids = functionIdioms(*callee);
            for (const auto &id : ids) record.site(id, i, callee->getName());
            if (ids.count("allocation")) allocationUses(*call, record);
            if (!callee->isIntrinsic() && native.count(callee->getName().str())) {
              const Names &classes = effects[callee->getName().str()];
              record.nativeCalls.push_back(json::Object{{"callee", callee->getName()},
                  {"effects", strings(classes)}});
              for (const auto &effect : classes)
                record.site("native_effect:" + effect, i, callee->getName());
            }
          } else if (auto *assembly = dyn_cast<InlineAsm>(call->getCalledOperand())) {
            assemblyWrites(*call, *assembly, record);
            StringRef text = assembly->getAsmString();
            if (text.contains("%gs:")) record.site("per_cpu", i, "explicit x86 GS memory operand");
            if (text.contains("__ex_table")) record.site("user_copy_candidate", i, "inline exception-table access (may be a kernel probe)");
            if (text.trim() == "cli" || text.trim() == "sti") record.site("interrupt_state", i, text);
          } else if (!ebpfos::stockScalarHelperRead(*call))
            record.site("indirect_call", i, "unresolved indirect target");
        }
        if (auto *gep = dyn_cast<GetElementPtrInst>(&i)) {
          APInt offset(module.getDataLayout().getIndexTypeSizeInBits(gep->getType()), 0);
          if (gep->accumulateConstantOffset(module.getDataLayout(), offset) && offset.isNegative())
            record.site("container_of_candidate", i, "negative constant GEP offset " + std::to_string(offset.getSExtValue()));
          Names accessedTypes{typeText(gep->getSourceElementType()), typeText(gep->getResultElementType())};
          for (auto path = gep_type_begin(gep), end = gep_type_end(gep); path != end; ++path)
            if (StructType *structure = path.getStructTypeOrNull()) accessedTypes.insert(typeText(structure));
          for (const std::string &type : accessedTypes) {
            if (StringRef(type).contains("list_head") || StringRef(type).contains("hlist_node") ||
                StringRef(type).contains("rb_node")) record.site("list_or_tree", i, type);
            if (StringRef(type).contains("refcount") || StringRef(type).contains("kref"))
              record.site("reference_count", i, type);
          }
        }
        if (auto *binary = dyn_cast<BinaryOperator>(&i))
          if ((binary->getOpcode() == Instruction::And || binary->getOpcode() == Instruction::Or ||
               binary->getOpcode() == Instruction::Xor)) {
            if (pointerInteger(binary))
              record.site("tagged_pointer_candidate", i, "bitwise operation with ptrtoint ancestry");
            else if (storedAddresses.count(binary) || storedAddresses.count(binary->getOperand(0)) ||
                     storedAddresses.count(binary->getOperand(1)))
              record.site("tagged_pointer_candidate", i, "bitwise operation on an integer carrier converted to a pointer");
          }
        if (auto *load = dyn_cast<LoadInst>(&i)) {
          if (rcuContext && load->isVolatile() && load->getType()->isPointerTy())
            record.site("rcu_pointer_load_candidate", i, "volatile pointer load in a function containing RCU evidence; region not proven");
          if (auto *global = dyn_cast<GlobalVariable>(getUnderlyingObject(load->getPointerOperand())))
            if (global->getSection().contains("percpu") || global->getName() == "__per_cpu_offset")
              record.site("per_cpu", i, global->getName());
        }
        Value *written = nullptr;
        if (auto *store = dyn_cast<StoreInst>(&i)) written = store->getPointerOperand();
        if (auto *atomic = dyn_cast<AtomicRMWInst>(&i)) written = atomic->getPointerOperand();
        if (auto *atomic = dyn_cast<AtomicCmpXchgInst>(&i)) written = atomic->getPointerOperand();
        if (auto *memory = dyn_cast<MemIntrinsic>(&i)) written = memory->getRawDest();
        if (written) recordWrite(written, i, record, "LLVM memory write");
      }
      if (!f.isDeclaration()) {
        auto &loops = functions.getResult<LoopAnalysis>(f);
        auto &evolution = functions.getResult<ScalarEvolutionAnalysis>(f);
        std::vector<Loop *> work(loops.begin(), loops.end());
        while (!work.empty()) {
          Loop *loop = work.back(); work.pop_back();
          work.insert(work.end(), loop->begin(), loop->end());
          const SCEV *bound = evolution.getConstantMaxBackedgeTakenCount(loop);
          std::string value;
          raw_string_ostream stream(value); bound->print(stream);
          record.loops.push_back(json::Object{{"header", loop->getHeader()->getName()},
              {"constant_max_backedges", isa<SCEVConstant>(bound)}, {"scev", value}});
          if (!isa<SCEVConstant>(bound)) record.site("loop_no_static_bound", *loop->getHeader()->getTerminator(), "ScalarEvolution has no constant maximum backedge count");
          for (BasicBlock *block : loop->blocks())
            for (Instruction &i : *block)
              if (auto *load = dyn_cast<LoadInst>(&i))
                if (load->getType()->isPointerTy() && fieldGEP(load->getPointerOperand()))
                  record.site("pointer_traversal_candidate", i, destination(load->getPointerOperand()));
        }
      }
      rows.push_back(json::Object{{"function", f.getName()}, {"declaration", f.isDeclaration()},
          {"idioms", strings(record.idioms)}, {"sites", std::move(record.sites)},
          {"allocation_sinks", std::move(record.allocations)},
          {"native_calls", std::move(record.nativeCalls)}, {"loops", std::move(record.loops)}});
    }
    Names missing;
    for (const auto &name : selected) if (!found.count(name)) missing.insert(name);
    std::error_code error;
    raw_fd_ostream file(output, error);
    if (error) report_fatal_error("cannot write idiom census");
    file << formatv("{0:2}\n", json::Value(json::Object{{"schema", 2},
        {"functions", std::move(rows)}, {"missing", strings(missing)},
        {"call_graph", std::move(graph)}, {"image_functions", std::move(imageFunctions)},
        {"effect_scope", "native callee's own body, inlined debug scopes and immediate named API calls; no transitive closure proof"}}));
    return PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-idiom-census", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &manager, ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "ebpfos-idiom-census") return false;
                  manager.addPass(Census()); return true;
                });
          }};
}
