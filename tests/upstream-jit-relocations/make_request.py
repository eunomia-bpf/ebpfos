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
BPF_ADDR_SPACE_CAST = 1
BPF_FUNC_ktime_get_ns = 5


def insn(code, dst=0, src=0, off=0, imm=0):
    return INSN.pack(code, dst | src << 4, off, imm)


def program(object_btf_id, subprogram=False, subprograms=0):
    body = [
        # r1 = arena map (slot 1); the compiler rewrites the immediate to the fd
        insn(0x18, 1, BPF_PSEUDO_MAP_FD, 0, 1), insn(0, 0, 0, 0, 0),
        insn(0xBF, 1, 1, BPF_ADDR_SPACE_CAST, 1),   # r1 = arena pointer
        insn(0x79, 6, 1, 0, 0),                     # r6 = *(u64 *)(r1 + 0)
        insn(0x85, 0, 0, 0, BPF_FUNC_ktime_get_ns), # a real helper call
        insn(0xB7, 1, 0, 0, 0),                     # r1 = 0
        insn(0xB7, 2, 0, 0, object_btf_id),         # r2 = the btf id to cast to
        insn(0x85, 0, BPF_PSEUDO_CALL, 0, -1),      # patched to the kfunc call
    ]
    if subprograms:
        # A forest the size of the canonical program's: main threads its value
        # through every subprogram, so each one is really called and each one
        # really returns.
        calls = []
        for index in range(subprograms):
            calls.append(insn(0xBF, 1, 0 if index else 6, 0, 0))  # r1 = value
            calls.append(insn(0x85, 0, BPF_PSEUDO_CALL, 0, 0))    # patched below
        calls.append(insn(0x95, 0, 0, 0, 0))                      # exit
        body += calls
        main_len = len(body)
        for index in range(subprograms):
            body += [
                insn(0xBF, 0, 1, 0, 0),                 # r0 = r1
                insn(0x07, 0, 0, 0, 1),                 # r0 += 1
                insn(0x95, 0, 0, 0, 0),                 # exit
            ]
        # now that the layout is known, aim each call at its subprogram
        for index in range(subprograms):
            site = main_len - 1 - 2 * (subprograms - index)
            target = main_len + 3 * index
            body[site + 1] = insn(0x85, 0, BPF_PSEUDO_CALL, 0,
                                  target - (site + 1) - 1)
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
    return b"".join(body), len(body)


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
    args = parser.parse_args()
    directory = pathlib.Path(args.output)
    directory.mkdir(parents=True)
    body, count = program(args.object_btf_id, args.subprogram,
                          args.subprograms)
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
        REQUEST_MAGIC, REQUEST_VERSION, HEADER.size, count, 1,
        HEADER.size, args.arena_bytes, *([0] * (MAX_ARENAS - 1)),
        1, args.kfunc_btf_id, args.object_btf_id, 0,
        kfunc_index, *([0] * (MAX_KFUNC - 1)),
        0, 0, 0,
        *([0] * MAX_TERMINAL),
        0, 0, 0, 0, 0)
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
          "arena_bytes=%d subprogram=%d subprograms=%d"
          % (count, kfunc_index, args.arena_bytes, int(args.subprogram),
             args.subprograms))


if __name__ == "__main__":
    main()
