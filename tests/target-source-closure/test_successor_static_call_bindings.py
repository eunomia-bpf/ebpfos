#!/usr/bin/env python3
"""Check successor static-call metadata extraction fails closed."""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile


ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))

import target_successor_image as IMAGE  # noqa: E402
import target_successor_runtime as RUNTIME  # noqa: E402


def relocation(offset: int, relocation_type: int, symbol: str,
               symbol_index: int, addend: int = 0) -> dict[str, object]:
    return {
        "target_index": 1, "offset": offset, "type": relocation_type,
        "symbol": symbol, "symbol_table_index": 7,
        "symbol_index": symbol_index, "addend": addend,
    }


def parsed(target_load: bytes = b"\x48\x8b\x50\x10") -> dict[str, object]:
    sequence = (b"\x48\x8b\x05\x00\x00\x00\x00" + target_load +
                b"\x48\xc7\xc7\x00\x00\x00\x00" +
                b"\x48\xc7\xc6\x00\x00\x00\x00" +
                b"\xe8\x00\x00\x00\x00")
    assert len(sequence) == 30
    return {
        "data": sequence,
        "sections": [{"index": 1, "offset": 0, "size": len(sequence)}],
        "relocations": [
            relocation(3, 2, "configured_provider", 11),
            relocation(14, 11, "static_call_key", 12),
            relocation(21, 11, "static_call_template", 13),
            relocation(26, 4, "__static_call_update", 14),
        ],
    }


def check_entrypoint_role_contract() -> None:
    """Role designation must stay inside this closure and be unambiguous."""
    inside_a = "sha256:" + "11" * 32
    inside_b = "sha256:" + "22" * 32
    outside = "sha256:" + "33" * 32
    closure = frozenset((inside_a, inside_b))
    closure_sha = "sha256:" + "ab" * 32
    with tempfile.TemporaryDirectory() as raw:
        path = pathlib.Path(raw) / "roles.json"

        def designate(records):
            path.write_text(json.dumps(records))
            return IMAGE.entrypoint_role_contract(
                str(path), closure, closure_sha)

        first = {"component_identity": inside_a, "role_type": 0x5150,
                 "method_id": 0}
        second = {"component_identity": inside_b, "role_type": 0x5151,
                  "method_id": 1}
        roles = designate([first, second])
        assert [role["role_type"] for role in roles] == [0x5150, 0x5151]
        assert roles[0]["contract_digest"] == \
            IMAGE.entrypoint_role_contract_digest(
                inside_a, 0x5150, 0, closure_sha)
        # The digest is closure-bound, so the same role against another image
        # is a different contract.
        assert IMAGE.entrypoint_role_contract_digest(
            inside_a, 0x5150, 0, "sha256:" + "cd" * 32) != \
            roles[0]["contract_digest"]
        # Handle and method are both inside the contract.
        assert IMAGE.entrypoint_role_contract_digest(
            inside_a, 0x5151, 0, closure_sha) != roles[0]["contract_digest"]
        assert IMAGE.entrypoint_role_contract_digest(
            inside_a, 0x5150, 1, closure_sha) != roles[0]["contract_digest"]
        # Nothing designated places nothing.
        assert IMAGE.entrypoint_role_contract(None, closure, closure_sha) is None

        refusals = (
            ("no designation", []),
            ("a component outside the image",
             [{"component_identity": outside, "role_type": 0x5150,
               "method_id": 0}]),
            ("one component twice", [first, dict(second,
                                                 component_identity=inside_a)]),
            ("one handle twice", [first, dict(second, role_type=0x5150)]),
            ("an unbound handle", [dict(first, role_type=0)]),
            ("an out-of-range method", [dict(first, method_id=1 << 32)]),
            ("a truncated identity",
             [dict(first, component_identity="sha256:11")]),
            ("an incomplete designation", [{"component_identity": inside_a}]),
        )
        for label, records in refusals:
            try:
                designate(records)
            except (IMAGE.ImageError, ValueError):
                continue
            raise AssertionError("entrypoint role contract admitted " + label)


