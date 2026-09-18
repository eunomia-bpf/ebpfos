#!/usr/bin/env python3
"""Compile the dynamic-memset reproducer with the project's stock LLVM."""

import re
import subprocess
import tempfile
import unittest
from pathlib import Path


FIXTURE = Path(__file__).with_name("upstream_repro_dynamic_memset.ll")


def function(assembly: str, symbol: str) -> str:
  match = re.search(
      rf"(?ms)^{re.escape(symbol)}:.*?^\s*\.size\s+{re.escape(symbol)},",
      assembly)
  if match is None:
    raise AssertionError(f"missing BPF assembly function {symbol}")
  return match.group(0)


class UpstreamDynamicMemsetRepro(unittest.TestCase):
  def test_stock_backend_preserves_only_explicit_offset_bound(self) -> None:
    with tempfile.TemporaryDirectory() as directory:
      assembly = Path(directory) / "upstream_repro_dynamic_memset.s"
      subprocess.run(
          ["/usr/bin/llc", "-march=bpfel", "-filetype=asm", str(FIXTURE),
           "-o", str(assembly)], check=True)
      text = assembly.read_text()

    unbounded = function(text, "upstream_repro_unbounded")
    bounded = function(text, "upstream_repro_bounded")
    provider = function(text, "upstream_repro_memset")

    self.assertRegex(unbounded, r"r1 \+= r2")
    self.assertNotRegex(unbounded, r"if r2 (?:>|>=) [0-9]+ goto")
    self.assertRegex(bounded, r"if r2 > 4064 goto")
    self.assertLess(bounded.index("if r2 > 4064 goto"),
                    bounded.index("r1 += r2"))
    self.assertRegex(provider, r"\*\(u8 \*\)\(r[0-9]+ \+ 0\) = r[0-9]+")
    self.assertRegex(provider, r"goto LBB[0-9_]+")


if __name__ == "__main__":
  unittest.main()
