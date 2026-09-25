#!/usr/bin/env python3
"""Check exact successor runtime relocation primitives."""

from __future__ import annotations

import json
import pathlib
import struct
import tempfile
import sys


ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))

import target_successor_runtime as RUNTIME  # noqa: E402
import target_successor_executor as EXECUTOR  # noqa: E402
import upstream_jit_binding as BINDING  # noqa: E402


def kernel_continuation_edge_layout() -> tuple[int, dict[str, int]]:
    """Derive the edge offsets from the committed kernel header itself.

    The runtime mirrors `struct ebpfos_continuation_edge` by hand, so this
    reads the committed declaration and recomputes the C layout rather than
    trusting the mirror.  If the kernel struct is reordered or widened, the
    packing below stops matching and this test fails instead of the image
    silently handing the kernel a differently-shaped manifest.
    """
    header = (ROOT / "kernel/include/linux/ebpfos.h").read_text()
    start = header.index("struct ebpfos_continuation_edge {")
    body = header[start:header.index("\n};", start)]
    widths = {"u64": 8, "u32": 4, "u8": 1}
    offset = 0
    offsets: dict[str, int] = {}
    for line in body.splitlines()[1:]:
        field = line.split("/*")[0].strip().rstrip(";")
        if not field or " " not in field:
            continue
        kind, name = field.split(None, 1)
        if kind not in widths:
            continue
        count = 1
        if "[" in name:
            name, _, extent = name.partition("[")
            extent = extent.rstrip("]")
            count = (RUNTIME.CONTINUATION_SCALAR_SLOTS
                     if not extent.isdigit() else int(extent))
        width = widths[kind]
        offset += -offset % width
        offsets[name] = offset
        offset += width * count
    return offset + -offset % 8, offsets


def check_continuation_manifest() -> None:
    """The serialised manifest must be byte-exact for the committed ABI."""
    size, offsets = kernel_continuation_edge_layout()
    assert size == RUNTIME.CONTINUATION_EDGE.size, (size, offsets)
    source = "sha256:" + "11" * 32
    destination = "sha256:" + "22" * 32
    edge = {
        "source_component_identity": source,
        "destination_component_identity": destination,
        "destination_role_type": 0x5150,
        "destination_method_id": 3,
        "disposition": RUNTIME.CONTINUATION_DISPOSITION_CONTINUE,
        "transport_kind": RUNTIME.CONTINUATION_TRANSPORT_SCALAR,
        "scalar_limits": [131072, 4096, 0, 0],
        "boundary_digest": "sha256:" + "aa" * 32,
        "destination_content_digest": "sha256:" + "bb" * 32,
        "destination_contract_digest": "sha256:" + "cc" * 32,
    }
    manifest = RUNTIME.continuation_manifest_bytes(
        [edge], "sha256:" + "dd" * 32)
    assert len(manifest) == RUNTIME.CONTINUATION_MANIFEST_BYTES
    version, count, flags, reserved = struct.unpack_from("<IIII", manifest, 0)
    assert (version, count, flags, reserved) == (
        RUNTIME.CONTINUATION_ABI_VERSION, 1, 0, 0)
    body = manifest[RUNTIME.CONTINUATION_MANIFEST_HEADER.size:]
    # Each value must land at the offset the committed kernel header implies.
    assert struct.unpack_from("<Q", body, offsets["ordinal"])[0] == 0
    assert body[offsets["source_component_id"]:
                offsets["source_component_id"] + 16] == \
        bytes.fromhex("11" * 16)
    assert body[offsets["destination_component_id"]:
                offsets["destination_component_id"] + 16] == \
        bytes.fromhex("22" * 16)
    assert struct.unpack_from(
        "<Q", body, offsets["destination_role_type"])[0] == 0x5150
    assert struct.unpack_from(
        "<I", body, offsets["destination_method_id"])[0] == 3
    assert struct.unpack_from("<I", body, offsets["transport_kind"])[0] == \
        RUNTIME.CONTINUATION_TRANSPORT_SCALAR
    assert struct.unpack_from("<I", body, offsets["reserved"])[0] == 0
    assert struct.unpack_from(
        "<Q", body, offsets["scalar_limit"])[0] == 131072
    assert body[offsets["boundary_digest"]:
                offsets["boundary_digest"] + 32] == bytes.fromhex("aa" * 32)
    # Unused slots stay zero so the kernel reads them as absent.
    assert not any(manifest[RUNTIME.CONTINUATION_MANIFEST_HEADER.size +
                            RUNTIME.CONTINUATION_EDGE.size:])
    refusals = (
        ("raw pointer transport", dict(edge, transport_kind=2)),
        ("unknown disposition", dict(edge, disposition=9)),
        ("truncated identity", dict(edge, source_component_identity="sha256:11")),
        ("zero identity",
         dict(edge, source_component_identity="sha256:" + "00" * 32)),
        ("self crossing",
         dict(edge, destination_component_identity=source)),
        ("unbound role", dict(edge, destination_role_type=0)),
        ("wrong slot count", dict(edge, scalar_limits=[1, 2, 3])),
        ("short digest", dict(edge, boundary_digest="sha256:beef")),
    )
    for label, broken in refusals:
        try:
            RUNTIME.continuation_manifest_bytes(
                [broken], "sha256:" + "dd" * 32)
        except RUNTIME.RuntimeError:
            continue
        raise AssertionError("continuation manifest admitted " + label)
    for label, edges in (("no edge", []),
                         ("over the kernel bound",
                          [edge] * (RUNTIME.CONTINUATION_EDGE_MAX_ENTRIES + 1)),
                         ("a repeated crossing", [edge, dict(edge)])):
        try:
            RUNTIME.continuation_manifest_bytes(edges, "sha256:" + "dd" * 32)
        except RUNTIME.RuntimeError:
            continue
        raise AssertionError("continuation manifest admitted " + label)


def write_entrypoint_member(directory, index, image_sha, role, identity):
    """Write one member's real request, artifact and binding report."""
    artifact = directory / ("member%d.artifact.bin" % index)
    request = directory / ("member%d.request.bin" % index)
    binding = directory / ("member%d.binding.json" % index)
    artifact.write_bytes(bytes((index, 0xA5)) * 64)
    program = (bytes((0xB7, 0, 0, 0)) + index.to_bytes(4, "little") +
               bytes((0x95, 0, 0, 0, 0, 0, 0, 0)))
    request.write_bytes(BINDING.REQUEST_PREFIX.pack(
        BINDING.REQUEST_MAGIC, BINDING.REQUEST_VERSION,
        BINDING.REQUEST_PREFIX.size, len(program) // 8, 0,
        BINDING.REQUEST_PREFIX.size) + program)
    binding.write_text(json.dumps({
        "artifact_kind": "ebpfos-upstream-jit-binding",
        "format_version": 1,
        "inputs": {"successor_image_manifest_sha256": image_sha,
                   "request_manifest_sha256": "sha256:" + "31" * 32,
                   "program_sha256":
                       RUNTIME.source_component.sha256_bytes(
                           program).removeprefix("sha256:")},
        "call_sites": {"total": 4, "real_pseudo_call": 4,
                       "placeholder_call": 0, "placeholder_mov": 0},
        "projected_call_sites": 0,
        "projected_call_sites_without_obligation": 0,
        "resolved": True,
        "artifact": {"present": True},
        "components": {"upstream_executable": 1, "projection_divergent": 0},
        "upstream_execution_claim_allowed": True,
    }))
    return {"artifact": str(artifact), "request": str(request),
            "binding": str(binding), "component_identity": identity,
            "contract_digest": "sha256:" + "c0" * 32,
            "method_id": index, "role_type": role}


