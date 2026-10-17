// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Object/ELFObjectFile.h"
#include "llvm/Support/Endian.h"
#include <map>
namespace ebpfos::native_set {
using namespace llvm;
using namespace llvm::object;
inline std::map<unsigned,unsigned> registeredKfuncFlags(ObjectFile &object)
{
 std::map<unsigned,unsigned> result;
 for (auto symbol : object.symbols()) {
  auto name = symbol.getName();
  if (!name) {consumeError(name.takeError());continue;}
  if (!name->starts_with("__BTF_ID__set8__")) continue;
  auto address = symbol.getAddress();auto section = symbol.getSection();
  if (!address || !section || *section == object.section_end())
   report_fatal_error("invalid kfunc set symbol");
  auto bytes = (**section).getContents();auto sectionName = (**section).getName();
  if (!bytes || !sectionName || *sectionName != ".BTF_ids" ||
      *address < (**section).getAddress()) report_fatal_error("invalid kfunc set storage");
  uint64_t offset = *address - (**section).getAddress();
  uint64_t size = ELFSymbolRef(symbol).getSize();
  if (offset > bytes->size() || size < 8 || size > bytes->size() - offset)
   report_fatal_error("truncated kfunc set");
  const auto *p = reinterpret_cast<const uint8_t *>(bytes->data() + offset);
  unsigned count = support::endian::read32le(p);
  // BTF_SET8_KFUNCS distinguishes actual kfunc contracts from other sets.
  if (support::endian::read32le(p + 4) != 1) continue;
  if (count > (size - 8) / 8) report_fatal_error("truncated kfunc pairs");
  for (unsigned i = 0; i < count; ++i)
   result[support::endian::read32le(p + 8 + i * 8)] |=
    support::endian::read32le(p + 12 + i * 8);
 }
 return result;
}
} // namespace ebpfos::native_set
