#!/usr/bin/env python3
"""A workload PASS requires an enterable placed upstream JIT native program."""

import importlib.util
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
MONITOR = ROOT / "scripts/run-selfhost-successor-publication-monitor.py"
EVIDENCE = ROOT / "results/selfhost-successor-head-6b955be-kvm"
sys.dont_write_bytecode = True


def load_monitor():
    spec = importlib.util.spec_from_file_location(
        "run_selfhost_successor_publication_monitor", MONITOR)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def refuses(module, call, needle: str) -> None:
    try:
        call()
    except SystemExit as error:
        assert needle in str(error) or needle in repr(error), (
            f"expected a refusal mentioning {needle!r}, got {error!r}")
        return
    raise AssertionError(f"expected a refusal mentioning {needle!r}")


def main() -> int:
    module = load_monitor()
    recorded = json.loads((EVIDENCE / "runtime-entry-points.json").read_text())
    base = recorded["virtual_base"]

    # The retained 6b955be gate placed nothing: it ran the successor's own
    # executor.  That is a complete answer, so it reads as "no entry" rather
    # than as a malformed set.
    assert recorded["upstream_jit_native_entry"] is None
    assert recorded["upstream_jit_native_functions"] == []
    assert module.placed_native_program_set(recorded) is None, (
        "an image that placed nothing must not present an enterable set")

    # An image from before the placement path states neither key.  That is
    # "none placed", not a malformed set: it keeps older publication
    # diagnostics readable and still cannot yield a workload PASS.
    legacy = {name: value for name, value in recorded.items()
              if not name.startswith("upstream_jit_native")}
    assert module.placed_native_program_set(legacy) is None, (
        "an image that states nothing must not present an enterable set")
    # Stating an entry without the functions that back it is not an older
    # image, it is a malformed one, so it fails closed rather than reading as
    # "none".  Stating the functions without an entry is the same answer the
    # generator writes for unenterable placed code: nothing to enter.
    entry_only = dict(legacy)
    entry_only["upstream_jit_native_entry"] = recorded["virtual_base"] + 0x2000
    refuses(module, lambda: module.placed_native_program_set(entry_only),
            "function set is malformed")
    functions_only = dict(legacy)
    functions_only["upstream_jit_native_functions"] = []
    assert module.placed_native_program_set(functions_only) is None, (
        "functions stated without an entry must not present one")

    placed = dict(recorded)
    placed["upstream_jit_native_functions"] = [base + 0x3000, base + 0x2000]
    placed["upstream_jit_native_entry"] = base + 0x2000
    result = module.placed_native_program_set(placed)
    assert result == {
        "entry": base + 0x2000, "function_count": 2,
        "functions": [base + 0x2000, base + 0x3000],
    }, result

    # Functions without an entry: placement emitted code whose operands did
    # not all resolve, so nothing there may be entered.
    blocked = dict(placed)
    blocked["upstream_jit_native_entry"] = None
    assert module.placed_native_program_set(blocked) is None, (
        "unenterable placed code must not present an entry")

    # An entry no placed function backs is a stale identity, not an absence.
    stray = dict(placed)
    stray["upstream_jit_native_entry"] = base + 0x4000
    refuses(module, lambda: module.placed_native_program_set(stray),
            "not a placed function")

    # An entry below the image cannot be code this image placed.
    outside = dict(placed)
    outside["upstream_jit_native_functions"] = [base - 0x1000]
    outside["upstream_jit_native_entry"] = base - 0x1000
    refuses(module, lambda: module.placed_native_program_set(outside),
            "outside the image")

    # Two names for one address cannot be two placed functions.
    aliased = dict(placed)
    aliased["upstream_jit_native_functions"] = [base + 0x2000, base + 0x2000]
    refuses(module, lambda: module.placed_native_program_set(aliased),
            "not distinct")

    for bad in (None, {}, "0x1000", 7):
        broken = dict(placed)
        broken["upstream_jit_native_functions"] = bad
        refuses(module, lambda v=broken: module.placed_native_program_set(v),
                "function set is malformed")

    # booleans are ints in Python; neither an address nor an entry may be one.
    for bad in (True, False, 0, -1, "0x2000"):
        broken = dict(placed)
        broken["upstream_jit_native_functions"] = [bad]
        refuses(module, lambda v=broken: module.placed_native_program_set(v),
                "function address is malformed")
    for bad in (True, False):
        broken = dict(placed)
        broken["upstream_jit_native_functions"] = [bad, base + 0x2000]
        refuses(module, lambda v=broken: module.placed_native_program_set(v),
                "function address is malformed")

    # The workload PASS verdict is guarded by the same fact, and the guard is
    # reached only after the UART oracle matched -- so matching bytes alone
    # cannot produce a PASS from an image that placed nothing.
    source = MONITOR.read_text()
    guard = 'if placed_natives is None:'
    assert guard in source, "the workload verdict has no placed-native guard"
    verdict = source.index('"artifact_kind": "ebpfos-successor-workload-kvm'
                           '-oracle"')
    assert source.index(guard) < verdict, (
        "the placed-native guard must precede the workload oracle")
    assert '"placed_native_entry": placed_natives["entry"]' in source, (
        "the workload oracle must name the placed entry it is about")
    # And the publication path states the same fact rather than omitting it.
    assert '"placed_native_entry": (' in source, (
        "the publication oracle must state whether anything was placed")

    print("SELFHOST_SUCCESSOR_PLACED_NATIVE_GATE_PASS "
          "recorded_gate=no_placed_native "
          "positive=3 negatives=14 native_fallback=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
