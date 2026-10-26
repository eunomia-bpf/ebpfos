// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Option F's permission decision only. The verifier must still check the
// destination, field bounds, stored value, address space and modeled lifetime.
// Read permissions and the differential effects contract do not use this set.
#include <map>
#include <set>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

namespace ebpfos::effects {
struct TypeWriteAuthority {
  using Write = std::tuple<std::string, unsigned, unsigned, unsigned>;
  using Types = std::map<std::string, std::set<unsigned>>;
  struct Subobject { unsigned type, offset, size; };
  using Subobjects = std::map<unsigned, std::vector<Subobject>>;
  std::set<Write> fields;
  Types types;
  Subobjects subobjects;

  // Take the actual original source-written types, independently of whether
  // an exact destination span could be declared. Never infer this set from
  // a read, a requested replacement write or another function's declarations.
  TypeWriteAuthority(std::set<Write> original, Types written,
                     Subobjects contained = {})
      : fields(std::move(original)), types(std::move(written)),
        subobjects(std::move(contained)) {}
  bool authorizes(const Write &write) const {
    const auto &[function, type, offset, size] = write;
    auto found = types.find(function);
    if (fields.count(write)) return true;
    if (!type || found == types.end()) return false;
    if (found->second.count(type)) return true;
    auto layout = subobjects.find(type);
    if (layout == subobjects.end()) return false;
    for (const auto &part : layout->second)
      if (found->second.count(part.type) && offset >= part.offset &&
          size <= part.size && offset - part.offset <= part.size - size)
        return true;
    return false;
  }
  bool usesF(const Write &write) const {
    return !fields.count(write) && authorizes(write);
  }
  std::set<Write> supplement(const std::set<Write> &requests) const {
    // Retain the exact original declarations, including functions absent
    // from this linked unit. Binding to final func_info remains the loader's
    // existing responsibility; one function never gets another's types.
    auto result = fields;
    for (const auto &write : requests)
      if (authorizes(write)) result.insert(write);
    return result;
  }
};
} // namespace ebpfos::effects
