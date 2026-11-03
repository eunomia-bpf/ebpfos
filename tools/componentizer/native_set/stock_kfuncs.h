// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Object/ELFObjectFile.h"
#include "llvm/Support/Endian.h"
#include <map>
#include <optional>
#include <set>
namespace ebpfos::native_set {
using namespace llvm;
using namespace llvm::object;
// Read the verifier's existing special-protocol identities, not a copied
// function-name classifier. BTF_ID_LIST labels in Linux have zero ELF size;
// generated per-ID labels are elements, while the next owner bounds the list.
inline std::optional<std::set<unsigned>> specialKfuncIds(ObjectFile &object)
{
 std::optional<SymbolRef> list;
 for (auto symbol : object.symbols()) {
  auto name=symbol.getName();if (!name) {consumeError(name.takeError());return {};}
  if (*name!="special_kfunc_list") continue;
  if (list) return {};
  list=symbol;
 }
 if (!list) return {};
 auto address=list->getAddress();auto section=list->getSection();
 if (!address || !section || *section==object.section_end()) return {};
 auto bytes=(**section).getContents();auto name=(**section).getName();
 if (!bytes || !name || *name!=".BTF_ids" || *address<(**section).getAddress()) return {};
 uint64_t within=*address-(**section).getAddress(),size=ELFSymbolRef(*list).getSize();
 if (within>bytes->size()) return {};
 if (!size) {
  size=bytes->size()-within;
  for (auto symbol : object.symbols()) {
   auto nextName=symbol.getName();auto nextAddress=symbol.getAddress();auto nextSection=symbol.getSection();
   if (!nextName || !nextAddress || !nextSection) return {};
   bool element=nextName->starts_with("__BTF_ID__") &&
       !nextName->starts_with("__BTF_ID__set__") && !nextName->starts_with("__BTF_ID__set8__");
   if (element || nextName->starts_with(".L") ||
       *nextSection!=*section || *nextAddress<=*address) continue;
   size=std::min(size,*nextAddress-*address);
  }
 }
 if (!size || size%4 || size>bytes->size()-within) return {};
 std::set<unsigned> ids;const auto *p=reinterpret_cast<const uint8_t *>(bytes->data()+within);
 for (uint64_t i=0;i<size;i+=4) if (unsigned id=support::endian::read32le(p+i)) ids.insert(id);
 return ids;
}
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
  // BTF_SET8_KFUNCS is a bit: optional sets retain the same kfunc pairs.
  if (!(support::endian::read32le(p + 4) & 1)) continue;
  if (count > (size - 8) / 8) report_fatal_error("truncated kfunc pairs");
  for (unsigned i = 0; i < count; ++i)
   if (unsigned id=support::endian::read32le(p + 8 + i * 8))
    result[id] |= support::endian::read32le(p + 12 + i * 8);
 }
 return result;
}
} // namespace ebpfos::native_set
