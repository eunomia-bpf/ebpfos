"""Read frozen upstream JIT output without rewriting its native bytes.

Addresses describe the compiler guest's layout, not valid host mappings.
Authenticating this export does not admit projected code as successor semantics.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import struct


HEADER = struct.Struct("<8s6I8Q8s32s32s32s65s65s6sII32s")
FUNCTION = struct.Struct("<QQII")


class ArtifactError(ValueError):
    pass


@dataclass(frozen=True)
class FrozenFunction:
    address: int
    offset: int
    code: bytes


@dataclass(frozen=True)
class FrozenArtifact:
    sha256: str
    request_sha256: str
    program_id: int
    cpu_features: tuple[int, ...]
    program_tag: bytes
    translated_bpf: bytes
    functions: tuple[FrozenFunction, ...]


def read_artifact(data: bytes, request: bytes, *, artifact_sha256: str,
                  verifier_source_sha256: str,
                  jit_source_sha256: str) -> FrozenArtifact:
    """Authenticate an export against independently retained input identities."""
    def require(condition: bool, message: str) -> None:
        if not condition:
            raise ArtifactError(message)

    digest = hashlib.sha256(data).hexdigest()
    require(digest == artifact_sha256, "artifact digest differs")
    require(len(data) >= HEADER.size, "artifact header is truncated")
    (magic, version, header_bytes, calls, flags, program_id, reserved,
     request_bytes, xlated_bytes, jited_bytes, entry_address,
     cpu0, cpu1, cpu2, cpu3, tag, request_digest, xlated_digest, jited_digest,
     verifier, jit, padding, count, stride, functions_digest) = \
        HEADER.unpack_from(data)
    require(magic == b"EBPFJIT2" and version == 2 and
            header_bytes == HEADER.size, "unsupported artifact ABI")
    require(calls == 1 and flags == 1 and program_id > 0 and
            reserved == 0 and padding == bytes(6), "invalid artifact header")
    require(verifier == verifier_source_sha256.encode("ascii") + b"\0" and
            jit == jit_source_sha256.encode("ascii") + b"\0",
            "compiler source identity differs")
    require(request_bytes == len(request) and
            request_digest == hashlib.sha256(request).digest(),
            "request identity differs")
    require(count > 0 and stride == FUNCTION.size and
            xlated_bytes > 0 and xlated_bytes % 8 == 0 and jited_bytes > 0,
            "invalid artifact extents")
    code_start = header_bytes + count * stride
    code_end = code_start + jited_bytes
    require(code_end + xlated_bytes == len(data), "artifact extent differs")
    table = data[header_bytes:code_start]
    code = data[code_start:code_end]
    translated = data[code_end:]
    require(hashlib.sha256(table).digest() == functions_digest,
            "function layout digest differs")
    require(hashlib.sha256(code).digest() == jited_digest and
            hashlib.sha256(translated).digest() == xlated_digest,
            "compiler output digest differs")
    functions = []
    cursor = 0
    for address, offset, size, record_reserved in FUNCTION.iter_unpack(table):
        require(address > 0 and size > 0 and record_reserved == 0 and
                address + size <= 1 << 64 and offset == cursor and
                offset + size <= jited_bytes, "invalid function extent")
        functions.append(FrozenFunction(address, offset, code[offset:offset + size]))
        cursor += size
    require(cursor == jited_bytes and functions[0].address == entry_address,
            "function layout coverage differs")
    ordered = sorted(functions, key=lambda function: function.address)
    require(all(left.address + len(left.code) <= right.address
                for left, right in zip(ordered, ordered[1:])),
            "native function extents overlap")
    return FrozenArtifact(digest, request_digest.hex(), program_id,
                          (cpu0, cpu1, cpu2, cpu3), tag, translated,
                          tuple(functions))
