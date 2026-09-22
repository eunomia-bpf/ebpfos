#!/usr/bin/env python3
import importlib.util
import pathlib
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "component-gen"))
SPEC = importlib.util.spec_from_file_location(
    "target_successor_image",
    ROOT / "tools" / "component-gen" / "target_successor_image.py")
IMAGE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(IMAGE)


class NumericIteratorRelocationCountTests(unittest.TestCase):
    def record(self, symbol: str, count: int) -> dict:
        return {
            "kfunc_call_count": count,
            "kfunc_symbol": symbol,
            "relation_kind": "upstream-numeric-iterator-kfunc",
        }

    def test_destroy_allows_dead_source_exits_only(self) -> None:
        lowerings = [{}, {}, {}]
        IMAGE.validate_kfunc_relocation_count(
            self.record("bpf_iter_num_destroy", 8), 5, lowerings)
        for count in (2, 9):
            with self.assertRaisesRegex(
                    IMAGE.ImageError, "relocation identity is incomplete"):
                IMAGE.validate_kfunc_relocation_count(
                    self.record("bpf_iter_num_destroy", 8), count, lowerings)

    def test_new_and_next_remain_exact(self) -> None:
        lowerings = [{}, {}, {}]
        for symbol in ("bpf_iter_num_new", "bpf_iter_num_next"):
            IMAGE.validate_kfunc_relocation_count(
                self.record(symbol, 3), 3, lowerings)
            with self.assertRaisesRegex(
                    IMAGE.ImageError, "relocation identity is incomplete"):
                IMAGE.validate_kfunc_relocation_count(
                    self.record(symbol, 3), 2, lowerings)


if __name__ == "__main__":
    unittest.main()