def check_entrypoint_program_set() -> None:
    """An independently verified set binds stable handles or none at all."""
    image_sha = "sha256:" + "7e" * 32
    with tempfile.TemporaryDirectory() as raw:
        directory = pathlib.Path(raw)
        first = write_entrypoint_member(
            directory, 1, image_sha, 0x5150, "sha256:" + "11" * 32)
        second = write_entrypoint_member(
            directory, 2, image_sha, 0x5151, "sha256:" + "22" * 32)
        path = directory / "set.json"

        def resolve(members):
            path.write_text(json.dumps(members))
            return RUNTIME.entrypoint_program_set(str(path), image_sha)

        members = resolve([first, second])
        assert [member["role_type"] for member in members] == [0x5150, 0x5151]
        # The content digest is taken from the artifact actually on disk.
        assert members[0]["content_digest"] == RUNTIME.source_component \
            .sha256_bytes(pathlib.Path(first["artifact"]).read_bytes())
        assert members[0]["binding"]["artifact_bound"] is True
        package_files = RUNTIME.component_package_files(members)
        package = json.loads(package_files["component-package.json"])
        assert sorted(package_files) == [
            "component-member-000.bpf.bin",
            "component-member-001.bpf.bin",
            "component-package.json",
        ]
        assert package_files["component-member-000.bpf.bin"] == \
            members[0]["program"]
        assert [entry["role_type"] for entry in package["entrypoints"]] == \
            [0x5150, 0x5151]
        assert package["entrypoints"][0]["load_image_sha256"] == \
            RUNTIME.packed_program_load_digest(members[0]["program"]).removeprefix("sha256:")
        digest = RUNTIME.entrypoint_program_set_digest(members)
        assert digest.startswith("sha256:")
        # Order and content are both inside the set identity.
        assert RUNTIME.entrypoint_program_set_digest(
            list(reversed(members))) != digest
        swapped = dict(members[0], content_digest="sha256:" + "ee" * 32)
        assert RUNTIME.entrypoint_program_set_digest(
            [swapped, members[1]]) != digest
        same_component = dict(second,
                              component_identity=first["component_identity"])
        shared = resolve([first, same_component])
        assert len(shared) == 2
        assert [member["component_identity"] for member in shared] == \
            [first["component_identity"]] * 2

        other = "sha256:" + "7f" * 32
        refusals = (
            ("no member", []),
            ("a duplicate role",
             [first, dict(second, role_type=first["role_type"])]),
            ("a duplicate component method",
             [first, dict(second, component_identity=first["component_identity"],
                          method_id=first["method_id"])]),
            ("an unbound role", [dict(first, role_type=0)]),
            ("a missing artifact",
             [dict(first, artifact=str(directory / "absent.bin"))]),
            ("a truncated identity",
             [dict(first, component_identity="sha256:11")]),
            ("an incomplete member",
             [{key: value for key, value in first.items() if key != "binding"}]),
        )
        for label, members in refusals:
            try:
                resolve(members)
            except (RUNTIME.RuntimeError, ValueError):
                continue
            raise AssertionError("entrypoint program set admitted " + label)
        # A member bound to a different successor image refuses the whole set.
        path.write_text(json.dumps([first, second]))
        try:
            RUNTIME.entrypoint_program_set(str(path), other)
        except RUNTIME.RuntimeError:
            pass
        else:
            raise AssertionError("entrypoint program set crossed images")


def check_continuation_chain() -> None:
    """Every crossing must resolve inside the set the epoch publishes."""
    image_sha = "sha256:" + "7e" * 32
    with tempfile.TemporaryDirectory() as raw:
        directory = pathlib.Path(raw)
        first = write_entrypoint_member(
            directory, 1, image_sha, 0x5150, "sha256:" + "11" * 32)
        second = write_entrypoint_member(
            directory, 2, image_sha, 0x5151, "sha256:" + "22" * 32)
        path = directory / "set.json"
        path.write_text(json.dumps([first, second]))
        members = RUNTIME.entrypoint_program_set(str(path), image_sha)
        target = members[1]

        def edge(**overrides):
            base = {
                "source_component_identity": members[0]["component_identity"],
                "destination_component_identity":
                    target["component_identity"],
                "destination_role_type": target["role_type"],
                "destination_method_id": target["method_id"],
                "destination_content_digest": target["content_digest"],
                "destination_contract_digest": target["contract_digest"],
                "disposition": RUNTIME.CONTINUATION_DISPOSITION_CONTINUE,
                "transport_kind": RUNTIME.CONTINUATION_TRANSPORT_SCALAR,
                "scalar_limits": [131072, 4096, 0, 0],
                "boundary_digest": "sha256:" + "aa" * 32,
            }
            base.update(overrides)
            return base

        chain = RUNTIME.continuation_chain(members, [edge()])
        assert len(chain["manifest"]) == RUNTIME.CONTINUATION_MANIFEST_BYTES
        assert chain["edge_count"] == 1 and chain["member_count"] == 2
        assert chain["session_digest"] == \
            RUNTIME.entrypoint_program_set_digest(members)
        # The session digest the kernel compares is in the packed header.
        assert chain["manifest"][16:48] == bytes.fromhex(
            chain["session_digest"].removeprefix("sha256:"))
        # A published member no edge reaches is reported, not hidden.
        assert chain["unreached_members"] == [members[0]["component_identity"]]
        assert [role["reached_by_edge"] for role in chain["roles"]] == \
            [False, True]
        shared = dict(members[1],
                      component_identity=members[0]["component_identity"])
        shared_members = [members[0], shared]
        shared_edge = edge(
            source_component_identity="sha256:" + "33" * 32,
            destination_component_identity=shared["component_identity"])
        shared_chain = RUNTIME.continuation_chain(
            shared_members, [shared_edge])
        assert [role["reached_by_edge"] for role in shared_chain["roles"]] == \
            [False, True]

        refusals = (
            ("a destination outside the set",
             edge(destination_component_identity="sha256:" + "33" * 32)),
            ("a mismatched role handle",
             edge(destination_role_type=0x5150)),
            ("a mismatched method", edge(destination_method_id=9)),
            ("a mismatched content digest",
             edge(destination_content_digest="sha256:" + "ee" * 32)),
            ("a mismatched contract digest",
             edge(destination_contract_digest="sha256:" + "ee" * 32)),
        )
        for label, broken in refusals:
            try:
                RUNTIME.continuation_chain(members, [broken])
            except RUNTIME.RuntimeError:
                continue
            raise AssertionError("continuation chain admitted " + label)
        for label, args in (("no crossing", (members, [])),
                            ("no published set", ([], [edge()]))):
            try:
                RUNTIME.continuation_chain(*args)
            except RUNTIME.RuntimeError:
                continue
            raise AssertionError("continuation chain admitted " + label)


