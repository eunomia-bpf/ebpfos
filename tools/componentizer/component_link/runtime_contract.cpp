// SPDX-License-Identifier: GPL-2.0-only
// Serialize the existing BTF model's link contract for the compiled runtime.
#include "../../ownership/btf_model.h"
#include "../../../runtime/compiled/link.h"
#include "llvm/Support/Endian.h"
#include "llvm/Support/raw_ostream.h"
#include <fstream>
#include <stdexcept>

static void digest(const std::string &text, ebpfos_u64 words[4])
{
 std::string hex = e2::sha256(text);
 unsigned char bytes[32];
 for (unsigned i = 0; i < 32; ++i)
  bytes[i] = std::stoul(hex.substr(i*2, 2), nullptr, 16);
 for (unsigned i = 0; i < 4; ++i)
  words[i] = llvm::support::endian::read64le(bytes+i*8);
}

int main(int argc, char **argv)
{
 if (argc != 5 && (argc != 7 || std::string(argv[5]) != "--btf-name")) {
  llvm::errs() << "usage: runtime-contract BTF SYMBOL CONTRACT.bin REPORT.json [--btf-name NAME]\n";
  return 2;
 }
 e2::BtfModel model(argv[1]);
 const char *btfName = argc == 7 ? argv[6] : argv[2];
 auto found = model.functions.find(btfName);
 if (found == model.functions.end() || found->second.empty()) {
  llvm::errs() << "missing BTF function: " << btfName << '\n'; return 1;
 }
 std::string prototype, layouts;
 for (const auto &record : found->second) {
  auto current = record.getString("canonical_prototype");
  auto *types = record.getObject("type_versions");
  if (!current || current->empty() || !types) {
   llvm::errs() << "incomplete BTF contract\n"; return 1;
  }
  for (const auto &type : *types)
   if (!type.second.getAsString() || type.second.getAsString()->empty()) {
    llvm::errs() << "ambiguous interface layout: " << type.first << '\n'; return 1;
   }
  std::string currentLayouts = e2::canonical(llvm::json::Object(*types));
  if (!prototype.empty() && (prototype != *current || layouts != currentLayouts)) {
   llvm::errs() << "ambiguous BTF contract\n"; return 1;
  }
  prototype = current->str(); layouts = currentLayouts;
 }
 ebpfos_link_contract contract = {};
 digest(argv[2], contract.symbol);
 digest(prototype, contract.prototype);
 digest(layouts, contract.layouts);
 unsigned char bytes[sizeof(contract)];
 for (unsigned i = 0; i < 4; ++i) {
  llvm::support::endian::write64le(bytes+i*8, contract.symbol[i]);
  llvm::support::endian::write64le(bytes+32+i*8, contract.prototype[i]);
  llvm::support::endian::write64le(bytes+64+i*8, contract.layouts[i]);
 }
 std::ofstream output(argv[3], std::ios::binary);
 output.write((const char *)bytes, sizeof(bytes));
 if (!output) return 1;
 e2::writeJson(argv[4], llvm::json::Object{{"symbol", argv[2]}, {"btf_name", btfName},
  {"canonical_prototype", prototype}, {"type_versions", layouts},
  {"symbol_hash", e2::sha256(argv[2])}, {"prototype_hash", e2::sha256(prototype)},
  {"layouts_hash", e2::sha256(layouts)}});
 return 0;
}
