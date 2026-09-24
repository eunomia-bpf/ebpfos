#!/usr/bin/env python3
"""Check that role programs bind one real artifact per designated role."""

from __future__ import annotations

import hashlib
import json
import pathlib
import struct
import sys
import tempfile


ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))

import upstream_jit_artifact as ARTIFACT  # noqa: E402
import upstream_jit_binding as BINDING  # noqa: E402

VERIFIER_SHA = "11" * 32
JIT_SHA = "22" * 32


def instruction(opcode: int, registers: int, offset: int, immediate: int) -> bytes:
    return struct.pack("<BBhi", opcode, registers, offset, immediate)


def build_artifact(request: bytes, *, translated: bytes, code: bytes = b"\x90" * 8,
                   relocation_kind: int | None = None,
                   version: int = 4, program_id: int = 7,
                   corrupt_magic: bool = False,
                   relocation_value: int = 0x1234,
                   relocation_width: int = 8,
                   entry_address: int = 0xFFFFFFFFC0000000) -> bytes:
    """Emit a real artifact in the committed export format."""
    magic = {3: b"EBPFJIT3", 4: b"EBPFJIT4"}[version]
    layout = {3: ARTIFACT.HEADER_V3, 4: ARTIFACT.HEADER}[version]
    table = ARTIFACT.FUNCTION.pack(entry_address, 0, len(code), 0)
    relocations = b""
    if relocation_kind is not None:
        relocations = ARTIFACT.RELOCATION.pack(
            0, relocation_kind, relocation_width, relocation_value, 0, 0,
            b"\0" * 48)
    exceptions = b""
    head = [
        magic, version, layout.size, 1, 1, program_id, 0,
        len(request), len(translated), len(code), entry_address,
        0, 0, 0, 0, b"\0" * 8,
        hashlib.sha256(request).digest(),
        hashlib.sha256(translated).digest(),
        hashlib.sha256(code).digest(),
        VERIFIER_SHA.encode() + b"\0", JIT_SHA.encode() + b"\0", bytes(6),
        1, ARTIFACT.FUNCTION.size, hashlib.sha256(table).digest(),
        len(relocations) // ARTIFACT.RELOCATION.size, ARTIFACT.RELOCATION.size,
        hashlib.sha256(relocations).digest(),
    ]
    if version >= 4:
        head += [0, ARTIFACT.EXCEPTION.size, hashlib.sha256(exceptions).digest()]
    body = layout.pack(*head) + table + code + translated + relocations + \
        exceptions
    if corrupt_magic:
        body = b"EBPFJIT9" + body[8:]
    return body


