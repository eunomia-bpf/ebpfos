#!/usr/bin/env python3
"""Compile the trip-extent reproducer with the project's stock LLVM.

The fixture isolates the residual BusyBox kfree/memset blocker that survived
the wide-store fix: the copy loop's *trip count* is unbounded at the verifier
because the length argument (a runtime slab object_size field) arrives with
umax 0xffffffff.  The shared provider mirrors the aligned
__ebpfos_component_llvm_memset_p0_i64 (wide 4 x u64 stride 32, word 1 x u64
stride 8, byte 1 x u8 stride 1), so store width is invariant across the two
caller shapes - it is the single noinline definition both callers call.

  * the unbounded caller zext's the length and calls the provider with no
    trip-extent guard, so the wide-loop trip counter (the length register)
    is a diverging register and the upstream verifier's per-backedge state
    never converges (the 1M BPF_COMPLEXITY_LIMIT_INSNS cap);

  * the guarded caller first proves  length <= 4096  (the sidecar-proven
    copy-extent bound) with  if length > 4096 goto, which dominates the
    provider call.  The upstream verifier then tracks the trip counter as a
    bounded scalar (< 4096), so the wide-loop state dedupes at the backedge.

The test asserts the stock-LLVM codegen difference (constant trip-extent
guard present vs absent at the provider call) that the upstream verifier keys
on, and that the provider's wide-tier width is shared - proving store width,
not trip count, is held constant and therefore is not the driver.
"""

import re
import subprocess
import tempfile
import unittest
from pathlib import Path


FIXTURE = Path(__file__).with_name("upstream_repro_trip_extent.ll")


def function(assembly: str, symbol: str) -> str:
  match = re.search(
      rf"(?ms)^{re.escape(symbol)}:.*?^\s*\.size\s+{re.escape(symbol)},",
      assembly)
  if match is None:
    raise AssertionError(f"missing BPF assembly function {symbol}")
  return match.group(0)


class UpstreamTripExtentRepro(unittest.TestCase):
  def test_stock_backend_keys_trip_extent_on_length_argument_bound(
      self) -> None:
    with tempfile.TemporaryDirectory() as directory:
      assembly = Path(directory) / "upstream_repro_trip_extent.s"
      subprocess.run(
          ["/usr/bin/llc", "-march=bpfel", "-filetype=asm", str(FIXTURE),
           "-o", str(assembly)], check=True)
      text = assembly.read_text()

    unbounded = function(text, "upstream_repro_trip_unbounded")
    guarded = function(text, "upstream_repro_trip_guarded")
    provider = function(text, "upstream_repro_trip_provider")

    # Both callers build the trip count the same way: zext the i32 object
    # size to i64, the shape the gate's R3 smin=0 umax=0xffffffff register
    # arrives with at the provider boundary.
    self.assertRegex(unbounded, r"r3 <<= 32")
    self.assertRegex(guarded, r"r3 <<= 32")

    # The unbounded caller carries no constant trip-extent guard before the
    # provider call, so the wide-loop trip counter stays an unbounded
    # register the upstream verifier cannot converge on.
    self.assertRegex(unbounded, r"call upstream_repro_trip_provider")
    self.assertNotRegex(unbounded, r"if r\d+ > \d+ goto")

    # The guarded caller's trip-extent guard (length <= 4096) dominates the
    # provider call, giving the upstream verifier a bounded scalar trip
    # counter.
    self.assertRegex(guarded, r"if r3 > 4096 goto")
    self.assertLess(guarded.index("if r3 > 4096 goto"),
                    guarded.index("call upstream_repro_trip_provider"))

    # The shared provider is the wide-store shape 473f12e committed: four
    # u64 wide stores advanced by 32, a word u64 store advanced by 8, and a
    # byte u8 tail advanced by 1.  Because both callers call this one
    # definition, store width is invariant across the two shapes - proving
    # width, not trip count, is held constant here.
    self.assertRegex(provider, r"\*\(u64 \*\)\(r[0-9]+ \+ 0\) = r[0-9]+")
    self.assertRegex(provider, r"r[0-9]+ \+= 32")
    self.assertRegex(provider, r"r[0-9]+ \+= 8")
    self.assertRegex(provider, r"\*\(u8 \*\)\(r[0-9]+ \+ 0\) = r[0-9]+")
    self.assertRegex(provider, r"r[0-9]+ \+= 1")


if __name__ == "__main__":
  unittest.main()
