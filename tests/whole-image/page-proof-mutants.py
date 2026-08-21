#!/usr/bin/env python3
"""Fail-closed mutants for the exact executable-page proof batch."""

from __future__ import annotations

import argparse
import copy
import pathlib
import struct
import sys


def expect_reject(pages, fragments, programs, instances, semantic, semantic_sha,
                  label, vmlinux=None):
    try:
        page_tool.validate_batch(pages, fragments, programs, instances, semantic,
                                 semantic_sha, vmlinux)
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
    semantic = page_tool.semantics(semantic_path)
    semantic_sha = whole_image.sha256_file(semantic_path)
    pages = list(whole_image.lines(batch / "page-obligations.ndjson"))
    fragments = list(whole_image.lines(batch / "fragment-proofs.ndjson"))
    programs = list(whole_image.lines(batch / "proof-programs.ndjson"))
    instances = list(whole_image.lines(batch / "semantic-instances.ndjson"))
    program_by_id = {program["id"]: program for program in programs}
    instance_by_id = {instance["id"]: instance for instance in instances}
    selected = next(fragment for fragment in fragments
                    if any(instance_by_id[step["instance_id"]]["family"] ==
                           "x86.mov-gpr" for step in fragment["semantic_steps"]))
    selected_index = fragments.index(selected)
    selected_instances = sorted({
        instance_by_id[step["instance_id"]]["id"]:
        instance_by_id[step["instance_id"]]
        for step in selected["semantic_steps"]
    }.values(), key=lambda item: item["id"])
    selected_programs = sorted({
        program_by_id[instance["program_id"]]["id"]:
        program_by_id[instance["program_id"]]
        for instance in selected_instances
    }.values(), key=lambda item: item["id"])
    page_tool.validate_batch(pages, fragments, programs, instances, semantic,
                             semantic_sha, pathlib.Path(args.vmlinux))
    exact_pages = [copy.deepcopy(next(page for page in pages if page["id"] == identity))
                   for identity in selected["page_ids"]]
    for exact_page in exact_pages:
        exact_page["lifted_bytes"] = sum(
            extent["size"] for extent in selected["page_extents"]
            if extent["page_id"] == exact_page["id"])
        exact_page["program_ids"] = [program["id"] for program in selected_programs]
    page_tool.validate_batch(exact_pages, [selected], selected_programs,
                             selected_instances, semantic, semantic_sha)

    drift = copy.deepcopy(selected)
    drift["native_bytes_sha256"] = "sha256:" + "f" * 64
    drift_fragments = list(fragments)
    drift_fragments[selected_index] = drift
    expect_reject(pages, drift_fragments, programs, instances, semantic,
                  semantic_sha, "native-drift", pathlib.Path(args.vmlinux))
    stale = copy.deepcopy(selected)
    stale["semantic_steps"][0]["instance_id"] = "sha256:" + "e" * 64
    expect_reject(exact_pages, [stale], selected_programs, selected_instances,
                  semantic, semantic_sha, "stale-program")
    selected_program = selected_programs[0]
    noncanonical_program = copy.deepcopy(selected_program)
    noncanonical_program["insns"][8]["imm"] ^= 1
    raw = b"".join(struct.pack(
        "<BBhi", insn["code"], insn["dst_reg"] | insn["src_reg"] << 4,
        insn["off"], insn["imm"]) for insn in noncanonical_program["insns"])
    noncanonical_program["insns_sha256"] = whole_image.sha256_bytes(raw)
    mutant_programs = [noncanonical_program if value["id"] == selected_program["id"]
                       else value for value in selected_programs]
    if ({instance["program_id"] for instance in selected_instances} !=
            {program["id"] for program in mutant_programs}
            or noncanonical_program["id"] != selected_program["id"]):
        raise SystemExit("noncanonical-program mutant broke referential integrity")
    expect_reject(exact_pages, [selected], mutant_programs,
                  selected_instances, semantic, semantic_sha,
                  "noncanonical-program")
    stale = copy.deepcopy(selected)
    stale["semantic_artifact_sha256"] = "sha256:" + "d" * 64
    expect_reject(exact_pages, [stale], selected_programs, selected_instances,
                  semantic, semantic_sha, "stale-semantic")
    stale = copy.deepcopy(selected)
    stale["basic_block_id"] = "sha256:" + "c" * 64
    expect_reject(exact_pages, [stale], selected_programs, selected_instances,
                  semantic, semantic_sha, "stale-fragment")
    stale_instance = copy.deepcopy(selected_instances[0])
    stale_instance["transition"]["rip_advance"] += 1
    mutant_instances = [stale_instance if value["id"] == stale_instance["id"] else value
                        for value in selected_instances]
    expect_reject(exact_pages, [selected], selected_programs, mutant_instances,
                  semantic, semantic_sha, "stale-instance")

    size = selected["native_size"]
    first = size // 2
    base = 0xFFFFFFFF90000000
    synthetic_pages = [page(base, first, selected_programs[0]["id"]),
                       page(base + page_tool.PAGE_SIZE, size - first,
                            selected_programs[0]["id"])]
    for synthetic_page in synthetic_pages:
        synthetic_page["program_ids"] = [program["id"] for program in selected_programs]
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
    crossing["id"] = whole_image.stable_id(
        "x86-ebpf-fragment-v4", crossing["basic_block_id"],
        crossing["native_address"], crossing["native_size"],
        whole_image.canonical_bytes(crossing["semantic_steps"]).hex(), semantic_sha)
    page_tool.validate_batch(synthetic_pages, [crossing], selected_programs,
                             selected_instances, semantic, semantic_sha)
    for label, delta in (("gap", 1), ("overlap", -1)):
        mutant = copy.deepcopy(crossing)
        mutant["page_extents"][1]["address"] += delta
        expect_reject(synthetic_pages, [mutant], selected_programs,
                      selected_instances, semantic, semantic_sha, label)
    mutant = copy.deepcopy(crossing)
    mutant["page_extents"][0]["size"] += 1
    expect_reject(synthetic_pages, [mutant], selected_programs,
                  selected_instances, semantic, semantic_sha, "cross-page-loss")
    expect_reject(pages[:-1], fragments, programs, instances, semantic,
                  semantic_sha, "missing-page", pathlib.Path(args.vmlinux))
    print("WHOLE_IMAGE_PAGE_MUTANTS_PASS mutants=gap,overlap,cross-page-loss,"
          "missing-page,stale-program,noncanonical-program,stale-semantic,"
          "stale-fragment,stale-instance,native-drift")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
