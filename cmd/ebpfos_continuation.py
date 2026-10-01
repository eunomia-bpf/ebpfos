"""Serialize the retained userspace continuation test's fixed wire format.

The kernel L1 dispatcher uses handles and typed frames; this serializer is for
older package artifacts still exercised by the closure tooling.
"""

import hashlib
import struct

CONTINUATION_DISPOSITION_COMPLETE = 2
CONTINUATION_TRANSPORT_SCALAR = 1
_EDGE = struct.Struct("<Q16s16sQIIIIQQQQ32s32s32s")
_HEADER = struct.Struct("<IIII32s")
_MAX_EDGES = 64


def _digest(value):
    return bytes.fromhex(value.removeprefix("sha256:"))


def _stable_id(*parts):
    return hashlib.sha256("\0".join(str(p) for p in parts).encode()).digest()


def continuation_chain(members, edges):
    """Bind each edge to a published member and return the padded manifest."""
    by_handle = {(m["component_identity"], m["method_id"]): m for m in members}
    session = _stable_id(
        "ebpfos-entrypoint-program-set-v1",
        *(part for m in members for part in (
            m["component_identity"], m["role_type"], m["method_id"],
            m["content_digest"], m["contract_digest"])),
    )
    result = bytearray(_HEADER.pack(1, len(edges), 0, 0, session))
    for ordinal, edge in enumerate(edges):
        member = by_handle[(edge["destination_component_identity"],
                            edge["destination_method_id"])]
        if (member["role_type"] != edge["destination_role_type"] or
                member["content_digest"] != edge["destination_content_digest"] or
                member["contract_digest"] != edge["destination_contract_digest"]):
            raise ValueError("continuation edge disagrees with published member")
        result.extend(_EDGE.pack(
            ordinal,
            _digest(edge["source_component_identity"])[:16],
            _digest(edge["destination_component_identity"])[:16],
            edge["destination_role_type"], edge["destination_method_id"],
            edge["disposition"], edge["transport_kind"], 0,
            *edge["scalar_limits"],
            _digest(edge["boundary_digest"]),
            _digest(edge["destination_content_digest"]),
            _digest(edge["destination_contract_digest"]),
        ))
    result.extend(bytes(_EDGE.size * (_MAX_EDGES - len(edges))))
    return {"manifest": bytes(result)}
