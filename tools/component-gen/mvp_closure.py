#!/usr/bin/env python3
"""Fail-closed validator for the tracked all-eBPF MVP component matrix."""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any


REQUIRED_ROLES = {
    "arch.entry", "arch.exception", "block.core", "bus.pci", "component.control",
    "console", "context.switch", "debug.observability", "dma.iommu",
    "driver.virtio-block", "driver.virtio-net", "driver.virtio-rng",
    "file.object-fd", "filesystem.tmpfs-root", "firmware.power", "hal.resource",
    "ipc.signal", "irq.apic", "memory.page-allocator", "memory.page-table-tlb",
    "memory.vm", "module.loader", "network.core", "network.tcp", "resource.rcu-sync",
    "rng.core", "scheduler.policy", "security.policy", "syscall.abi", "task.process",
    "timer.clock", "update.rollback-recovery", "verifier.jit-executor", "vfs.namespace",
}
ALLOWED_SUBSTRATE = {
    "bpf.execute-admitted-program",
    "component.root-epoch-publish",
    "cpu.entry-return",
    "koperation.kprog-generic-execute",
}
STATUS = {
    "required-unimplemented", "donor-dependent-policy-shim",
    "donor-dependent-transition-slice", "closed-canonical-ebpf",
}
ROLE_KEYS = {
    "artifact", "capabilities", "class", "id", "owner", "rollback", "root",
    "runtime_proof", "state", "status",
}


class ClosureError(ValueError):
    pass


def fail(message: str) -> None:
    raise ClosureError(message)


