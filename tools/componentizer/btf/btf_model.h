// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Support/JSON.h"
#include <bpf/btf.h>
#include <map>
#include <set>
#include <string>
#include <vector>

namespace e2 {
using Json = llvm::json::Value;
struct Field {
  std::string name, type;
  uint32_t id, bits, width;
  int64_t size; // bits; -1 means unknown without the native ABI
};
struct Layout {
  uint32_t id, root, size;
  std::string name, version;
  std::vector<Field> fields;
  llvm::json::Object json;
};
std::string canonical(const Json &value);
Json readJson(const std::string &path);
void writeJson(const std::string &path, const Json &value);
unsigned elfPointerSize(const std::string &path);

class BtfModel {
  btf *data;
  unsigned pointerBytes;
  std::map<std::pair<uint32_t, bool>, std::string> cachedShapes;
  std::string nominal(uint32_t id, bool callable);
  std::string shapeImpl(uint32_t id, bool callable, std::set<uint32_t> visiting);
  void namedFields(uint32_t id, uint32_t base, std::set<uint32_t> visiting,
                   std::vector<Field> &fields);
public:
  std::map<std::string, std::vector<Layout>> layouts;
  std::map<std::string, std::vector<llvm::json::Object>> functions;
  BtfModel(const std::string &path, unsigned pointerBytes = 0, bool fieldSummary = false);
  ~BtfModel();
  BtfModel(const BtfModel &) = delete;
  uint32_t typeCount() const { return btf__type_cnt(data); }
  const btf_type *type(uint32_t id) const;
  std::string name(uint32_t id) const;
  std::string memberName(uint32_t id, unsigned index) const;
  std::string enumeratorName(uint32_t id, unsigned index) const;
  uint32_t resolve(uint32_t id) const;
  int64_t size(uint32_t id) const;
  std::string shape(uint32_t id, bool callable = false);
  std::string summaryShape(uint32_t id);
  std::set<std::string> interfaceTypes(uint32_t id, std::set<uint32_t> visiting = {});
  const Layout &oneLayout(const std::string &name) const;
  llvm::json::Object versionsJson() const;
  llvm::json::Object functionsJson() const;
  std::set<std::tuple<std::string, std::string, uint32_t>> atOffset(
      const std::string &name, uint64_t bits) const;
};
}
