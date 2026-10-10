#!/usr/bin/env python3
"""Exercise process migration, siblings and idle CPU stack separation."""
from collections import Counter
from boundaries import call_edges, count

trace = '''# tracer: function_graph
 0) sh-10 | |  a() {
 0) sh-10 | 1 us |    b();
 0) swapper-0 | |  idle0() {
 1) swapper-0 | |  idle1() {
 1) sh-10 | |    c() {
 1) sh-10 | 1 us |      d();
 1) sh-10 | |    } /* c */
 0) sh-10 | 1 us |    b();
 0) sh-10 | |  } /* a */
 0) swapper-0 | 1 us |    wake0();
 1) swapper-0 | 1 us |    wake1();
'''
edges, roots, calls = call_edges(trace)
assert edges == Counter({('a', 'b'): 2, ('a', 'c'): 1, ('c', 'd'): 1,
                         ('idle0', 'wake0'): 1, ('idle1', 'wake1'): 1})
assert roots == Counter({'a': 1, 'idle0': 1, 'idle1': 1})
assert count(edges, roots, {'b', 'c', 'd'}) == dict(nn=2, nc=3, cn=0, cc=1, boundaries=3, compiled_roots=0)
try:
    call_edges(' 0) sh-10 | |  a() {\n 0) sh-10 | |  } /* wrong */\n')
except ValueError:
    pass
else:
    raise AssertionError('corrupt return silently accepted')
print('S_BOUNDARIES_HOST_PASS')
