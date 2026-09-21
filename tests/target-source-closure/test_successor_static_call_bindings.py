#!/usr/bin/env python3
"""Check successor static-call metadata extraction fails closed."""

from __future__ import annotations

import pathlib
import sys


ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))

import target_successor_image as IMAGE  # noqa: E402
import target_successor_runtime as RUNTIME  # noqa: E402


def relocation(offset: int, relocation_type: int, symbol: str,
               symbol_index: int) -> dict[str, object]:
    return {
        "target_index": 1, "offset": offset, "type": relocation_type,
        "symbol": symbol, "symbol_table_index": 7,
        "symbol_index": symbol_index,
    }


def parsed(target_load: bytes = b"\x48\x8b\x50\x10") -> dict[str, object]:
    sequence = (b"\x48\x8b\x05\x00\x00\x00\x00" + target_load +
                b"\x48\xc7\xc7\x00\x00\x00\x00" +
                b"\x48\xc7\xc6\x00\x00\x00\x00" +
                b"\xe8\x00\x00\x00\x00")
    assert len(sequence) == 30
    return {
        "data": sequence,
        "sections": [{"index": 1, "offset": 0, "size": len(sequence)}],
        "relocations": [
            relocation(3, 2, "configured_provider", 11),
            relocation(14, 11, "static_call_key", 12),
            relocation(21, 11, "static_call_template", 13),
            relocation(26, 4, "__static_call_update", 14),
        ],
    }


def main() -> int:
    bindings = IMAGE.static_call_bindings(parsed())
    assert len(bindings) == 1
    binding = bindings[0]
    assert binding["configuration_symbol"] == "configured_provider"
    assert binding["configuration_offset"] == 0x10
    assert binding["key_symbol"] == "static_call_key"
    assert binding["trampoline_symbol"] == "static_call_template"
    base = 0xFFFFFFFF90000000
    runtime = bytearray(128)
    runtime[0:8] = (base + 16).to_bytes(8, "little")
    runtime[32:40] = (base + 64).to_bytes(8, "little")
    target, functions = RUNTIME.static_call_runtime_target(
        runtime, base, {"virtual_address": base, "bytes": 8}, binding,
        {base + 64: [{"id": "canonical", "name": "provider"}]})
    assert target == base + 64 and functions[0]["name"] == "provider"
    runtime[32:40] = bytes(8)
    try:
        RUNTIME.static_call_runtime_target(
            runtime, base, {"virtual_address": base, "bytes": 8}, binding,
            {base + 64: [{"id": "canonical", "name": "provider"}]})
    except RUNTIME.RuntimeError:
        pass
    else:
        raise AssertionError("non-canonical static-call target was accepted")
    malformed = parsed(b"\x48\x8b\x58\x10")
    try:
        IMAGE.static_call_bindings(malformed)
    except IMAGE.ImageError:
        pass
    else:
        raise AssertionError("unrecognised static-call target load was accepted")
    missing = parsed()
    missing["relocations"] = missing["relocations"][1:]
    try:
        IMAGE.static_call_bindings(missing)
    except IMAGE.ImageError:
        pass
    else:
        raise AssertionError("missing static-call configuration was accepted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
