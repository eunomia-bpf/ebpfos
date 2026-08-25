#!/usr/bin/env python3
"""Check the fixed-profile successor verifier admission contract."""

from __future__ import annotations

import pathlib
import sys


ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))

import target_successor_verifier as VERIFIER  # noqa: E402


def main() -> int:
    profile = {0x00, 0x18, 0x79, 0x7B, 0x85, 0x8D, 0x95, 0xBF}
    source = VERIFIER.verifier_source(2048, profile, 16, 100000)
    assert "__ebpfos_successor_verify_program" in source
    assert "destination == 10" in source
    assert "source != 1" in source
    assert "runtime_authority_profile" in source
    assert "program->max_steps > 100000" in source
    assert f"source == {15}" in source
    assert f"source == {VERIFIER.PERCPU_LDDW_SRC_REG}" in source
    assert "program->percpu_template_start" in source
    assert "address - program->percpu_template_start" in source
    assert VERIFIER.RUNTIME_AUTHORITY_PROFILE.startswith("sha256:")
    try:
        VERIFIER.verifier_source(2048, {0x95, 0xFF}, 16, 100000)
    except VERIFIER.VerifierError:
        pass
    else:
        raise AssertionError("unknown opcode did not close verifier generation")
    print("TARGET_SUCCESSOR_VERIFIER_PASS fixed_profile=PASS "
          "runtime_authority=PASS native_fallback=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
