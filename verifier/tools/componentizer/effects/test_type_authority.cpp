// SPDX-License-Identifier: GPL-2.0-only
#include "type_authority.h"
#include <cassert>
#include <iostream>

int main() {
  using A = ebpfos::effects::TypeWriteAuthority;
  std::set<A::Write> original{{"first", 3, 0, 4}, {"second", 7, 8, 8}};
  unsigned checks = 0;
  auto check = [&](bool condition) { assert(condition); ++checks; };
  A policy(original, {{"first", {3}}, {"second", {7}}, {"dynamic", {11}}});
  check(policy.authorizes({"first", 3, 4, 4}));
  check(!policy.authorizes({"first", 7, 8, 8}));
  check(!policy.authorizes({"second", 3, 0, 4}));
  check(!policy.authorizes({"unknown", 3, 0, 4}));
  auto result = policy.supplement({{"first", 3, 4, 4}, {"first", 7, 8, 8},
                                   {"unknown", 3, 0, 4}});
  check(result.size() == 3);
  for (const auto &row : original) check(result.count(row));
  check(result.count({"first", 3, 4, 4}));
  check(!result.count({"first", 7, 8, 8}));
  // The policy may authorize a pointer-slot write. This supplies no pointer
  // value capability; the existing typed-store verifier still decides it.
  check(policy.authorizes({"second", 7, 16, 8}));
  check(A({}, {}).supplement({{"first", 3, 0, 4}}).empty());
  check(policy.authorizes({"dynamic", 11, 16, 4}));
  check(!policy.authorizes({"first", 11, 16, 4}));
  check(!policy.authorizes({"dynamic", 0, 0, 4}));
  check(policy.usesF({"dynamic", 11, 16, 4}));
  check(!policy.usesF({"first", 3, 0, 4}));
  // Existing exact permissions remain even when inventory recovery fails.
  A partial(original, {});
  check(partial.authorizes({"first", 3, 0, 4}));
  check(!partial.authorizes({"first", 3, 4, 4}));
  std::cout << "{\"controls\":" << checks << ",\"passed\":true,\"verifier_runs\":0}\n";
}
