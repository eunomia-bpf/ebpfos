#!/usr/bin/env python3
"""Reproduce the 65ff canonical-request load failure without QEMU or KVM.

The request that the frozen placement kernel must load
(`.build/tujr-return-effects-snapshot-65ff`, bound to the placement vmlinux
sha256:65ff272b...) fails before instruction 0:

    EBPFOS_UPSTREAM_JIT_COMPILER_FAIL phase=upstream-bpf-prog-load errno=22
        log=kernel btf_id 23565 is not a function
    processed 0 insns (limit 1000000)

That is not a verifier frontier.  kernel/bpf/verifier.c rejects a kfunc call
whose BTF id is not a FUNC:

    func = btf_type_by_id(btf, func_id);
    if (!func || !btf_type_is_func(func)) {
        verbose(env, "kernel btf_id %d is not a function\n", func_id);
        return -EINVAL;
    }

A request carries three kfunc-call BTF ids (a KOperation call id for the
bounded-memset provider, one for the terminal-effect provider, and the
read-only-cast kfunc).  They are resolved against *one* vmlinux, so every one
of them must be a FUNC in the vmlinux the request is packed against.  This
module parses the ids straight out of the request header -- at the offsets the
kernel itself pins with ``_Static_assert(offsetof(...))`` in
``cmd/ebpfos-upstream-jit-compiler.c`` -- and checks each against a vmlinux's
BTF, using the in-tree strict BTF reader (``tools/component-gen/whole_image``)
so the check needs no ``bpftool``.

Run it directly for the executable proof:

    python3 upstream_repro_kfunc_btf_identity.py <request.bin> <vmlinux>
    python3 upstream_repro_kfunc_btf_identity.py --symbols <vmlinux>

It exits non-zero and names every id that the target kernel will reject.
"""
from __future__ import annotations

import argparse
import pathlib
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]
                       / "tools/component-gen"))
import whole_image  # noqa: E402

# The request ABI, pinned by cmd/ebpfos-upstream-jit-compiler.c.  The offsets
# are the C struct offsets the kernel compiler asserts at build time; the
# compiler prints exactly these fields as EBPFOS_UPSTREAM_JIT_REQUEST_IDS.
REQUEST_MAGIC = b"EBPFJIT1"
REQUEST_VERSION = 7
SUPPORTED_REQUEST_VERSIONS = (6, REQUEST_VERSION)
REQUEST_BYTES = 2328
KFUNC_BTF_ID_OFFSET = 100              # offsetof(..., kfunc_btf_id)
OBJECT_BTF_ID_OFFSET = 104             # offsetof(..., object_btf_id)
TERMINAL_KOP_BTF_ID_OFFSET = 2164      # _Static_assert(...) == 2164
# bounded_memory_kop_count is pinned at 2304 and bounded_memory_kop_payload at
# 2312 by _Static_assert(offsetof(...)), so the btf_id field between them sits
# at 2308; verified against the packed header of the retained requests.
BOUNDED_MEMORY_KOP_BTF_ID_OFFSET = 2308

# A kfunc call names its callee by a FUNC BTF id.  bpf_rdonly_cast is the
# upstream kfunc; the two KOperation providers are the registered ->kfuncs in
# kernel/kernel/ebpfos/koperation.c.
KFUNC_SYMBOLS = {
    "kfunc_btf_id": "bpf_rdonly_cast",
    "bounded_memory_kop_btf_id": "bpf_ebpfos_kprog_bounded_memset",
    "terminal_kop_btf_id": "bpf_ebpfos_kprog_terminal_effect",
}


def request_identity(data: bytes) -> dict[str, int]:
    """The kfunc-call BTF ids the request asks its target kernel to resolve."""
    if len(data) < REQUEST_BYTES:
        raise ValueError("request shorter than its fixed header")
    if data[:8] != REQUEST_MAGIC:
        raise ValueError("not an upstream JIT request")
    version, header_bytes = struct.unpack_from("<II", data, 8)
    if version not in SUPPORTED_REQUEST_VERSIONS or header_bytes != REQUEST_BYTES:
        raise ValueError("unexpected request ABI version")
    return {field: struct.unpack_from("<I", data, offset)[0]
            for field, offset in (
                ("kfunc_btf_id", KFUNC_BTF_ID_OFFSET),
                ("object_btf_id", OBJECT_BTF_ID_OFFSET),
                ("terminal_kop_btf_id", TERMINAL_KOP_BTF_ID_OFFSET),
                ("bounded_memory_kop_btf_id",
                 BOUNDED_MEMORY_KOP_BTF_ID_OFFSET))}


def func_ids(vmlinux: pathlib.Path) -> dict[str, int]:
    """Every FUNC name -> BTF id in the image, i.e. what btf_type_is_func sees."""
    with whole_image.ElfImage(pathlib.Path(vmlinux), str(vmlinux)) as image:
        records, _ = whole_image.btf_records(image)
    return {record["name"]: record["id"]
            for record in records if record["kind"] == "FUNC"}


def audit(data: bytes, vmlinux: pathlib.Path) -> dict[str, object]:
    """Ids the target kernel will refuse, with the actual FUNC id per symbol."""
    advertised = request_identity(data)
    functions = func_ids(pathlib.Path(vmlinux))
    resolved = {field: functions.get(symbol)
                for field, symbol in KFUNC_SYMBOLS.items()}
    rejected = {field: advertised[field]
                for field, symbol in KFUNC_SYMBOLS.items()
                if resolved[field] != advertised[field]}
    return {"advertised": advertised, "func_ids": resolved,
            "rejected": rejected}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=pathlib.Path, nargs="?")
    parser.add_argument("vmlinux", type=pathlib.Path)
    parser.add_argument("--symbols", action="store_true",
                        help="print every kfunc FUNC id in the vmlinux and stop")
    args = parser.parse_args(argv)
    if args.symbols:
        functions = func_ids(args.vmlinux)
        for symbol in sorted(KFUNC_SYMBOLS.values()):
            print(f"{symbol} = {functions.get(symbol, 'absent')}")
        return 0
    if args.request is None:
        parser.error("request is required unless --symbols is given")
    result = audit(args.request.read_bytes(), args.vmlinux)
    advertised = result["advertised"]
    functions = result["func_ids"]
    for field, symbol in KFUNC_SYMBOLS.items():
        want = functions[field]
        have = advertised[field]
        mark = "ok" if want == have else "REJECTED"
        print(f"{field:<28} request={have:<7} FUNC({symbol})={want}  {mark}")
    rejected = result["rejected"]
    if rejected:
        print(f"REJECTED_IDS {rejected}")
        return 1
    print("KFUNC_BTF_IDENTITY_PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
