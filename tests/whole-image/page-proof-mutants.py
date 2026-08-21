#!/usr/bin/env python3
"""Fail-closed mutants for the exact executable-page proof batch."""

from __future__ import annotations

import argparse
import copy
import pathlib
import struct
import sys


def expect_reject(pages, fragments, programs, semantic, semantic_sha, encodings,
                  label, vmlinux=None):
    try:
        page_tool.validate_batch(pages, fragments, programs, semantic,
                                 semantic_sha, encodings, vmlinux)
    except page_tool.PageError:
        print(f"WHOLE_IMAGE_PAGE_MUTANT_PASS mutant={label}")
        return
    raise SystemExit(f"mutant unexpectedly passed: {label}")


def page(address: int, lifted: int, program_id: str) -> dict:
    identity = whole_image.stable_id("koperation-page-v2", "vmlinux", address,
                                     page_tool.PAGE_SIZE)
    return {
        "address": address,
        "executable_bytes": page_tool.PAGE_SIZE,
        "executable_extents": [{
            "address": address,
            "native_bytes_sha256": "sha256:" + "0" * 64,
            "section": ".text",
            "size": page_tool.PAGE_SIZE,
        }],
        "execution_proof_complete": False,
        "id": identity,
        "lifted_bytes": lifted,
        "program_ids": [program_id],
        "size": page_tool.PAGE_SIZE,
        "status": "required-unproved",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", required=True)
    parser.add_argument("--semantics", required=True)
    parser.add_argument("--tool", required=True)
    parser.add_argument("--vmlinux", required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(pathlib.Path(args.tool).resolve().parent))
    global page_tool, whole_image
    import whole_image  # type: ignore
    import whole_image_pages as page_tool  # type: ignore

    batch = pathlib.Path(args.batch)
    semantic_path = pathlib.Path(args.semantics)
    semantic, encodings = page_tool.semantics(semantic_path)
    semantic_sha = whole_image.sha256_file(semantic_path)
    pages = list(whole_image.lines(batch / "page-obligations.ndjson"))
    fragments = list(whole_image.lines(batch / "fragment-proofs.ndjson"))
    programs = list(whole_image.lines(batch / "proof-programs.ndjson"))
    program_by_id = {program["id"]: program for program in programs}
    selected = next(fragment for fragment in fragments if fragment["native_size"] >= 2)
    selected_index = fragments.index(selected)
    selected_program = program_by_id[selected["program_id"]]

    page_tool.validate_batch(pages, fragments, programs, semantic, semantic_sha,
                             encodings, pathlib.Path(args.vmlinux))
    exact_pages = [copy.deepcopy(next(page for page in pages if page["id"] == identity))
                   for identity in selected["page_ids"]]
    for exact_page in exact_pages:
        exact_page["lifted_bytes"] = sum(
            extent["size"] for extent in selected["page_extents"]
            if extent["page_id"] == exact_page["id"])
        exact_page["program_ids"] = [selected_program["id"]]
    page_tool.validate_batch(exact_pages, [selected], [selected_program], semantic,
                             semantic_sha, encodings)

    drift = copy.deepcopy(selected)
    drift["native_bytes_sha256"] = "sha256:" + "f" * 64
    drift_fragments = list(fragments)
    drift_fragments[selected_index] = drift
    expect_reject(pages, drift_fragments, programs, semantic, semantic_sha,
                  encodings, "native-drift", pathlib.Path(args.vmlinux))
    stale = copy.deepcopy(selected)
    stale["proof_program_sha256"] = "sha256:" + "e" * 64
    expect_reject(exact_pages, [stale], [selected_program], semantic, semantic_sha,
                  encodings, "stale-program")
    noncanonical_program = copy.deepcopy(selected_program)
    noncanonical_program["insns"][8]["imm"] ^= 1
    raw = b"".join(struct.pack(
        "<BBhi", insn["code"], insn["dst_reg"] | insn["src_reg"] << 4,
        insn["off"], insn["imm"]) for insn in noncanonical_program["insns"])
    noncanonical_program["insns_sha256"] = whole_image.sha256_bytes(raw)
    noncanonical_program["id"] = whole_image.stable_id(
        "x86-ebpf-program-v2", semantic_sha, raw.hex())
    expect_reject(exact_pages, [selected], [noncanonical_program], semantic,
                  semantic_sha, encodings, "noncanonical-program")
    stale = copy.deepcopy(selected)
    stale["semantic_artifact_sha256"] = "sha256:" + "d" * 64
    expect_reject(exact_pages, [stale], [selected_program], semantic, semantic_sha,
                  encodings, "stale-semantic")
    stale = copy.deepcopy(selected)
    stale["basic_block_id"] = "sha256:" + "c" * 64
    expect_reject(exact_pages, [stale], [selected_program], semantic, semantic_sha,
                  encodings, "stale-fragment")

    size = selected["native_size"]
    first = size // 2
    base = 0xFFFFFFFF90000000
    synthetic_pages = [page(base, first, selected_program["id"]),
                       page(base + page_tool.PAGE_SIZE, size - first,
                            selected_program["id"])]
    crossing = copy.deepcopy(selected)
    crossing["native_address"] = base + page_tool.PAGE_SIZE - first
    crossing["page_extents"] = [
        {"address": crossing["native_address"],
         "native_bytes_sha256": "sha256:" + "1" * 64,
         "page_id": synthetic_pages[0]["id"], "size": first},
        {"address": base + page_tool.PAGE_SIZE,
         "native_bytes_sha256": "sha256:" + "2" * 64,
         "page_id": synthetic_pages[1]["id"], "size": size - first},
    ]
    crossing["page_ids"] = [value["id"] for value in synthetic_pages]
    page_tool.validate_batch(synthetic_pages, [crossing], [selected_program], semantic,
                             semantic_sha, encodings)
    for label, delta in (("gap", 1), ("overlap", -1)):
        mutant = copy.deepcopy(crossing)
        mutant["page_extents"][1]["address"] += delta
        expect_reject(synthetic_pages, [mutant], [selected_program], semantic,
                      semantic_sha, encodings, label)
    mutant = copy.deepcopy(crossing)
    mutant["page_extents"][0]["size"] += 1
    expect_reject(synthetic_pages, [mutant], [selected_program], semantic,
                  semantic_sha, encodings, "cross-page-loss")
    expect_reject(pages[:-1], fragments, programs, semantic, semantic_sha,
                  encodings, "missing-page", pathlib.Path(args.vmlinux))
    print("WHOLE_IMAGE_PAGE_MUTANTS_PASS mutants=gap,overlap,cross-page-loss,"
          "missing-page,stale-program,noncanonical-program,stale-semantic,"
          "stale-fragment,native-drift")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