def check_continuation_placement() -> None:
    """Placement is read-only data and is all-or-nothing."""
    image_sha = "sha256:" + "7e" * 32
    with tempfile.TemporaryDirectory() as raw:
        directory = pathlib.Path(raw)
        member = write_entrypoint_member(
            directory, 1, image_sha, 0x5150, "sha256:" + "11" * 32)
        path = directory / "set.json"
        path.write_text(json.dumps([member]))
        members = RUNTIME.entrypoint_program_set(str(path), image_sha)
        edges = [{
            "source_component_identity": "sha256:" + "44" * 32,
            "destination_component_identity": members[0]["component_identity"],
            "destination_role_type": members[0]["role_type"],
            "destination_method_id": members[0]["method_id"],
            "destination_content_digest": members[0]["content_digest"],
            "destination_contract_digest": members[0]["contract_digest"],
            "disposition": RUNTIME.CONTINUATION_DISPOSITION_COMPLETE,
            "transport_kind": RUNTIME.CONTINUATION_TRANSPORT_SCALAR,
            "scalar_limits": [0, 0, 0, 0],
            "boundary_digest": "sha256:" + "aa" * 32,
        }]
        edge_path = directory / "edges.json"
        edge_path.write_text(json.dumps(edges))

        class Args:
            entrypoint_program_set = str(path)
            continuation_edges = str(edge_path)

        chain = RUNTIME.resolve_continuation_chain(Args(), members)
        buffer = bytearray(b"\0" * 64)
        segments: list = []
        record = RUNTIME.place_continuation_chain(chain, buffer, segments)
        assert record["segment_bytes"] == RUNTIME.CONTINUATION_MANIFEST_BYTES
        assert record["edge_count"] == 1 and "manifest" not in record
        assert segments[-1]["permissions"] == "r"
        assert buffer[record["segment_virtual_offset"]:
                      record["segment_virtual_offset"] + 4] == \
            struct.pack("<I", RUNTIME.CONTINUATION_ABI_VERSION)
        # Nothing supplied places nothing.
        empty = bytearray()
        assert RUNTIME.place_continuation_chain(None, empty, []) is None
        assert not empty

        class NoEdges:
            entrypoint_program_set = str(path)
            continuation_edges = None

        class NoSet:
            entrypoint_program_set = None
            continuation_edges = str(edge_path)

        class Neither:
            entrypoint_program_set = None
            continuation_edges = None

        assert RUNTIME.resolve_continuation_chain(Neither(), None) is None
        for label, args, supplied in (("a set with no chain", NoEdges(), members),
                                      ("a chain with no set", NoSet(), None)):
            try:
                RUNTIME.resolve_continuation_chain(args, supplied)
            except RUNTIME.RuntimeError:
                continue
            raise AssertionError("runtime admitted " + label)


def check_upstream_jit_publication() -> None:
    program = {
        "component_identity": "sha256:" + "1" * 64, "role_type": 1,
        "content_digest": "sha256:" + "a" * 64,
        "request_digest": "sha256:" + "b" * 64,
        "binding": {"upstream_execution_claim_allowed": True,
                    "projected_call_sites": 0}}
    record = {
        "component_identity": program["component_identity"], "role_type": 1,
        "artifact_sha256": "a" * 64, "request_sha256": "b" * 64,
        "entry_capable": True, "entry_blocked_by": [],
        "entry_image_address": 0x1000, "insnsi_image_address": 0x2000}
    names = {"__ebpfos_successor_jit_program_count": 8,
             "__ebpfos_successor_jit_programs": 16}
    buffer = bytearray(40)
    RUNTIME.publish_upstream_jit_programs(
        buffer, names, [program], {"members": [record]})
    assert struct.unpack_from("<QQQ", buffer, 8) == (1, 0x1000, 0x2000)
    for bad in ({**record, "role_type": 2},
                {**record, "entry_capable": False,
                 "entry_blocked_by": ["unbound operand"]}):
        try:
            RUNTIME.publish_upstream_jit_programs(
                bytearray(40), names, [program], {"members": [bad]})
        except RUNTIME.RuntimeError:
            continue
        raise AssertionError("invalid JIT ordinal was published")

    for binding in (
            {"upstream_execution_claim_allowed": False,
             "projected_call_sites": 0},
            {"upstream_execution_claim_allowed": True,
             "projected_call_sites": 1}):
        try:
            RUNTIME.publish_upstream_jit_programs(
                bytearray(40), names, [{**program, "binding": binding}],
                {"members": [record]})
        except RUNTIME.RuntimeError:
            continue
        raise AssertionError("projected JIT member was published")


def check_direct_jit_launch() -> None:
    with tempfile.TemporaryDirectory() as raw:
        directory = pathlib.Path(raw)
        request = directory / "upstream-jit-request.bin"
        manifest = directory / "upstream-jit-request.manifest.json"
        request.write_bytes(b"verified request")
        identity = "sha256:" + "6" * 64
        manifest.write_text(json.dumps({
            "artifacts": {"upstream-jit-request.bin": {
                "sha256": RUNTIME.source_component.sha256_file(request)}},
            "aggregate_root": {
                "root_symbol": RUNTIME.BUSYBOX_LAUNCH_SYMBOL,
                "root_component_identity": identity},
        }))
        binding = {
            "request_manifest_sha256":
                RUNTIME.source_component.sha256_file(manifest),
            "upstream_execution_claim_allowed": True,
            "projected_call_sites": 0,
        }
        placed = {"entry_capable": True, "entry_image_address": 0x1000,
                  "insnsi_image_address": 0x2000}
        assert RUNTIME.direct_jit_launch(
            str(request), binding, placed, {"id": identity}) == {
                "entry": 0x1000, "insnsi": 0x2000}
        assert RUNTIME.direct_jit_launch(
            str(request), binding, placed, {"id": "other"}) is None
        assert RUNTIME.direct_jit_launch(
            str(request), {**binding, "projected_call_sites": 1},
            placed, {"id": identity}) is None
        request.write_bytes(b"substituted request")
        try:
            RUNTIME.direct_jit_launch(
                str(request), binding, placed, {"id": identity})
        except RUNTIME.RuntimeError:
            pass
        else:
            raise AssertionError("substituted JIT launch request was admitted")
        members = [
            {"entry_image_address": 0x3000, "insnsi_image_address": 0x4000},
            {"entry_image_address": 0x5000, "insnsi_image_address": 0x6000},
        ]
        programs = [{"component_identity": "other"},
                    {"component_identity": identity}]
        assert RUNTIME.direct_jit_launch(
            None, None, {"members": members}, {"id": identity}, programs) == {
                "entry": 0x5000, "insnsi": 0x6000}
        assert RUNTIME.direct_jit_launch(
            None, None, {"members": members}, {"id": "missing"},
            programs) is None


