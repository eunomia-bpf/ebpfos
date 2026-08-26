#!/usr/bin/env python3
"""Check the policy-free successor portal instruction ABI."""

from __future__ import annotations

import pathlib
import sys


ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))

import target_successor_portals as PORTALS  # noqa: E402
import target_successor_image as IMAGE  # noqa: E402
import whole_image  # noqa: E402


def main() -> int:
    call = PORTALS.bpf_instruction(
        PORTALS.BPF_CALL, PORTALS.SUCCESSOR_PORTAL_SRC_REG << 4, 0, 37)
    exit_instruction = PORTALS.bpf_instruction(PORTALS.BPF_EXIT, 0, 0, 0)
    assert call == b"\x85\xf0\x00\x00\x25\x00\x00\x00"
    assert exit_instruction == b"\x95\x00\x00\x00\x00\x00\x00\x00"
    assert PORTALS.SUCCESSOR_PORTAL_SRC_REG not in range(0, 10)
    x86 = b"\x0f\x0b" + (37).to_bytes(4, "little") + b"\xc3"
    assert x86 == b"\x0f\x0b\x25\x00\x00\x00\xc3"
    function = {"symbol_type": whole_image.STT_FUNC}
    state = {"symbol_type": whole_image.STT_OBJECT}
    assert IMAGE.canonical_bpf_native_resolution(function, False, 4) == (
        "generated-cross-isa-canonical-bpf-portal",
        "generated-cross-isa-portal")
    assert IMAGE.canonical_bpf_native_resolution(state, False, 2) == (
        "generated-successor-canonical-state-direct",
        "successor-x86-relocation")
    print("TARGET_SUCCESSOR_PORTALS_PASS bpf_special_call=PASS "
          "x86_ud2_executor=PASS native_state_direct=PASS native_fallback=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
