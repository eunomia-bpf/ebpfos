"""Reuse source-graph closures across mutually recursive functions."""
from native_dependencies import ebpf_callees


class Reachability:
    def __init__(self, graph):
        self.graph = graph
        self.edges = {name: ebpf_callees(row)
                      for name, row in graph.items()}
        reverse = {name: [] for name in graph}
        for name, edges in self.edges.items():
            for target in edges:
                if target in reverse:
                    reverse[target].append(name)
        seen, order = set(), []
        for root in graph:
            if root in seen:
                continue
            seen.add(root)
            stack = [(root, iter(self.edges[root]))]
            while stack:
                name, edges = stack[-1]
                for target in edges:
                    if target in graph and target not in seen:
                        seen.add(target)
                        stack.append((target, iter(self.edges[target])))
                        break
                else:
                    order.append(name)
                    stack.pop()
        seen = set()
        self.shared = {}
        self.recursive_components = []
        for root in reversed(order):
            if root in seen:
                continue
            seen.add(root)
            pending, component = [root], []
            while pending:
                name = pending.pop()
                component.append(name)
                for target in reverse[name]:
                    if target not in seen:
                        seen.add(target)
                        pending.append(target)
            if len(component) > 1:
                # Cache only recursive components, not every root's large
                # overlapping closure. Members share one immutable tuple.
                closure = self(root)
                self.recursive_components.append(len(component))
                for name in component:
                    self.shared[name] = closure

    def __call__(self, root):
        if root in self.shared:
            return self.shared[root]
        pending, seen, external, indirect = [root], set(), set(), False
        while pending:
            name = pending.pop()
            if name in seen:
                continue
            if name not in self.graph:
                external.add(name)
                continue
            shared = self.shared.get(name)
            if shared is not None:
                members, unavailable, calls = shared
                seen.update(members)
                external.update(unavailable)
                indirect |= calls
            else:
                seen.add(name)
                indirect |= bool(int(self.graph[name]['indirect']))
                pending.extend(self.edges[name])
        return frozenset(seen), frozenset(external), indirect