def check_entrypoint_program_scope_is_authenticated() -> None:
    """A program's component set comes from the unit's own evidence."""
    first = "sha256:" + "11" * 32
    second = "sha256:" + "22" * 32
    with tempfile.TemporaryDirectory() as raw:
        directory = pathlib.Path(raw)
        path = directory / "unit.json"

        def scope(manifest):
            path.write_text(json.dumps(manifest))
            return IMAGE.entrypoint_program_scope(str(path))

        # A unit whose identities and layout agree is one program.
        assert scope({
            "artifact_kind":
                "ebpfos-independent-component-verifier-unit-v1",
            "component_identities": [first, second],
            "component_layout": [{"component_identity": first},
                                 {"component_identity": second}],
        }) == frozenset((first, second))
        # No program named at all is not an error: the scope is optional and
        # its absence means the caller did not supply one.
        assert IMAGE.entrypoint_program_scope(None) is None
        refusals = (
            ("another artifact kind", {
                "artifact_kind": "something-else",
                "component_identities": [first],
                "component_layout": [{"component_identity": first}]}),
            ("no components", {
                "artifact_kind":
                    "ebpfos-independent-component-verifier-unit-v1",
                "component_identities": [],
                "component_layout": [{"component_identity": first}]}),
            ("a layout that disagrees", {
                "artifact_kind":
                    "ebpfos-independent-component-verifier-unit-v1",
                "component_identities": [first],
                "component_layout": [{"component_identity": second}]}),
            ("a malformed identity", {
                "artifact_kind":
                    "ebpfos-independent-component-verifier-unit-v1",
                "component_identities": ["sha256:11"],
                "component_layout": [{"component_identity": "sha256:11"}]}),
        )
        for label, manifest in refusals:
            try:
                scope(manifest)
            except (IMAGE.ImageError, ValueError):
                continue
            raise AssertionError("entrypoint program scope admitted " + label)


def check_roles_are_bounded_by_the_program() -> None:
    """A role outside the published program is refused, not truncated.

    The kernel binds one role list per independently verified program.  A
    contract derived from a whole image can name more components than that
    program contains -- and more than the ABI has slots for -- so the
    program's own authenticated component set is what bounds the designation.
    """
    inside = "sha256:" + "11" * 32
    outside = "sha256:" + "22" * 32
    closure = frozenset((inside, outside))
    closure_sha = "sha256:" + "ab" * 32
    with tempfile.TemporaryDirectory() as raw:
        path = pathlib.Path(raw) / "roles.json"
        path.write_text(json.dumps([
            {"component_identity": inside, "role_type": 0x5150,
             "method_id": 0},
            {"component_identity": outside, "role_type": 0x5151,
             "method_id": 0}]))
        # Without a program scope both components are admissible, because the
        # image does contain both.
        assert len(IMAGE.entrypoint_role_contract(
            str(path), closure, closure_sha)) == 2
        # Scoped to a program containing only one of them, the other is
        # refused rather than silently dropped from the list.
        try:
            IMAGE.entrypoint_role_contract(
                str(path), closure, closure_sha, frozenset((inside,)))
        except IMAGE.ImageError:
            pass
        else:
            raise AssertionError(
                "a role outside the published program was admitted")


def check_the_bound_refuses_an_oversized_program() -> None:
    """A program exceeding the kernel's slots fails closed.

    The bound is applied to the designation itself, so an oversized contract
    is refused where the cause is still visible instead of being cut down to
    the first slots.
    """
    closure = frozenset("sha256:" + "%064x" % (0x10 + value)
                        for value in range(0, 70))
    closure_sha = "sha256:" + "ab" * 32
    with tempfile.TemporaryDirectory() as raw:
        path = pathlib.Path(raw) / "roles.json"
        path.write_text(json.dumps([
            {"component_identity": identity, "role_type": 0x5150 + index,
             "method_id": 0}
            for index, identity in enumerate(sorted(closure))]))
        try:
            IMAGE.entrypoint_role_contract(
                str(path), closure, closure_sha, closure)
        except (IMAGE.ImageError, RUNTIME.RuntimeError, ValueError):
            pass
        else:
            raise AssertionError(
                "an oversized role contract was admitted")


