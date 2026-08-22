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


def fragment_subset(fragment, pages, program_by_id, instance_by_id):
    subset_instances = sorted({
        instance_by_id[step["instance_id"]]["id"]:
        instance_by_id[step["instance_id"]]
        for step in fragment["semantic_steps"]
    }.values(), key=lambda item: item["id"])
    subset_programs = sorted({
        program_by_id[instance["program_id"]]["id"]:
        program_by_id[instance["program_id"]]
        for instance in subset_instances
    }.values(), key=lambda item: item["id"])
    subset_pages = [copy.deepcopy(next(
        page for page in pages if page["id"] == identity))
        for identity in fragment["page_ids"]]
    for record in subset_pages:
        record["lifted_bytes"] = sum(
            extent["size"] for extent in fragment["page_extents"]
            if extent["page_id"] == record["id"])
        record["program_ids"] = [program["id"] for program in subset_programs]
    return subset_pages, subset_programs, subset_instances


def replace_instance(fragment, old_id, replacement):
    result = copy.deepcopy(fragment)
    for step in result["semantic_steps"]:
        if step["instance_id"] == old_id:
            step["instance_id"] = replacement["id"]
    result["id"] = whole_image.stable_id(
        "x86-ebpf-fragment-v4", result["basic_block_id"],
        result["native_address"], result["native_size"],
        whole_image.canonical_bytes(result["semantic_steps"]).hex(),
        result["semantic_artifact_sha256"])
    return result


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
    exact_pages, selected_programs, selected_instances = fragment_subset(
        selected, pages, program_by_id, instance_by_id)
    page_tool.validate_batch(pages, fragments, programs, instances, semantic,
                             semantic_sha, pathlib.Path(args.vmlinux))
    page_tool.validate_batch(exact_pages, [selected], selected_programs,
                             selected_instances, semantic, semantic_sha)

    immediate_instances = [item for item in instances
                           if item["family"] == "x86.mov-immediate-gpr"]
    immediate_program_ids = {item["program_id"] for item in immediate_instances}
    if (not immediate_instances
            or len(immediate_instances) < 10 * len(immediate_program_ids)):
        raise SystemExit("staged-immediate proof programs were not substantially deduplicated")
    immediate_fragment = next(fragment for fragment in fragments if any(
        instance_by_id[step["instance_id"]]["family"] == "x86.mov-immediate-gpr"
        and instance_by_id[step["instance_id"]]["transition"]["operations"][0]
        ["encoded_width"] == 32
        and instance_by_id[step["instance_id"]]["transition"]["operations"][0]
        ["extension"] == "zero"
        for step in fragment["semantic_steps"]))
    immediate_pages, immediate_programs, immediate_subset = fragment_subset(
        immediate_fragment, pages, program_by_id, instance_by_id)
    immediate = next(item for item in immediate_subset
                     if item["family"] == "x86.mov-immediate-gpr"
                     and item["transition"]["operations"][0]["encoded_width"] == 32
                     and item["transition"]["operations"][0]["extension"] == "zero")
    page_tool.validate_batch(immediate_pages, [immediate_fragment], immediate_programs,
                             immediate_subset, semantic, semantic_sha)

    duplicate = copy.deepcopy(next(item for item in semantic["families"]
                                   if item["id"] == "x86.mov-immediate-gpr"))
    duplicate["id"] = "x86.mov-immediate-ambiguous-mutant"
    try:
        page_tool.decode_instruction(bytes.fromhex(immediate["native"]),
                                     [*semantic["families"], duplicate])
    except page_tool.PageError:
        print("WHOLE_IMAGE_PAGE_MUTANT_PASS mutant=decoder-ambiguity")
    else:
        raise SystemExit("ambiguous immediate decoder unexpectedly passed")

    def mutated_instance(label, original, fragment, subset_pages,
                         subset_programs, subset_instances, change):
        mutant = copy.deepcopy(original)
        old_id = mutant["id"]
        change(mutant)
        mutant_fragment = replace_instance(fragment, old_id, mutant)
        mutant_instances = [mutant if item["id"] == old_id else item
                            for item in subset_instances]
        if mutant["id"] != old_id:
            mutant_instances = [item for item in mutant_instances if item["id"] != old_id]
            if mutant not in mutant_instances:
                mutant_instances.append(mutant)
            mutant_instances.sort(key=lambda item: item["id"])
        mutant_programs = {item["id"]: item for item in subset_programs}
        for item in mutant_instances:
            mutant_programs.setdefault(item["program_id"], program_by_id[item["program_id"]])
        program_values = sorted(mutant_programs.values(), key=lambda item: item["id"])
        mutant_pages = copy.deepcopy(subset_pages)
        for record in mutant_pages:
            record["program_ids"] = sorted({
                item["program_id"] for item in mutant_instances
            })
        expect_reject(mutant_pages, [mutant_fragment], program_values,
                      mutant_instances, semantic, semantic_sha, label)

    def mutate_immediate(label, change):
        mutated_instance(label, immediate, immediate_fragment, immediate_pages,
                         immediate_programs, immediate_subset, change)

    mutate_immediate("binding-drift", lambda item: item.update(
        binding_sha256="sha256:" + "b" * 64))

    def operand_drift(item):
        operation = item["transition"]["operations"][0]
        operation["encoded_value"] ^= 1
        raw = bytes.fromhex(item["native"])
        item["id"] = whole_image.stable_id(
            "x86-semantic-instance-v1", semantic_sha, item["family"], raw.hex(),
            whole_image.canonical_bytes(item["transition"]).hex())
        item["binding_sha256"] = page_tool.instance_binding(
            item["family"], raw, item["transition"], item["program_id"], semantic_sha)

    mutate_immediate("operand-without-raw", operand_drift)

    def raw_drift(item):
        raw = bytearray.fromhex(item["native"])
        raw[-1] ^= 1
        item["native"] = raw.hex()
        item["native_sha256"] = whole_image.sha256_bytes(bytes(raw))
        item["id"] = whole_image.stable_id(
            "x86-semantic-instance-v1", semantic_sha, item["family"], item["native"],
            whole_image.canonical_bytes(item["transition"]).hex())
        item["binding_sha256"] = page_tool.instance_binding(
            item["family"], bytes(raw), item["transition"], item["program_id"], semantic_sha)

    mutate_immediate("raw-without-operand", raw_drift)

    def width_drift(item):
        operation = item["transition"]["operations"][0]
        operation.update(extension="sign", width=64, encoded_width=32)
        program = page_tool.proof_program(item["transition"],
                                          semantic["semantic_engine"], semantic_sha)
        program_by_id[program["id"]] = program
        item["program_id"] = program["id"]
        raw = bytes.fromhex(item["native"])
        item["id"] = whole_image.stable_id(
            "x86-semantic-instance-v1", semantic_sha, item["family"], raw.hex(),
            whole_image.canonical_bytes(item["transition"]).hex())
        item["binding_sha256"] = page_tool.instance_binding(
            item["family"], raw, item["transition"], item["program_id"], semantic_sha)

    mutate_immediate("extension-width-drift", width_drift)

    immediate_program = program_by_id[immediate["program_id"]]
    alternate = next(item for item in programs
                     if item["id"] != immediate["program_id"]
                     and item["advance"] == immediate_program["advance"])
    program_by_id[alternate["id"]] = alternate

    def program_drift(item):
        item["program_id"] = alternate["id"]
        item["binding_sha256"] = page_tool.instance_binding(
            item["family"], bytes.fromhex(item["native"]), item["transition"],
            item["program_id"], semantic_sha)

    mutate_immediate("proof-program-id-drift", program_drift)

    noncanonical_immediate = copy.deepcopy(immediate_program)
    operand_load = next(insn for insn in noncanonical_immediate["insns"]
                        if insn["code"] == 0x79 and insn["off"] == 208)
    operand_load["off"] -= 8
    raw = b"".join(struct.pack(
        "<BBhi", insn["code"], insn["dst_reg"] | insn["src_reg"] << 4,
        insn["off"], insn["imm"]) for insn in noncanonical_immediate["insns"])
    noncanonical_immediate["insns_sha256"] = whole_image.sha256_bytes(raw)
    immediate_mutant_programs = [
        noncanonical_immediate if item["id"] == immediate_program["id"] else item
        for item in immediate_programs
    ]
    if (noncanonical_immediate["id"] != immediate_program["id"]
            or immediate["program_id"] not in {
                item["id"] for item in immediate_mutant_programs
            }):
        raise SystemExit("immediate canonical-lowering mutant broke references")
    expect_reject(immediate_pages, [immediate_fragment], immediate_mutant_programs,
                  immediate_subset, semantic, semantic_sha,
                  "immediate-canonical-lowering")

    lea_fragment = next(fragment for fragment in fragments if any(
        instance_by_id[step["instance_id"]]["family"] == "x86.lea-gpr"
        and instance_by_id[step["instance_id"]]["transition"]["operations"][0]
        ["has_base"]
        and instance_by_id[step["instance_id"]]["transition"]["operations"][0]
        ["has_index"]
        for step in fragment["semantic_steps"]))
    lea_pages, lea_programs, lea_instances = fragment_subset(
        lea_fragment, pages, program_by_id, instance_by_id)
    lea = next(item for item in lea_instances if item["family"] == "x86.lea-gpr"
               and item["transition"]["operations"][0]["has_base"]
               and item["transition"]["operations"][0]["has_index"])
    lea_family = next(item for item in semantic["families"] if item["id"] == "x86.lea-gpr")
    duplicate_lea = copy.deepcopy(lea_family)
    duplicate_lea["id"] = "x86.lea-ambiguous-mutant"
    try:
        page_tool.decode_instruction(bytes.fromhex(lea["native"]),
                                     [*semantic["families"], duplicate_lea])
    except page_tool.PageError:
        print("WHOLE_IMAGE_PAGE_MUTANT_PASS mutant=lea-decoder-ambiguity")
    else:
        raise SystemExit("ambiguous LEA decoder unexpectedly passed")

    def mutate_lea(label, change):
        mutated_instance(label, lea, lea_fragment, lea_pages,
                         lea_programs, lea_instances, change)

    def lea_rebind(item):
        raw = bytes.fromhex(item["native"])
        item["id"] = whole_image.stable_id(
            "x86-semantic-instance-v1", semantic_sha, item["family"], raw.hex(),
            whole_image.canonical_bytes(item["transition"]).hex())
        item["binding_sha256"] = page_tool.instance_binding(
            item["family"], raw, item["transition"], item["program_id"], semantic_sha)

    def lea_displacement_drift(item):
        item["transition"]["operations"][0]["displacement"] ^= 1
        lea_rebind(item)

    mutate_lea("lea-displacement-without-raw", lea_displacement_drift)

    def lea_shape_drift(item):
        item["transition"]["operations"][0].update(
            has_index=False, index=0, scale_log2=0)
        lea_rebind(item)

    mutate_lea("lea-shape-without-raw", lea_shape_drift)

    def lea_raw_drift(item):
        raw = bytearray.fromhex(item["native"])
        raw[-1] ^= 1
        item["native"] = raw.hex()
        item["native_sha256"] = whole_image.sha256_bytes(bytes(raw))
        lea_rebind(item)

    mutate_lea("lea-raw-without-semantics", lea_raw_drift)
    lea_program = program_by_id[lea["program_id"]]
    lea_alternate = next(item for item in programs
                         if item["id"] != lea_program["id"]
                         and item["advance"] == lea_program["advance"])

    def lea_program_drift(item):
        item["program_id"] = lea_alternate["id"]
        lea_rebind(item)

    mutate_lea("lea-proof-program-id-drift", lea_program_drift)
    noncanonical_lea = copy.deepcopy(lea_program)
    shape_offset = next(field["offset"] for field in semantic["semantic_engine"][
        "state_layout"] if field["name"] == "operand_shape_u64")
    shape_load = next(insn for insn in noncanonical_lea["insns"]
                      if insn["code"] == 0x79 and insn["off"] == shape_offset)
    shape_load["off"] -= 8
    raw = b"".join(struct.pack(
        "<BBhi", insn["code"], insn["dst_reg"] | insn["src_reg"] << 4,
        insn["off"], insn["imm"]) for insn in noncanonical_lea["insns"])
    noncanonical_lea["insns_sha256"] = whole_image.sha256_bytes(raw)
    lea_mutant_programs = [
        noncanonical_lea if item["id"] == lea_program["id"] else item
        for item in lea_programs
    ]
    if (noncanonical_lea["id"] != lea_program["id"]
            or lea["program_id"] not in {item["id"] for item in lea_mutant_programs}):
        raise SystemExit("LEA canonical-lowering mutant broke references")
    expect_reject(lea_pages, [lea_fragment], lea_mutant_programs,
                  lea_instances, semantic, semantic_sha, "lea-canonical-lowering")

    memory_fragment = next(fragment for fragment in fragments if any(
        instance_by_id[step["instance_id"]]["family"].startswith(
            "x86.mov-memory-")
        and instance_by_id[step["instance_id"]]["transition"]["operations"][0]
        ["displacement"] != 0
        for step in fragment["semantic_steps"]))
    memory_pages, memory_programs, memory_instances = fragment_subset(
        memory_fragment, pages, program_by_id, instance_by_id)
    memory = next(item for item in memory_instances
                  if item["family"].startswith("x86.mov-memory-")
                  and item["transition"]["operations"][0]["displacement"] != 0)
    memory_family = next(item for item in semantic["families"]
                         if item["id"] == memory["family"])
    duplicate_memory = copy.deepcopy(memory_family)
    duplicate_memory["id"] = "x86.mov-memory-ambiguous-mutant"
    try:
        page_tool.decode_instruction(bytes.fromhex(memory["native"]),
                                     [*semantic["families"], duplicate_memory])
    except page_tool.PageError:
        print("WHOLE_IMAGE_PAGE_MUTANT_PASS mutant=memory-decoder-ambiguity")
    else:
        raise SystemExit("ambiguous MOV memory decoder unexpectedly passed")

    def mutate_memory(label, change):
        mutated_instance(label, memory, memory_fragment, memory_pages,
                         memory_programs, memory_instances, change)

    def memory_rebind(item):
        raw = bytes.fromhex(item["native"])
        item["id"] = whole_image.stable_id(
            "x86-semantic-instance-v1", semantic_sha, item["family"], raw.hex(),
            whole_image.canonical_bytes(item["transition"]).hex())
        item["binding_sha256"] = page_tool.instance_binding(
            item["family"], raw, item["transition"], item["program_id"],
            semantic_sha)

    def memory_displacement_drift(item):
        item["transition"]["operations"][0]["displacement"] ^= 1
        memory_rebind(item)

    mutate_memory("memory-displacement-without-raw", memory_displacement_drift)

    def memory_width_drift(item):
        operation = item["transition"]["operations"][0]
        operation["width"] = 32 if operation["width"] == 64 else 64
        memory_rebind(item)

    mutate_memory("memory-width-without-raw", memory_width_drift)

    def memory_direction_drift(item):
        operation = item["transition"]["operations"][0]
        operation["direction"] = "store" if operation["direction"] == "load" \
            else "load"
        memory_rebind(item)

    mutate_memory("memory-direction-without-raw", memory_direction_drift)

    def memory_raw_drift(item):
        raw = bytearray.fromhex(item["native"])
        raw[-1] ^= 1
        item["native"] = raw.hex()
        item["native_sha256"] = whole_image.sha256_bytes(bytes(raw))
        memory_rebind(item)

    mutate_memory("memory-raw-without-semantics", memory_raw_drift)
    memory_program = program_by_id[memory["program_id"]]
    memory_alternate = next(item for item in programs
                            if item["id"] != memory_program["id"]
                            and item["advance"] == memory_program["advance"])

    def memory_program_drift(item):
        item["program_id"] = memory_alternate["id"]
        memory_rebind(item)

    mutate_memory("memory-proof-program-id-drift", memory_program_drift)
    noncanonical_memory = copy.deepcopy(memory_program)
    portal_capability_offset = next(
        field["offset"] for field in semantic["semantic_engine"]["state_layout"]
        if field["name"] == "memory_portal_capabilities_u32")
    portal_load = next(insn for insn in noncanonical_memory["insns"]
                       if insn["code"] == 0x61
                       and insn["off"] == portal_capability_offset)
    portal_load["off"] -= 4
    raw = b"".join(struct.pack(
        "<BBhi", insn["code"], insn["dst_reg"] | insn["src_reg"] << 4,
        insn["off"], insn["imm"]) for insn in noncanonical_memory["insns"])
    noncanonical_memory["insns_sha256"] = whole_image.sha256_bytes(raw)
    memory_mutant_programs = [
        noncanonical_memory if item["id"] == memory_program["id"] else item
        for item in memory_programs
    ]
    if (noncanonical_memory["id"] != memory_program["id"]
            or memory["program_id"] not in {
                item["id"] for item in memory_mutant_programs
            }):
        raise SystemExit("MOV memory canonical-lowering mutant broke references")
    expect_reject(memory_pages, [memory_fragment], memory_mutant_programs,
                  memory_instances, semantic, semantic_sha,
                  "memory-canonical-lowering")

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
          "stale-fragment,stale-instance,native-drift,decoder-ambiguity,"
          "binding-drift,operand-without-raw,raw-without-operand,"
          "extension-width-drift,proof-program-id-drift,"
          "immediate-canonical-lowering,lea-decoder-ambiguity,"
          "lea-displacement-without-raw,lea-shape-without-raw,"
          "lea-raw-without-semantics,lea-proof-program-id-drift,"
          "lea-canonical-lowering,memory-decoder-ambiguity,"
          "memory-displacement-without-raw,memory-width-without-raw,"
          "memory-direction-without-raw,memory-raw-without-semantics,"
          "memory-proof-program-id-drift,memory-canonical-lowering "
          f"immediate_instances={len(immediate_instances)} "
          f"immediate_programs={len(immediate_program_ids)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
