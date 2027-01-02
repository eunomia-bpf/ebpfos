// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
#include "llvm/IR/Module.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/Support/raw_ostream.h"
#include <map>
#include <set>
#include <vector>

namespace ebpfos {
inline constexpr const char *NativeSection = "ebpfos.native.section";
inline constexpr const char *DerivedNativeSection = "ebpfos.native.section.derived";

inline bool isExportRecordSection(llvm::StringRef section) {
  return section == ".export_symbol";
}

// The BPF load section describes a program type, not the native lifetime.
// Attributes survive cloning and physical ABI changes independently of it.
inline void rememberNativeSections(llvm::Module &module) {
  for (auto &function : module)
    if (!function.isDeclaration() && !function.hasFnAttribute(NativeSection))
      function.addFnAttr(NativeSection,
          function.hasSection() ? function.getSection() : llvm::StringRef(".text"));
}

inline constexpr llvm::StringLiteral NativeTextFamilies[] = {
       ".init.text.nofill", ".init.text", ".exit.text",
       ".ref.text", ".noinstr.text", ".sched.text", ".spinlock.text",
       ".cpuidle.text", ".entry.text", ".irqentry.text", ".softirqentry.text", ".text"};

inline llvm::StringRef nativeSectionFamily(llvm::StringRef section) {
  for (llvm::StringRef family : NativeTextFamilies)
    if (section == family || section.starts_with((family + ".").str())) return family;
  return section;
}

inline std::string nativeBodySection(llvm::StringRef section, llvm::StringRef function) {
  for (llvm::StringRef family : NativeTextFamilies)
    if (section == family) return (section + "." + function).str();
  return section.str();
}

// Generated helpers inherit their actual source callers' section family.
// Shared helpers and escaped addresses retain permanent storage when their
// callers disagree. Explicit source definitions always keep their own section.
inline void inheritNativeSections(llvm::Module &module) {
  using namespace llvm;
  std::map<Function *, std::set<std::string>> sections;
  std::map<Function *, std::set<Function *>> edges;
  for (auto &function : module) {
    if (function.isDeclaration()) continue;
    if (function.hasFnAttribute(NativeSection) && !function.hasFnAttribute(DerivedNativeSection))
      sections[&function].insert(nativeSectionFamily(
          function.getFnAttribute(NativeSection).getValueAsString()).str());
    else if (function.hasAddressTaken(nullptr, false, true, true, false, true))
      sections[&function].insert(".text");
    for (auto &instruction : instructions(function))
      if (auto *call = dyn_cast<CallBase>(&instruction))
        if (auto *target = dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases()))
          if (!target->isDeclaration() && (!target->hasFnAttribute(NativeSection) ||
                                          target->hasFnAttribute(DerivedNativeSection)))
            edges[&function].insert(target);
  }
  bool changed;
  do {
    changed = false;
    for (auto &[caller, targets] : edges)
      for (auto *target : targets) {
        auto &values = sections[target];
        auto before = values.size();
        values.insert(sections[caller].begin(), sections[caller].end());
        changed |= before != values.size();
      }
  } while (changed);
  for (auto &function : module)
    if (!function.isDeclaration() && (!function.hasFnAttribute(NativeSection) ||
                                    function.hasFnAttribute(DerivedNativeSection))) {
      const auto &values = sections[&function];
      function.addFnAttr(DerivedNativeSection);
      function.addFnAttr(NativeSection, values.size() == 1 ? *values.begin() : ".text");
    }
}

// Shared nonallocated string records; metadata adds no call-path work.
inline void emitNativeRecords(llvm::Module &module, llvm::StringRef section,
 const std::vector<std::pair<std::string,std::string>> &records) {
  std::string assembly;llvm::raw_string_ostream output(assembly);
  output << ".pushsection " << section << ",\"\",@progbits\n";
  for (const auto &record : records)
    for (llvm::StringRef value : {llvm::StringRef(record.first),llvm::StringRef(record.second)}) {
      output << ".byte ";
      for (unsigned char byte : value.bytes()) output << unsigned(byte) << ',';
      output << "0\n";
    }
  output << ".popsection\n";module.appendModuleInlineAsm(output.str());
}

// Non-allocated ELF metadata: no BPF instruction, data map or runtime check.
// Byte directives also handle arbitrary LLVM symbol spelling without assembly
// quoting. Each record is a NUL-terminated function and section string.
inline void emitNativeSections(llvm::Module &module) {
  inheritNativeSections(module);
  for (bool derivedOnly : {false, true}) {
    std::vector<std::pair<std::string,std::string>> records;
    for (auto &function : module) {
      if (function.isDeclaration() || function.getName().starts_with("__wk_load_test") ||
          (derivedOnly && !function.hasFnAttribute(DerivedNativeSection))) continue;
      records.emplace_back(function.getName().str(),
          function.getFnAttribute(NativeSection).getValueAsString().str());
    }
    emitNativeRecords(module,derivedOnly?".BPF.derived_sections":".BPF.native_sections",records);
  }
}
}
