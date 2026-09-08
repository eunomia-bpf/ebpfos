"""Bind LLVM-declared runtime objects to explicit owned storage extents."""
from collections.abc import Mapping, Sequence


def bind_roots(records: Sequence[Mapping], segments: Sequence[Mapping],
               virtual_base: int, arena_bytes: int) -> dict[str, dict]:
    bound = {}
    used_segments = set()
    for record in records:
        identity = record.get("identity")
        symbol = record.get("arena_root_symbol")
        minimum = record.get("minimum_bytes")
        if (not isinstance(symbol, str) or not symbol or
                identity != "llvm-runtime-object-root:" + symbol or
                identity in bound or type(minimum) is not int or minimum < 0 or
                record.get("runtime_virtual_base") != virtual_base or
                record.get("runtime_arena_bytes") != arena_bytes or
                record.get("mutability") != "successor-owned-writable-arena" or
                record.get("object_lifetime") != "runtime-segment"):
            raise ValueError("LLVM runtime object root contract is malformed")
        matches = [s for s in segments if s.get("name") == record.get("runtime_segment")]
        if len(matches) != 1:
            raise ValueError("runtime object root lacks one storage segment")
        segment = matches[0]
        offset, size = segment.get("virtual_offset"), segment.get("bytes")
        if (segment.get("name") in used_segments or
                segment.get("donor_resource") is not False or
                segment.get("permissions") != "rw" or
                type(offset) is not int or type(size) is not int or
                offset < 0 or size <= 0 or size < minimum or
                offset + size > arena_bytes or
                segment.get("virtual_address") != virtual_base + offset):
            raise ValueError("runtime object root storage bounds or authority differ")
        for other in bound.values():
            if offset < other["offset"] + other["bytes"] and other["offset"] < offset + size:
                raise ValueError("runtime object roots overlap")
        used_segments.add(segment["name"])
        bound[identity] = dict(record, offset=offset, bytes=size,
                               segment_identity=segment.get("id"))
    return bound
