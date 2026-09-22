#!/usr/bin/env python3
"""The publication oracle must not report a workload result it never ran.

The monitor emits two oracles from two different runs.  `publication-oracle.json`
records that the successor published and sustained execution; it runs no
workload at all.  `workload-oracle.json` records that a workload ran and that
its exact UART bytes matched.  Only the second may claim a business oracle.

These tests read the monitor's own source rather than a KVM artifact so the
contract is pinned without a four-vCPU run.  They inspect the literal dicts the
monitor writes, so a future edit that reintroduces an inherited verdict fails
here instead of in a gate that is expensive to reach.
"""

import ast
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
MONITOR = ROOT / "scripts/run-selfhost-successor-publication-monitor.py"

PUBLICATION_KIND = "ebpfos-successor-publication-kvm-oracle"
WORKLOAD_KIND = "ebpfos-successor-workload-kvm-oracle"


def oracle_literals() -> dict[str, dict[str, object]]:
    """Every oracle dict the monitor builds, keyed by its artifact_kind."""
    tree = ast.parse(MONITOR.read_text(encoding="utf-8"))
    found: dict[str, dict[str, object]] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Dict):
            continue
        fields: dict[str, object] = {}
        for key, value in zip(node.keys, node.values):
            if not isinstance(key, ast.Constant) or not isinstance(
                    key.value, str):
                continue
            fields[key.value] = (value.value
                                 if isinstance(value, ast.Constant)
                                 else value)
        kind = fields.get("artifact_kind")
        if isinstance(kind, str) and kind.endswith("-kvm-oracle"):
            found[kind] = fields
    return found


def main() -> int:
    oracles = oracle_literals()
    assert PUBLICATION_KIND in oracles, "publication oracle literal is absent"
    assert WORKLOAD_KIND in oracles, "workload oracle literal is absent"

    publication = oracles[PUBLICATION_KIND]
    # A publication run executes no workload, so neither field may inherit the
    # publication verdict.
    assert publication.get("business_oracle") == "NOT_EXECUTED", (
        "publication oracle claims a business result it did not run: "
        f"{publication.get('business_oracle')!r}")
    assert publication.get("workload_oracle") == "NOT_EXECUTED", (
        "publication oracle must state that no workload oracle ran")

    # The publication run still reports its own subject truthfully; the point
    # is scope separation, not suppressing the publication verdict.
    assert publication.get("root_publication") == "FOUR_CPU_SUCCESSOR_OWNED"
    assert publication.get("scope") == (
        "sustained-compiled-idle-irq-successor-publication")

    # The workload oracle is the only one that may claim a business result,
    # and it is reached only after the exact UART comparison.
    workload = oracles[WORKLOAD_KIND]
    assert workload.get("business_oracle") == "PASS", (
        "the workload oracle is the one that reports the business result")
    assert workload.get("scope") == "successor-initramfs-workload"

    source = MONITOR.read_text(encoding="utf-8")
    # The workload verdict must remain downstream of the exact UART check.
    assert "successor workload did not emit its exact UART oracle" in source, (
        "the exact UART failure path is the workload oracle's precondition")
    assert source.index("did not emit its exact UART oracle") < source.index(
        WORKLOAD_KIND), (
        "the UART comparison must precede the workload oracle it justifies")

    print("SELFHOST_SUCCESSOR_ORACLE_SCOPE_SEPARATION_PASS "
          f"publication_business={publication['business_oracle']} "
          f"workload_business={workload['business_oracle']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
