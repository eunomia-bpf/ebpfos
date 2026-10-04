#!/usr/bin/env python3
"""Binding safety and dependency scheduling diagnostics, not KVM evidence."""
import unittest
from plan import binding, load_order


def component(name, prototype="i64(i64)", version="v1"):
    return {"id": name, "exports": [{"symbol": "callee", "btf": [{"prototype": prototype}]}],
            "read_type_versions": {"state": version}, "write_type_versions": {}}


class BindingTests(unittest.TestCase):
    def test_contract_mismatches(self):
        caller = component("caller")
        item = caller["exports"][0]
        self.assertEqual(binding(caller, item, component("callee"))["shared_type_versions"],
                         {"state": "v1"})
        for callee in (component("callee", prototype="i32(i64)"),
                       component("callee", version="v2"),
                       component("callee", version=None)):
            with self.assertRaises(ValueError):
                binding(caller, item, callee)

    def test_dependency_order_and_cycles(self):
        groups = load_order({"root": {"a"}, "a": {"b"}, "b": {"a", "leaf"}, "leaf": set()})
        self.assertEqual(groups, [{"components": ["leaf"], "stubs_first": False},
                                {"components": ["a", "b"], "stubs_first": True},
                                {"components": ["root"], "stubs_first": False}])


if __name__ == "__main__":
    unittest.main()