def check_roles_are_bounded_by_the_package_not_the_edge_manifest() -> None:
    """A role costs a package entry, so the package's bound is the one.

    The continuation manifest's 64-entry limit belongs to its edges.  Using
    it for roles admitted four times as many as any package can publish, so a
    contract could pass this stage and be unpublishable later with nothing
    left to say why.
    """
    assert IMAGE.PACKAGE_MAX_ROLE_ENTRIES == 16
    closure_sha = "sha256:" + "ab" * 32

    def designate(count):
        # Leading bytes must be non-zero: the identity decoder refuses an
        # all-zero component id, as the kernel does.
        records = [{"component_identity": "sha256:%02x%062x" % (index, index),
                    "role_type": 0x5150 + index, "method_id": 0}
                   for index in range(1, count + 1)]
        closure = frozenset(r["component_identity"] for r in records)
        with tempfile.TemporaryDirectory() as raw:
            path = pathlib.Path(raw) / "roles.json"
            path.write_text(json.dumps(records))
            return IMAGE.entrypoint_role_contract(
                str(path), closure, closure_sha, None)

    assert len(designate(IMAGE.PACKAGE_MAX_ROLE_ENTRIES)) == 16
    try:
        designate(IMAGE.PACKAGE_MAX_ROLE_ENTRIES + 1)
    except IMAGE.ImageError:
        pass
    else:
        raise AssertionError("more roles than a package can publish were "
                             "admitted")


def check_continuation_edge_contract() -> None:
    """Crossings must stay inside the closure and match its designations."""
    inside_a = "sha256:" + "11" * 32
    inside_b = "sha256:" + "22" * 32
    outside = "sha256:" + "33" * 32
    closure = frozenset((inside_a, inside_b))
    closure_sha = "sha256:" + "ab" * 32
    with tempfile.TemporaryDirectory() as raw:
        directory = pathlib.Path(raw)
        role_path = directory / "roles.json"
        role_path.write_text(json.dumps([
            {"component_identity": inside_a, "role_type": 0x5150,
             "method_id": 0},
            {"component_identity": inside_b, "role_type": 0x5151,
             "method_id": 1}]))
        roles = IMAGE.entrypoint_role_contract(
            str(role_path), closure, closure_sha)
        edge_path = directory / "edges.json"

        def authenticate(records, designated=roles):
            edge_path.write_text(json.dumps(records))
            return IMAGE.continuation_edge_contract(
                str(edge_path), designated, closure)
        crossing = {
            "source_component_identity": inside_a,
            "destination_component_identity": inside_b,
            "disposition": RUNTIME.CONTINUATION_DISPOSITION_CONTINUE,
            "transport_kind": RUNTIME.CONTINUATION_TRANSPORT_SCALAR,
            "scalar_limits": [131072, 4096, 0, 0],
            "boundary_digest": "sha256:" + "aa" * 32,
        }
        contract = authenticate([crossing])
        edge = contract["edges"][0]
        # The handle and contract come from the designation, not the caller.
        assert edge["destination_role_type"] == 0x5151
        assert edge["destination_method_id"] == 1
        assert edge["destination_contract_digest"] == roles[1]["contract_digest"]
        # A role nothing enters is reported rather than dropped.
        assert contract["unreached_roles"] == [inside_a]
        assert contract["contract_digest"].startswith("sha256:")
        assert IMAGE.continuation_edge_contract(None, roles, closure) is None

        # The same crossing declared against another image yields a different
        # contract, because the designation it resolves to is closure-bound.
        other = IMAGE.entrypoint_role_contract(
            str(role_path), closure, "sha256:" + "cd" * 32)
        assert authenticate([crossing], other)["contract_digest"] != \
            contract["contract_digest"]

        refusals = (
            ("no crossing", []),
            ("a source outside the image",
             [dict(crossing, source_component_identity=outside)]),
            ("an undesignated destination",
             [dict(crossing, destination_component_identity=outside)]),
            ("a self crossing",
             [dict(crossing, destination_component_identity=inside_a,
                   source_component_identity=inside_a)]),
            ("raw pointer transport", [dict(crossing, transport_kind=2)]),
            ("an unknown disposition", [dict(crossing, disposition=9)]),
            ("the wrong slot count",
             [dict(crossing, scalar_limits=[1, 2, 3])]),
            ("a malformed boundary digest",
             [dict(crossing, boundary_digest="sha256:beef")]),
            ("a repeated crossing", [crossing, dict(crossing)]),
            ("an incomplete record",
             [{key: value for key, value in crossing.items()
               if key != "disposition"}]),
        )
        for label, records in refusals:
            try:
                authenticate(records)
            except (IMAGE.ImageError, RUNTIME.RuntimeError, ValueError):
                continue
            raise AssertionError("continuation edge contract admitted " + label)
        # Edges without designated roles are refused outright.
        try:
            authenticate([crossing], None)
        except IMAGE.ImageError:
            pass
        else:
            raise AssertionError("continuation edges bound no designated role")
        # A contract carrying more crossings than the ABI has slots is refused
        # rather than truncated: the kernel publishes one slot per edge, so a
        # shortened list would silently drop authenticated crossings.  The
        # sources are made distinct so every record is a genuine crossing
        # rather than a repeat of another.
        crowded = [
            dict(crossing,
                 source_component_identity="sha256:" +
                     "%032x" % (0x41 + n) + "%032x" % (0x42 + n),
                 boundary_digest="sha256:" +
                     "%032x" % (0x51 + n) + "%032x" % (0x52 + n))
            for n in range(RUNTIME.CONTINUATION_EDGE_MAX_ENTRIES + 1)]
        crowded_closure = closure | frozenset(
            record["source_component_identity"] for record in crowded)
        edge_path.write_text(json.dumps(crowded))
        try:
            IMAGE.continuation_edge_contract(
                str(edge_path), roles, crowded_closure)
        except IMAGE.ImageError:
            pass
        else:
            raise AssertionError("an oversized crossing set was published")

