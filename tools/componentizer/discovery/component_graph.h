// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <deque>
#include <set>
#include <vector>

namespace ebpfos::components {
// A seed stops incoming ownership. For other nodes the meet of all incoming
// paths is either one component or shared. Each node changes at most twice:
// unreachable -> one owner -> shared, giving O(vertices + edges) propagation.
// Components nested behind another component's seeds belong to the inner one.
inline std::vector<int> partition(const std::vector<std::set<unsigned>> &edges,
                                  const std::vector<std::set<int>> &seeds,
                                  const std::set<unsigned> &roots) {
  constexpr int unseen = -2, shared = -1;
  std::vector<int> owner(edges.size(), unseen);
  std::deque<unsigned> pending;
  auto merge = [&](unsigned node, int incoming) {
    if (owner[node] == incoming || owner[node] == shared) return;
    owner[node] = owner[node] == unseen ? incoming : shared;
    pending.push_back(node);
  };
  for (unsigned node = 0; node < seeds.size(); ++node)
    if (!seeds[node].empty()) merge(node, seeds[node].size() == 1 ? *seeds[node].begin() : shared);
  for (auto node : roots) if (seeds[node].empty()) merge(node, shared);
  while (!pending.empty()) {
    auto node = pending.front(); pending.pop_front();
    for (auto target : edges[node])
      if (seeds[target].empty()) merge(target, owner[node]);
  }
  return owner;
}
}
