#!/usr/bin/env python3
"""Compile the null-provenance reproducer with the project's stock LLVM.

The fixture isolates the BusyBox caller-frame-v1 verifier frontier (packed
instruction 713: "R6 invalid mem access 'scalar'", processed 1690 insns,
total_states 139).  This is the reject class left after commit b82bb75
monomorphized the shared-body pointer-class collision away: the v5 gate's
"same insn cannot be used with different pointers" (insn 1043) no longer
appears post-v5, and the new blocker is a *provenance* reject.

The shared provider body (packed insn 712-713:  r6 = r1 ; r7 = *(u64 *)(r6
+8)) unconditionally loads a field at argument+8.  One caller site hands it
an argument the upstream verifier proves is the scalar 0 on an explored path
(the fp-16 stack slot the verifier tracks as known zero), so the body's load
base is a known-zero scalar and the stock rule
(kernel/bpf/verifier.c:7168-7172, the else branch of check_mem_access for a
non-pointer base) soundly rejects it.  A second caller site passes a live
object pointer, which the stock verifier accepts.

Whether the load verifies is decided entirely at the caller boundary:

  * the unguarded null caller passes the null constant, which lowers to a
    known-zero scalar (mov rN, #0) with no guard, so the provider's field
    load has a scalar base and the upstream verifier rejects it;

  * the guarded caller first proves  head != 0  with a null-provenance guard
    that dominates the provider call, so the NULL path never reaches the
    body's unconditional load.

The test asserts the stock-LLVM codegen difference (guard present vs absent
at the call boundary) that the upstream verifier keys on.
"""

import re
import subprocess
import tempfile
import unittest
from pathlib import Path


FIXTURE = Path(__file__).with_name("upstream_repro_null_provenance.ll")


def function(assembly: str, symbol: str) -> str:
  match = re.search(
      rf"(?ms)^{re.escape(symbol)}:.*?^\s*\.size\s+{re.escape(symbol)},",
      assembly)
  if match is None:
    raise AssertionError(f"missing BPF assembly function {symbol}")
  return match.group(0)


class UpstreamNullProvenanceRepro(unittest.TestCase):
  def test_stock_backend_keys_provider_field_load_on_caller_null_guard(
      self) -> None:
    with tempfile.TemporaryDirectory() as directory:
      assembly = Path(directory) / "upstream_repro_null_provenance.s"
      subprocess.run(
          ["/usr/bin/llc", "-march=bpfel", "-filetype=asm", str(FIXTURE),
           "-o", str(assembly)], check=True)
      text = assembly.read_text()

    real = function(text, "upstream_repro_null_real")
    unbounded = function(text, "upstream_repro_null_unbounded")
    guarded = function(text, "upstream_repro_null_guarded")
    provider = function(text, "upstream_repro_null_provider")

    # The shared provider body is byte-identical for every caller: it
    # unconditionally loads the field at argument+8.  This is the packed
    # insn 712-713 shape the verifier rejects, so the body cannot carry
    # pointer provenance through its own load.
    self.assertRegex(provider, r"\*\(u64 \*\)\(r1 \+ 8\) = ")

    # The real caller passes its live pointer argument straight through to
    # the provider, so the field load base is a pointer and the upstream
    # verifier accepts it.
    self.assertRegex(real, r"call upstream_repro_null_provider")

    # The unguarded null caller lowers the null constant to a known-zero
    # scalar and hands that to the provider with no guard dominating the
    # call, so the provider's field load has a scalar base and the upstream
    # verifier rejects it.
    self.assertRegex(unbounded, r"r1 = 0")
    self.assertLess(unbounded.index("r1 = 0"),
                    unbounded.index("call upstream_repro_null_provider"))
    self.assertNotRegex(unbounded, r"if r1 == 0 goto")

    # The guarded caller's null-provenance guard (head != 0) dominates the
    # provider call, so the NULL path never reaches the unconditional field
    # load and the upstream verifier accepts it.
    self.assertRegex(guarded, r"if r1 == 0 goto")
    self.assertLess(guarded.index("if r1 == 0 goto"),
                    guarded.index("call upstream_repro_null_provider"))


if __name__ == "__main__":
  unittest.main()
