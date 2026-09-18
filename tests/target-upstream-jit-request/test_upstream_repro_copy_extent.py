#!/usr/bin/env python3
"""Compile the kfree/memset copy-extent reproducer with the project's stock LLVM.

The fixture isolates the BusyBox kfree/memset byte-block frontier (packed
instruction 134049: "R0 unbounded memory access").  The memset provider
byte-stores through a base re-derived from the caller's slab destination
plus a bounded counter.  Whether that base verifies is decided entirely at
the caller boundary:

  * the unbounded caller builds  slab + unbounded object_offset  and passes
    the result to the provider with no copy-extent guard, so the byte-store
    base's variable offset stays unbounded (>= BPF_MAX_VAR_OFF = 1<<29);
    the upstream verifier rejects the byte store;

  * the guarded caller first proves  object_offset <= extent  (the
    copy-extent guard) before building the base, so the byte-store base's
    variable offset is a bounded scalar the verifier accepts.

The test asserts the stock-LLVM codegen difference (guard present vs
absent at the base construction) that the upstream verifier then keys on.
"""

import re
import subprocess
import tempfile
import unittest
from pathlib import Path


FIXTURE = Path(__file__).with_name("upstream_repro_copy_extent.ll")


def function(assembly: str, symbol: str) -> str:
  match = re.search(
      rf"(?ms)^{re.escape(symbol)}:.*?^\s*\.size\s+{re.escape(symbol)},",
      assembly)
  if match is None:
    raise AssertionError(f"missing BPF assembly function {symbol}")
  return match.group(0)


class UpstreamCopyExtentRepro(unittest.TestCase):
  def test_stock_backend_keys_byte_store_base_on_caller_copy_extent(
      self) -> None:
    with tempfile.TemporaryDirectory() as directory:
      assembly = Path(directory) / "upstream_repro_copy_extent.s"
      subprocess.run(
          ["/usr/bin/llc", "-march=bpfel", "-filetype=asm", str(FIXTURE),
           "-o", str(assembly)], check=True)
      text = assembly.read_text()

    unbounded = function(text, "upstream_repro_copy_extent_unbounded")
    guarded = function(text, "upstream_repro_copy_extent_guarded")
    provider = function(text, "upstream_repro_copy_extent_provider")

    # Both callers build the slab destination base the same way: zext the
    # object offset to 64 bits and add it to the slab pointer.
    self.assertRegex(unbounded, r"r1 \+= r2")
    self.assertRegex(guarded, r"r1 \+= r2")

    # The unbounded caller carries no copy-extent guard, so its byte-store
    # base register's variable offset is unbounded at the call boundary.
    self.assertNotRegex(unbounded, r"if r2 (?:>|>=) [0-9]+ goto")

    # The guarded caller's copy-extent guard (object_offset <= extent)
    # dominates base construction, bounding the byte-store base register.
    self.assertRegex(guarded, r"if r2 > 4064 goto")
    self.assertLess(guarded.index("if r2 > 4064 goto"),
                    guarded.index("r1 += r2"))

    # The provider byte-stores through the base re-derived from destination
    # plus a bounded counter (the 134049/134077 byte-block/byte-remainder
    # tier), advancing by 8 bytes per iteration.
    self.assertRegex(provider, r"\*\(u8 \*\)\(r[0-9]+ \+ 0\) = r[0-9]+")
    self.assertRegex(provider, r"r[0-9]+ \+= 8")


if __name__ == "__main__":
  unittest.main()