def check_image_contract_binds_the_runtime_chain() -> None:
    """An image-authenticated crossing must bind only under its own contract.

    The image derives a role's contract digest from its closure and the
    runtime refuses an edge whose destination contract disagrees with the
    member it binds.  Together those two checks are what stop a role
    designated for one image from being bound in another, so exercise them as
    one path rather than trusting each half separately.
    """
    inside_a = "sha256:" + "11" * 32
    inside_b = "sha256:" + "22" * 32
    closure = frozenset((inside_a, inside_b))
    closure_sha = "sha256:" + "ab" * 32
    with tempfile.TemporaryDirectory() as raw:
        directory = pathlib.Path(raw)
        role_path = directory / "roles.json"
        role_path.write_text(json.dumps([
            {"component_identity": inside_b, "role_type": 0x5151,
             "method_id": 1}]))
        roles = IMAGE.entrypoint_role_contract(
            str(role_path), closure, closure_sha)
        edge_path = directory / "edges.json"
        edge_path.write_text(json.dumps([{
            "source_component_identity": inside_a,
            "destination_component_identity": inside_b,
            "disposition": RUNTIME.CONTINUATION_DISPOSITION_COMPLETE,
            "transport_kind": RUNTIME.CONTINUATION_TRANSPORT_SCALAR,
            "scalar_limits": [0, 0, 0, 0],
            "boundary_digest": "sha256:" + "aa" * 32,
        }]))
        contract = IMAGE.continuation_edge_contract(
            str(edge_path), roles, closure)
        edge = dict(contract["edges"][0])

        member = {
            "component_identity": inside_b,
            "role_type": roles[0]["role_type"],
            "method_id": roles[0]["method_id"],
            "contract_digest": roles[0]["contract_digest"],
            "content_digest": "sha256:" + "5c" * 32,
        }
        edge["destination_content_digest"] = member["content_digest"]
        chain = RUNTIME.continuation_chain([member], [edge])
        assert chain["edge_count"] == 1
        assert len(chain["manifest"]) == RUNTIME.CONTINUATION_MANIFEST_BYTES
        # The contract digest the image derived is what the kernel receives.
        body = chain["manifest"][RUNTIME.CONTINUATION_MANIFEST_HEADER.size:]
        assert body[160:192] == bytes.fromhex(
            roles[0]["contract_digest"].removeprefix("sha256:"))

        # The same role designated against another closure does not bind.
        stale = IMAGE.entrypoint_role_contract(
            str(role_path), closure, "sha256:" + "cd" * 32)
        assert stale[0]["contract_digest"] != roles[0]["contract_digest"]
        try:
            RUNTIME.continuation_chain(
                [dict(member, contract_digest=stale[0]["contract_digest"])],
                [edge])
        except RUNTIME.RuntimeError:
            pass
        else:
            raise AssertionError("a cross-image role contract was bound")


