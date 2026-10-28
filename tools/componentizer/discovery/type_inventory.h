// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../../ownership/btf_model.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/Path.h"
#include <algorithm>
#include <fstream>
#include <memory>

namespace ebpfos::components {
// Join the existing E2 memory analysis to component membership. These facts
// describe observed accesses, not a closed writer graph or write authority.
class TypeInventory {
  using Names = std::set<std::string>;
  struct Access { Names readers, writers, ambiguous; };
  std::map<std::string, Access> types;
  std::unique_ptr<e2::BtfModel> btf;
  int64_t exact = 0, bulk = 0, mayAlias = 0;
  static llvm::json::Array array(const Names &names) {
    llvm::json::Array out;for (auto &name : names) out.push_back(name);return out;
  }
  static bool intersects(const Names &a, const Names &b) {
    return llvm::any_of(a,[&](const std::string &name){return b.count(name);});
  }
  llvm::json::Value version(const std::string &name) const {
    Names versions;
    if (auto found = btf->layouts.find(name);found != btf->layouts.end())
      for (auto &layout : found->second) versions.insert(layout.version);
    return versions.size() == 1 ? llvm::json::Value(*versions.begin()) : llvm::json::Value(nullptr);
  }
public:
  TypeInventory(const std::string &directory, const std::string &btfPath,
                const std::string &elfPath) {
    if (directory.empty()) return;
    btf = std::make_unique<e2::BtfModel>(btfPath,e2::elfPointerSize(elfPath));
    std::error_code error;Names paths;
    for (llvm::sys::fs::directory_iterator it(directory,error),end;!error && it != end;it.increment(error))
      if (llvm::sys::path::extension(it->path()) == ".tsv") paths.insert(it->path());
    if (error || paths.empty()) llvm::report_fatal_error("cannot read E2 type inventory");
    for (auto &path : paths) {
      std::ifstream file(path);std::string line;
      if (!file) llvm::report_fatal_error("cannot open E2 type inventory");
      while (std::getline(file,line)) {
        llvm::SmallVector<llvm::StringRef,16> row;llvm::StringRef(line).split(row,'\t');
        if (row.size() < 2 || row[0] != "E2IR") continue;
        if (row[1] == "identity_ambiguous" && row.size() == 6) {
          types[row[4].str()].ambiguous.insert(row[3].str());continue;
        }
        if (!((row[1] == "access" && row.size() == 11) ||
              (row[1] == "bulk_access" && row.size() == 14))) continue;
        if (row[7] != "exact") {++mayAlias;continue;}
        ++exact;bulk += row[1] == "bulk_access";
        auto &access = types[row[4].str()];
        if (row[6].contains('R')) access.readers.insert(row[3].str());
        if (row[6].contains('W')) access.writers.insert(row[3].str());
      }
    }
  }
  bool enabled() const {return bool(btf);}
  llvm::json::Object component(const Names &members) const {
    llvm::json::Object reads,writes;Names candidates,shared;
    for (auto &[name,access] : types) {
      if (intersects(access.readers,members)) reads[name] = version(name);
      if (!intersects(access.writers,members)) continue;
      writes[name] = version(name);
      if (llvm::all_of(access.writers,[&](const std::string &writer){return members.count(writer);}) &&
          access.ambiguous.empty() && !version(name).getAsNull()) candidates.insert(name);
      else shared.insert(name);
    }
    return llvm::json::Object{{"read_type_versions",std::move(reads)},{"write_type_versions",std::move(writes)},
      {"observed_writer_candidates",array(candidates)},{"shared_or_unresolved_write_types",array(shared)}};
  }
  llvm::json::Object report() const {
    llvm::json::Array entries;int64_t versioned = 0,ambiguous = 0;
    for (auto &[name,access] : types) {
      auto layout = version(name);versioned += !layout.getAsNull();ambiguous += !access.ambiguous.empty();
      entries.push_back(llvm::json::Object{{"type",name},{"version",std::move(layout)},
        {"readers",array(access.readers)},{"writers",array(access.writers)},
        {"ambiguous_type_writers",array(access.ambiguous)}});
    }
    return llvm::json::Object{{"types",std::move(entries)},{"versioned_types",versioned},
      {"ambiguous_types",ambiguous},{"exact_access_records",exact},
      {"bulk_access_records",bulk},{"may_alias_records_excluded",mayAlias},
      {"complete",false},{"allocation_ownership_complete",false},
      {"scope","E2 exact IR accesses by emitted function and BTF layouts; opaque/alias/assembly writes, allocation and final inline users remain incomplete; candidates grant no authority"}};
  }
};
}
