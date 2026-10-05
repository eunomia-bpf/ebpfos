#!/usr/bin/env python3
"""Exercise the C++ preparation path against an actual image's libbpf BTF."""
import argparse
import csv
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from run import prepare_koperation_inputs, koperation_ids_environment


class InputsTest(unittest.TestCase):
    def test_matching_image_and_absent_optional_descriptor(self):
        with tempfile.TemporaryDirectory(prefix="kop-inputs-") as scratch:
            out = Path(scratch)
            module = out / "source.ll"
            module.write_text('''target triple = "x86_64-pc-linux-gnu"
declare i64 @llvm.x86.rdtsc()
declare {i64, i32} @llvm.x86.rdseed.64()
define i64 @fixture() {
  %timestamp = call i64 @llvm.x86.rdtsc()
  %seed = call {i64, i32} @llvm.x86.rdseed.64()
  %value = extractvalue {i64, i32} %seed, 0
  %sum = add i64 %timestamp, %value
  ret i64 %sum
}
''')
            table = out / "table.tsv"
            table.write_text("")
            # The pinned image has RDTSC, but no RDSEED descriptor. Neither
            # the stale optional ID nor candidate-report input may leak in.
            with patch.dict(os.environ, {"P_X86_KOP_RDSEED64_BTF_ID": "999999",
                                         "P_X86_KOP_CANDIDATES": str(out / "absent.json")}):
                ids_path = prepare_koperation_inputs(PLUGIN, module, IMAGE, table, out)
                bound_ids = koperation_ids_environment(ids_path)
                self.assertEqual(bound_ids["P_X86_KOP_RDSEED64_BTF_ID"], "0")
                lowered = subprocess.run([
                    "opt", "-load-pass-plugin=" + str(PLUGIN),
                    "-passes=p-x86-lower,verify", "-S", str(module), "-o", "-"],
                    env={**os.environ, **bound_ids, "P_X86_TABLE": str(table)},
                    capture_output=True, text=True, check=True)
                self.assertIn("P_X86_LOWER changed=1", lowered.stderr)
                self.assertIn("call { i64, i32 } @llvm.x86.rdseed.64()", lowered.stdout)
            with ids_path.open() as stream:
                ids = dict(csv.reader(stream, delimiter="\t"))
            self.assertIn("rdtsc", ids)
            self.assertEqual(bound_ids["P_X86_KOP_RDTSC_BTF_ID"], ids["rdtsc"])
            self.assertNotIn("rdseed64", ids)
            self.assertEqual(ids_path.read_bytes(), EXPECTED.read_bytes())
            with (out / "whole-forms.tsv").open() as stream:
                forms = list(csv.reader(stream, delimiter="\t"))
            with (out / "whole-ready.tsv").open() as stream:
                ready = list(csv.reader(stream, delimiter="\t"))
            self.assertEqual(len(forms), 2)
            self.assertEqual(ready, [["0", *forms[0]]])
            data = out / "koperation-data"
            self.assertEqual(len(list(data.glob("*.h"))), 11)
            for header in data.glob("*.h"):
                self.assertEqual(header.read_bytes(), (RECORDED / header.name).read_bytes())
            with (data / "btf-bindings.tsv").open() as stream:
                self.assertEqual(len(list(csv.DictReader(stream, delimiter="\t"))), 19)
            self.assertFalse((data / "candidate-opcodes.tsv").exists())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plugin", type=Path, required=True)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--expected-ids", type=Path, required=True)
    parser.add_argument("--recorded-data", type=Path, required=True)
    args, rest = parser.parse_known_args()
    PLUGIN, IMAGE = args.plugin.resolve(), args.image.resolve()
    EXPECTED, RECORDED = args.expected_ids.resolve(), args.recorded_data.resolve()
    unittest.main(argv=[__file__, *rest])
