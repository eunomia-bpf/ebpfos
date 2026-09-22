#!/usr/bin/env python3
"""Emit the runtime serializer's exact P2 manifest for the KVM artifacts."""

from __future__ import annotations

import importlib.util
import pathlib
import sys


ROOT = pathlib.Path(__file__).resolve().parents[2]
MODULE = ROOT / "tools/component-gen/target_successor_runtime.py"
SPEC = importlib.util.spec_from_file_location("target_successor_runtime", MODULE)
assert SPEC and SPEC.loader
RUNTIME = importlib.util.module_from_spec(SPEC)
sys.path.insert(0, str(MODULE.parent))
SPEC.loader.exec_module(RUNTIME)

IDENTITIES = ("sha256:" + "11" * 32, "sha256:" + "22" * 32)
CONTRACTS = ("sha256:" + "c1" * 32, "sha256:" + "c2" * 32)
ROLES = (0x43414C4C524F4C45, 0x43414C4C524F4C46)
METHODS = (16, 47)


def main() -> int:
    artifact = pathlib.Path(sys.argv[1])
    output = pathlib.Path(sys.argv[2])
    content = RUNTIME.source_component.sha256_bytes(artifact.read_bytes())
    members = [{
        "component_identity": IDENTITIES[index],
        "role_type": ROLES[index],
        "method_id": METHODS[index],
        "content_digest": content,
        "contract_digest": CONTRACTS[index],
    } for index in range(2)]
    edge = {
        "source_component_identity": IDENTITIES[0],
        "destination_component_identity": IDENTITIES[1],
        "destination_role_type": ROLES[1],
        "destination_method_id": METHODS[1],
        "destination_content_digest": content,
        "destination_contract_digest": CONTRACTS[1],
        "disposition": RUNTIME.CONTINUATION_DISPOSITION_COMPLETE,
        "transport_kind": RUNTIME.CONTINUATION_TRANSPORT_SCALAR,
        "scalar_limits": [4096, 4096, 0, 0],
        "boundary_digest": "sha256:" + "a5" * 32,
    }
    chain = RUNTIME.continuation_chain(members, [edge])
    output.write_bytes(chain["manifest"])
    print("CONTINUATION_SERIALIZER_PASS bytes=%d edges=1 members=2" %
          len(chain["manifest"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
