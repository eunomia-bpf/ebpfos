#!/usr/bin/env python3
"""Attribute the aggregate-image cost to per-subprogram bodies.

The component-model doc (docs/component-model.md) classifies the
1375-subprogram aggregate image as verifier stress evidence, not the runtime.
The cost of that image must be attributable to per-subprogram bodies, or the
"one mega-program" misread stays live: if the packed-instruction total were
not a sum of the subprogram `packed_instructions` entries plus a bounded
inter-subprogram gap, the aggregate could not be decomposed into
independently loadable programs and the demotion would be unsupported.

The test reads a retained request manifest's `component_layout`, which records
each subprogram's `entry_instruction`, `packed_instructions`, and
`canonical_instructions`, and asserts real instruction costs only:

  1. the aggregate is covered: the sum of `packed_instructions` is a large
     majority of the program's packed-instruction total, with a bounded
     inter-subprogram overhead (call instructions, entry prologues, and CFG
     join instructions between bodies);
  2. the heavy subprograms are a small, named set: only a bounded fraction
     carry a heavy body, so the verifier's state-explosion / jump-sequence-
     complexity cost localizes to specific subprograms rather than diffusing
     across all of them.

No verifier state is fabricated: every assertion is over packed-instruction
counts recorded in the retained manifest. Skipped unless a retained request
manifest with a per-subprogram layout is present.
"""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# Retained requests whose component_layout records per-subprogram costs.
LAYOUTS = [
    ROOT / ".build/tujr-dynamic-caller-frame-pointer-65ff",
    ROOT / ".build/tujr-typed-write-priority-65ff",
]

# Overhead between subprogram bodies: call instructions, entry prologues, and
# CFG join instructions that do not belong to any single body.
MAX_OVERHEAD_FRACTION = 0.10

# A subprogram body this large carries the verifier's heavy-state cost.
HEAVY_BODY_INSN = 256

# If a larger fraction of subprograms were heavy than this, the stress cost
# would diffuse across the aggregate instead of localizing to a named set.
MAX_HEAVY_FRACTION = 0.20


def _load_layout():
  """Return (component_layout, packed_total) from a retained request."""
  for d in LAYOUTS:
    manifest = d / "upstream-jit-request.manifest.json"
    if not manifest.is_file():
      continue
    root = json.loads(manifest.read_text())["root"]
    layout = root.get("component_layout")
    total = root.get("instructions")
    if not isinstance(layout, list) or not layout or not total:
      continue
    if "packed_instructions" not in layout[0]:
      continue
    return layout, total
  return None, None


class SubprogramCostAttribution(unittest.TestCase):
  def test_the_aggregate_is_a_sum_of_subprogram_bodies(self):
    layout, total = _load_layout()
    if layout is None:
      self.skipTest("no retained request manifest with a per-subprogram "
                    "cost layout is present")
    packed = sum(e["packed_instructions"] for e in layout)
    fraction = packed / total
    self.assertGreaterEqual(
        fraction, 1.0 - MAX_OVERHEAD_FRACTION,
        f"aggregate not covered by subprogram bodies: {packed}/{total} "
        f"({100*fraction:.1f}%), overhead {total-packed} insns exceeds the "
        f"{MAX_OVERHEAD_FRACTION:.0%} bound")

  def test_the_heavy_subprograms_are_a_small_named_set(self):
    layout, total = _load_layout()
    if layout is None:
      self.skipTest("no retained request manifest with a per-subprogram "
                    "cost layout is present")
    heavy = [e for e in layout if e["packed_instructions"] >= HEAVY_BODY_INSN]
    fraction = len(heavy) / len(layout)
    self.assertLess(
        fraction, MAX_HEAVY_FRACTION,
        f"stress cost does not localize: {len(heavy)}/{len(layout)} "
        f"({100*fraction:.1f}%) of subprograms carry a heavy body; the cost "
        f"diffuses across the aggregate instead of naming a small set")
    tops = sorted(layout, key=lambda e: -e["packed_instructions"])
    self.assertGreaterEqual(
        tops[0]["packed_instructions"], HEAVY_BODY_INSN,
        "no subprogram is heavy; the attribution is degenerate")


if __name__ == "__main__":
  unittest.main()
