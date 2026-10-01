// SPDX-License-Identifier: GPL-2.0-only
// Integer-capacity s/t min-cut for the ownership graph. Input: N E, then E
// directed edges (from, to, capacity). Nodes 0/1 are source/sink.
#include <algorithm>
#include <climits>
#include <iostream>
#include <queue>
#include <vector>

struct Edge { int to, rev; long long cap; };
int main() {
  int n, count;
  if (!(std::cin >> n >> count) || n < 2 || count < 0) return 1;
  std::vector<std::vector<Edge>> graph(n);
  auto add = [&](int a, int b, long long cap) {
    graph[a].push_back({b, int(graph[b].size()), cap});
    graph[b].push_back({a, int(graph[a].size()) - 1, 0});
  };
  for (int i = 0; i < count; ++i) {
    int a, b; long long cap;
    if (!(std::cin >> a >> b >> cap) || a < 0 || b < 0 || a >= n || b >= n || cap < 0)
      return 1;
    add(a, b, cap);
  }
  std::vector<int> level(n), next(n);
  while (true) {
    std::fill(level.begin(), level.end(), -1);
    std::queue<int> q;
    q.push(0); level[0] = 0;
    while (!q.empty()) {
      int u = q.front(); q.pop();
      for (const Edge &e : graph[u])
        if (e.cap && level[e.to] < 0) { level[e.to] = level[u] + 1; q.push(e.to); }
    }
    if (level[1] < 0) break;
    std::fill(next.begin(), next.end(), 0);
    auto send = [&](auto &&self, int u, long long flow) -> long long {
      if (u == 1) return flow;
      for (int &i = next[u]; i < int(graph[u].size()); ++i) {
        Edge &e = graph[u][i];
        if (!e.cap || level[e.to] != level[u] + 1) continue;
        long long pushed = self(self, e.to, std::min(flow, e.cap));
        if (pushed) { e.cap -= pushed; graph[e.to][e.rev].cap += pushed; return pushed; }
      }
      return 0;
    };
    while (send(send, 0, LLONG_MAX)) {}
  }
  std::vector<bool> inside(n);
  std::queue<int> q;
  inside[0] = true; q.push(0);
  while (!q.empty()) {
    int u = q.front(); q.pop();
    for (const Edge &e : graph[u])
      if (e.cap && !inside[e.to]) { inside[e.to] = true; q.push(e.to); }
  }
  for (int i = 2; i < n; ++i) std::cout << i << '\t' << inside[i] << '\n';
}