def build_request(program: bytes) -> bytes:
    """Emit a request in the ABI the binding reads, carrying this program."""
    header = BINDING.REQUEST_PREFIX.size
    return BINDING.REQUEST_PREFIX.pack(
        BINDING.REQUEST_MAGIC, BINDING.REQUEST_VERSION, header,
        len(program) // 8, 0, header) + program


def build_manifest(image_sha: str) -> dict:
    """The role's own request manifest, with no call site to project."""
    return {
        "request_identity": "sha256:" + "5e" * 32,
        "inputs": {"successor_image_manifest_sha256": image_sha},
        "root": {"compiler_call_relocations": [], "component_layout": []},
    }


def contract(identities):
    """The image-side contract these role programs must bind back to."""
    roles = [{"component_identity": identity, "role_type": 0x5150 + index,
              "method_id": index,
              "contract_digest": "sha256:" + ("%02x" % (0xC0 + index)) * 32}
             for index, identity in enumerate(identities)]
    edges = [{"source_component_identity": "sha256:" + "99" * 32,
              "destination_component_identity": role["component_identity"],
              "destination_role_type": role["role_type"],
              "destination_method_id": role["method_id"],
              "destination_contract_digest": role["contract_digest"]}
             for role in roles]
    return {"roles": roles, "edges": edges}


def resolve(members, designated):
    return BINDING.role_program_members(
        designated, members, verifier_source_sha256=VERIFIER_SHA,
        jit_source_sha256=JIT_SHA)


def check_role_emitter() -> None:
    """A role is its entry plus the callees that entry can actually reach."""
    call = lambda target, here: instruction(0x85, 0x10, 0, target - here - 1)
    exit_ = instruction(0x95, 0, 0, 0)
    mov = instruction(0xB7, 0, 0, 1)
    # 0..1 entry (calls the leaf at 6), 2..5 unreachable, 6..7 leaf.
    program = (call(6, 0) + exit_ +
               mov + mov + mov + exit_ +
               mov + exit_)
    entries = [0, 2, 6]
    assert BINDING.role_reachable_closure(program, 0, entries) == [0, 6]
    assert BINDING.role_reachable_closure(program, 2, entries) == [2]

    emitted = BINDING.emit_role_program(program, 0, entries)
    # The unreachable subprogram is not carried, so the role is 4 not 8.
    assert emitted["instructions"] == 4
    assert emitted["source_subprograms"] == [0, 6]
    assert emitted["subprogram_entries"] == [0, 2]
    # The call was rewritten for the new position, not copied verbatim.
    _, _, _, immediate = struct.unpack_from("<BBhi", emitted["program"], 0)
    assert immediate == 1
    _, _, _, original = struct.unpack_from("<BBhi", program, 0)
    assert original == 5
    # The leaf body survives byte for byte.
    assert emitted["program"][16:32] == program[48:64]

    request = BINDING.emit_role_request(emitted["program"])
    assert BINDING.role_program_request_program(request) == emitted["program"]

    escaping = call(99, 0) + exit_ + mov + exit_
    marker = (instruction(0x85, 0, 0, BINDING.BPF_FUNC_KTIME_GET_NS) + exit_ +
              mov + exit_)
    refusals = (
        ("a call outside the declared subprograms", escaping, 0, [0, 2]),
        ("a discard marker in the closure", marker, 0, [0, 2]),
        ("an entry that is not a subprogram", program, 1, entries),
        ("unsorted subprogram entries", program, 0, [0, 6, 2]),
        ("entries that miss the program entry", program, 2, [2, 6]),
        ("an entry outside the program", program, 0, [0, 2, 600]),
    )
    for label, body, entry, declared in refusals:
        try:
            BINDING.emit_role_program(body, entry, declared)
        except BINDING.BindingError:
            continue
        raise AssertionError("role emitter admitted " + label)
    for label, body in (("a misaligned program", b"\x00" * 6),
                        ("an empty program", b"")):
        try:
            BINDING.emit_role_request(body)
        except BINDING.BindingError:
            continue
        raise AssertionError("role request admitted " + label)


def check_role_set_emitter() -> None:
    """Emission is driven by the image's roles and the unit's entries."""
    call = lambda target, here: instruction(0x85, 0x10, 0, target - here - 1)
    exit_ = instruction(0x95, 0, 0, 0)
    mov = instruction(0xB7, 0, 0, 1)
    # 0..1 first role (calls the shared leaf), 2..3 second role (distinct
    # body, also calls it), 4..5 the shared leaf.
    program = (call(4, 0) + exit_ +
               mov + call(4, 3) +
               mov + exit_)
    entries = [0, 2, 4]
    first = "sha256:" + "11" * 32
    second = "sha256:" + "22" * 32
    designated = contract([first, second])
    layout = [{"component_identity": first, "unit_entry_instruction": 0},
              {"component_identity": second, "unit_entry_instruction": 2}]
    with tempfile.TemporaryDirectory() as raw:
        directory = pathlib.Path(raw)
        emitted = BINDING.emit_role_program_set(
            designated, program, entries, layout, directory)
        assert [record["role_type"] for record in emitted] == [0x5150, 0x5151]
        # Each role carries the shared leaf: both are independently loadable.
        assert [record["instructions"] for record in emitted] == [4, 4]
        assert emitted[0]["source_subprograms"] == [0, 4]
        assert emitted[1]["source_subprograms"] == [2, 4]
        # Distinct bodies mean distinct artifacts and distinct requests.
        assert emitted[0]["program_digest"] != emitted[1]["program_digest"]
        assert emitted[0]["request_digest"] != emitted[1]["request_digest"]
        for record in emitted:
            body = pathlib.Path(record["program"]).read_bytes()
            request = pathlib.Path(record["request"]).read_bytes()
            assert BINDING.role_program_request_program(request) == body
            assert record["contract_digest"].startswith("sha256:")

        # Two roles over one entry are the same program under two handles.
        same = [{"component_identity": first, "unit_entry_instruction": 0},
                {"component_identity": second, "unit_entry_instruction": 0}]
        try:
            BINDING.emit_role_program_set(
                designated, program, entries, same, directory)
        except BINDING.BindingError:
            pass
        else:
            raise AssertionError("two roles emitted the same program")

        refusals = (
            ("a role with no entry in the unit", designated, layout[:1]),
            ("a unit naming one component twice", designated,
             layout + [dict(layout[0])]),
            ("a layout without entries", designated, []),
        )
        for label, designation, records in refusals:
            try:
                BINDING.emit_role_program_set(
                    designation, program, entries, records, directory)
            except BINDING.BindingError:
                continue
            raise AssertionError("role set emission admitted " + label)

        # A designated role the chain never enters is not emitted.
        unreached = dict(designated)
        unreached["edges"] = [edge for edge in designated["edges"]
                              if edge["destination_component_identity"] == first]
        try:
            BINDING.emit_role_program_set(
                unreached, program, entries, layout, directory)
        except BINDING.BindingError:
            pass
        else:
            raise AssertionError("an unreached role was emitted")


def check_typed_role_preserves_its_arena_request_environment() -> None:
    """A typed root keeps instruction zero and the arena map declaration."""
    lddw = instruction(0x18, 0x10, 0, 1) + bytes(8)
    cast = instruction(0xBF, 0x11, 1, 1)
    load = instruction(0x61, 0x11, 0, 0)
    exit_ = instruction(0x95, 0, 0, 0)
    program = lddw + cast + load + exit_
    identity = "sha256:" + "33" * 32
    designated = contract([identity])
    arena_header = bytearray(BINDING.REQUEST_ARENA_PREFIX.size)
    BINDING.REQUEST_ARENA_PREFIX.pack_into(
        arena_header, 0, BINDING.REQUEST_MAGIC, BINDING.REQUEST_VERSION,
        len(arena_header), len(program) // 8, 1, len(arena_header),
        4096, 0, 0, 0, 0, 0, 0, 0)
    template = bytes(arena_header) + program
    with tempfile.TemporaryDirectory() as raw:
        directory = pathlib.Path(raw)
        emitted = BINDING.emit_role_program_set(
            designated, program, [0],
            [{"component_identity": identity,
              "unit_entry_instruction": 0}], directory,
            request_template=template)
        assert emitted[0]["instructions"] == len(program) // 8
        request = pathlib.Path(emitted[0]["request"]).read_bytes()
        fields = BINDING.REQUEST_ARENA_PREFIX.unpack_from(request)
        assert fields[3] == len(program) // 8
        assert fields[4] == 1 and fields[6] == 4096
        assert BINDING.role_program_request_program(request) == program

        # The atomic publisher must emit the same typed request.  Otherwise
        # the compiler artifact above can pass independently and then fail to
        # bind only because publication silently rebuilt a prefix-only request.
        artifact = directory / "typed.artifact.bin"
        artifact.write_bytes(build_artifact(request, translated=program))
        image_sha = "sha256:" + "7e" * 32
        manifest = {
            "request_identity": identity,
            "inputs": {"successor_image_manifest_sha256": image_sha},
            "root": {"compiler_call_relocations": [],
                     "component_layout": [], "instructions": 4},
        }
        published = BINDING.emit_role_program_set_atomically(
            designated, program, [0],
            [{"component_identity": identity,
              "unit_entry_instruction": 0}],
            {identity: str(artifact)}, {identity: manifest}, image_sha,
            directory / "typed-set",
            verifier_source_sha256=VERIFIER_SHA,
            jit_source_sha256=JIT_SHA,
            request_template=template)
        assert published["emitted"][0]["request_digest"] == \
            "sha256:" + hashlib.sha256(request).hexdigest()
        emitted_request = pathlib.Path(
            published["members"][0]["request"]).read_bytes()
        assert BINDING.REQUEST_ARENA_PREFIX.unpack_from(emitted_request)[4] == 1
        runtime_members = json.loads(
            (directory / "typed-set/entrypoint-program-members.json")
            .read_bytes())
        runtime_edges = json.loads(
            (directory / "typed-set/runtime-continuation-edges.json")
            .read_bytes())
        assert runtime_members == published["members"]
        assert runtime_edges[0]["destination_content_digest"] == \
            "sha256:" + hashlib.sha256(artifact.read_bytes()).hexdigest()


def check_emission_binds_its_own_requests(directory, member, first, one):
    """An artifact must be for the request its role actually emitted."""
    call = lambda target, here: instruction(0x85, 0x10, 0, target - here - 1)
    exit_ = instruction(0x95, 0, 0, 0)
    mov = instruction(0xB7, 0, 0, 1)
    program = call(2, 0) + exit_ + mov + exit_
    layout = [{"component_identity": first, "unit_entry_instruction": 0}]
    emitted = BINDING.emit_role_program_set(
        one, program, [0, 2], layout, directory)
    emitted_request = pathlib.Path(emitted[0]["request"]).read_bytes()

    # Build the artifact the compiler would return for that exact request.
    artifact_path = directory / "emitted.artifact.bin"
    artifact_path.write_bytes(build_artifact(
        emitted_request, translated=emitted_request[
            BINDING.REQUEST_PREFIX.size:]))
    bound = BINDING.role_program_members(
        one, [{"component_identity": first, "artifact": str(artifact_path),
               "request": emitted[0]["request"]}],
        verifier_source_sha256=VERIFIER_SHA, jit_source_sha256=JIT_SHA,
        emitted=emitted)
    assert bound[0]["request_digest"] == emitted[0]["request_digest"]

    # A different, well-formed request for the same role is refused.
    other = member(40, first)
    try:
        BINDING.role_program_members(
            one, [other], verifier_source_sha256=VERIFIER_SHA,
            jit_source_sha256=JIT_SHA, emitted=emitted)
    except BINDING.BindingError:
        pass
    else:
        raise AssertionError("an artifact for another request was bound")
    # A role that was emitted but never bound is refused.
    try:
        BINDING.role_program_members(
            one, [], verifier_source_sha256=VERIFIER_SHA,
            jit_source_sha256=JIT_SHA, emitted=emitted)
    except BINDING.BindingError:
        pass
    else:
        raise AssertionError("an emitted role was left unbound")


def run_cli(arguments):
    """Run the module's real entrypoint the way a build would."""
    import subprocess
    return subprocess.run(
        [sys.executable, str(ROOT / "tools/component-gen/upstream_jit_binding.py")]
        + arguments, capture_output=True, text=True)


def check_role_set_cli() -> None:
    """The CLI publishes a whole set atomically or leaves nothing behind."""
    call = lambda target, here: instruction(0x85, 0x10, 0, target - here - 1)
    exit_ = instruction(0x95, 0, 0, 0)
    mov = instruction(0xB7, 0, 0, 1)
    program = (call(4, 0) + exit_ + mov + call(4, 3) + mov + exit_)
    entries = [0, 2, 4]
    first = "sha256:" + "11" * 32
    second = "sha256:" + "22" * 32
    designated = contract([first, second])
    layout = [{"component_identity": first, "unit_entry_instruction": 0},
              {"component_identity": second, "unit_entry_instruction": 2}]
    image_sha = "sha256:" + "7e" * 32
    with tempfile.TemporaryDirectory() as raw:
        directory = pathlib.Path(raw)
        inputs = directory / "inputs"
        inputs.mkdir()
        (inputs / "contract.json").write_text(json.dumps(designated))
        (inputs / "unit.bin").write_bytes(program)
        (inputs / "subprograms.json").write_text(json.dumps(entries))
        (inputs / "layout.json").write_text(json.dumps(layout))
        (inputs / "manifest.json").write_text(
            json.dumps(build_manifest(image_sha)))

        # The compiler is run on the requests the emitter produces, so learn
        # them first; re-running the emitter must reproduce them exactly.
        scratch = directory / "scratch"
        scratch.mkdir()
        emitted = BINDING.emit_role_program_set(
            designated, program, entries, layout, scratch)
        artifacts = {}
        for record in emitted:
            request = pathlib.Path(record["request"]).read_bytes()
            path = inputs / ("%016x.artifact.bin" % record["role_type"])
            path.write_bytes(build_artifact(
                request,
                translated=request[BINDING.REQUEST_PREFIX.size:],
                code=bytes([0x90 + record["role_type"] % 7]) * 8))
            artifacts[record["component_identity"]] = path

        def invoke(output, supplied):
            arguments = [
                "--role-set",
                "--image-contract", str(inputs / "contract.json"),
                "--unit-program", str(inputs / "unit.bin"),
                "--unit-subprograms", str(inputs / "subprograms.json"),
                "--unit-layout", str(inputs / "layout.json"),
                "--image-manifest-sha256", image_sha,
                "--output-directory", str(output),
                "--verifier-source-sha256", VERIFIER_SHA,
                "--jit-source-sha256", JIT_SHA,
            ]
            for identity in supplied:
                arguments += ["--artifact-for",
                              "%s=%s" % (identity, artifacts[identity])]
            for identity in (first, second):
                arguments += ["--role-request-manifest",
                              "%s=%s" % (identity, inputs / "manifest.json")]
            return arguments

        published = directory / "set"
        result = run_cli(invoke(published, (first, second)))
        assert result.returncode == 0, result.stderr
        assert "EBPFOS_UPSTREAM_JIT_ROLE_SET members=2" in result.stdout
        manifest = json.loads(
            (published / "entrypoint-program-set.json").read_bytes())
        assert manifest["artifact_kind"] == "ebpfos-entrypoint-program-set"
        assert manifest["successor_image_manifest_sha256"] == image_sha
        assert len(manifest["members"]) == 2
        # The published set is what the runtime consumes, unmodified.
        sys.path.insert(0, str(ROOT / "tools/component-gen"))
        import target_successor_runtime as RUNTIME
        set_path = published / "runtime-set.json"
        set_path.write_text(json.dumps(manifest["members"]))
        bound = RUNTIME.entrypoint_program_set(str(set_path), image_sha)
        assert [value["role_type"] for value in bound] == [0x5150, 0x5151]
        for member in manifest["members"]:
            assert pathlib.Path(member["binding"]).is_file()
            assert pathlib.Path(member["request"]).is_file()

        # One member missing must leave nothing publishable behind.
        partial = directory / "partial"
        result = run_cli(invoke(partial, (first,)))
        assert result.returncode == 2, result.stdout
        assert "no upstream export was supplied" in result.stderr
        assert not partial.exists()
        assert not partial.with_name(partial.name + ".staging").exists()

        # A member whose export is for another request also publishes nothing.
        swapped = directory / "swapped"
        artifacts[second] = artifacts[first]
        result = run_cli(invoke(swapped, (first, second)))
        assert result.returncode == 2, result.stdout
        assert not swapped.exists()

        # Refusing to overwrite an existing set keeps the first publication.
        result = run_cli(invoke(published, (first, second)))
        assert result.returncode == 2
        assert (published / "entrypoint-program-set.json").is_file()


def check_unit_subprogram_entries() -> None:
    """A unit's subprogram set includes the adapter the layout omits.

    The shape here is the one an authentic unit has: an entry adapter at
    instruction 0 that the component layout does not name, followed by
    contiguous components.
    """
    manifest = {
        "entry_adapter_instructions": 5,
        "instructions": 343,
        "component_layout": [
            {"component_identity": "sha256:" + "11" * 32,
             "unit_entry_instruction": 5, "packed_instructions": 185},
            {"component_identity": "sha256:" + "22" * 32,
             "unit_entry_instruction": 190, "packed_instructions": 34},
            {"component_identity": "sha256:" + "33" * 32,
             "unit_entry_instruction": 224, "packed_instructions": 119},
        ],
    }
    body = bytearray(343 * 8)
    body[5 * 8:6 * 8] = instruction(0x85, 0x10, 0, 190 - 5 - 1)
    body[6 * 8:7 * 8] = instruction(0x85, 0x10, 0, 224 - 6 - 1)
    entries = BINDING.unit_subprogram_entries(manifest, bytes(body))
    assert entries == [0, 190, 224]
    body[6 * 8:7 * 8] = b"\0" * 8
    assert BINDING.unit_subprogram_entries(manifest, bytes(body)) == [0, 190]
    body[6 * 8:7 * 8] = instruction(0x85, 0x10, 0, 224 - 6 - 1)
    # Taking the layout alone would omit the adapter and main body and refuse
    # the unit.
    try:
        BINDING.subprogram_extents(
            b"\0" * 8 * 343,
            [record["unit_entry_instruction"]
             for record in manifest["component_layout"]])
    except BINDING.BindingError:
        pass
    else:
        raise AssertionError("a layout without the adapter was accepted")
    # The order the layout happens to be in does not matter.
    shuffled = dict(manifest,
                    component_layout=list(reversed(manifest["component_layout"])))
    assert BINDING.unit_subprogram_entries(shuffled, bytes(body)) == entries

    no_adapter = {
        "entry_adapter_instructions": 0,
        "instructions": 7,
        "component_layout": [
            {"component_identity": "sha256:" + "44" * 32,
             "unit_entry_instruction": 0, "packed_instructions": 7},
        ],
    }
    assert BINDING.unit_subprogram_entries(
        no_adapter, b"\0" * 7 * 8) == [0]

    refusals = (
        ("a gap after the adapter",
         dict(manifest, entry_adapter_instructions=4)),
        ("a gap between components",
         dict(manifest, component_layout=[
             dict(manifest["component_layout"][0]),
             dict(manifest["component_layout"][1],
                  unit_entry_instruction=191)])),
        ("components that overrun the unit",
         dict(manifest, instructions=342)),
        ("components that underrun the unit",
         dict(manifest, instructions=344)),
        ("no layout", dict(manifest, component_layout=[])),
        ("a component with no extent",
         dict(manifest, component_layout=[
             dict(manifest["component_layout"][0], packed_instructions=0)])),
    )
    for label, broken in refusals:
        try:
            BINDING.unit_subprogram_entries(broken, bytes(body))
        except BINDING.BindingError:
            continue
        raise AssertionError("unit subprogram entries admitted " + label)


def check_only_rebound_operands_allow_execution(directory, member, first, one):
    """An export claims execution only where its operands can be rebound.

    Counting projected call sites says the program has nothing left that
    upstream did not verify; it does not say the operands upstream resolved
    have an address in this image.  A recorded arena base is the placer's own
    address, so until a caller names it the export is verified but not placed,
    and the claim has to follow.  The arena's user-side alias is fixed for
    every successor image, so it never needs a caller to supply it.
    """
    image_sha = "sha256:" + "7e" * 32
    manifest = build_manifest(image_sha)
    manifest_sha = hashlib.sha256(json.dumps(manifest).encode()).hexdigest()
    positioned = member(50, first,
                        relocation_kind=ARTIFACT.RELOC_ARENA_BASE,
                        relocation_value=0xFFFFC90002029000)
    request = pathlib.Path(positioned["request"]).read_bytes()
    program = BINDING.role_program_request_program(request)
    artifact = pathlib.Path(positioned["artifact"]).read_bytes()

    def report(**named):
        return BINDING.bind(
            manifest, program,
            manifest_sha256=manifest_sha,
            artifact=artifact, request=request,
            artifact_sha256=hashlib.sha256(artifact).hexdigest(),
            verifier_source_sha256=VERIFIER_SHA, jit_source_sha256=JIT_SHA,
            **named)

    unplaced = report()
    assert unplaced["resolved"] and unplaced["artifact"]["present"]
    assert unplaced["artifact"]["translated_relocations_resolved"] is False
    assert unplaced["upstream_execution_claim_allowed"] is False
    assert [entry["kind"] for entry
            in unplaced["artifact"]["translated_relocations_unresolved"]] == \
        ["arena_base"]
    placed = report(image_base=0xFFFFFFFF90000000)
    assert placed["artifact"]["translated_relocations_resolved"] is True
    assert placed["upstream_execution_claim_allowed"] is True
    # A caller that names the operands itself never has to name a base.
    assert report(bindings={0xFFFFC90002029000: 0xFFFFFFFF90000000})[
        "upstream_execution_claim_allowed"] is True
    # The arena's user-side alias is fixed for every successor image, so an
    # export that only carries it is placed without any caller input.
    alias = member(51, first,
                   relocation_kind=ARTIFACT.RELOC_ARENA_USER_BASE,
                   relocation_value=0xFFFFC90002029000, relocation_width=4)
    alias_artifact = pathlib.Path(alias["artifact"]).read_bytes()
    alias_request = pathlib.Path(alias["request"]).read_bytes()
    aliased = BINDING.bind(
        manifest, BINDING.role_program_request_program(alias_request),
        manifest_sha256=manifest_sha,
        artifact=alias_artifact, request=alias_request,
        artifact_sha256=hashlib.sha256(alias_artifact).hexdigest(),
        verifier_source_sha256=VERIFIER_SHA, jit_source_sha256=JIT_SHA)
    assert aliased["artifact"]["translated_relocations_resolved"] is True
    assert aliased["upstream_execution_claim_allowed"] is True

    # The role set writes whatever the binding reports, so it has to hand the
    # placer's base on or publish a claim the runtime's own placer will not
    # honour.
    bound = resolve([positioned], one)
    for base, claim in ((None, False), (0xFFFFFFFF90000000, True)):
        described = BINDING.role_program_descriptor(
            bound, [manifest], image_sha, directory,
            verifier_source_sha256=VERIFIER_SHA, jit_source_sha256=JIT_SHA,
            image_base=base)
        written = json.loads(
            pathlib.Path(described[0]["binding"]).read_bytes())
        assert written["upstream_execution_claim_allowed"] is claim, base

    # The CLI is the module's other consumer, and the same flag reaches it.
    with tempfile.TemporaryDirectory() as raw:
        inputs = pathlib.Path(raw)
        (inputs / "contract.json").write_text(json.dumps(one))
        (inputs / "program.bin").write_bytes(program)
        (inputs / "subprograms.json").write_text(json.dumps([0]))
        (inputs / "layout.json").write_text(json.dumps(
            [{"component_identity": first, "unit_entry_instruction": 0}]))
        (inputs / "manifest.json").write_text(json.dumps(manifest))
        scratch = inputs / "scratch"
        scratch.mkdir()
        emitted = BINDING.emit_role_program_set(
            one, program, [0],
            [{"component_identity": first, "unit_entry_instruction": 0}],
            scratch)
        artifact_path = inputs / "role.artifact.bin"
        emitted_request = pathlib.Path(emitted[0]["request"]).read_bytes()
        artifact_path.write_bytes(build_artifact(
            emitted_request, translated=program,
            relocation_kind=ARTIFACT.RELOC_ARENA_BASE,
            relocation_value=0xFFFFC90002029000))
        for base, claim in (("0xffffffff90000000", True), (None, False)):
            output = inputs / ("set-%s" % (base or "unbased"))
            arguments = [
                "--role-set",
                "--image-contract", str(inputs / "contract.json"),
                "--unit-program", str(inputs / "program.bin"),
                "--unit-subprograms", str(inputs / "subprograms.json"),
                "--unit-layout", str(inputs / "layout.json"),
                "--image-manifest-sha256", image_sha,
                "--output-directory", str(output),
                "--verifier-source-sha256", VERIFIER_SHA,
                "--jit-source-sha256", JIT_SHA,
                "--artifact-for", "%s=%s" % (first, artifact_path),
                "--role-request-manifest",
                "%s=%s" % (first, inputs / "manifest.json"),
            ]
            if base is not None:
                arguments += ["--image-base", base]
            result = run_cli(arguments)
            assert result.returncode == 0, result.stderr
            set_manifest = json.loads(
                (output / "entrypoint-program-set.json").read_bytes())
            written = json.loads(
                pathlib.Path(set_manifest["members"][0]["binding"]).read_bytes())
            assert written["upstream_execution_claim_allowed"] is claim, base


def main() -> int:
    check_unit_subprogram_entries()
    check_role_emitter()
    check_role_set_emitter()
    check_typed_role_preserves_its_arena_request_environment()
    check_role_set_cli()
    first = "sha256:" + "11" * 32
    second = "sha256:" + "22" * 32
    real = instruction(0x85, 0x10, 0, 4) + instruction(0x95, 0, 0, 0)
    with tempfile.TemporaryDirectory() as raw:
        directory = pathlib.Path(raw)

        def member(index, identity, **artifact_args):
            program = artifact_args.pop("program", None) or (
                instruction(0xB7, 0, 0, index) + instruction(0x95, 0, 0, 0))
            request = build_request(program)
            request_path = directory / ("r%d.bin" % index)
            artifact_path = directory / ("a%d.bin" % index)
            request_path.write_bytes(request)
            artifact_args.setdefault("translated", real)
            artifact_path.write_bytes(build_artifact(
                request, code=bytes([0x90 + index]) * 8, **artifact_args))
            return {"component_identity": identity,
                    "artifact": str(artifact_path),
                    "request": str(request_path)}

        designated = contract([first, second])
        members = [member(1, first), member(2, second)]
        resolved = resolve(members, designated)
        assert [value["role_type"] for value in resolved] == [0x5150, 0x5151]
        # The handle and contract come from the image, the content from disk.
        assert resolved[0]["contract_digest"] == \
            designated["roles"][0]["contract_digest"]
        assert resolved[0]["content_digest"] == "sha256:" + hashlib.sha256(
            pathlib.Path(members[0]["artifact"]).read_bytes()).hexdigest()
        assert resolved[0]["request_digest"] != resolved[1]["request_digest"]
        assert resolved[0]["artifact_version"] == 4
        assert resolved[0]["native_functions"] == 1

        # A real relocation kind is carried; an undescribed one is refused.
        described = [member(3, first)]
        described[0] = member(3, first,
                              relocation_kind=ARTIFACT.RELOC_ARENA_BASE)
        one = contract([first])
        assert resolve(described, one)[0]["relocations"] == 1

        # Version 3 already carries the relocation table, so it is placeable
        # and is accepted; only an export older than that cannot be placed.
        assert resolve([member(15, first, version=3)], one)[0][
            "artifact_version"] == 3

        placeholder = instruction(0x85, 0, 0, BINDING.BPF_FUNC_KTIME_GET_NS) + \
            instruction(0x95, 0, 0, 0)
        assert BINDING.role_program_placeholders(placeholder) == 1
        assert BINDING.role_program_placeholders(real) == 0

        shared = member(9, first)
        duplicate_artifact = dict(member(10, second),
                                  artifact=shared["artifact"])
        duplicate_request = dict(member(11, second), request=shared["request"])
        refusals = (
            ("no member", [], designated),
            ("a missing role", [members[0]], designated),
            ("an undesignated component",
             [member(4, "sha256:" + "33" * 32)], one),
            ("one component twice", [member(5, first), member(6, first)],
             contract([first])),
            ("a discard marker",
             [member(7, first, translated=placeholder)], one),
            ("an undescribed operand",
             [member(8, first,
                     relocation_kind=ARTIFACT.RELOC_UNDESCRIBED)], one),
            ("an unreadable ABI", [member(12, first, corrupt_magic=True)],
             one),
            ("a shared artifact", [shared, duplicate_artifact], designated),
            ("a shared request", [shared, duplicate_request], designated),
            ("an absent artifact",
             [dict(member(13, first), artifact=str(directory / "gone.bin"))],
             one),
            ("an incomplete member", [{"component_identity": first}], one),
        )
        for label, records, designation in refusals:
            try:
                resolve(records, designation)
            except (BINDING.BindingError, ARTIFACT.ArtifactError, ValueError):
                continue
            raise AssertionError("role program set admitted " + label)

        # A role the chain never enters is not a publishable program.
        unreachable = dict(contract([first]))
        unreachable["edges"] = [dict(unreachable["edges"][0],
                                     destination_component_identity=second)]
        try:
            resolve([member(14, first)], unreachable)
        except BINDING.BindingError:
            pass
        else:
            raise AssertionError("role program set admitted an unreached role")
        # A call that stays inside this export is self-contained; one that
        # leaves it has no callee once the set is split into programs.
        inside = member(30, first,
                        relocation_kind=ARTIFACT.RELOC_INTERNAL_CALL,
                        relocation_value=0xFFFFFFFFC0000000)
        assert resolve([inside], one)[0]["relocations"] == 1
        outside = member(31, first,
                         relocation_kind=ARTIFACT.RELOC_INTERNAL_CALL,
                         relocation_value=0xFFFFFFFFD0000000)
        try:
            resolve([outside], one)
        except BINDING.BindingError:
            pass
        else:
            raise AssertionError("a role program called outside its export")

        check_emission_binds_its_own_requests(
            directory, member, first, one)

        # The descriptor must be exactly what the runtime consumes.
        image_sha = "sha256:" + "7e" * 32
        manifests = [build_manifest(image_sha), build_manifest(image_sha)]
        described = BINDING.role_program_descriptor(
            resolved, manifests, image_sha, directory,
            verifier_source_sha256=VERIFIER_SHA, jit_source_sha256=JIT_SHA)
        sys.path.insert(0, str(ROOT / "tools/component-gen"))
        import target_successor_runtime as RUNTIME
        assert {key for record in described for key in record} == \
            RUNTIME.ENTRYPOINT_PROGRAM_SET_REQUIRED
        set_path = directory / "set.json"
        set_path.write_text(json.dumps(described))
        bound = RUNTIME.entrypoint_program_set(str(set_path), image_sha)
        assert [value["role_type"] for value in bound] == [0x5150, 0x5151]
        # The runtime recomputes the content digest and must reach the same
        # value this module bound the role's contract to.
        assert bound[0]["content_digest"] == resolved[0]["content_digest"]
        assert bound[0]["contract_digest"] == resolved[0]["contract_digest"]
        report = json.loads(pathlib.Path(described[0]["binding"]).read_bytes())
        assert report["inputs"]["successor_image_manifest_sha256"] == image_sha
        assert report["upstream_execution_claim_allowed"] is True
        # A report built for another image is refused by this module, before
        # the runtime ever compares it.
        try:
            BINDING.role_program_descriptor(
                resolved[:1], [build_manifest("sha256:" + "7f" * 32)],
                image_sha, directory,
                verifier_source_sha256=VERIFIER_SHA, jit_source_sha256=JIT_SHA)
        except BINDING.BindingError:
            pass
        else:
            raise AssertionError("a cross-image role binding was written")
        # A projected call site refuses the role rather than reporting it.
        projected = build_manifest(image_sha)
        projected["root"]["compiler_call_relocations"] = [
            {"instruction": 0, "binding_kind": "generated-component-call"}]
        projected["root"]["component_layout"] = [
            {"component_identity": first, "body_instruction": 0,
             "packed_instructions": 2}]
        marked = member(20, first, program=placeholder)
        marked_set = resolve([marked], one)
        try:
            BINDING.role_program_descriptor(
                marked_set, [projected], image_sha, directory,
                verifier_source_sha256=VERIFIER_SHA,
                jit_source_sha256=JIT_SHA)
        except BINDING.BindingError:
            pass
        else:
            raise AssertionError("a projected role binding was written")

        check_only_rebound_operands_allow_execution(
            directory, member, first, one)

    print("UPSTREAM_JIT_ROLE_PROGRAM_SET_PASS per_role_artifacts=PASS "
          "unit_entries=PASS role_emitter=PASS role_set_emitter=PASS "
          "role_set_cli=PASS "
          "emitted_request_binding=PASS "
          "image_contract_binding=PASS placeholder_refusal=PASS "
          "aggregate_reuse_refusal=PASS abi_refusal=PASS "
          "self_contained=PASS "
          "runtime_descriptor=PASS placement_binding=PASS "
          "native_fallback=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