def main() -> int:
    check_placed_fault_sink_probe()
    check_placed_fault_region_publication()
    check_upstream_jit_publication()
    check_direct_jit_launch()
    generator = (ROOT / "tools/component-gen/target_successor_runtime.py").read_text()
    generator = generator.split("def generate(", 1)[1]
    authority = generator.index("primary_resource_count =")
    for placement in ("upstream_jit_native = place_upstream_jit_native(",
                      "placed_fault_publication = publish_placed_fault_regions(",
                      "continuation_chain_record = place_continuation_chain("):
        assert generator.index(placement) < authority
    base = 0xFFFFFFFF90000000
    image = bytearray(32)
    value = RUNTIME.x86_apply(
        image, 4, base + 20, 2, -4, base, "test PC32")
    assert value == 12
    assert int.from_bytes(image[4:8], "little", signed=True) == 12
    value = RUNTIME.x86_apply(
        image, 8, base + 24, 1, 0, base, "test ABS64")
    assert value == base + 24
    assert int.from_bytes(image[8:16], "little") == base + 24
    section_call = bytearray(bytes((0x85, 0x10, 0, 0)) +
                             (474187).to_bytes(4, "little", signed=True))
    section_id = "sha256:" + "ab" * 32
    function_id = "sha256:" + "cd" * 32
    target, functions, encoded = RUNTIME.bpf_section_relocation_target(
        section_call, 0, base, 10, 0,
        {"symbol_type": 3, "section_id": section_id,
         "section_offset": 0},
        {"load_section_id": section_id, "bytes": 0x400000,
         "permissions": "rx"},
        {(section_id, 0x39e260): [{"id": function_id,
                                  "name": "handle_invalid_op"}]})
    assert target == base + 0x39e260
    assert functions == [{"id": function_id, "name": "handle_invalid_op"}]
    assert encoded == 0x39e260
    section_pointer = bytearray(16)
    struct.pack_into("<Q", section_pointer, 0, 0x1238)
    target, functions, encoded = RUNTIME.bpf_section_relocation_target(
        section_pointer, 0, base, 2, 0,
        {"symbol_type": 3, "section_id": section_id,
         "section_offset": 0},
        {"load_section_id": section_id, "bytes": 0x400000,
         "permissions": "rx"},
        {(section_id, 0x1238): [{"id": function_id,
                                "name": "indirect_target"}]})
    assert target == base + 0x1238 and encoded == 0x1238
    assert functions[0]["name"] == "indirect_target"
    implicit_pointer = bytearray(16)
    struct.pack_into("<q", implicit_pointer, 0, 40)
    assert RUNTIME.bpf_implicit_data_addend(
        implicit_pointer, 0, 2) == 40
    struct.pack_into("<i", implicit_pointer, 0, -16)
    assert RUNTIME.bpf_implicit_data_addend(
        implicit_pointer, 0, 3) == -16
    implicit_lddw = bytearray(b"\x18\x00\x00\x00" +
                              struct.pack("<I", 0x89abcdef) +
                              b"\x00\x00\x00\x00" +
                              struct.pack("<I", 0x01234567))
    assert RUNTIME.bpf_implicit_data_addend(
        implicit_lddw, 0, 1) == 0x0123456789abcdef
    kfunc_id = "sha256:" + "ef" * 32
    kfunc_call = bytearray(struct.pack(
        "<BBhi", RUNTIME.BPF_CALL, RUNTIME.BPF_PSEUDO_CALL << 4, 0, -1))
    kfunc_relocation = {
        "id": kfunc_id,
        "provider_id": "llvm-identity-bound-read-only-pointer:dentry",
        "symbol": "__ebpfos_bpf_rdonly_cast_dentry",
        "relocation": "R_BPF_64_32", "type": 10,
        "addend": 0, "addend_kind": "implicit",
        "provenance": "llvm-btf-kfunc-provenance",
        "application": "compiler-service-required",
        "kfunc_btf_id": 16577, "object_btf_id": 18172,
        "native_fallback": 0,
    }
    certificate = RUNTIME.deferred_upstream_kfunc_relocation(
        kfunc_call, 0, base, kfunc_relocation)
    assert certificate == {
        "id": kfunc_id, "isa": "bpf", "place": base,
        "applied_value": 0, "type": "R_BPF_64_32",
        "resolution": "successor-bpf-rdonly-cast-identity",
        "provider_id": "llvm-identity-bound-read-only-pointer:dentry",
        "symbol": "__ebpfos_bpf_rdonly_cast_dentry",
        "kfunc_btf_id": 16577, "object_btf_id": 18172,
        "compiler_service_required": False,
        "percpu_translation": False, "native_fallback": 0,
    }
    assert kfunc_call == bytearray(struct.pack(
        "<BBhi", RUNTIME.BPF_MOV64_REG, 0x10, 0, 0))
    iterator_call = bytearray(struct.pack(
        "<BBhi", RUNTIME.BPF_CALL, RUNTIME.BPF_PSEUDO_CALL << 4, 0, -1))
    iterator_relocation = dict(
        kfunc_relocation,
        provider_id="llvm-upstream-numeric-iterator-kfunc:bpf_iter_num_next:42",
        symbol="bpf_iter_num_next", kfunc_btf_id=42, object_btf_id=0)
    iterator_certificate = RUNTIME.deferred_upstream_kfunc_relocation(
        iterator_call, 0, base, iterator_relocation)
    assert iterator_certificate["compiler_service_required"] is True
    assert iterator_certificate["kfunc_btf_id"] == 42
    assert iterator_certificate["object_btf_id"] == 0
    redirected_call = bytearray(struct.pack(
        "<BBhi", RUNTIME.BPF_CALL, RUNTIME.BPF_PSEUDO_CALL << 4, 0, -1))
    helper_address = base + 0x400
    runtime_symbols = {
        "__ebpfos_successor_iter_num_next": {
            "virtual_address": helper_address,
            "section_id": "sha256:" + "ab" * 32,
            "implementation": "canonical-bpf",
            "symbol_type": 2, "bytes": 0x30,
        },
        "__ebpfos_successor_iter_num_next.init": {
            "virtual_address": base + 0x800,
            "section_id": "sha256:" + "cd" * 32,
            "implementation": "canonical-bpf",
            "symbol_type": 2, "bytes": 0x30,
        },
    }
    redirected_relocation = dict(
        iterator_relocation,
        target_section_id="sha256:" + "ab" * 32)
    redirected_certificate = RUNTIME.deferred_upstream_kfunc_relocation(
        redirected_call, 0, base, redirected_relocation, runtime_symbols)
    delta = (helper_address - (base + 8)) // 8
    assert redirected_certificate == {
        "id": kfunc_id, "isa": "bpf", "place": base,
        "applied_value": delta, "type": "R_BPF_64_32",
        "resolution": "successor-bpf-numeric-iterator-identity",
        "provider_id":
            "llvm-upstream-numeric-iterator-kfunc:bpf_iter_num_next:42",
        "symbol": "bpf_iter_num_next",
        "kfunc_btf_id": 42, "object_btf_id": 0,
        "compiler_service_required": False,
        "percpu_translation": False, "native_fallback": 0,
    }
    assert redirected_call == bytearray(struct.pack(
        "<BBhi", RUNTIME.BPF_CALL, RUNTIME.BPF_PSEUDO_CALL << 4, 0, delta))
    other_section_call = bytearray(struct.pack(
        "<BBhi", RUNTIME.BPF_CALL, RUNTIME.BPF_PSEUDO_CALL << 4, 0, -1))
    other_section = RUNTIME.deferred_upstream_kfunc_relocation(
        other_section_call, 0, base,
        dict(iterator_relocation, target_section_id="sha256:" + "cd" * 32),
        runtime_symbols)
    assert other_section["resolution"] == \
        "successor-bpf-numeric-iterator-identity"
    assert other_section["compiler_service_required"] is False
    assert struct.unpack_from("<i", other_section_call, 4)[0] == \
        (base + 0x800 - (base + 8)) // 8
    absent_section_call = bytearray(struct.pack(
        "<BBhi", RUNTIME.BPF_CALL, RUNTIME.BPF_PSEUDO_CALL << 4, 0, -1))
    absent = RUNTIME.deferred_upstream_kfunc_relocation(
        absent_section_call, 0, base,
        dict(iterator_relocation, target_section_id="sha256:" + "ef" * 32),
        runtime_symbols)
    assert absent["resolution"] == \
        "upstream-linux-verifier-jit-kfunc-deferred"
    assert absent["compiler_service_required"] is True
    assert absent_section_call == bytearray(struct.pack(
        "<BBhi", RUNTIME.BPF_CALL, RUNTIME.BPF_PSEUDO_CALL << 4, 0, -1))
    try:
        RUNTIME.deferred_upstream_kfunc_relocation(
            iterator_call, 0, base,
            dict(iterator_relocation, object_btf_id=-1))
    except RUNTIME.RuntimeError:
        pass
    else:
        raise AssertionError("negative object BTF identity was deferred")
    assert iterator_call == bytearray(struct.pack(
        "<BBhi", RUNTIME.BPF_CALL, RUNTIME.BPF_PSEUDO_CALL << 4, 0, -1))
    malformed_kfunc = bytearray(iterator_call)
    struct.pack_into("<i", malformed_kfunc, 4, 16577)
    try:
        RUNTIME.deferred_upstream_kfunc_relocation(
            malformed_kfunc, 0, base, kfunc_relocation)
    except RUNTIME.RuntimeError:
        pass
    else:
        raise AssertionError("resolved BTF kfunc placeholder was deferred")
    mismatched_kfunc = dict(kfunc_relocation, application="runtime")
    try:
        RUNTIME.deferred_upstream_kfunc_relocation(
            iterator_call, 0, base, mismatched_kfunc)
    except RUNTIME.RuntimeError:
        pass
    else:
        raise AssertionError("mismatched BTF kfunc provenance was deferred")
    mutable_root = bytearray(struct.pack(
        "<BBhiBBhi", RUNTIME.BPF_LDDW, 9, 0, 0, 0, 0, 0, 0))
    mutable_relocation = {
        "provider_id": "llvm-returned-pointer-induction:test:1",
        "symbol": "__ebpfos_successor_mutable_progress_arena_root",
        "relocation": "R_BPF_64_64", "type": 1,
        "addend": 0, "addend_kind": "implicit",
        "provenance": "llvm-mutable-arena-root-provenance",
        "application": "successor-runtime-map-value-relocation",
        "runtime_virtual_base": base, "runtime_arena_bytes": 4096,
        "donor_resource": False, "native_fallback": 0,
    }
    assert RUNTIME.successor_mutable_arena_root_address(
        mutable_root, 0, base, mutable_relocation) == base
    assert mutable_root == bytearray(struct.pack(
        "<BBhiBBhi", RUNTIME.BPF_LDDW, 9, 0, 0, 0, 0, 0, 0))
    try:
        RUNTIME.successor_mutable_arena_root_address(
            mutable_root, 0, base + 4096, mutable_relocation)
    except RUNTIME.RuntimeError:
        pass
    else:
        raise AssertionError("mutable arena root escaped its admitted base")
    try:
        RUNTIME.bpf_section_relocation_target(
            section_call, 0, base, 10, 0,
            {"symbol_type": 3, "section_id": section_id,
             "section_offset": 0},
            {"load_section_id": section_id, "bytes": 0x400000,
             "permissions": "rx"}, {})
    except RUNTIME.RuntimeError:
        pass
    else:
        raise AssertionError("unowned BPF section call target was admitted")
    segments = []
    packed = bytearray()
    offset = RUNTIME.append_segment(
        packed, segments, "rx-test", b"\x0f\x0b", "rx", "test")
    assert offset == 0 and segments[0]["rights"] == 5
    gate = RUNTIME.encode_idt_gate(base + 0x123456, 0x10, 0x8e00)
    low, segment, bits, middle, high, reserved = struct.unpack(
        "<HHHHII", gate)
    assert (low | middle << 16 | high << 32) == base + 0x123456
    assert (segment, bits, reserved) == (0x10, 0x8e00, 0)
    irq_stubs = b"".join(
        bytes((0x6a, vector, 0xe9, 0, 0, 0, 0, 0xcc))
        for vector in range(0x20, 0x28))
    assert RUNTIME.decode_vector_stubs(
        irq_stubs, "test-irq-stubs", early=False) == (0x20, 8, 8)
    early_stubs = b"".join(
        bytes((0x6a, 0, 0x6a, vector, 0xe9, 0, 0, 0, 0))
        for vector in range(4))
    assert RUNTIME.decode_vector_stubs(
        early_stubs, "test-early-stubs", early=True) == (0, 4, 9)
    page_segments = [
        {"name": "code", "virtual_offset": 0, "bytes": 4096,
         "permissions": "rx"},
        {"name": "stack", "virtual_offset": 4096, "bytes": 4096,
         "permissions": "rw"},
        {"name": "idt", "virtual_offset": 8192, "bytes": 4096,
         "permissions": "r"},
        {"name": "page-tables", "virtual_offset": 12288,
         "bytes": 4 * 4096, "permissions": "rw"},
    ]
    assert RUNTIME.page_table_page_count(page_segments, base, {}) == 4
    tables, mappings, cr3 = RUNTIME.instantiate_page_tables(
        page_segments, base, 0x2000000, 12288, 4 * 4096, {})
    assert len(tables) == 4 * 4096 and len(mappings) == 7
    assert cr3 == 0x2000000 + 12288
    percpu = RUNTIME.percpu_template_layout([
        {"id": "a", "load_section_id": "sa", "origin": "canonical-bpf",
         "section": ".data..percpu", "virtual_offset": 0x2000,
         "bytes": 24, "alignment": 1, "permissions": "rw",
         "donor_resource": False},
        {"id": "b", "load_section_id": "sb", "origin": "canonical-bpf",
         "section": ".data..percpu..hot", "virtual_offset": 0x2040,
         "bytes": 8, "alignment": 1, "permissions": "rw",
         "donor_resource": False},
        {"id": "c", "load_section_id": "sc", "origin": "canonical-bpf",
         "section": ".data", "virtual_offset": 0x3000,
         "bytes": 8, "alignment": 1, "permissions": "rw",
         "donor_resource": False},
    ])
    assert percpu["virtual_offset"] == 0x2000
    assert percpu["bytes"] == 0x48
    assert percpu["alignment"] == 1
    assert percpu["section_ids"] == {"sa", "sb"}
    allocator, allocator_state = RUNTIME.allocator_metadata(
        base + 0x8000, 0x2800000, 8 * 4096)
    assert len(allocator) == 4096
    assert allocator[:8] == RUNTIME.ALLOCATOR_MAGIC
    assert allocator_state["pages"] == 8
    assert allocator_state["free_pages"] == 8
    assert allocator[allocator_state["bitmap_offset"]] == 0xff
    assert RUNTIME.cpu_topology_mask(4, 8) == 0x0f
    assert RUNTIME.cpu_topology_mask(64, 8) == 0xffffffffffffffff
    try:
        RUNTIME.cpu_topology_mask(65, 8)
    except RUNTIME.RuntimeError:
        pass
    else:
        raise AssertionError("oversized successor CPU topology was admitted")
    assert RUNTIME.executor_stack_bytes(2048, 16) == 2048 * 17
    assert RUNTIME.replacement_component_bytes(
        b"\x95\0\0\0\0\0\0\0") == (
            b"\xbf\0\0\0\0\0\0\0\x95\0\0\0\0\0\0\0")
    try:
        RUNTIME.replacement_component_bytes(b"\x95" * 8)
    except RUNTIME.RuntimeError:
        pass
    else:
        raise AssertionError("non-leaf replacement source was admitted")
    for frame_bytes, depth in ((504, 16), (2048, 0), (2048, 65)):
        try:
            RUNTIME.executor_stack_bytes(frame_bytes, depth)
        except RUNTIME.RuntimeError:
            pass
        else:
            raise AssertionError("invalid executor stack geometry was admitted")
    dwarf = RUNTIME.parse_dwarf_struct('''
0x00000001: DW_TAG_structure_type
              DW_AT_name ("x86_hw_tss")
              DW_AT_byte_size (0x68)
0x00000002:   DW_TAG_member
                DW_AT_name ("sp0")
                DW_AT_type (0x3 "u64")
                DW_AT_data_member_location (0x04)
0x00000003:   DW_TAG_member
                DW_AT_name ("ist")
                DW_AT_type (0x4 "u64[7]")
                DW_AT_data_member_location (0x24)
0x00000004:   DW_TAG_member
                DW_AT_name ("io_bitmap_base")
                DW_AT_type (0x5 "u16")
                DW_AT_data_member_location (0x66)
''', "x86_hw_tss")
    assert dwarf["bytes"] == 104
    assert dwarf["members"]["ist"] == {"offset": 36, "array_count": 7}
    nested = RUNTIME.parse_dwarf_nested_member('''
0x00000010: DW_TAG_structure_type
              DW_AT_name ("mm_struct")
              DW_AT_byte_size (0x480)
0x00000011:   DW_TAG_member
                DW_AT_type (0x00000012 "mm_struct::structure ")
                DW_AT_data_member_location (0x00)
0x00000012:   DW_TAG_structure_type
                DW_AT_byte_size (0x480)
0x00000013:     DW_TAG_member
                  DW_AT_name ("task_size")
                  DW_AT_data_member_location (0x60)
0x00000014:     DW_TAG_member
                  DW_AT_name ("pgd")
                  DW_AT_type (0x00000015 "pgd_t *")
                  DW_AT_data_member_location (0x68)
0x00000016:     NULL
0x00000017:   NULL
0x00000018: NULL
''', "mm_struct", "pgd")
    assert nested == {
        "structure": "mm_struct", "structure_bytes": 0x480,
        "member": "pgd", "offset": 0x68,
        "anonymous_offsets": [0], "anonymous_depth": 1,
    }
    descriptor = RUNTIME.encode_tss_descriptor(0xffffffff90123000, 103)
    assert len(descriptor) == 16
    assert descriptor[5] == 0x89
    assert int.from_bytes(descriptor[8:12], "little") == 0xffffffff
    startup = bytearray(96)
    startup[12:18] = b"\x66\xc7\x04\x24\x7f\x00"
    startup[44:48] = b"\x0f\x01\x14\x24"
    limit, sequence_identity = RUNTIME.compiled_gdt_limit(
        startup, {"virtual_offset": 0, "bytes": len(startup)})
    assert limit == 127 and sequence_identity.startswith("sha256:")
    prefix = bytearray(160)
    prefix[0:8] = bytes((0xbf, 0x16, 0, 0, 0, 0, 0, 0))
    prefix[8:24] = bytes((0x18, 0xe1, 0, 0, 0, 0, 0, 0,
                          0, 0, 0, 0, 0, 0, 0, 0))
    prefix[24:32] = bytes((0x85, 0x10, 0, 0, 8, 0, 0, 0))
    prefix[32:40] = bytes((0x61, 0x01, 44, 0, 0, 0, 0, 0))
    prefix[40:48] = bytes((0x47, 0x01, 0, 0, 2, 0, 0, 0))
    prefix[48:56] = bytes((0x63, 0x10, 44, 0, 0, 0, 0, 0))
    prefix[56:64] = bytes((0x85, 0x10, 0, 0, 6, 0, 0, 0))
    prefix[64:72] = bytes((0xbf, 0x61, 0, 0, 0, 0, 0, 0))
    prefix[72:80] = bytes((0x85, 0x10, 0, 0, 6, 0, 0, 0))
    prefix[96:104] = bytes((0x85, 0xf0, 0, 0, 7, 0, 0, 0))
    prefix[104:112] = bytes((0x95, 0, 0, 0, 0, 0, 0, 0))
    prefix[112:120] = bytes((0x95, 0, 0, 0, 0, 0, 0, 0))
    prefix[128:136] = bytes((0xbf, 0x16, 0, 0, 0, 0, 0, 0))
    prefix[136:152] = bytes((0x18, 0xe1, 0, 0, 0, 0, 0, 0,
                             0, 0, 0, 0, 0, 0, 0, 0))
    prefix[152:160] = bytes((0x85, 0xf0, 0, 0, 9, 0, 0, 0))
    identity = "sha256:" + "12" * 32
    idle_identity = "sha256:" + "34" * 32
    probe = RUNTIME.component_probe_prefix(
        prefix, base,
        {"id": "component", "name": "cpu_startup_entry",
         "virtual_address": base}, 96, 64, [{
             "id": "portal", "index": 7, "portal_offset": 0,
             "direction": "bpf-to-native",
             "provider_kind": "verified-koperation-leaf",
             "semantic_descriptor": {
                 "abi": "direct", "signature": "i64(ptr)",
                 "template": "movq %gs:${1:a}, $0",
                 "constraints": "=r,i,~{dirflag},~{fpsr},~{flags}",
                 "arguments": [{
                     "llvm_prefix": "ptr", "type": "ptr",
                     "value": "dynamic", "value_kind": "dynamic",
                 }],
             },
             "descriptor_identities": [identity], "native_fallback": 0,
         }, {
             "id": "idle-portal", "index": 9, "portal_offset": 56,
             "direction": "bpf-to-native",
             "provider_kind": "verified-koperation-leaf",
             "semantic_descriptor": {
                 "abi": "direct", "signature": "i64(ptr)",
                 "template": "movq %gs:$1, $0",
                 "constraints": "=r,*m,~{dirflag},~{fpsr},~{flags}",
                 "arguments": [{
                     "llvm_prefix": "ptr elementtype(i64)", "type": "ptr",
                     "value": "dynamic", "value_kind": "dynamic",
                 }],
             },
             "descriptor_identities": [idle_identity], "native_fallback": 0,
         }], {
             "arch_cpu_idle_prepare": {
                 "id": "prepare", "name": "arch_cpu_idle_prepare",
                 "virtual_address": base + 112, "implementation": "canonical-bpf",
                 "symbol_type": 2, "donor_resource": False,
             },
             "cpuhp_online_idle": {
                 "id": "online", "name": "cpuhp_online_idle",
                 "virtual_address": base + 128, "implementation": "canonical-bpf",
                 "symbol_type": 2, "donor_resource": False,
             },
         })
    assert probe["fuel"] == 15 and probe["portal_index"] == 7
    assert probe["descriptor_identity"] == identity
    assert probe["idle_portal_index"] == 9
    assert probe["idle_descriptor_identity"] == idle_identity
    assert [(value["name"], value["identity"], value["call_step"])
            for value in probe["idle_component_lineage"]] == [
                ("arch_cpu_idle_prepare", "prepare", 9),
                ("cpuhp_online_idle", "online", 12),
            ]
    assert probe["portal_abi"] == EXECUTOR.PORTAL_ABI_DYNAMIC_GS_LOAD64
    assert probe["idle_portal_abi"] == \
        EXECUTOR.PORTAL_ABI_DYNAMIC_GS_LOAD64
    assert probe["store_offset"] == 44 and probe["store_bytes"] == 4
    assert probe["store_or_mask"] == 2
    assert [value["transition"] for value in probe["steps"]] == [
        "linear", "lddw-continuation", "canonical-bpf-call",
        "verified-koperation-portal", "canonical-bpf-return",
        "successor-state-load", "successor-state-or-immediate",
        "successor-state-store", "canonical-bpf-call",
        "canonical-bpf-return", "linear", "canonical-bpf-call", "linear",
        "lddw-continuation", "verified-koperation-portal"]

    def table_value(physical: int, index: int) -> int:
        offset = physical - cr3 + index * 8
        return struct.unpack_from("<Q", tables, offset)[0]

    address = base
    mask = 0x000ffffffffff000
    pml4e = table_value(cr3, (address >> 39) & 0x1ff)
    pdpte = table_value(pml4e & mask, (address >> 30) & 0x1ff)
    pde = table_value(pdpte & mask, (address >> 21) & 0x1ff)
    pte = table_value(pde & mask, (address >> 12) & 0x1ff)
    assert pte & mask == 0x2000000 and not pte & (1 << 63)
    stack_pte = table_value(pde & mask, ((base + 4096) >> 12) & 0x1ff)
    assert stack_pte & 2 and stack_pte & (1 << 63)
    alias = 0xffff888002000000
    alias_pages = [{
        "virtual_address": alias,
        "physical_address": 0x2000000,
        "permissions": "rx",
        "owners": ["successor-handoff-bridge-alias"],
    }]
    alias_table_pages = RUNTIME.page_table_page_count(
        page_segments, base, {}, alias_pages)
    alias_tables, alias_mappings, alias_cr3 = RUNTIME.instantiate_page_tables(
        page_segments, base, 0x2000000, 12288,
        alias_table_pages * 4096, {}, alias_pages)
    assert len(alias_mappings) == 8
    direct_aliases = RUNTIME.successor_direct_map_aliases(
        page_segments, base, 0x2000000, {}, alias_pages)
    assert len(direct_aliases) == 7
    assert direct_aliases[0] == {
        "virtual_address": 0xffff888002000000,
        "physical_address": 0x2000000,
        "permissions": "rx",
        "owners": ["successor-physical-direct-map",
                   "successor-handoff-bridge-alias"],
    }

    arena_aliases = RUNTIME.successor_arena_aliases(
        page_segments, base, 0x2000000, {})
    arena_tables_count = RUNTIME.page_table_page_count(
        page_segments, base, {}, [*direct_aliases, *arena_aliases])
    _, arena_mappings, _ = RUNTIME.instantiate_page_tables(
        page_segments, base, 0x2000000, 12288,
        arena_tables_count * 4096, {}, [*direct_aliases, *arena_aliases])
    assert any(value["virtual_address"] ==
               RUNTIME.RUNTIME_LAYOUT_ARENA_USER_BASE + 4096 and
               value["physical_address"] == 0x2001000 and
               value["permissions"] == "rw" for value in arena_mappings)

    def alias_table_value(physical: int, index: int) -> int:
        offset = physical - alias_cr3 + index * 8
        return struct.unpack_from("<Q", alias_tables, offset)[0]

    pml4e = alias_table_value(alias_cr3, (alias >> 39) & 0x1ff)
    pdpte = alias_table_value(pml4e & mask, (alias >> 30) & 0x1ff)
    pde = alias_table_value(pdpte & mask, (alias >> 21) & 0x1ff)
    pte = alias_table_value(pde & mask, (alias >> 12) & 0x1ff)
    assert pte & mask == 0x2000000 and not pte & 2 and not pte & (1 << 63)
    try:
        RUNTIME.x86_apply(
            image, 0, base + (1 << 40), 2, 0, base, "overflow")
    except RUNTIME.RuntimeError:
        pass
    else:
        raise AssertionError("overflowing PC32 relocation was admitted")
    check_continuation_manifest()
    check_entrypoint_program_set()
    check_continuation_chain()
    check_continuation_placement()
    print("TARGET_SUCCESSOR_RUNTIME_PASS relocation_math=PASS "
          "section_call_identity=PASS "
          "upstream_kfunc_identity_and_defer=PASS "
          "mutable_arena_root=PASS "
          "compiled_idt_primitives=PASS dwarf_nested_layout=PASS "
          "generated_component_koperation_probe=PASS "
          "compiled_different_digest_replacement=PASS "
          "cr3_page_tables=PASS "
          "wx_resources=PASS continuation_manifest=PASS "
          "entrypoint_program_set=PASS continuation_chain=PASS "
          "continuation_placement=PASS "
          "upstream_jit_publication=PASS "
          "native_fallback=0")
    return 0


