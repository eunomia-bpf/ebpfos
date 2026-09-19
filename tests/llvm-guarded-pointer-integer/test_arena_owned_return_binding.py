"""Bind the arena-owned-return certificate to the call sites that may use it.

The packer models a dropped pointer-returning call with a stub, and the value
that stub returns asserts a representation. `f15ce97` asserted the arena-word
representation for every dropped call from the `ptr` return type alone. This
binding narrows that to the call sites whose callee the LLVM relation actually
certifies; every other site keeps the earlier map-value model.

A packed component can stand for several LLVM functions, so the interesting
case is a component with more than one alias: one uncertified name is enough
to withdraw the site.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/component-gen'))
import target_upstream_jit_request as request  # noqa: E402


def relation(function, owned=True):
    return {'function': function, 'arena_owned': owned,
            'identity': f'llvm-arena-owned-pointer-return:{function}',
            'relation_kind': 'arena-owned-pointer-return'}


class ArenaOwnedReturnBindingTests(unittest.TestCase):
    def places(self, providers, pointer_result_places, relations,
               runtime_pointer_load_provider_ids=frozenset()):
        selected = [{'id': 'caller'}]
        direct_sites = {'caller': providers}
        return request.bpf_arena_owned_return_call_places(
            selected, direct_sites, set(pointer_result_places), relations,
            set(runtime_pointer_load_provider_ids))

    def test_generated_runtime_pointer_load_binds_by_manifest_identity(self):
        places, identities = self.places(
            {80: {'id': 'runtime-load', 'aliases': []}}, [80], [],
            {'runtime-load'})
        self.assertEqual(places, {80})
        self.assertEqual(identities,
                         {'runtime-pointer-load:runtime-load'})

    def test_unlisted_generated_helper_keeps_the_default_model(self):
        places, identities = self.places(
            {80: {'id': 'lookalike', 'aliases': [
                '__ebpfos_generated_runtime_pointer_load_align_8']}},
            [80], [], set())
        self.assertEqual((places, identities), (set(), set()))

    def test_a_certified_callee_binds_its_site(self):
        places, identities = self.places(
            {80: {'id': 'a', 'aliases': ['slab_alloc_node']}},
            [80], [relation('slab_alloc_node')])
        self.assertEqual(places, {80})
        self.assertEqual(
            identities, {'llvm-arena-owned-pointer-return:slab_alloc_node'})

    def test_a_refused_callee_keeps_the_default_model(self):
        places, identities = self.places(
            {80: {'id': 'a', 'aliases': ['pte_offset_map_lock']}},
            [80], [relation('pte_offset_map_lock', owned=False)])
        self.assertEqual((places, identities), (set(), set()))

    def test_a_callee_with_no_record_keeps_the_default_model(self):
        places, _ = self.places({80: {'id': 'a', 'aliases': ['unanalysed']}},
                                [80], [])
        self.assertEqual(places, set())

    def test_one_uncertified_alias_withdraws_the_whole_site(self):
        providers = {80: {'id': 'a', 'aliases': ['certified', 'other']}}
        places, _ = self.places(providers, [80], [relation('certified')])
        self.assertEqual(places, set())
        places, _ = self.places(
            providers, [80], [relation('certified'), relation('other')])
        self.assertEqual(places, {80})

    def test_a_component_with_no_alias_is_never_bound(self):
        places, _ = self.places({80: {'id': 'a', 'aliases': []}}, [80],
                                [relation('anything')])
        self.assertEqual(places, set())

    def test_only_dropped_pointer_result_places_are_considered(self):
        """A retained call keeps its real callee and has no stub at all."""
        places, _ = self.places(
            {80: {'id': 'a', 'aliases': ['slab_alloc_node']}},
            [], [relation('slab_alloc_node')])
        self.assertEqual(places, set())

    def test_identities_accumulate_across_sites(self):
        places, identities = self.places(
            {80: {'id': 'a', 'aliases': ['one']},
             88: {'id': 'b', 'aliases': ['two']}},
            [80, 88], [relation('one'), relation('two')])
        self.assertEqual(places, {80, 88})
        self.assertEqual(len(identities), 2)

    def test_a_malformed_relation_is_ignored(self):
        for bad in ([{'function': 'f'}],
                    [{'function': 'f', 'arena_owned': 'yes',
                      'identity': 'x'}],
                    ['not-a-mapping']):
            places, _ = self.places({80: {'id': 'a', 'aliases': ['f']}},
                                    [80], bad)
            self.assertEqual(places, set(), bad)


if __name__ == '__main__':
    unittest.main(verbosity=2)
