// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
#include <cstdint>
#include <cstring>
#include <functional>
#include <map>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>
#include "../../../kernel/kernel/ebpfos/entry_slot_instruction.h"

namespace ebpfos::component_link {
struct NativeEntryGlobal { uint64_t address, size; };
enum class NativeEntryRegion { Constant, Text };
using NativeEntryRead = std::function<bool(uint64_t, void *, uint64_t,
                                         NativeEntryRegion)>;

// Read the same optional compiler table consumed by L1. Membership reserves
// an instruction; entry ABI, live text and verifier/context checks stay separate.
inline std::set<uint64_t> reservedNativeEntries(
    const std::map<std::string, std::vector<NativeEntryGlobal>> &globals,
    const NativeEntryRead &read) {
  auto table = globals.find("ebpfos_native_entry_functions");
  auto count = globals.find("ebpfos_native_entry_function_count");
  auto offsets = globals.find("ebpfos_native_entry_offsets");
  if (table == globals.end() && count == globals.end()) return {};
  auto fail = []() -> void {
    throw std::runtime_error("invalid native entry reservation table");
  };
  if (table == globals.end() || count == globals.end() ||
      table->second.size() != 1 || count->second.size() != 1 ||
      table->second[0].size != 8 || count->second[0].size != 4) fail();
  uint64_t address = 0;
  uint32_t entries = 0;
  if (!read(table->second[0].address, &address, sizeof(address), NativeEntryRegion::Constant) ||
      !read(count->second[0].address, &entries, sizeof(entries), NativeEntryRegion::Constant)) fail();
  std::vector<uint64_t> functions;
  // Validate the complete mapped extent before allocating from an ELF count.
  // A read with no destination checks bounds without copying any bytes.
  uint64_t bytes = uint64_t(entries) * sizeof(uint64_t);
  if (entries && !read(address, nullptr, bytes, NativeEntryRegion::Constant)) fail();
  functions.resize(entries);
  if (entries && !read(address, functions.data(), bytes, NativeEntryRegion::Constant)) fail();
  std::vector<unsigned char> positions(entries,4);
  if(offsets!=globals.end()) {
    uint64_t data=0;
    if(offsets->second.size()!=1||offsets->second[0].size!=8||
       !read(offsets->second[0].address,&data,sizeof(data),NativeEntryRegion::Constant)||
       (entries&&!read(data,positions.data(),entries,NativeEntryRegion::Constant)))fail();
  }
  std::set<uint64_t> sites;
  const unsigned char endbr[] = {0xf3, 0x0f, 0x1e, 0xfa};
  for (unsigned index=0;index<functions.size();++index) {
    uint64_t function=functions[index];
    unsigned offset=positions[index] & ENTRY_NATIVE_OFFSET_MASK;
    const auto *nop = positions[index] & ENTRY_NATIVE_CANONICAL_NOP ?
      entry_native_emulation : entry_native_nop;
    unsigned char code[sizeof(endbr) + sizeof(entry_native_nop)];
    if (offset&&offset!=sizeof(endbr)) fail();
    // The emitted image can include assembly or older native bodies without
    // a patch instruction. One such body must not hide other reservations.
    // Only matching text enters the patch set; table bounds remain checked.
    if (!read(function, code, offset+sizeof(entry_native_nop), NativeEntryRegion::Text) ||
        (offset&&std::memcmp(code, endbr, sizeof(endbr))) ||
        std::memcmp(code + offset, nop, sizeof(entry_native_nop))) continue;
    sites.insert(function + offset);
  }
  return sites;
}
} // namespace ebpfos::component_link