def check_placed_fault_region_publication() -> None:
    """A placed set's fixups are published into the image that runs them.

    After handoff no donor adds the regions at run time, so the records, the
    entries and the list linking them all have to be in the image already.
    The layout mirrors struct ebpfos_jit_fault_region as the kernel header
    declares it.
    """
    layout = {
        "region": {"structure_bytes": 64},
        "node": {"offset": 0},
        "start": {"offset": 16},
        "end": {"offset": 24},
        "extable": {"offset": 32},
        "num_exentries": {"offset": 40},
    }
    virtual_base = 0xffffffff90000000
    buffer = bytearray(0x4000)
    segments: list[dict] = []
    symbols = {
        "ebpfos_jit_fault_regions": {
            "virtual_address": virtual_base + 0x100,
            "virtual_offset": 0x100, "bytes": 16},
        "ebpfos_jit_static_fault_regions": {
            "virtual_address": virtual_base + 0x200,
            "virtual_offset": 0x200, "bytes": 64 * 8},
    }
    first_base = virtual_base + 0x1000
    second_base = virtual_base + 0x2000
    placed = [
        {"image_base": first_base, "span_bytes": 0x800,
         "component_identity": "one",
         # deliberately out of address order: search_extable binary-searches
         "exception_table": [
             {"faulting_address": first_base + 0x40, "fixup": 0x11,
              "data": 0x22},
             {"faulting_address": first_base + 0x10, "fixup": 0x33,
              "data": 0x44}]},
        {"image_base": second_base, "span_bytes": 0x400,
         "component_identity": "two",
         "exception_table": [
             {"faulting_address": second_base + 0x20, "fixup": 0x55,
              "data": 0x66}]},
        {"image_base": virtual_base + 0x3000, "span_bytes": 0x100,
         "component_identity": "three", "exception_table": []},
    ]
    result = RUNTIME.publish_placed_fault_regions(
        placed, buffer, segments, virtual_base, symbols, layout)
    assert result is not None
    assert result["region_count"] == 2 and result["entries"] == 3, \
        "a placement without fixups must not take a region"
    first, second = result["regions"]

    table_offset = first["table_address"] - virtual_base
    first_insn = struct.unpack_from("<i", buffer, table_offset)[0]
    second_insn = struct.unpack_from("<i", buffer, table_offset + 12)[0]
    # Emitted in address order, each insn relative to its own location.
    assert first["table_address"] + first_insn == first_base + 0x10, \
        "first entry does not point at the lower faulting address"
    assert first["table_address"] + 12 + second_insn == first_base + 0x40, \
        "entries are not in address order"
    # EX_TYPE_BPF packs bitfields here, not addresses: they move verbatim.
    assert struct.unpack_from("<I", buffer, table_offset + 4)[0] == 0x33
    assert struct.unpack_from("<I", buffer, table_offset + 8)[0] == 0x44

    for index, (region, base, span) in enumerate(
            ((first, first_base, 0x800), (second, second_base, 0x400))):
        at = 0x200 + index * 64
        assert struct.unpack_from("<Q", buffer, at + 16)[0] == base
        assert struct.unpack_from("<Q", buffer, at + 24)[0] == base + span
        assert struct.unpack_from("<Q", buffer, at + 32)[0] == \
            region["table_address"]
        assert region["region_end"] == base + span

    # Walking the published list from the head has to reach every record once
    # and come back, exactly as list_for_each_entry_rcu() would.
    head_address = symbols["ebpfos_jit_fault_regions"]["virtual_address"]
    walked = []
    node = struct.unpack_from("<Q", buffer, 0x100)[0]
    while node != head_address:
        walked.append(node)
        assert len(walked) <= 4, "the published region list does not close"
        node = struct.unpack_from("<Q", buffer, node - virtual_base)[0]
    assert walked == [region["region_address"] for region in result["regions"]], \
        "the published list does not reach the published records in order"
    # And the back links match, so a removal from either end stays consistent.
    back = []
    node = struct.unpack_from("<Q", buffer, 0x108)[0]
    while node != head_address:
        back.append(node)
        assert len(back) <= 4, "the published region list does not close back"
        node = struct.unpack_from("<Q", buffer, node - virtual_base + 8)[0]
    assert back == list(reversed(walked)), "published list back links disagree"

    # A set with no fixups at all publishes nothing.
    assert RUNTIME.publish_placed_fault_regions(
        [{"image_base": first_base, "span_bytes": 0x100,
          "exception_table": []}], bytearray(0x1000), [], virtual_base,
        symbols, layout) is None

    # An image without the list cannot publish into it.
    try:
        RUNTIME.publish_placed_fault_regions(
            placed, bytearray(0x4000), [], virtual_base, {}, layout)
    except RUNTIME.RuntimeError:
        pass
    else:
        raise AssertionError("publication into an image with no list head")

    # A fixup outside the code it belongs to is a mis-carried address.
    try:
        RUNTIME.publish_placed_fault_regions(
            [{"image_base": first_base, "span_bytes": 0x20,
              "exception_table": [{"faulting_address": first_base + 0x40,
                                   "fixup": 0, "data": 0}]}],
            bytearray(0x4000), [], virtual_base, symbols, layout)
    except RUNTIME.RuntimeError:
        pass
    else:
        raise AssertionError("a fault entry outside its own code was published")

    # More regions than the image reserved storage for is refused.
    try:
        RUNTIME.publish_placed_fault_regions(
            placed[:2] * 5, bytearray(0x4000), [], virtual_base, symbols,
            layout)
    except RUNTIME.RuntimeError:
        pass
    else:
        raise AssertionError("more regions than reserved storage were published")


