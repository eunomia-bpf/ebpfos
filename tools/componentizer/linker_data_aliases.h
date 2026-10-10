// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/ErrorHandling.h"
#include <cctype>
#include <fstream>
#include <map>
#include <set>
#include <sstream>

namespace ebpfos {
// Both source preparation's symbolic assignments and the component linker's
// address-equality witnesses require the same physical storage agreement.
template <typename TypeEqual>
inline bool linkerDataStorageMatches(const llvm::GlobalVariable &alias,
                                    const llvm::GlobalVariable &storage,
                                    TypeEqual equal) {
  return alias.getAddressSpace() == storage.getAddressSpace() &&
      alias.isConstant() == storage.isConstant() &&
      equal(alias.getValueType(), storage.getValueType());
}

// LLD's map retains linker-script symbol assignments which are absent from
// LLVM IR. Recover only a bare, exact storage alias, never an address literal,
// offset expression or unavailable object. All users share the existing IR
// definition and its initializer; mutable state remains mutable.
inline unsigned resolveLinkerDataAliases(llvm::Module &module,
                                         llvm::StringRef path) {
  using namespace llvm;
  if (path.empty()) return 0;
  std::ifstream stream(path.str());
  if (!stream) report_fatal_error(Twine("cannot read linker map: ") + path);
  std::map<std::string, std::string> assignments;
  auto symbol = [](StringRef name) {
    return !name.empty() && !std::isdigit(static_cast<unsigned char>(name.front())) &&
        name.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.$") == StringRef::npos;
  };
  std::string line;
  while (std::getline(stream, line)) {
    std::istringstream row(line);
    std::string address, load, size, alignment, alias, equals, target, extra;
    if (!(row >> address >> load >> size >> alignment >> alias >> equals >> target) ||
        row >> extra || equals != "=" || !symbol(alias) || !symbol(target)) continue;
    uint64_t number;
    if (StringRef(address).getAsInteger(16, number) ||
        StringRef(load).getAsInteger(16, number) ||
        StringRef(size).getAsInteger(16, number) || number ||
        StringRef(alignment).getAsInteger(10, number)) continue;
    auto [entry, inserted] = assignments.emplace(alias, target);
    if (!inserted && entry->second != target) entry->second.clear();
  }
  SmallVector<std::pair<GlobalVariable *, GlobalVariable *>, 8> plans;
  for (const auto &[name, target] : assignments) {
    auto *alias = module.getGlobalVariable(name, true);
    auto *storage = module.getGlobalVariable(target, true);
    std::set<std::string> seen{name};
    std::string current = target;
    while (storage && storage->isDeclaration()) {
      auto next = assignments.find(current);
      if (!seen.insert(current).second || next == assignments.end()) { storage = nullptr; break; }
      current = next->second;
      storage = module.getGlobalVariable(current, true);
    }
    if (!alias || !storage || alias == storage || !alias->isDeclaration() ||
        !storage->hasDefinitiveInitializer() ||
        !linkerDataStorageMatches(*alias, *storage, [](Type *a, Type *b) { return a == b; }) ||
        alias->getAddressSpace() ||
        storage->getAddressSpace() || alias->isThreadLocal() || storage->isThreadLocal() ||
        alias->getSection().contains("percpu") || storage->getSection().contains("percpu")) continue;
    plans.emplace_back(alias, storage);
  }
  for (auto [alias, storage] : plans) {
    alias->replaceAllUsesWith(storage);
    errs() << "linker_data_alias " << alias->getName() << " -> " << storage->getName() << '\n';
    alias->eraseFromParent();
  }
  return plans.size();
}
} // namespace ebpfos