def load(path: pathlib.Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ClosureError(f"cannot read MVP matrix: {error}") from error
    if not isinstance(value, dict):
        fail("MVP matrix must be an object")
    return value


def strings(value: object, what: str) -> list[str]:
    if (not isinstance(value, list) or not value or value != sorted(set(value))
            or not all(isinstance(item, str) and item for item in value)):
        fail(f"{what} must be a sorted nonempty string set")
    return value


def object_keys(value: object, keys: set[str], what: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != keys:
        fail(f"{what} fields are incomplete or unexpected")
    return value


def reject_placeholders(value: object) -> None:
    if isinstance(value, str) and any(word in value.lower() for word in ("unknown", "todo")):
        fail("MVP matrix contains an UNKNOWN/TODO placeholder")
    if isinstance(value, dict):
        for item in value.values():
            reject_placeholders(item)
    elif isinstance(value, list):
        for item in value:
            reject_placeholders(item)


def validate(path: pathlib.Path) -> dict[str, int]:
    matrix = load(path)
    reject_placeholders(matrix)
    if set(matrix) != {
        "artifact_kind", "closure_complete", "first_vertical", "format_version",
        "gates", "platform", "roles", "substrate",
    }:
        fail("MVP matrix envelope is incomplete or unexpected")
    if (matrix["artifact_kind"] != "ebpfos-all-ebpf-mvp-component-closure"
            or matrix["format_version"] != 1 or matrix["closure_complete"] is not False
            or matrix["platform"] != "x86_64-kvm-virtio"):
        fail("MVP matrix stage or platform boundary is invalid")
    gates = object_keys(matrix["gates"], {
        "app_continuity", "boot_install", "donor_refs", "execution_proof_complete",
        "native_fallback", "rollback_recovery", "roots_component_owned", "unknown",
    }, "MVP gates")
    if gates != {
        "app_continuity": False, "boot_install": False, "donor_refs": "required-zero",
        "execution_proof_complete": False, "native_fallback": "required-zero",
        "rollback_recovery": False, "roots_component_owned": False, "unknown": 0,
    }:
        fail("MVP gates must remain fail-closed until the product certificate exists")
    substrate = object_keys(matrix["substrate"],
                            {"allowed_primitives", "forbidden_roles", "identity"},
                            "substrate")
    if set(strings(substrate["allowed_primitives"],
                   "substrate.allowed_primitives")) != ALLOWED_SUBSTRATE:
        fail("substrate must expose only generic BPF/root/KOperation execution")
    if set(strings(substrate["forbidden_roles"],
                   "substrate.forbidden_roles")) != REQUIRED_ROLES:
        fail("every MVP OS role must be forbidden in the native substrate")
    if substrate["identity"] != "generated-minimal-root-executor-v1":
        fail("substrate identity is not the closed generated executor")
    roles = matrix["roles"]
    if not isinstance(roles, list) or len(roles) != len(REQUIRED_ROLES):
        fail("MVP role matrix is incomplete")
    ids = {role.get("id") for role in roles if isinstance(role, dict)}
    if ids != REQUIRED_ROLES or len(ids) != len(roles):
        fail("MVP role set is missing, duplicated, or unexpected")
    closed = donor = unimplemented = 0
    for role in roles:
        if not isinstance(role, dict) or set(role) != ROLE_KEYS:
            fail("MVP role fields are incomplete or unexpected")
        role_id = role["id"]
        status = role["status"]
        if status not in STATUS or role["class"] not in {
            "architecture", "control", "device", "driver", "execution", "firmware",
            "io", "memory", "object", "policy", "security",
        }:
            fail(f"{role_id}: role status or class is invalid")
        strings(role["capabilities"], f"{role_id}.capabilities")
        artifact = object_keys(role["artifact"],
                               {"format", "path", "source", "status"},
                               f"{role_id}.artifact")
        if (artifact["format"] != "canonical-ebpf-elf"
                or artifact["status"] != status
                or not all(isinstance(artifact[key], str) and artifact[key]
                           for key in ("path", "source"))):
            fail(f"{role_id}: canonical eBPF artifact binding is invalid")
        root = object_keys(role["root"], {"handoff", "id", "kind", "status"},
                           f"{role_id}.root")
        if (root["handoff"] != "generated-typed-root-transaction-v1"
                or root["status"] not in {"linux-donor-active", "component-owned"}
                or not isinstance(root["id"], str) or not root["id"]
                or not isinstance(root["kind"], str) or not root["kind"]):
            fail(f"{role_id}: root binding is invalid")
        owner = object_keys(role["owner"], {"current", "required"}, f"{role_id}.owner")
        if owner["required"] != "component:" + role_id:
            fail(f"{role_id}: required owner is not its canonical component identity")
        state = object_keys(role["state"], {"migration", "schema", "status"},
                            f"{role_id}.state")
        rollback = object_keys(role["rollback"], {"owner", "protocol", "status"},
                               f"{role_id}.rollback")
        proof = object_keys(role["runtime_proof"], {"contract", "oracles", "status"},
                            f"{role_id}.runtime_proof")
        strings(proof["oracles"], f"{role_id}.runtime_proof.oracles")
        if (not all(isinstance(state[key], str) and state[key]
                    for key in ("migration", "schema", "status"))
                or rollback["owner"] != "component:update.rollback-recovery"
                or rollback["protocol"] != "epoch-precommit-or-successor-checkpoint-v1"
                or proof["contract"] != "root-owner-zero-donor-v1"):
            fail(f"{role_id}: state, rollback, or runtime proof is not concrete")
        if status == "closed-canonical-ebpf":
            if (owner["current"] != owner["required"] or root["status"] != "component-owned"
                    or state["status"] != "migrated-exact"
                    or rollback["status"] != "verified"
                    or proof["status"] != "proved"):
                fail(f"{role_id}: closed ownership lacks a complete product witness")
            closed += 1
        else:
            if (owner["current"] != "linux-donor" or root["status"] != "linux-donor-active"
                    or state["status"] != "required-unmigrated"
                    or rollback["status"] != "required-unproved"
                    or proof["status"] != "required-unproved"):
                fail(f"{role_id}: incomplete ownership is not truthfully fail-closed")
            donor += int(status.startswith("donor-dependent"))
            unimplemented += int(status == "required-unimplemented")
    vertical = object_keys(matrix["first_vertical"],
                           {"acceptance", "id", "roles", "status"}, "first vertical")
    required_vertical = {
        "bus.pci", "dma.iommu", "driver.virtio-rng", "hal.resource", "irq.apic",
        "memory.vm", "rng.core", "syscall.abi",
    }
    if (vertical["id"] != "getrandom-to-virtio-rng-v1"
            or set(strings(vertical["roles"], "first_vertical.roles")) != required_vertical
            or vertical["status"] != "required-unimplemented"):
        fail("first full hardware vertical is not exact or truthfully incomplete")
    strings(vertical["acceptance"], "first_vertical.acceptance")
    if closed or matrix["closure_complete"]:
        fail("no post-handoff role is closed by current runtime evidence")
    return {"closed": closed, "donor_dependent": donor, "required": len(roles),
            "unimplemented": unimplemented}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("matrix")
    args = parser.parse_args()
    try:
        counts = validate(pathlib.Path(args.matrix))
    except ClosureError as error:
        print(f"mvp-closure: {error}", file=sys.stderr)
        return 2
    print("MVP_COMPONENT_CLOSURE " + " ".join(
        f"{key}={counts[key]}" for key in sorted(counts)) +
        " unknown=0 closure_complete=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
