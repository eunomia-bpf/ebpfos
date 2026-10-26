import random
import unittest

from reachability import Reachability
from scope_affected import closed_functions
from scope_measure import complete_source_functions


class SourceLoadPolicy(unittest.TestCase):
    def test_native_field_boundary_is_not_a_complete_source_closure(self):
        graph={
            'caller':dict(function='caller',callees='provider',native_callees='',indirect=0),
            'provider':dict(function='provider',callees='native_field',native_callees='native_field',indirect=0),
            'leaf':dict(function='leaf',callees='',native_callees='',indirect=0)}
        rows=[dict(function=name,admitted=True)for name in graph]
        # The load may use a native field entry, but the headline cannot
        # remove its source exception or the caller's dependency on it.
        self.assertEqual(complete_source_functions(rows,graph,{'native_field'}),{'leaf'})

    def test_closed_graphs_match_census_reachability(self):
        rng=random.Random(19)
        for _ in range(100):
            names=[str(i)for i in range(12)]
            inventory=[dict(function=name,callees=','.join(rng.sample(names+['external'],rng.randrange(4))),
                native_callees='external'if rng.randrange(2)else'',indirect=int(rng.randrange(10)==0))for name in names]
            compiled={name:rng.randrange(10)!=0 for name in names}
            reach=Reachability({r['function']:r for r in inventory})
            expected=set()
            for name in names:
                members,external,indirect=reach(name)
                if not external and not indirect and all(compiled[n]for n in members):expected.add(name)
            self.assertEqual(closed_functions(inventory,compiled),expected)

    def test_erased_own_unit_call_keeps_closed_source_dependence(self):
        inventory=[dict(function='caller',callees='provider',native_callees='',indirect=0),
                   dict(function='provider',callees='',native_callees='',indirect=0)]
        closed=closed_functions(inventory,dict(caller=True,provider=True))
        # No own-unit relocation remains, but source linking retains provider.
        source_affected={'caller','provider'};actual_affected={'provider'}
        self.assertEqual(actual_affected|(source_affected&closed),{'caller','provider'})
        self.assertEqual(closed_functions(inventory,dict(caller=True,provider=False)),set())


if __name__=='__main__':unittest.main()
