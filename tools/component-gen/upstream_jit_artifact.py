"""Read frozen upstream JIT output without rewriting its native bytes.

Addresses describe the compiler guest's layout, not valid host mappings.
Authenticating this export does not admit projected code as successor semantics.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import struct


HEADER_V2 = struct.Struct("<8s6I8Q8s32s32s32s65s65s6sII32s")
HEADER_V3 = struct.Struct("<8s6I8Q8s32s32s32s65s65s6sII32sII32s")
HEADER = struct.Struct("<8s6I8Q8s32s32s32s65s65s6sII32sII32sII32s")
FUNCTION = struct.Struct("<QQII")
RELOCATION = struct.Struct("<IHHQII48s")
EXCEPTION = struct.Struct("<IIII")

RELOC_HELPER_CALL = 1
RELOC_KFUNC_CALL = 2
RELOC_INTERNAL_CALL = 3
RELOC_PSEUDO_IMM64 = 4
RELOC_ARENA_BASE = 5
RELOC_KOP_CALL = 6
RELOC_ARENA_USER_BASE = 7
RELOC_PERCPU_OFFSET = 8
RELOC_PRIV_STACK = 9
RELOC_UNDESCRIBED = 10
RELOC_THUNK_JUMP = 11
RELOC_KOP_CALL_PIC = 12
RELOC_KINDS = {
    RELOC_HELPER_CALL: "helper_call",
    RELOC_KFUNC_CALL: "kfunc_call",
    RELOC_INTERNAL_CALL: "internal_call",
    RELOC_PSEUDO_IMM64: "pseudo_imm64",
    RELOC_ARENA_BASE: "arena_base",
    RELOC_KOP_CALL: "koperation_call",
    RELOC_ARENA_USER_BASE: "arena_user_base",
    RELOC_PERCPU_OFFSET: "percpu_offset",
    RELOC_PRIV_STACK: "private_stack",
    RELOC_UNDESCRIBED: "undescribed_emission",
    RELOC_THUNK_JUMP: "thunk_jump",
    RELOC_KOP_CALL_PIC: "koperation_call_position_independent",
}


class ArtifactError(ValueError):
    pass


@dataclass(frozen=True)
class FrozenFunction:
    address: int
    offset: int
    code: bytes


@dataclass(frozen=True)
class FrozenRelocation:
    """One operand the emitting kernel resolved, and where it wrote it."""
    offset: int
    kind: int
    width: int
    value: int
    insn_index: int
    function_index: int
    symbol: str = ""

    @property
    def kind_name(self) -> str:
        return RELOC_KINDS.get(self.kind, "unknown")


@dataclass(frozen=True)
class FrozenException:
    """One fault fixup, addressed from the same base as its function."""
    insn_offset: int
    fixup: int
    data: int
    function_index: int


@dataclass(frozen=True)
class FrozenArtifact:
    sha256: str
    request_sha256: str
    program_id: int
    cpu_features: tuple[int, ...]
    program_tag: bytes
    translated_bpf: bytes
    functions: tuple[FrozenFunction, ...]
    relocations: tuple[FrozenRelocation, ...] = ()
    exceptions: tuple[FrozenException, ...] = ()
    version: int = 2


def read_artifact(data: bytes, request: bytes, *, artifact_sha256: str,
                  verifier_source_sha256: str,
                  jit_source_sha256: str) -> FrozenArtifact:
    """Authenticate an export against independently retained input identities."""
    def require(condition: bool, message: str) -> None:
        if not condition:
            raise ArtifactError(message)

    digest = hashlib.sha256(data).hexdigest()
    require(digest == artifact_sha256, "artifact digest differs")
    require(len(data) >= HEADER_V2.size, "artifact header is truncated")
    # Version 3 carries the emitting kernel's relocation table; version 2 has no
    # way to say where its absolute operands are, so its image cannot be placed.
    magic_value = data[:8]
    layout = {b"EBPFJIT2": HEADER_V2, b"EBPFJIT3": HEADER_V3,
              b"EBPFJIT4": HEADER}.get(magic_value)
    require(layout is not None, "unsupported artifact ABI")
    version_number = {b"EBPFJIT2": 2, b"EBPFJIT3": 3, b"EBPFJIT4": 4}[magic_value]
    version_three = version_number >= 3
    version_four = version_number >= 4
    require(len(data) >= layout.size, "artifact header is truncated")
    fields = layout.unpack_from(data)
    (magic, version, header_bytes, calls, flags, program_id, reserved,
     request_bytes, xlated_bytes, jited_bytes, entry_address,
     cpu0, cpu1, cpu2, cpu3, tag, request_digest, xlated_digest, jited_digest,
     verifier, jit, padding, count, stride, functions_digest) = fields[:25]
    reloc_count, reloc_stride, reloc_digest = \
        fields[25:28] if version_three else (0, RELOCATION.size, None)
    exception_count, exception_stride, exception_digest = \
        fields[28:] if version_four else (0, EXCEPTION.size, None)
    require(magic == magic_value and version == version_number and
            header_bytes == layout.size, "unsupported artifact ABI")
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
    translated_end = code_end + xlated_bytes
    require(reloc_stride == RELOCATION.size and
            (version_three or not reloc_count), "invalid relocation stride")
    reloc_end = translated_end + reloc_count * reloc_stride
    require(exception_stride == EXCEPTION.size and
            (version_four or not exception_count),
            "invalid exception stride")
    require(reloc_end + exception_count * exception_stride == len(data),
            "artifact extent differs")
    table = data[header_bytes:code_start]
    code = data[code_start:code_end]
    translated = data[code_end:translated_end]
    reloc_table = data[translated_end:reloc_end]
    exception_table = data[reloc_end:]
    require(not version_three or
            hashlib.sha256(reloc_table).digest() == reloc_digest,
            "relocation table digest differs")
    require(not version_four or
            hashlib.sha256(exception_table).digest() == exception_digest,
            "exception table digest differs")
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
    relocations = []
    for offset, kind, width, value, insn_index, function_index, symbol in \
            RELOCATION.iter_unpack(reloc_table):
        require(kind in RELOC_KINDS and width <= 128 and
                function_index < len(functions),
                "invalid relocation record")
        require(offset + max(width, 1) <= len(functions[function_index].code),
                "relocation lies outside its function")
        name = symbol.split(b"\0", 1)[0].decode("ascii", "strict")
        relocations.append(FrozenRelocation(offset, kind, width, value,
                                            insn_index, function_index, name))
    exceptions = []
    for insn_offset, fixup, exception_data, function_index in \
            EXCEPTION.iter_unpack(exception_table):
        require(function_index < len(functions),
                "exception names an unknown function")
        require(insn_offset < len(functions[function_index].code),
                "exception lies outside its function")
        exceptions.append(FrozenException(insn_offset, fixup, exception_data,
                                          function_index))
    return FrozenArtifact(digest, request_digest.hex(), program_id,
                          (cpu0, cpu1, cpu2, cpu3), tag, translated,
                          tuple(functions), tuple(relocations),
                          tuple(exceptions), version_number)


def self_contained_violations(artifact: FrozenArtifact) -> list[str]:
    """Name every operand that stops this export standing on its own.

    An aggregate may call out of any one function because the callee is
    elsewhere in the same program.  A role program is loaded as its own BPF
    program, so an internal call that lands outside the functions this export
    actually carries has no callee after the split and cannot be placed
    independently, whatever the emitting kernel resolved it to.

    Reported rather than raised: the caller decides whether an export is being
    read as one member of an aggregate or as a program in its own right.
    """
    extents = [(function.address, function.address + len(function.code))
               for function in artifact.functions]
    violations = []
    for relocation in artifact.relocations:
        if relocation.kind != RELOC_INTERNAL_CALL:
            continue
        if not any(start <= relocation.value < end for start, end in extents):
            violations.append(
                "internal call at function %d offset %d targets %#x outside "
                "this export" % (relocation.function_index, relocation.offset,
                                 relocation.value))
    return violations
