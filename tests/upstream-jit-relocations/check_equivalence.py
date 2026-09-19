#!/usr/bin/env python3
"""Compare a placed artifact against the kernel's own JIT output at that address.

Two compiles of one request in one boot differ only in where the code landed:
the helpers, the arena and the percpu base are the same addresses for both, and
every displacement differs by exactly the move. So placing the first artifact at
the second's address, rebinding each operand to the value the second compile
itself recorded, must reproduce the second artifact's bytes exactly. Anything
else means the placement is not what the emitter would have written.
"""
import argparse
import hashlib
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))
import upstream_jit_artifact as artifact
import upstream_jit_segment as segment


def load(path, request, kernel):
    data = path.read_bytes()
    digest = lambda name: hashlib.sha256((kernel / name).read_bytes()).hexdigest()
    return artifact.read_artifact(
        data, request, artifact_sha256=hashlib.sha256(data).hexdigest(),
        verifier_source_sha256=digest("kernel/bpf/verifier.c"),
        jit_source_sha256=digest("arch/x86/net/bpf_jit_comp.c"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--result", required=True)
    parser.add_argument("--request", required=True)
    parser.add_argument("--kernel", required=True)
    args = parser.parse_args()
    result = pathlib.Path(args.result)
    request = pathlib.Path(args.request).read_bytes()
    kernel = pathlib.Path(args.kernel)
    first = load(result / "artifact-1.bin", request, kernel)
    second = load(result / "artifact-2.bin", request, kernel)

    if len(first.functions) != len(second.functions):
        raise SystemExit("the two compiles disagree on function count")
    origin_first = min(f.address for f in first.functions)
    origin_second = min(f.address for f in second.functions)
    if origin_first == origin_second:
        raise SystemExit("both compiles landed at the same address; "
                         "the comparison would prove nothing")
    # Bind each operand to what the second compile resolved for the same site.
    # Per-compile values differ legitimately -- each load creates its own arena,
    # so its kernel base is not the first compile's -- and the equivalence is
    # about the bytes the emitter writes once the targets are the same.
    key = lambda reloc: (reloc.kind, reloc.function_index, reloc.offset,
                         reloc.insn_index)
    second_by_site = {key(reloc): reloc for reloc in second.relocations}
    symbols, values = {}, {}
    for reloc in first.relocations:
        match = second_by_site.get(key(reloc))
        if match is None:
            raise SystemExit("the two compiles disagree on relocation sites: %s"
                             % (key(reloc),))
        if reloc.symbol:
            if reloc.symbol != match.symbol:
                raise SystemExit("the same site named different symbols")
            symbols[reloc.symbol] = match.value
        else:
            values[reloc.value] = match.value
    placed = segment.placement(first, image_base=origin_second,
                               bindings=values, symbols=symbols,
                               fault_table_sink=True)
    record = placed["record"]
    expected = segment.build(second.functions, second.functions[0].address)
    if placed["bytes"] != expected["bytes"]:
        differences = [index for index, (left, right)
                       in enumerate(zip(placed["bytes"], expected["bytes"]))
                       if left != right]
        raise SystemExit(
            "placed bytes differ from the kernel's own output at %d offsets: %s"
            % (len(differences), differences[:16]))
    faults = [entry["faulting_address"] for entry in record["exception_table"]]
    expected_faults = [
        second.functions[e.function_index].address + e.insn_offset
        for e in second.exceptions]
    if faults != expected_faults:
        raise SystemExit("carried fixups do not land where the second compile's "
                         "own fixups are: %s vs %s" % (faults, expected_faults))
    print("EBPFOS_JIT_PLACEMENT_EQUIVALENCE_PASS moved=%#x bytes=%d "
          "relocations=%d symbols=%d fixups=%d entry_capable=%s"
          % (origin_second - origin_first, len(placed["bytes"]),
             record["relocation_table"]["relocations"], len(symbols),
             len(faults), record["entry_capable"]))


if __name__ == "__main__":
    main()
