#!/usr/bin/env python3
"""Check a request against the kernel it is about to be booted on.

A request names kernel symbols by BTF id, and those ids are a property of one
vmlinux.  A request carrying another kernel's ids cannot be placed -- it cannot
even be loaded -- so booting it spends a four-vCPU run to learn one fact that
is already sitting in the two files.  Three runs went that way before this
existed, and the last one then needed the request decoded by hand, because a
KOperation is named twice and only one of the two names was stale.

So: every name the request carries, resolved against the vmlinux, before QEMU
starts.

    python3 audit_request_identity.py <request.bin> <vmlinux>

It exits non-zero and says which name is wrong.  It is not a verifier and
deliberately says nothing about whether the program is correct -- a request can
pass this and still be rejected on its merits, which is the interesting case.
"""
from __future__ import annotations

import argparse
import pathlib
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]
                       / "tools/component-gen"))
import whole_image  # noqa: E402

# The request ABI, as cmd/ebpfos-upstream-jit-compiler.c pins it with
# _Static_assert.  Anything read below a fixed offset is checked against those
# asserts, so a request ABI change breaks this loudly rather than silently.
MAGIC = b"EBPFJIT1"
VERSION = 6
HEADER_BYTES = 2328
OFF_INSTRUCTION_COUNT = 16
OFF_PROGRAM_OFFSET = 24
OFF_KFUNC_RELOCATION_COUNT = 96
OFF_KFUNC_BTF_ID = 100
OFF_OBJECT_BTF_ID = 104
OFF_KFUNC_INDICES = 112
OFF_TERMINAL_PAIR_COUNT = 2160
OFF_TERMINAL_BTF_ID = 2164
OFF_TERMINAL_INDICES = 2176
OFF_BOUNDED_COUNT = 2304
OFF_BOUNDED_BTF_ID = 2308
OFF_BOUNDED_INDEX = 2320

BPF_PSEUDO_KOP_CALL = 4
INSN_BYTES = 8

# A kfunc call names its callee by a FUNC id; bpf_rdonly_cast additionally
# takes a type id that the verifier requires to be a struct.
FUNC_FIELDS = {
    "kfunc_btf_id": "bpf_rdonly_cast",
    "terminal_kop_btf_id": "bpf_ebpfos_kprog_terminal_effect",
    "bounded_memory_kop_btf_id": "bpf_ebpfos_kprog_bounded_memset",
}

BTF_KIND_STRUCT = 4
BTF_KIND_FUNC = 12
# byte cost of each kind's trailing payload, as a function of vlen
KIND_EXTRA = {1: lambda v: 4, 3: lambda v: 12, 4: lambda v: 12 * v,
              5: lambda v: 12 * v, 6: lambda v: 8 * v, 13: lambda v: 8 * v,
              14: lambda v: 4, 15: lambda v: 12 * v, 17: lambda v: 4,
              19: lambda v: 12 * v}


def btf_types(vmlinux: pathlib.Path) -> dict[int, tuple[int, str]]:
    """id -> (kind, name) for every BTF type, not just the named kinds.

    whole_image.btf_records() reports FUNC/VAR/DATASEC, which is what the
    provenance work needs; a stale id usually lands on some *other* kind, and
    saying which kind it landed on is most of the diagnosis.
    """
    with whole_image.ElfImage(vmlinux, str(vmlinux)) as image:
        section = image.section_by_name.get(".BTF")
        if section is None or not section["size"]:
            raise SystemExit(f"{vmlinux} carries no .BTF")
        data = image.section_bytes(section)
    magic, version, _flags, header_len, type_off, type_len, str_off, str_len = \
        struct.unpack_from("<HBBIIIII", data, 0)
    if magic != 0xEB9F or version != 1:
        raise SystemExit(f"{vmlinux} has an unsupported BTF header")
    start, end = header_len + type_off, header_len + type_off + type_len
    strings = data[header_len + str_off:header_len + str_off + str_len]
    types: dict[int, tuple[int, str]] = {}
    offset, type_id = start, 1
    while offset < end:
        name_off, info, _size_type = struct.unpack_from("<III", data, offset)
        offset += 12
        vlen, kind = info & 0xFFFF, (info >> 24) & 0x1F
        offset += KIND_EXTRA.get(kind, lambda v: 0)(vlen)
        name = strings[name_off:strings.index(b"\0", name_off)].decode()
        types[type_id] = (kind, name)
        type_id += 1
    if offset != end:
        raise SystemExit(f"{vmlinux} has a BTF type boundary mismatch")
    return types


