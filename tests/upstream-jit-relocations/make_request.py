#!/usr/bin/env python3
"""Build a minimal genuine upstream JIT request that exercises every relocation
kind the JIT now records: the prologue's arena base, a map immediate, a helper
call and a KOperation kfunc call. It is small on purpose -- its point is that the
relocation table comes from a real verifier/JIT run, not from a fixture."""
import argparse
import json
import pathlib
import struct

REQUEST_MAGIC = b"EBPFJIT1"
REQUEST_VERSION = 6
MAX_ARENAS = 8
MAX_KFUNC = 512
MAX_TERMINAL = 32
HEADER = struct.Struct("<8sIIII Q%dQ IIII %dI IIQ %dI IIQII" % (MAX_ARENAS, MAX_KFUNC, MAX_TERMINAL))
INSN = struct.Struct("<BBhi")

BPF_PSEUDO_MAP_FD = 1
BPF_PSEUDO_CALL = 1
BPF_PSEUDO_KOP_SIDECAR = 3
BPF_PSEUDO_KOP_CALL = 4
BOUNDED_MEMSET_PAYLOAD = 4096
# the arena user base the compiler service mmaps slot 1 at
ARENA_BASE = (1 << 44) + (1 << 25)
BPF_ADDR_SPACE_CAST = 1
BPF_FUNC_ktime_get_ns = 5


def insn(code, dst=0, src=0, off=0, imm=0):
    return INSN.pack(code, dst | src << 4, off, imm)


def sidecar(payload):
    """The payload the KOperation reads out of its sidecar instruction."""
    if payload & 0xf == 10 or (payload >> 20) >> 32:
        raise SystemExit("this payload does not fit the sidecar encoding")
    return insn(0xB7, payload & 0xf, BPF_PSEUDO_KOP_SIDECAR,
                (payload >> 4) & 0xffff, payload >> 20)


