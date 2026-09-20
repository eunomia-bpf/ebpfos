#!/usr/bin/env python3
"""Compile the field-provenance reproducer with the project's stock LLVM.

The fixture isolates the BusyBox caller-frame-v1 verifier frontier (packed
instruction 713: "R6 invalid mem access 'scalar'", processed 1690 insns).
It is the *field-provenance* refinement of
upstream_repro_null_provenance.ll: the null fixture models the rejected
argument as "the null constant," while this one isolates the real packed
shape, where a caller-local `struct path` (fs/namei.c do_tmpfile:4807) has
its out-param field 0 (path.mnt) read back as a proven zero even though the
callee `path_lookupat` is contracted to fill both path.mnt and
path.dentry.  The packed program proves path.dentry (offset 8) is a live
arena pointer but path.mnt (offset 0) is the scalar 0, and the shared
provider body (packed insn 712-713: r6 = r1 ; r7 = *(u64 *)(r6 + 8))
unconditionally loads at argument+8, so the stock verifier soundly rejects
the known-zero base (kernel/bpf/verifier.c:7168-7172, the else branch of
check_mem_access for a non-pointer base).

Attribution: the zero is a TRANSFORM ARTIFACT, not a stock-LLVM or
stock-verifier defect.  The project packer loses the out-param write effect
of path_lookupat on the caller's &path.mnt.  The write IS present in the
resolved IR: the body's success-only block %116 ends with
`llvm.memcpy.p0.p0.i64(ptr %2, ptr %0, i64 16, ...)` at
successor.resolved.ll:245197 (`*path = nd->path`, both fields), and that
block is the sole predecessor returning 0, so on rc==0 the callee does fill
&path.  The caller's proven-zero path.mnt is therefore a lost effect, not
source semantics.  The sibling path.dentry stays tracked, which is why only
the field-0 (mnt) read is zero.

Whether the load verifies is decided at the callee boundary: the stock-LLVM
codegen below makes the differentiator visible.

  * the dropped callee fills only the sibling out-param field 8 and DROPS
    the write to field 0; the caller's load of field 0 returns the
    zero-initialized value, so the provider's field load has a known-zero
    scalar base and the upstream verifier rejects it (the current 713
    frontier);

  * the written callee also writes field 0 (the tracked out-param effect
    that the buggy packer loses); the load of field 0 returns a live
    pointer, so the provider's field load is a valid pointer access the
    upstream verifier accepts.

The fix belongs on the project sidecar/packer side: track the out-param
write effect of path_lookupat on &path.mnt so it carries a live pointer
(or a possibly-NULL pointer with a dominating null-provenance guard),
never a known-zero scalar.  That is the call-argument / out-param analogue
of the existing copy-extent and trip-extent caller-side guard shapes.
"""

import re
import subprocess
import tempfile
import unittest
from pathlib import Path


FIXTURE = Path(__file__).with_name("upstream_repro_field_provenance.ll")


def function(assembly: str, symbol: str) -> str:
  match = re.search(
      rf"(?ms)^{re.escape(symbol)}:.*?^\s*\.size\s+{re.escape(symbol)},",
      assembly)
  if match is None:
    raise AssertionError(f"missing BPF assembly function {symbol}")
  return match.group(0)


class UpstreamFieldProvenanceRepro(unittest.TestCase):
  def test_stock_backend_keys_field_load_on_callee_outparam_write(
      self) -> None:
    with tempfile.TemporaryDirectory() as directory:
      assembly = Path(directory) / "upstream_repro_field_provenance.s"
      subprocess.run(
          ["/usr/bin/llc", "-march=bpfel", "-filetype=asm", str(FIXTURE),
           "-o", str(assembly)], check=True)
      text = assembly.read_text()

    provider = function(text, "upstream_repro_field_provider")
    dropped = function(text, "upstream_repro_callee_dropped")
    written = function(text, "upstream_repro_callee_written")
    field_dropped = function(text, "upstream_repro_field_dropped")
    field_written = function(text, "upstream_repro_field_written")

    # The shared provider body is byte-identical for every caller: it
    # unconditionally loads the field at argument+8.  This is the packed
    # insn 712-713 shape the verifier rejects, so the body cannot carry
    # pointer provenance through its own load.
    self.assertRegex(provider, r"\*\(u64 \*\)\(r1 \+ 8\) = ")

    # The dropped callee fills the sibling out-param field 8 (path.dentry)
    # with the valid value, mirroring the packed path_lookupat, but
    # contains NO store to offset 0 (path.mnt).  The caller's read of
    # field 0 therefore returns its zero-initialized value and the
    # provider's field load is rejected by the upstream verifier.
    self.assertRegex(dropped, r"\*\(u64 \*\)\(r1 \+ 8\) = ")
    self.assertNotRegex(dropped, r"\*\(u64 \*\)\(r1 \+ 0\) = ")

    # The written callee fills the sibling field 8 AND writes field 0
    # (path.mnt) - the tracked out-param effect that the buggy packer
    # loses.  The sibling write precedes the mnt write, matching the C
    # contract that both fields are filled before the call returns.
    self.assertRegex(written, r"\*\(u64 \*\)\(r1 \+ 8\) = ")
    self.assertRegex(written, r"\*\(u64 \*\)\(r1 \+ 0\) = ")
    self.assertLess(
        written.index("*(u64 *)(r1 + 8) = "),
        written.index("*(u64 *)(r1 + 0) = "))

    # Both caller forms load the callee's field 0 (path.mnt) and hand it
    # to the shared provider after the callee returns, so the provider's
    # field load base is exactly the value the callee wrote to field 0
    # (zero for the dropped form, a live pointer for the written form).
    for caller in (field_dropped, field_written):
      self.assertRegex(caller, r"r1 = \*\(u64 \*\)\(r6 \+ 0\)")
      self.assertLess(
          caller.index("call upstream_repro_callee_"),
          caller.index("call upstream_repro_field_provider"))


if __name__ == "__main__":
  unittest.main()
