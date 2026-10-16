// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/StringExtras.h"
#include "llvm/ADT/StringRef.h"
#include <string>
namespace ebpfos::native_set {
inline std::string literalVariadicBytes(llvm::StringRef format) {
  constexpr char alphabet[] = "abcdefghijklmnopqrstuvwxyz234567";
  if (format.empty()) return "0";
  std::string out; unsigned buffer = 0, bits = 0;
  for (unsigned char c : format.bytes()) {
    buffer = (buffer << 8) | c; bits += 8;
    while (bits >= 5) { bits -= 5; out.push_back(alphabet[(buffer >> bits) & 31]); }
  }
  if (bits) out.push_back(alphabet[(buffer << (5 - bits)) & 31]);
  return out;
}
inline std::string literalVariadicName(llvm::StringRef original, unsigned fixed,
                                      llvm::StringRef profile, llvm::StringRef format) {
  return "__ebpfos_native_literal_words_" + std::to_string(fixed) + "_" +
      (profile.empty() ? "none" : profile.str()) + "_" +
      literalVariadicBytes(format) + "_" + original.str();
}
// Encode the complete immutable format, not just a hash. Source selection
// uses an alias; this exact value and the image prototype still must match.
inline bool literalVariadicName(llvm::StringRef name, llvm::StringRef &original,
    unsigned &fixed, std::string &profile, std::string &format) {
  if (!name.consume_front("__ebpfos_native_literal_words_")) return false;
  auto a = name.split('_');
  if (a.first.getAsInteger(10, fixed) || !fixed || fixed > 4) return false;
  auto b = a.second.split('_'); profile = b.first == "none" ? "" : b.first.str();
  if (llvm::StringRef(profile).find_first_not_of("ws") != llvm::StringRef::npos) return false;
  auto c = b.second.split('_'); original = c.second;
  if (original.empty()) return false;
  format.clear();
  if (c.first != "0") {
    constexpr llvm::StringLiteral alphabet("abcdefghijklmnopqrstuvwxyz234567");
    unsigned buffer = 0, bits = 0;
    for (char letter : c.first) {
      size_t value = alphabet.find(letter); if (value == llvm::StringRef::npos) return false;
      buffer = (buffer << 5) | unsigned(value); bits += 5;
      if (bits >= 8) { bits -= 8; format.push_back(char((buffer >> bits) & 255)); }
    }
    if (literalVariadicBytes(format) != c.first) return false;
  }
  return format.find('\0') == std::string::npos;
}
}
