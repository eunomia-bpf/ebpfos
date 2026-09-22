#!/usr/bin/env python3
"""A workload verdict may not be written about an unverified provider set.

The workload oracle states that a named workload ran and produced exact bytes.
That is a statement about the providers which served it and about the loops its
components had to transport across a boundary.  Both are validated before the
run, and both fail closed.

The retained four-vCPU evidence is the positive case for the provider set: the
image already declares five distinct independently loaded provider identities.
It is also the negative case for continuation metadata, which the image does
not export yet -- so a workload verdict against that image is refused, which is
the intended behaviour rather than a gap to paper over.
"""

import importlib.util
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
MONITOR = ROOT / "scripts/run-selfhost-successor-publication-monitor.py"
EVIDENCE = ROOT / "results/selfhost-successor-busybox-echo-kvm-ee7-x5"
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


def boundary(identity: str, exits: int = 2) -> dict:
    return {
        "identity": identity,
        "backedge_instruction_ordinal": 7,
        "entry_edge_count": 1,
        "early_exit_count": exits,
        "early_exit_terminators": list(range(exits)),
        "early_exit_destinations": list(range(exits)),
        "loop_block_count": 4,
        "loop_instruction_count": 31,
        "ordered_effects": [],
    }


def main() -> int:
    module = load_monitor()
    entries = json.loads((EVIDENCE / "runtime-entry-points.json").read_text())

    # Positive: the retained image declares the full, distinct provider set.
    providers = module.provider_identity_set(entries)
    assert set(providers) == set(module.PROVIDER_IDENTITY_KEYS)
    assert len(set(providers.values())) == len(providers), "aliased identity"
    for name, value in providers.items():
        assert module.SHA256_IDENTITY.fullmatch(value), name

    # Negative: a missing identity is refused, not partially accepted.
    for name in module.PROVIDER_IDENTITY_KEYS:
        pruned = {k: v for k, v in entries.items() if k != name}
        refuses(module, lambda p=pruned: module.provider_identity_set(p), name)

    # Negative: a malformed identity is refused.
    malformed = dict(entries)
    malformed["boot_state_identity"] = "sha256:not-a-digest"
    refuses(module, lambda: module.provider_identity_set(malformed),
            "boot_state_identity")

    # Negative: two providers claiming one component is a stale identity.
    aliased = dict(entries)
    aliased["handoff_descriptor_identity"] = entries["boot_state_identity"]
    refuses(module, lambda: module.provider_identity_set(aliased),
            "not distinct")

    # Continuation metadata: absent in the retained image, so refused.
    refuses(module, lambda: module.continuation_metadata(entries), "absent")
    refuses(module, lambda: module.continuation_metadata(
        {"continuation_boundaries": []}), "absent")

    # Positive: a fully formed record set is accepted.
    good = {"continuation_boundaries": [
        boundary("sha256:" + "a" * 64), boundary("sha256:" + "b" * 64, 0)]}
    assert len(module.continuation_metadata(good)) == 2

    # Negative: each incompleteness is named rather than tolerated.
    for field in module.CONTINUATION_REQUIRED_FIELDS:
        record = boundary("sha256:" + "c" * 64)
        record.pop(field)
        refuses(module, lambda r=record: module.continuation_metadata(
            {"continuation_boundaries": [r]}), "incomplete")

    duplicated = {"continuation_boundaries": [
        boundary("sha256:" + "d" * 64), boundary("sha256:" + "d" * 64)]}
    refuses(module, lambda: module.continuation_metadata(duplicated),
            "duplicated")

    mismatched = boundary("sha256:" + "e" * 64, 3)
    mismatched["early_exit_destinations"] = [0]
    refuses(module, lambda: module.continuation_metadata(
        {"continuation_boundaries": [mismatched]}), "not fully described")

    unreachable = boundary("sha256:" + "f" * 64)
    unreachable["entry_edge_count"] = 0
    refuses(module, lambda: module.continuation_metadata(
        {"continuation_boundaries": [unreachable]}), "no entry edge")

    print("SELFHOST_SUCCESSOR_PROVIDER_CONTINUATION_GATE_PASS "
          f"providers={len(providers)} "
          "continuation_metadata=ABSENT_IN_RETAINED_IMAGE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
