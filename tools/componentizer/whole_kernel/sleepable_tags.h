// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../debug_linkage.h"
#include "../native_import_names.h"
#include "../native_set/call_witness.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include <cstdlib>
#include <set>
#include <string>

namespace ebpfos::sleepable_tags {
// Seeds are the source's own blocking primitives: the annotated
// might_sleep()/might_fault() sites compiled into calls, and the classic
// scheduling/wait entry points. An empty IR name set keeps the pass a no-op.
inline void seedSleepableNames(const llvm::Module &module,
    std::set<std::string> &names) {
  using namespace llvm;
  static const char *const primitives[] = {
      "might_sleep", "might_fault", "__might_sleep", "___might_sleep",
      "__might_resched", "might_resched", "schedule", "schedule_timeout",
      "schedule_timeout_interruptible", "schedule_timeout_uninterruptible",
      "io_schedule", "io_schedule_timeout", "cond_resched", "__cond_resched",
      "mutex_lock", "mutex_lock_interruptible", "mutex_lock_killable",
      "_mutex_lock", "__mutex_lock_slowpath", "down", "down_interruptible",
      "down_killable", "down_timeout", "wait_event_interruptible",
      "wait_event_killable", "wait_event_timeout", "wait_event_interruptible_timeout",
      "__wait_event", "__wait_event_interruptible_timeout", NULL,
  };
  // The closed list seeds every module unconditionally: in native kernel IR
  // the blocking primitives are plain externs without a .ksyms section, and
  // the names are real vmlinux functions whatever the caller's origin.
  // Section-marked .ksyms imports add nothing beyond the list.
  for (unsigned i = 0; primitives[i]; ++i)
    names.insert(primitives[i]);
}

// KF_SLEEPABLE-registered native entries are sleepable by contract. Read the
// registry directives when EBPFOS_NATIVE_SET points at one.
inline void registeredSleepableNames(std::set<std::string> &names) {
  const char *path = std::getenv("EBPFOS_NATIVE_SET");
  if (!path || !*path) return;
  std::FILE *file = std::fopen(path, "r");
  if (!file) return;
  char *line = nullptr;
  size_t capacity = 0;
  while (getline(&line, &capacity, file) >= 0) {
    // rows: NATIVE_FUNCTION(..., NAME, ..., FLAGS) — the last argument holds
    // the kfunc flags; KF_SLEEPABLE marks the entry sleepable.
    std::string text(line);
    if (text.find("KF_SLEEPABLE") == std::string::npos) continue;
    auto open = text.find('(');
    if (open == std::string::npos) continue;
    auto firstComma = text.find(',', open);
    if (firstComma == std::string::npos) continue;
    auto secondComma = text.find(',', firstComma + 1);
    if (secondComma == std::string::npos) continue;
    auto start = text.find_first_not_of(" \t\"", firstComma + 1);
    auto end = text.find_last_not_of(" \t\"", secondComma - 1);
    if (start == std::string::npos || start > end) continue;
    names.insert(text.substr(start, end - start + 1));
  }
  std::free(line);
  std::fclose(file);
}

// One declared call's essential name, or an empty string when the call is
// not a direct callee. Native-call bindings and plain .ksyms declarations
// carry the same source name the registry uses.
inline std::string calledSleepableName(const llvm::CallBase &call,
    const std::set<std::string> &names) {
  using namespace llvm;
  std::string name;
  if (auto *record = native_set::nativeCallBinding(call))
    name = cast<MDString>(record->getOperand(1))->getString().str();
  else if (auto *callee = call.getCalledFunction();
           callee && callee->isDeclaration() &&
           callee->getSection() == ".ksyms")
    name = nativeEssentialName(callee->getName()).str();
  else if (auto *callee = call.getCalledFunction())
    name = nativeEssentialName(callee->getName()).str();
  return names.count(name) ? name : std::string();
}

// Mark every function that transitively reaches a seed. The fixpoint walks
// direct calls only: an unresolved indirect target is exactly the
// unmodeled body the safe policy refuses elsewhere.
inline unsigned markSleepableFunctions(llvm::Module &module) {
  using namespace llvm;
  std::set<std::string> names;
  seedSleepableNames(module, names);
  registeredSleepableNames(names);
  if (names.empty()) return 0;

  // A body is sleepable when it calls a seed name directly, when its own
  // name is registered sleepable, or transitively through another marked
  // body. Seed declarations themselves carry no body to tag.
  DenseMap<Function *, bool> sleepable;
  auto markedName = [&](Function *function) {
    auto entry = sleepable.find(function);
    return entry != sleepable.end() && entry->second;
  };
  auto nameSleepable = [&](const Function *function) {
    return names.count(function->isDeclaration() ?
        nativeEssentialName(function->getName()).str() :
        nativeImportTarget(*function).str()) > 0;
  };
  bool changed = true;
  while (changed) {
    changed = false;
    for (Function &function : module) {
      if (function.isDeclaration() || markedName(&function)) continue;
      bool reaches = nameSleepable(&function);
      if (!reaches)
        for (Instruction &instruction : instructions(function))
          if (auto *call = dyn_cast<CallBase>(&instruction)) {
            auto *callee = call->getCalledFunction();
            if (callee && (markedName(callee) || nameSleepable(callee) ||
                (!calledSleepableName(*call, names).empty()))) {
              reaches = true;
              break;
            }
          }
      if (reaches) {
        sleepable[&function] = true;
        changed = true;
      }
    }
  }

  unsigned marked = 0;
  for (Function &function : module) {
    if (function.isDeclaration() || !sleepable[&function]) continue;
    declareDebugTags(function, "btf_decl_tag", {"fn:sleepable"});
    ++marked;
  }
  return marked;
}
} // namespace ebpfos::sleepable_tags
