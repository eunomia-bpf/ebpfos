// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "declarations.h"

namespace ebpfos::native_set {
// A compiler failure selects an existing whole-function native boundary.
// It supplies no signature, registration, flag or argument contract. Those
// remain the declared catalog's data and NativeSet's ordinary checked import.
inline List selectFailedNativeFunctions(const List &catalog,
                                       const std::set<std::string> &failed) {
  List result;
  for (const auto &[source,target]:catalog.sources) {
    if(!failed.count(source))continue;
    result.sources.emplace(source,target);
    auto row=catalog.entries.at(target);
    // A failed body remains native as a whole. Do not retry it by inlining
    // the registered source template into each BPF caller.
    if(row.macro=="NATIVE_INLINE_FUNCTION")row.macro="NATIVE_FUNCTION";
    if(!result.entries.count(target)) {
      row.arguments[0]=source;
      result.entries.emplace(target,std::move(row));
    }
  }
  for(const auto &contract:catalog.contracts)
    if(result.entries.count(contract.arguments[0]))result.contracts.push_back(contract);
  for(const auto &row:catalog.directives)
    if(row.macro=="NATIVE_PROTOTYPE")result.directives.push_back(row);
  return result;
}
} // namespace ebpfos::native_set