def program(object_btf_id, subprogram=False, subprograms=0, memset_btf_id=0,
            filler=0, arena_loads=0, arena_slot=1):
    body = [
        # r1 = arena map (slot 1); the compiler rewrites the immediate to the fd
        # the arena is the request's last entry, as create_arena_map() requires
        insn(0x18, 1, BPF_PSEUDO_MAP_FD, 0, arena_slot), insn(0, 0, 0, 0, 0),
        insn(0xBF, 1, 1, BPF_ADDR_SPACE_CAST, 1),   # r1 = arena pointer
        insn(0xBF, 7, 1, 0, 0),                     # r7 keeps it across calls
        insn(0x79, 6, 1, 0, 0),                     # r6 = *(u64 *)(r1 + 0)
        insn(0x85, 0, 0, 0, BPF_FUNC_ktime_get_ns), # a real helper call
        insn(0xB7, 1, 0, 0, 0),                     # r1 = 0
        insn(0xB7, 2, 0, 0, object_btf_id),         # r2 = the btf id to cast to
        insn(0x85, 0, BPF_PSEUDO_CALL, 0, -1),      # patched to the kfunc call
    ]
    memset_index = 0
    if memset_btf_id:
        # A KOperation call: the verifier sees its instantiated expansion, the
        # JIT emits the operation's own bytes, and a placement has to carry
        # those bytes. The extent is zero, so the emitted sequence runs without
        # touching a page this arena has not faulted in.
        body += [
            insn(0x18, 1, 0, 0, ARENA_BASE & 0xffffffff),
            insn(0, 0, 0, 0, ARENA_BASE >> 32),
            insn(0xB7, 2, 0, 0, 0),                 # r2 = fill byte
            insn(0xB7, 3, 0, 0, 0),                 # r3 = extent
            sidecar(BOUNDED_MEMSET_PAYLOAD),
        ]
        memset_index = len(body)
        body.append(insn(0x85, 0, BPF_PSEUDO_KOP_CALL, 0, memset_btf_id))
    if subprograms:
        # A forest the size of the canonical program's: main threads its value
        # through every subprogram, so each one is really called and each one
        # really returns.
        calls = []
        for index in range(subprograms):
            calls.append(insn(0xBF, 1, 0 if index else 6, 0, 0))  # r1 = value
            if arena_loads:
                calls.append(insn(0xBF, 2, 7, 0, 0))              # r2 = arena
            calls.append(insn(0x85, 0, BPF_PSEUDO_CALL, 0, 0))    # patched below
        calls.append(insn(0x95, 0, 0, 0, 0))                      # exit
        body += calls
        main_len = len(body)
        for index in range(subprograms):
            body += [insn(0xBF, 0, 1, 0, 0)]            # r0 = r1
            # Each load through the arena pointer this subprogram was handed
            # installs a fault fixup of its own, which a placement has to
            # rebuild where the load now lives. The compiler service never maps
            # this arena, so every one of them really faults and really lands in
            # its fixup -- which is the property under test.
            for load in range(arena_loads):
                body.append(insn(0x79, 3, 2, load * 8, 0))
            body += [insn(0xB7, 2, 0, 0, 0)]            # r2 = 0, so the work
            # below reads something this subprogram set: straight-line work, so
            # a subprogram is the size one of the canonical program's
            # components is rather than three instructions
            body += [insn(0x07, 2, 0, 0, 1) for _ in range(filler)]
            body += [
                insn(0x07, 0, 0, 0, 1),                 # r0 += 1
                insn(0x95, 0, 0, 0, 0),                 # exit
            ]
        # now that the layout is known, aim each call at its subprogram
        per_call = 3 if arena_loads else 2
        for index in range(subprograms):
            site = main_len - 1 - per_call * (subprograms - index)
            # r0 = r1, the arena loads, r2 = 0, the filler, r0 += 1, exit
            stride = 4 + filler + arena_loads
            target = main_len + stride * index
            call_site = site + per_call - 1
            body[call_site] = insn(0x85, 0, BPF_PSEUDO_CALL, 0,
                                   target - call_site - 1)
    elif subprogram:
        # a real bpf-to-bpf call, so the program is a forest and the placement
        # has to rebind a call between two functions that both moved
        body += [
            insn(0xBF, 1, 6, 0, 0),                 # r1 = r6
            # a pseudo-call's target is idx + imm + 1, so the subprogram that
            # follows the caller's exit is one instruction away
            insn(0x85, 0, BPF_PSEUDO_CALL, 0, 1),
            insn(0x95, 0, 0, 0, 0),                 # exit with its result
            insn(0xBF, 0, 1, 0, 0),                 # subprogram: r0 = r1
            insn(0x07, 0, 0, 0, 1),                 # r0 += 1
            insn(0x95, 0, 0, 0, 0),                 # exit
        ]
    else:
        # return what the arena held, so a placed run has something to say
        body += [
            insn(0xBF, 0, 6, 0, 0),                 # r0 = r6
            insn(0x07, 0, 0, 0, 1),                 # r0 += 1
            insn(0x95, 0, 0, 0, 0),                 # exit
        ]
    return b"".join(body), len(body), memset_index


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kfunc-btf-id", type=int, required=True)
    parser.add_argument("--object-btf-id", type=int, required=True)
    parser.add_argument("--arena-bytes", type=int, default=1 << 20)
    parser.add_argument("--output", required=True)
    parser.add_argument("--subprogram", action="store_true",
                        help="call a second function, so the program is split")
    parser.add_argument("--subprograms", type=int, default=0,
                        help="call this many functions, for a forest at scale")
    parser.add_argument("--arenas", type=int, default=1,
                        help="request this many arena entries; the last is the "
                             "BPF_ARENA and the program references it")
    parser.add_argument("--arena-loads", type=int, default=0,
                        help="arena loads per subprogram, each a fault fixup")
    parser.add_argument("--filler", type=int, default=0,
                        help="instructions of straight-line work per subprogram")
    parser.add_argument("--memset-btf-id", type=int, default=0,
                        help="call the bounded memset KOperation by this id")
    args = parser.parse_args()
    directory = pathlib.Path(args.output)
    directory.mkdir(parents=True)
    body, count, memset_index = program(args.object_btf_id, args.subprogram,
                                                      args.subprograms, args.memset_btf_id,
                                        args.filler, args.arena_loads,
                                        args.arenas)
    # locate the call the request asks to be rebound, instead of counting back
    # from the end and breaking whenever the tail changes
    kfunc_index = -1
    for index in range(count):
        code, _, _, immediate = INSN.unpack_from(body, index * 8)
        if code == 0x85 and immediate == -1:
            kfunc_index = index
            break
    if kfunc_index < 0:
        raise SystemExit("the program carries no kfunc relocation site")
    header = HEADER.pack(
        REQUEST_MAGIC, REQUEST_VERSION, HEADER.size, count, args.arenas,
        HEADER.size,
        *([args.arena_bytes] * args.arenas),
        *([0] * (MAX_ARENAS - args.arenas)),
        1, args.kfunc_btf_id, args.object_btf_id, 0,
        kfunc_index, *([0] * (MAX_KFUNC - 1)),
        0, 0, 0,
        *([0] * MAX_TERMINAL),
        1 if args.memset_btf_id else 0, args.memset_btf_id,
        BOUNDED_MEMSET_PAYLOAD if args.memset_btf_id else 0,
        memset_index, 0)
    (directory / "upstream-jit-request.bin").write_bytes(header + body)
    (directory / "upstream-jit-request.manifest.json").write_text(json.dumps({
        "artifact_kind": "ebpfos-upstream-jit-request",
        "format_version": 6,
        "inputs": {},
        "root": {"instructions": count, "component_layout": [],
                 "compiler_call_relocations": []},
        "scope": "minimal relocation-coverage request",
    }, indent=1) + "\n")
    print("UPSTREAM_JIT_RELOCATION_REQUEST_PASS instructions=%d kfunc_index=%d "
          "arena_bytes=%d arenas=%d subprogram=%d subprograms=%d "
          "memset_index=%d"
          % (count, kfunc_index, args.arena_bytes, args.arenas,
             int(args.subprogram), args.subprograms, memset_index))


if __name__ == "__main__":
    main()
