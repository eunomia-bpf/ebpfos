#!/usr/bin/env python3
"""Check global STT_NOTYPE BPF entries own their exact relocation sites."""

from __future__ import annotations

import argparse
import pathlib
import sys
from types import SimpleNamespace


def symbol(index: int, name: str, address: int, size: int, symbol_type: int,
           bind: int) -> dict[str, int | str]:
    return {
        "table": 1,
        "index": index,
        "name": name,
        "section_index": 0,
        "address": address,
        "size": size,
        "type": symbol_type,
        "bind": bind,
    }


def expect_extent_failure(whole_image: object, symbols: list[dict[str, int | str]],
                          message: str) -> None:
    section = {
        "index": 0,
        "name": ".text",
        "address": 0x1000,
        "size": 0x30,
        "flags": whole_image.SHF_ALLOC | whole_image.SHF_EXECINSTR,
    }
    image = SimpleNamespace(image_id="fixture/synthetic.o",
                            machine=whole_image.EM_BPF, sections=[section],
                            symbols=symbols)
    try:
        whole_image.executable_symbol_sizes(image)
    except whole_image.WholeImageError:
        return
    raise SystemExit(message)


def synthetic_extent_checks(whole_image: object) -> None:
    section = {
        "index": 0,
        "name": ".text",
        "address": 0x1000,
        "size": 0x30,
        "flags": whole_image.SHF_ALLOC | whole_image.SHF_EXECINSTR,
    }
    aliases = [
        symbol(1, "entry", 0x1000, 0, whole_image.STT_NOTYPE,
               whole_image.STB_GLOBAL),
        symbol(2, "entry_alias", 0x1000, 0x10, whole_image.STT_FUNC,
               whole_image.STB_WEAK),
        symbol(3, "next_entry", 0x1010, 0, whole_image.STT_NOTYPE,
               whole_image.STB_GLOBAL),
        symbol(4, "local_branch", 0x1018, 0, whole_image.STT_NOTYPE, 0),
        symbol(5, "section_end", 0x1030, 0, whole_image.STT_NOTYPE,
               whole_image.STB_GLOBAL),
    ]
    image = SimpleNamespace(image_id="fixture/synthetic.o",
                            machine=whole_image.EM_BPF, sections=[section],
                            symbols=aliases)
    sizes = whole_image.executable_symbol_sizes(image)
    if (sizes != {(1, 1): 0x10, (1, 2): 0x10, (1, 3): 0x20} or
            any(size <= 0 or size > section["size"] for size in sizes.values())):
        raise SystemExit("same-address alias or section-end extent mismatch")

    x86_image = SimpleNamespace(image_id="fixture/native.o",
                                machine=whole_image.EM_X86_64,
                                sections=[section], symbols=[aliases[0]])
    if whole_image.executable_symbol_sizes(x86_image):
        raise SystemExit("ordinary x86 STT_NOTYPE symbol became a component entry")

    expect_extent_failure(whole_image, [
        symbol(1, "outside", 0x0fff, 1, whole_image.STT_NOTYPE,
               whole_image.STB_GLOBAL),
    ], "out-of-section executable symbol unexpectedly accepted")
    expect_extent_failure(whole_image, [
        symbol(1, "escape", 0x1020, 0x20, whole_image.STT_FUNC,
               whole_image.STB_GLOBAL),
    ], "escaping executable symbol extent unexpectedly accepted")
    expect_extent_failure(whole_image, [
        symbol(1, "alias_a", 0x1000, 8, whole_image.STT_FUNC,
               whole_image.STB_GLOBAL),
        symbol(2, "alias_b", 0x1000, 16, whole_image.STT_FUNC,
               whole_image.STB_WEAK),
    ], "conflicting same-address executable aliases unexpectedly accepted")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--object", type=pathlib.Path, required=True)
    parser.add_argument("--vmlinux", type=pathlib.Path, required=True)
    parser.add_argument("--component-gen", type=pathlib.Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.component_gen.resolve()))
    import whole_image

    synthetic_extent_checks(whole_image)

    source_sha256 = whole_image.sha256_file(args.object)
    with whole_image.ElfImage(args.object, "fixture/generated-component.bpf.o") as image:
        sizes = whole_image.executable_symbol_sizes(image)
        btf, _summary = whole_image.btf_records(image)
        state = whole_image.state_region_ids(image)
        entities, _symbols, links = whole_image.group_entities(
            image, btf, source_sha256, state
        )
        definitions = {
            relocation["symbol"]: [{
                "bind": whole_image.STB_GLOBAL,
                "entity_id": whole_image.stable_id("fixture", relocation["symbol"]),
                "image": "vmlinux",
            }]
            for relocation in image.relocations
            if relocation["symbol_section_index"] == whole_image.SHN_UNDEF
        }
        relocations = whole_image.bind_relocations(
            image, whole_image.function_intervals(entities), links, state, {},
            definitions, source_sha256,
        )

    functions = [entity for entity in entities if entity["kind"] == "function"]
    if (len(functions) != 3 or len(sizes) != 3 or len(relocations) != 3 or
            any(entity["size"] != 120 for entity in functions) or
            any(relocation["source_binding"] != "function-owner" or
                relocation["source_entity_id"] is None
                for relocation in relocations)):
        raise SystemExit("generated STT_NOTYPE entry ownership mismatch")

    with whole_image.ElfImage(args.vmlinux, "vmlinux") as image:
        sizes = whole_image.executable_symbol_sizes(image)
        boundary = [
            symbol for symbol in image.symbols
            if symbol["name"] and not symbol["size"] and
            symbol["section_index"] < len(image.sections) and
            symbol["address"] == (
                image.sections[symbol["section_index"]]["address"] +
                image.sections[symbol["section_index"]]["size"]
            ) and image.sections[symbol["section_index"]]["flags"] &
            whole_image.SHF_EXECINSTR
        ]
        if not boundary or any(
            (symbol["table"], symbol["index"]) in sizes for symbol in boundary
        ):
            raise SystemExit("section-end boundary symbol became an executable entry")
    print("WHOLE_IMAGE_NOTYPE_ENTRY_PASS entries=3 bytes=360 relocations=3 "
          "aliases=SAME_EXTENT bounds=FAIL_CLOSED "
          "x86_notype_entries=0 "
          f"source_binding=function-owner boundary_markers={len(boundary)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
