"""Derive the address window the successor's own page machinery indexes.

`virt_to_head_page(x)` in the successor compiles to

    pa   = x >u 0xffffffff7fffffff ? x + 0x80000000 + phys_base
                                   : x - page_offset_base
    page = vmemmap_base + (pa >> PAGE_SHIFT) * sizeof(struct page)

with `phys_base`, `page_offset_base` and `vmemmap_base` frozen in the runtime
image. Those three constants, together with the placement of the synthesized
`successor-allocator-vmemmap` segment, pin exactly which addresses `x` may
take: any other representation indexes outside the page array and reads
whatever segment happens to be there.

That is an image invariant, so it is checkable without executing anything, and
it decides the representation question that a pointer/integer conversion in
the compiler has to preserve.
"""
from __future__ import annotations

from typing import Any, Mapping, Sequence
import struct

PAGE_SHIFT = 12
STRUCT_PAGE_BYTES = 64
KERNEL_MAP_PIVOT = 0xFFFFFFFF7FFFFFFF
KERNEL_MAP_BIAS = 0x80000000
ADDRESS_MASK = (1 << 64) - 1
VMEMMAP_SEGMENT = "successor-allocator-vmemmap"
PAGE_ARENA_SEGMENT = "successor-free-page-arena"


class AddressWindowError(ValueError):
    pass


def _named_u64(image: bytes, symbols: Sequence[Mapping[str, Any]],
               name: str) -> int:
    matching = [value for value in symbols
                if value.get("name") == name and value.get("bytes") == 8]
    if len(matching) != 1:
        raise AddressWindowError(f"successor symbol {name} is not one u64")
    offset = matching[0].get("virtual_offset")
    if (not isinstance(offset, int) or offset < 0 or
            offset + 8 > len(image)):
        raise AddressWindowError(f"successor symbol {name} is outside the image")
    return struct.unpack_from("<Q", image, offset)[0]


def _segment(segments: Sequence[Mapping[str, Any]],
             name: str) -> Mapping[str, Any]:
    matching = [value for value in segments if value.get("name") == name]
    if len(matching) != 1:
        raise AddressWindowError(f"successor segment {name} is not unique")
    segment = matching[0]
    if (not isinstance(segment.get("virtual_offset"), int) or
            not isinstance(segment.get("bytes"), int) or
            segment["virtual_offset"] < 0 or segment["bytes"] <= 0):
        raise AddressWindowError(f"successor segment {name} extent is invalid")
    return segment


def physical_address(value: int, phys_base: int,
                     page_offset_base: int) -> tuple[int, str]:
    """The successor's own __phys_addr_nodebug, both arms."""
    if value > KERNEL_MAP_PIVOT:
        return (value + KERNEL_MAP_BIAS + phys_base) & ADDRESS_MASK, "kernel-map"
    return (value - page_offset_base) & ADDRESS_MASK, "direct-map"


def derive_managed_page_window(
        image: bytes, segments: Sequence[Mapping[str, Any]],
        symbols: Sequence[Mapping[str, Any]],
        runtime_virtual_base: int) -> dict[str, Any]:
    """Pin the addresses the frozen page machinery can actually resolve."""
    phys_base = _named_u64(image, symbols, "phys_base")
    page_offset_base = _named_u64(image, symbols, "page_offset_base")
    vmemmap_base = _named_u64(image, symbols, "vmemmap_base")
    vmemmap = _segment(segments, VMEMMAP_SEGMENT)
    arena = _segment(segments, PAGE_ARENA_SEGMENT)
    first = runtime_virtual_base + vmemmap["virtual_offset"]
    last = first + vmemmap["bytes"]
    if (first - vmemmap_base) % STRUCT_PAGE_BYTES or first < vmemmap_base:
        raise AddressWindowError(
            "frozen vmemmap_base does not index its own page array")
    if vmemmap["bytes"] % STRUCT_PAGE_BYTES:
        raise AddressWindowError("successor page array is not whole pages")
    pages = vmemmap["bytes"] // STRUCT_PAGE_BYTES
    if arena["bytes"] >> PAGE_SHIFT != pages:
        raise AddressWindowError(
            "successor page array and page arena describe different extents")
    first_pfn = (first - vmemmap_base) // STRUCT_PAGE_BYTES
    if first_pfn + pages > 1 << (64 - PAGE_SHIFT):
        raise AddressWindowError(
            "successor managed physical window exceeds the address space")
    return {
        "phys_base": phys_base,
        "page_offset_base": page_offset_base,
        "vmemmap_base": vmemmap_base,
        "managed_pages": pages,
        "physical_start": first_pfn << PAGE_SHIFT,
        "physical_end": (first_pfn + pages) << PAGE_SHIFT,
        "direct_map_start": page_offset_base + (first_pfn << PAGE_SHIFT),
        "direct_map_end": page_offset_base + ((first_pfn + pages) << PAGE_SHIFT),
        "page_array_offset": vmemmap["virtual_offset"],
        "page_array_end_offset": vmemmap["virtual_offset"] + vmemmap["bytes"],
    }


def required_page_offset_base(window: Mapping[str, Any],
                              page_arena_offset: int,
                              arena_user_base: int) -> int:
    """The `page_offset_base` that makes the successor's own __pa consistent.

    The runtime stores object pointers as `arena_user_base + object offset`
    (`cmd/ebpfos-upstream-jit-compiler.c` create_arena_map, and
    RUNTIME_LAYOUT_ARENA_USER_BASE in target_successor_runtime.py). Such a
    pointer is below the kernel-map pivot, so `__pa` takes the direct-map arm
    and must satisfy

        (arena_user_base + o) - page_offset_base
            == physical_start + (o - page_arena_offset)

    which fixes `page_offset_base` exactly, independently of `o`. A donor
    kernel's own `page_offset_base` describes the donor's direct map, not this
    representation, so inheriting it makes every page lookup miss.
    """
    return (arena_user_base - window["physical_start"] +
            page_arena_offset) & ADDRESS_MASK


def resolves_to_page_array(window: Mapping[str, Any], value: int,
                           runtime_virtual_base: int) -> bool:
    """Would the successor's own arithmetic land this address on a page?"""
    physical, _ = physical_address(
        value, window["phys_base"], window["page_offset_base"])
    page = window["vmemmap_base"] + (physical >> PAGE_SHIFT) * STRUCT_PAGE_BYTES
    offset = page - runtime_virtual_base
    return (window["page_array_offset"] <= offset <
            window["page_array_end_offset"])