def main() -> int:
    bindings = IMAGE.static_call_bindings(parsed())
    assert len(bindings) == 1
    binding = bindings[0]
    assert binding["configuration_symbol"] == "configured_provider"
    assert binding["configuration_offset"] == 0x10
    assert binding["configuration_addressing"] == "pointer-to-object"
    assert binding["key_symbol"] == "static_call_key"
    assert binding["trampoline_symbol"] == "static_call_template"
    direct_sequence = (b"\x48\x8b\x15\x00\x00\x00\x00" +
                       b"\x48\xc7\xc7\x00\x00\x00\x00" +
                       b"\x48\xc7\xc6\x00\x00\x00\x00" +
                       b"\xe8\x00\x00\x00\x00")
    direct = {
        "data": direct_sequence,
        "sections": [{"index": 1, "offset": 0,
                      "size": len(direct_sequence)}],
        "relocations": [
            relocation(3, 2, "configured_provider", 11, 12),
            relocation(10, 11, "static_call_key", 12),
            relocation(17, 11, "static_call_template", 13),
            relocation(22, 4, "__static_call_update", 14, -4),
        ],
    }
    direct_binding = IMAGE.static_call_bindings(direct)[0]
    assert direct_binding["configuration_symbol"] == "configured_provider"
    assert direct_binding["configuration_offset"] == 16
    assert direct_binding["configuration_addressing"] == "object-slot"
    immediate_sequence = (b"\x48\xc7\xc7\x00\x00\x00\x00" +
                          b"\x48\xc7\xc6\x00\x00\x00\x00" +
                          b"\x48\xc7\xc2\x00\x00\x00\x00" +
                          b"\xe9\x00\x00\x00\x00")
    immediate = {
        "data": immediate_sequence,
        "sections": [{"index": 1, "offset": 0,
                      "size": len(immediate_sequence)}],
        "relocations": [
            relocation(3, 11, "static_call_key", 12),
            relocation(10, 11, "static_call_template", 13),
            relocation(17, 11, "selected_target", 15),
            relocation(22, 4, "__static_call_update", 14, -4),
        ],
    }
    immediate_binding = IMAGE.static_call_bindings(immediate)[0]
    assert immediate_binding["configuration_symbol"] == "static_call_key"
    assert immediate_binding["configuration_offset"] == 0
    assert immediate_binding["configuration_addressing"] == "object-slot"
    unsafe_immediate = {**immediate,
                        "relocations": immediate["relocations"][:2] +
                        immediate["relocations"][3:]}
    try:
        IMAGE.static_call_bindings(unsafe_immediate)
    except IMAGE.ImageError:
        pass
    else:
        raise AssertionError("unrelocated dynamic target was accepted")
    hoisted_data = (b"\x48\xc7\xc7\x00\x00\x00\x00" +
                    b"\x48\xc7\xc6\x00\x00\x00\x00" + b"\x90" * 18 +
                    b"\x48\xc7\xc2\x00\x00\x00\x00" +
                    b"\xe8\x00\x00\x00\x00")
    hoisted = {
        "data": hoisted_data,
        "sections": [{"index": 1, "offset": 0, "size": len(hoisted_data)}],
        "symbols": [{"type": 2, "section_index": 1, "value": 0,
                     "size": len(hoisted_data)}],
        "relocations": [
            relocation(3, 11, "static_call_key", 12),
            relocation(10, 11, "static_call_template", 13),
            relocation(35, 11, "selected_target", 15),
            relocation(40, 4, "__static_call_update", 14, -4),
        ],
    }
    for item in hoisted["relocations"][:2]:
        item["symbol_type"] = 0
        item["symbol_section"] = "SHN_UNDEF"
    hoisted_binding = IMAGE.static_call_bindings(hoisted)[0]
    assert hoisted_binding["configuration_symbol"] == "static_call_key"
    outside_extent = {**hoisted, "symbols": [
        {"type": 2, "section_index": 1, "value": 0, "size": 20}]}
    assert IMAGE.static_call_bindings(outside_extent) == []
    unsafe_direct = {**direct, "data": b"\x48\x8b\x0d" + direct_sequence[3:]}
    try:
        IMAGE.static_call_bindings(unsafe_direct)
    except IMAGE.ImageError:
        pass
    else:
        raise AssertionError("unrecognised direct static-call load was accepted")
    dynamic = {**direct, "data": direct_sequence[:7] + b"\x90" * 14 +
               direct_sequence[-5:]}
    assert IMAGE.static_call_bindings(dynamic) == []
    address_reference = {**direct, "relocations": [
        relocation(0, 1, "__static_call_update", 14)]}
    assert IMAGE.static_call_bindings(address_reference) == []
    base = 0xFFFFFFFF90000000
    runtime = bytearray(128)
    runtime[0:8] = (base + 16).to_bytes(8, "little")
    runtime[32:40] = (base + 64).to_bytes(8, "little")
    target, functions = RUNTIME.static_call_runtime_target(
        runtime, base, {"virtual_address": base, "bytes": 8}, binding,
        {base + 64: [{"id": "canonical", "name": "provider"}]})
    assert target == base + 64 and functions[0]["name"] == "provider"
    direct_runtime = bytearray(128)
    direct_runtime[16:24] = (base + 64).to_bytes(8, "little")
    target, functions = RUNTIME.static_call_runtime_target(
        direct_runtime, base, {"virtual_address": base, "bytes": 24},
        direct_binding, {base + 64: [{"id": "direct", "name": "provider"}]})
    assert target == base + 64 and functions[0]["id"] == "direct"
    unsafe_addressing = {**direct_binding,
                         "configuration_addressing": "opaque"}
    try:
        RUNTIME.static_call_runtime_target(
            direct_runtime, base, {"virtual_address": base, "bytes": 24},
            unsafe_addressing, {base + 64: [{"id": "direct"}]})
    except RUNTIME.RuntimeError:
        pass
    else:
        raise AssertionError("opaque static-call carrier was accepted")
    runtime[32:40] = bytes(8)
    try:
        RUNTIME.static_call_runtime_target(
            runtime, base, {"virtual_address": base, "bytes": 8}, binding,
            {base + 64: [{"id": "canonical", "name": "provider"}]})
    except RUNTIME.RuntimeError:
        pass
    else:
        raise AssertionError("non-canonical static-call target was accepted")
    malformed = parsed(b"\x48\x8b\x58\x10")
    try:
        IMAGE.static_call_bindings(malformed)
    except IMAGE.ImageError:
        pass
    else:
        raise AssertionError("unrecognised static-call target load was accepted")
    missing = parsed()
    missing["relocations"] = missing["relocations"][1:]
    try:
        IMAGE.static_call_bindings(missing)
    except IMAGE.ImageError:
        pass
    else:
        raise AssertionError("missing static-call configuration was accepted")
    check_entrypoint_role_contract()
    check_entrypoint_program_scope_is_authenticated()
    check_roles_are_bounded_by_the_program()
    check_the_bound_refuses_an_oversized_program()
    check_continuation_edge_contract()
    check_roles_are_bounded_by_the_package_not_the_edge_manifest()
    check_image_contract_binds_the_runtime_chain()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
