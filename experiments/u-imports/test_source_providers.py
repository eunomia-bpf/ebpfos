import unittest

from source_providers import select


class SourceProvidersTest(unittest.TestCase):
    def test_only_retained_same_image_admitted_unique_exports_bind(self):
        coverage = [
            {"id": "1", "function": "real", "bpf_codegen": "pass"},
            {"id": "2", "function": "probe", "bpf_codegen": "pass"},
            {"id": "3", "function": "old", "bpf_codegen": "pass"},
            {"id": "4", "function": "duplicate", "bpf_codegen": "pass"},
            {"id": "5", "function": "duplicate", "bpf_codegen": "pass"},
        ]
        load = [{"id": str(i), "verified": "pass" if i != 3 else "fail"}
                for i in range(1, 6)]
        audit = [{"id": str(i), "function": row["function"],
                  "status": "probe_only" if i == 2 else "source_body"}
                 for i, row in enumerate(coverage, 1)]
        targets = [{"id": "10", "callee": row["function"]}
                   for row in coverage[:4]]
        providers, bound = select(coverage, load, audit, targets)
        self.assertEqual([row["function"] for row in providers], ["real"])
        self.assertEqual([row["callee"] for row in bound], ["real"])


if __name__ == "__main__":
    unittest.main()
