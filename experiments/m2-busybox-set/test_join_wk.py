#!/usr/bin/env python3
"""Report-accounting controls, not kernel fixtures or execution evidence."""
import unittest
from pathlib import Path
from join_wk import closure_complete, measure, status


def row(name, admitted=True):
    return dict(function=name, compiled=True, admitted=admitted,
                verification='admitted' if admitted else 'verifier_failure', compiler_stage='compiled')


def node(name, callees='', indirect=0):
    return dict(function=name, callees=callees, indirect=indirect)


class JoinTests(unittest.TestCase):
    def test_admitted_cycle_and_bad_callee_propagation(self):
        inventory = [node('caller','a'),node('a','b'),node('b','a')]
        graph = {r['function']:r for r in inventory}
        self.assertEqual(closure_complete([row(n) for n in graph], graph),set(graph))
        self.assertEqual(closure_complete([row('caller'),row('a'),row('b',False)], graph),set())

    def test_external_native_dependency_blocks_loaded_caller(self):
        graph = {'caller':node('caller','leaf'),'leaf':node('leaf','native_only')}
        self.assertEqual(closure_complete([row(n) for n in graph],graph),set())

    def test_unresolved_targets_propagate(self):
        graph = {'caller':node('caller','leaf'),'leaf':node('leaf',indirect=1)}
        self.assertEqual(closure_complete([row(n) for n in graph],graph),set())

    def test_unmeasured_helper_is_not_admission(self):
        graph = {'caller':node('caller','helper'),'helper':node('helper')}
        self.assertEqual(closure_complete([row('caller')],graph),set())

    def test_partial_and_diagnostic_cannot_be_published(self):
        for denominator, diagnostic in [(2,False),(1,True)]:
            result=measure([row('leaf')],[node('leaf')],dict(denominator=denominator,measured=1,diagnostic=diagnostic,closure_complete=1),{'leaf'})
            self.assertFalse(result['full_batch'])
            with self.assertRaises(ValueError):status(result,Path('/diagnostic'))

    def test_duplicate_outcomes_do_not_inflate_headline(self):
        with self.assertRaises(ValueError):
            measure([row('leaf'),row('leaf')],[node('leaf')],dict(denominator=2,measured=2,diagnostic=False,closure_complete=1),{'leaf'})


if __name__=='__main__':unittest.main()