def check_placed_fault_sink_probe() -> None:
    """The sink is live only when the image's fault path reaches the search.

    Carrying the registry symbols is not enough: an image whose
    search_exception_tables() never calls ebpfos_jit_search_extables() would
    register regions nothing consults, so a placement must stay unenterable.
    """
    virtual_base = 0xffffffff90000000
    buffer = bytearray(0x4000)
    symbols = {
        "ebpfos_jit_search_extables": {
            "virtual_address": virtual_base + 0x2000,
            "virtual_offset": 0x2000, "bytes": 0x80,
            "implementation": "canonical-bpf"},
        "ebpfos_jit_fault_regions": {
            "virtual_address": virtual_base + 0x100,
            "virtual_offset": 0x100, "bytes": 16},
        "ebpfos_jit_static_fault_regions": {
            "virtual_address": virtual_base + 0x200,
            "virtual_offset": 0x200, "bytes": 64 * 8},
        "search_exception_tables": {
            "virtual_address": virtual_base + 0x1000,
            "virtual_offset": 0x1000, "bytes": 0x20,
            "implementation": "canonical-bpf"},
    }
    # An image whose fault path does not reach the search has no sink, even
    # with every registry symbol present and the search right there.
    assert RUNTIME.placed_fault_sink(buffer, symbols) is None, \
        "inert bytes were accepted as a fault fixup sink"

    # The placed canonical BPF body calls the search with a pseudo-call.
    at = 0x1000 + 0x10
    displacement = ((symbols["ebpfos_jit_search_extables"]["virtual_address"] -
                     (virtual_base + at + 8)) // 8)
    struct.pack_into("<BBhi", buffer, at, RUNTIME.BPF_CALL,
                     RUNTIME.BPF_PSEUDO_CALL << 4, 0, displacement)
    sink = RUNTIME.placed_fault_sink(buffer, symbols)
    assert sink is not None and sink["call_offset"] == 0x10, \
        "the image's own BPF pseudo-call to the search was not found"
    assert sink["search_extables"] == virtual_base + 0x2000
    assert sink["native_fallback"] == 0 and sink["donor_resource"] is False

    # A call that lands somewhere else is not this sink.
    struct.pack_into("<i", buffer, at + 4, displacement + 1)
    assert RUNTIME.placed_fault_sink(buffer, symbols) is None, \
        "a branch to another target was accepted as the sink"

    # Missing any half of the registry leaves no sink either.
    struct.pack_into("<i", buffer, at + 4, displacement)
    for absent in ("ebpfos_jit_fault_regions",
                   "ebpfos_jit_static_fault_regions",
                   "ebpfos_jit_search_extables", "search_exception_tables"):
        partial = {name: value for name, value in symbols.items()
                   if name != absent}
        assert RUNTIME.placed_fault_sink(buffer, partial) is None, \
            "a sink was claimed without " + absent


if __name__ == "__main__":
    raise SystemExit(main())