def audit(request: bytes, vmlinux: pathlib.Path) -> list[str]:
    """Every name the request carries that its target kernel will refuse."""
    if len(request) < HEADER_BYTES or request[:8] != MAGIC:
        return [f"not an upstream JIT request ({len(request)} bytes)"]
    version, header_bytes = struct.unpack_from("<II", request, 8)
    if (version, header_bytes) != (VERSION, HEADER_BYTES):
        return [f"request ABI v{version}/{header_bytes} bytes, "
                f"expected v{VERSION}/{HEADER_BYTES}"]

    def word(offset: int) -> int:
        return struct.unpack_from("<I", request, offset)[0]

    program_offset = struct.unpack_from("<Q", request, OFF_PROGRAM_OFFSET)[0]
    instructions = word(OFF_INSTRUCTION_COUNT)

    def insn(index: int) -> tuple[int, int, int]:
        """(code, src_reg, imm) of one instruction of the carried program."""
        at = program_offset + INSN_BYTES * index
        return request[at], request[at + 1] >> 4, \
            struct.unpack_from("<i", request, at + 4)[0]

    types = btf_types(vmlinux)
    wrong: list[str] = []

    for field, symbol in FUNC_FIELDS.items():
        offset = {"kfunc_btf_id": OFF_KFUNC_BTF_ID,
                  "terminal_kop_btf_id": OFF_TERMINAL_BTF_ID,
                  "bounded_memory_kop_btf_id": OFF_BOUNDED_BTF_ID}[field]
        carried = word(offset)
        if not carried:
            continue            # the request does not use this provider
        kind, name = types.get(carried, (None, ""))
        if kind != BTF_KIND_FUNC or name != symbol:
            here = [i for i, (k, n) in types.items()
                    if k == BTF_KIND_FUNC and n == symbol]
            actual = f"kind {kind} '{name}'" if kind is not None else "absent"
            wrong.append(f"{field}={carried} is {actual}; FUNC {symbol} is "
                         f"{here[0] if here else 'not in this vmlinux'}")

    # bpf_rdonly_cast takes a type id the verifier requires to be a struct.
    obj = word(OFF_OBJECT_BTF_ID)
    kind, name = types.get(obj, (None, ""))
    if kind != BTF_KIND_STRUCT:
        actual = f"kind {kind} '{name}'" if kind is not None else "absent"
        wrong.append(f"object_btf_id={obj} is {actual}, not a struct")

    # A KOperation is named twice and both names must agree, because the
    # runtime reads the header field and the verifier reads the call's imm.
    for kind_name, id_offset, index_offsets in (
            ("terminal", OFF_TERMINAL_BTF_ID,
             [OFF_TERMINAL_INDICES + 4 * i
              for i in range(word(OFF_TERMINAL_PAIR_COUNT))]),
            ("bounded-memory", OFF_BOUNDED_BTF_ID,
             [OFF_BOUNDED_INDEX] if word(OFF_BOUNDED_COUNT) else [])):
        want = word(id_offset)
        for index_offset in index_offsets:
            index = word(index_offset)
            if not index or index >= instructions:
                wrong.append(f"{kind_name} KOperation index {index} is outside "
                             f"the {instructions}-instruction program")
                continue
            _code, src_reg, imm = insn(index)
            if src_reg == BPF_PSEUDO_KOP_CALL and imm != want:
                wrong.append(f"{kind_name} KOperation call at {index} says "
                             f"{imm & 0xffffffff}, header says {want}")

    # The service binds the bpf_rdonly_cast sites from the header field, so
    # they carry a placeholder; one that does not is naming a kernel itself.
    for i in range(word(OFF_KFUNC_RELOCATION_COUNT)):
        index = word(OFF_KFUNC_INDICES + 4 * i)
        if index < instructions and insn(index)[2] != -1:
            wrong.append(f"kfunc call at {index} carries imm "
                         f"{insn(index)[2]}, not the placeholder")
    return wrong


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=pathlib.Path)
    parser.add_argument("vmlinux", type=pathlib.Path)
    args = parser.parse_args(argv)
    wrong = audit(args.request.read_bytes(), args.vmlinux)
    for line in wrong:
        print(f"EBPFOS_REQUEST_IDENTITY_WRONG {line}", file=sys.stderr)
    if wrong:
        return 1
    print("EBPFOS_REQUEST_IDENTITY_PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
