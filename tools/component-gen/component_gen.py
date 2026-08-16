#!/usr/bin/env python3
"""Validate and deterministically compile eBPFOS component contracts.

This is deliberately a front-end for LLVM's normal BPF code path.  It emits
contract metadata and C compile-time checks; it never accepts or emits native
instruction blobs.
"""

from __future__ import annotations

import argparse
import copy
import ctypes
import errno
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Iterable, Mapping, Sequence

import elf_audit


FORMAT_VERSION = 1
MAX_ASSEMBLY_LEAF_INSTRUCTIONS = 64
KNOWN_ARCHITECTURES = frozenset({"aarch64", "riscv64", "x86_64"})

KNOWN_EFFECTS = frozenset(
    {
        "atomic",
        "call.block",
        "call.yield",
        "dma",
        "helper.call",
        "iommu",
        "irq",
        "leaf.call",
        "map.lookup",
        "map.update",
        "memory.allocate",
        "memory.free",
        "mmio",
        "object.read",
        "object.write",
        "page_table",
        "state.read",
        "state.write",
        "tlb",
    }
)
SCALAR_KINDS = frozenset(
    {"bool", "i8", "i16", "i32", "i64", "u8", "u16", "u32", "u64"}
)
SCALAR_SIZES = {
    "bool": 1,
    "i8": 1,
    "u8": 1,
    "i16": 2,
    "u16": 2,
    "i32": 4,
    "u32": 4,
    "i64": 8,
    "u64": 8,
}
KNOWN_MAP_TYPES = frozenset({"array", "hash", "percpu_array", "percpu_hash"})
KNOWN_MIGRATION_OPS = frozenset(
    {
        "capture_delta",
        "drain_old",
        "export_state",
        "import_state",
        "publish_epoch",
        "replay_delta",
        "retire_old",
        "rollback",
        "validate_refinement",
    }
)
REQUIRED_MIGRATION_OPS = frozenset(
    {
        "export_state",
        "import_state",
        "replay_delta",
        "validate_refinement",
        "publish_epoch",
    }
)
NONDETERMINISTIC_KEYS = frozenset(
    {"build_timestamp", "generated_at", "host", "nonce", "random_seed"}
)
SET_LIST_KEYS = frozenset(
    {
        "architectures",
        "capabilities",
        "ceiling",
        "effects",
        "flags",
        "headers",
        "include_dirs",
        "method_ids",
    }
)

IDENTIFIER_RE = re.compile(r"^[a-z][a-z0-9]*(?:[._-][a-z0-9]+)*$")
C_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
C_DEFINE_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:=[A-Za-z0-9_]+)?$")
C_SECTION_RE = re.compile(r"^[A-Za-z0-9_./+-]+$")
SHA256_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
U64_RE = re.compile(r"^0x[0-9a-f]{16}$")


class ContractError(ValueError):
    """A deterministic, user-facing contract validation failure."""


def _duplicate_rejecting_object(pairs: Sequence[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ContractError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_contract(path: os.PathLike[str] | str) -> dict[str, Any]:
    try:
        text = pathlib.Path(path).read_text(encoding="utf-8")
        value = json.loads(text, object_pairs_hook=_duplicate_rejecting_object)
    except ContractError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ContractError(f"cannot read contract {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ContractError("contract root must be a JSON object")
    return value


def _canonical_value(value: Any, key: str | None = None) -> Any:
    if isinstance(value, dict):
        return {name: _canonical_value(value[name], name) for name in sorted(value)}
    if isinstance(value, list):
        items = [_canonical_value(item) for item in value]
        if key in SET_LIST_KEYS:
            return sorted(items, key=_canonical_json_text)
        if items and all(isinstance(item, dict) and "id" in item for item in items):
            def id_key(item: Mapping[str, Any]) -> tuple[int, Any]:
                identifier = item["id"]
                return (0, identifier) if isinstance(identifier, int) else (1, str(identifier))

            return sorted(items, key=id_key)
        return items
    return value


def _canonical_json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def canonicalize_contract(contract: Mapping[str, Any]) -> dict[str, Any]:
    return _canonical_value(copy.deepcopy(dict(contract)))


def canonical_bytes(contract: Mapping[str, Any]) -> bytes:
    canonical = canonicalize_contract(contract)
    return (_canonical_json_text(canonical) + "\n").encode("ascii")


def content_hash(contract: Mapping[str, Any]) -> str:
    return "sha256:" + hashlib.sha256(canonical_bytes(contract)).hexdigest()


def _state_descriptor(state: Mapping[str, Any]) -> dict[str, Any]:
    return {
        key: copy.deepcopy(value)
        for key, value in state.items()
        if key not in {"schema_hash", "runtime_schema_hash"}
    }


def state_schema_hash(state: Mapping[str, Any]) -> str:
    return content_hash(_state_descriptor(state))


def _fail(path: str, message: str) -> None:
    raise ContractError(f"{path}: {message}")


def _object(value: Any, path: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        _fail(path, "must be an object")
    return value


def _array(value: Any, path: str) -> list[Any]:
    if not isinstance(value, list):
        _fail(path, "must be an array")
    return value


def _string(value: Any, path: str) -> str:
    if not isinstance(value, str):
        _fail(path, "must be a string")
    return value


def _integer(value: Any, path: str, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        _fail(path, "must be an integer")
    if value < minimum:
        _fail(path, f"must be >= {minimum}")
    return value


def _declared_integer(value: Any, path: str) -> int:
    if isinstance(value, bool):
        _fail(path, "must be an integer or canonical hexadecimal string")
    if isinstance(value, int):
        if value < 0:
            _fail(path, "must be non-negative")
        result = value
    elif isinstance(value, str) and re.fullmatch(r"0x[0-9a-f]+", value):
        result = int(value, 16)
    else:
        _fail(path, "must be an integer or lowercase 0x hexadecimal string")
    if result > 0xFFFFFFFFFFFFFFFF:
        _fail(path, "must fit an unsigned 64-bit integer")
    return result


def _keys(
    value: Mapping[str, Any],
    path: str,
    required: Iterable[str],
    optional: Iterable[str] = (),
) -> None:
    required_set = set(required)
    allowed = required_set | set(optional)
    missing = sorted(required_set - set(value))
    if missing:
        _fail(path, "missing required key(s): " + ", ".join(missing))
    unknown = sorted(set(value) - allowed)
    if unknown:
        if any(key in NONDETERMINISTIC_KEYS for key in unknown):
            _fail(path, "nondeterministic metadata is forbidden: " + ", ".join(unknown))
        _fail(path, "unknown key(s): " + ", ".join(unknown))


def _identifier(value: Any, path: str) -> str:
    result = _string(value, path)
    if not IDENTIFIER_RE.fullmatch(result):
        _fail(path, "must be a lowercase dotted, dashed, or underscored identifier")
    return result


def _c_identifier(value: Any, path: str) -> str:
    result = _string(value, path)
    if not C_IDENTIFIER_RE.fullmatch(result):
        _fail(path, "must be a C identifier")
    return result


def _safe_relative_path(value: Any, path: str, suffixes: tuple[str, ...] = ()) -> str:
    result = _string(value, path)
    candidate = pathlib.PurePosixPath(result)
    if candidate.is_absolute() or not candidate.parts or ".." in candidate.parts:
        _fail(path, "must be a repository-relative path without '..'")
    if suffixes and not result.endswith(suffixes):
        _fail(path, "must end in " + " or ".join(suffixes))
    return result


def _unique(values: Sequence[Any], path: str, field: str) -> None:
    seen: dict[Any, int] = {}
    for index, value in enumerate(values):
        item = _object(value, f"{path}[{index}]")
        if field not in item:
            _fail(f"{path}[{index}]", f"missing required key: {field}")
        key = item[field]
        if key in seen:
            _fail(
                f"{path}[{index}].{field}",
                f"duplicate {field} {key!r}; first used at index {seen[key]}",
            )
        seen[key] = index


def _string_set(value: Any, path: str) -> list[str]:
    items = _array(value, path)
    result: list[str] = []
    seen: set[str] = set()
    for index, item in enumerate(items):
        name = _identifier(item, f"{path}[{index}]")
        if name in seen:
            _fail(f"{path}[{index}]", f"duplicate value {name!r}")
        seen.add(name)
        result.append(name)
    return result


def _validate_type(value: Any, path: str, *, leaf: bool = False) -> int | None:
    type_spec = _object(value, path)
    kind = _string(type_spec.get("kind"), f"{path}.kind")
    if kind in SCALAR_KINDS:
        _keys(type_spec, path, {"kind"})
        return SCALAR_SIZES[kind]
    if leaf:
        _fail(path, "assembly leaves accept pure scalar values only; pointers/state/bytes are forbidden")
    if kind == "bytes":
        _keys(type_spec, path, {"kind", "max_length"})
        return _integer(type_spec["max_length"], f"{path}.max_length", 1)
    if kind == "handle":
        _keys(type_spec, path, {"kind", "resource", "mode"})
        _identifier(type_spec["resource"], f"{path}.resource")
        if type_spec["mode"] not in {"borrow", "own"}:
            _fail(f"{path}.mode", "must be 'borrow' or 'own'")
        return None
    _fail(f"{path}.kind", f"unsupported type kind {kind!r}")


def _validate_typed_fields(
    value: Any,
    path: str,
    *,
    leaf: bool = False,
    layout: bool = False,
) -> None:
    fields = _array(value, path)
    _unique(fields, path, "id")
    _unique(fields, path, "name")
    occupied: list[tuple[int, int, str]] = []
    for index, raw in enumerate(fields):
        field_path = f"{path}[{index}]"
        field = _object(raw, field_path)
        required = {"id", "name", "type"}
        if layout:
            required.add("offset")
        _keys(field, field_path, required, {"doc"})
        _integer(field["id"], f"{field_path}.id", 1)
        _identifier(field["name"], f"{field_path}.name")
        size = _validate_type(field["type"], f"{field_path}.type", leaf=leaf)
        if layout:
            if size is None:
                _fail(f"{field_path}.type", "ABI layout fields cannot be handles")
            offset = _integer(field["offset"], f"{field_path}.offset")
            for old_start, old_end, old_name in occupied:
                if offset < old_end and old_start < offset + size:
                    _fail(field_path, f"overlaps ABI field {old_name!r}")
            occupied.append((offset, offset + size, field["name"]))


def _validate_effects(value: Any, path: str) -> list[str]:
    effects = _string_set(value, path)
    unknown = sorted(set(effects) - KNOWN_EFFECTS)
    if unknown:
        _fail(path, "unknown effect(s): " + ", ".join(unknown))
    return effects


def _validate_state(value: Any, path: str, *, concrete: bool) -> None:
    state = _object(value, path)
    required = {"id", "version", "schema_hash", "fields", "invariants"}
    optional = {"runtime_schema_hash"} if concrete else set()
    _keys(state, path, required, optional)
    _identifier(state["id"], f"{path}.id")
    _integer(state["version"], f"{path}.version", 1)
    schema_hash = _string(state["schema_hash"], f"{path}.schema_hash")
    if not SHA256_RE.fullmatch(schema_hash):
        _fail(f"{path}.schema_hash", "must be sha256 followed by 64 lowercase hex digits")
    if concrete:
        runtime_hash = _string(
            state["runtime_schema_hash"], f"{path}.runtime_schema_hash"
        )
        if not U64_RE.fullmatch(runtime_hash):
            _fail(f"{path}.runtime_schema_hash", "must be a 16-digit lowercase u64 hex value")
    _validate_typed_fields(state["fields"], f"{path}.fields")
    invariants = _array(state["invariants"], f"{path}.invariants")
    if not invariants:
        _fail(f"{path}.invariants", "must declare at least one invariant")
    for index, invariant in enumerate(invariants):
        if not _string(invariant, f"{path}.invariants[{index}]").strip():
            _fail(f"{path}.invariants[{index}]", "must not be empty")
    expected = state_schema_hash(state)
    if schema_hash != expected:
        _fail(
            f"{path}.schema_hash",
            f"schema/hash drift: declared {schema_hash}, computed {expected}",
        )


def _validate_leaf(value: Any, path: str) -> None:
    leaf = _object(value, path)
    opaque = sorted(
        set(leaf)
        & {
            "asm",
            "body",
            "bytes",
            "code",
            "instructions",
            "native_blob",
            "object",
            "path",
            "raw_blob",
            "source",
        }
    )
    if opaque:
        _fail(path, "opaque assembly/native blob fields are forbidden: " + ", ".join(opaque))
    _keys(
        leaf,
        path,
        {
            "id",
            "name",
            "semantic_hash",
            "inputs",
            "outputs",
            "effects",
            "max_instructions",
            "architectures",
        },
    )
    _integer(leaf["id"], f"{path}.id", 1)
    _identifier(leaf["name"], f"{path}.name")
    semantic_hash = _string(leaf["semantic_hash"], f"{path}.semantic_hash")
    if not SHA256_RE.fullmatch(semantic_hash):
        _fail(f"{path}.semantic_hash", "must bind the leaf to a sha256 semantic hash")
    _validate_typed_fields(leaf["inputs"], f"{path}.inputs", leaf=True)
    _validate_typed_fields(leaf["outputs"], f"{path}.outputs", leaf=True)
    effects = _validate_effects(leaf["effects"], f"{path}.effects")
    if effects:
        _fail(f"{path}.effects", "assembly leaves must be pure and effect-free")
    maximum = _integer(leaf["max_instructions"], f"{path}.max_instructions", 1)
    if maximum > MAX_ASSEMBLY_LEAF_INSTRUCTIONS:
        _fail(
            f"{path}.max_instructions",
            f"bounded assembly leaves are limited to {MAX_ASSEMBLY_LEAF_INSTRUCTIONS} instructions",
        )
    architectures = _string_set(leaf["architectures"], f"{path}.architectures")
    if not architectures:
        _fail(f"{path}.architectures", "must name at least one architecture")
    unknown_architectures = sorted(set(architectures) - KNOWN_ARCHITECTURES)
    if unknown_architectures:
        _fail(
            f"{path}.architectures",
            "unknown architecture(s): " + ", ".join(unknown_architectures),
        )


def _validate_map(value: Any, path: str) -> int:
    item = _object(value, path)
    _keys(
        item,
        path,
        {
            "id",
            "name",
            "symbol",
            "type",
            "key_size",
            "value_size",
            "max_entries",
            "flags",
            "source_tuple",
        },
    )
    _integer(item["id"], f"{path}.id", 1)
    _identifier(item["name"], f"{path}.name")
    _c_identifier(item["symbol"], f"{path}.symbol")
    if item["type"] not in KNOWN_MAP_TYPES:
        _fail(f"{path}.type", f"unsupported map type {item['type']!r}")
    key_size = _integer(item["key_size"], f"{path}.key_size", 1)
    value_size = _integer(item["value_size"], f"{path}.value_size", 1)
    max_entries = _integer(item["max_entries"], f"{path}.max_entries", 1)
    flags = _string_set(item["flags"], f"{path}.flags")
    unknown_flags = sorted(set(flags) - {"user-frozen-before-attach"})
    if unknown_flags:
        _fail(f"{path}.flags", "unknown map flag(s): " + ", ".join(unknown_flags))
    source_tuple = _object(item["source_tuple"], f"{path}.source_tuple")
    _keys(
        source_tuple,
        f"{path}.source_tuple",
        {"group", "key_size", "value_size", "max_entries"},
    )
    _identifier(source_tuple["group"], f"{path}.source_tuple.group")
    for field in ("key_size", "value_size", "max_entries"):
        _c_identifier(source_tuple[field], f"{path}.source_tuple.{field}")
    return key_size * max_entries + value_size * max_entries


def _validate_budgets(value: Any, path: str, required_map_bytes: int) -> None:
    budgets = _object(value, path)
    _keys(
        budgets,
        path,
        {
            "max_stack_bytes",
            "max_instructions",
            "max_maps",
            "max_map_bytes",
            "max_call_bytes",
            "max_loop_iterations",
            "max_tail_calls",
        },
    )
    for key in budgets:
        minimum = 0 if key == "max_tail_calls" else 1
        _integer(budgets[key], f"{path}.{key}", minimum)
    if budgets["max_stack_bytes"] > 512:
        _fail(f"{path}.max_stack_bytes", "must fit the 512-byte BPF stack")
    if budgets["max_map_bytes"] < required_map_bytes:
        _fail(
            f"{path}.max_map_bytes",
            f"budget {budgets['max_map_bytes']} is below declared map tuples ({required_map_bytes})",
        )


def _validate_source_checks(value: Any, path: str) -> None:
    checks = _object(value, path)
    _keys(checks, path, {"groups"})
    groups = _array(checks["groups"], f"{path}.groups")
    if not groups:
        _fail(f"{path}.groups", "must not be empty")
    _unique(groups, f"{path}.groups", "id")
    for group_index, raw_group in enumerate(groups):
        group_path = f"{path}.groups[{group_index}]"
        group = _object(raw_group, group_path)
        _keys(
            group,
            group_path,
            {"id", "include_dirs", "headers", "constants", "layouts"},
        )
        _identifier(group["id"], f"{group_path}.id")
        include_dirs = _array(group["include_dirs"], f"{group_path}.include_dirs")
        headers = _array(group["headers"], f"{group_path}.headers")
        if not include_dirs or not headers:
            _fail(group_path, "include_dirs and headers must not be empty")
        for index, include_dir in enumerate(include_dirs):
            _safe_relative_path(include_dir, f"{group_path}.include_dirs[{index}]")
        for index, header in enumerate(headers):
            _safe_relative_path(header, f"{group_path}.headers[{index}]", (".h",))
        constants = _array(group["constants"], f"{group_path}.constants")
        _unique(constants, f"{group_path}.constants", "name")
        for index, raw_constant in enumerate(constants):
            constant_path = f"{group_path}.constants[{index}]"
            constant = _object(raw_constant, constant_path)
            _keys(constant, constant_path, {"name", "value"})
            _c_identifier(constant["name"], f"{constant_path}.name")
            _declared_integer(constant["value"], f"{constant_path}.value")
        layouts = _array(group["layouts"], f"{group_path}.layouts")
        _unique(layouts, f"{group_path}.layouts", "name")
        for index, raw_layout in enumerate(layouts):
            layout_path = f"{group_path}.layouts[{index}]"
            layout = _object(raw_layout, layout_path)
            _keys(layout, layout_path, {"kind", "name", "size", "align", "fields"})
            if layout["kind"] not in {"struct", "type", "union"}:
                _fail(f"{layout_path}.kind", "must be struct, union, or type")
            _c_identifier(layout["name"], f"{layout_path}.name")
            _integer(layout["size"], f"{layout_path}.size", 1)
            _integer(layout["align"], f"{layout_path}.align", 1)
            fields = _array(layout["fields"], f"{layout_path}.fields")
            if layout["kind"] == "type" and fields:
                _fail(f"{layout_path}.fields", "plain type checks cannot name fields")
            _unique(fields, f"{layout_path}.fields", "name")
            for field_index, raw_field in enumerate(fields):
                field_path = f"{layout_path}.fields[{field_index}]"
                field = _object(raw_field, field_path)
                _keys(field, field_path, {"name", "offset"})
                _c_identifier(field["name"], f"{field_path}.name")
                _integer(field["offset"], f"{field_path}.offset")


def validate_contract(contract: Mapping[str, Any]) -> None:
    root = _object(contract, "contract")
    _keys(
        root,
        "contract",
        {
            "$schema",
            "format_version",
            "component",
            "abi",
            "authority",
            "abstract_state",
            "resources",
            "methods",
            "providers",
            "migrations",
            "source_checks",
        },
    )
    _safe_relative_path(root["$schema"], "contract.$schema", (".json",))
    if root["format_version"] != FORMAT_VERSION:
        _fail("contract.format_version", f"must be {FORMAT_VERSION}")

    component = _object(root["component"], "contract.component")
    _keys(component, "contract.component", {"id", "name", "version"})
    _declared_integer(component["id"], "contract.component.id")
    _identifier(component["name"], "contract.component.name")
    _integer(component["version"], "contract.component.version", 1)

    abi = _object(root["abi"], "contract.abi")
    _keys(abi, "contract.abi", {"id", "version", "context", "flags"})
    _declared_integer(abi["id"], "contract.abi.id")
    _integer(abi["version"], "contract.abi.version", 1)
    context = _object(abi["context"], "contract.abi.context")
    _keys(context, "contract.abi.context", {"name", "size", "align", "fields"})
    _c_identifier(context["name"], "contract.abi.context.name")
    context_size = _integer(context["size"], "contract.abi.context.size", 1)
    context_align = _integer(context["align"], "contract.abi.context.align", 1)
    if context_align & (context_align - 1):
        _fail("contract.abi.context.align", "must be a power of two")
    _validate_typed_fields(context["fields"], "contract.abi.context.fields", layout=True)
    for index, field in enumerate(context["fields"]):
        size = _validate_type(field["type"], f"contract.abi.context.fields[{index}].type")
        assert size is not None
        if field["offset"] + size > context_size:
            _fail(f"contract.abi.context.fields[{index}]", "extends past context size")
    flags = _array(abi["flags"], "contract.abi.flags")
    _unique(flags, "contract.abi.flags", "id")
    _unique(flags, "contract.abi.flags", "name")
    _unique(flags, "contract.abi.flags", "bit")
    for index, raw_flag in enumerate(flags):
        path = f"contract.abi.flags[{index}]"
        flag = _object(raw_flag, path)
        _keys(flag, path, {"id", "name", "bit", "c_symbol"})
        _integer(flag["id"], f"{path}.id", 1)
        _identifier(flag["name"], f"{path}.name")
        _integer(flag["bit"], f"{path}.bit")
        if flag["bit"] >= 32:
            _fail(f"{path}.bit", "must fit the u32 flags field")
        _c_identifier(flag["c_symbol"], f"{path}.c_symbol")

    authority = _object(root["authority"], "contract.authority")
    _keys(authority, "contract.authority", {"capabilities", "ceiling"})
    capability_specs = _array(authority["capabilities"], "contract.authority.capabilities")
    _unique(capability_specs, "contract.authority.capabilities", "id")
    _unique(capability_specs, "contract.authority.capabilities", "name")
    capability_effects: dict[str, set[str]] = {}
    for index, raw_capability in enumerate(capability_specs):
        path = f"contract.authority.capabilities[{index}]"
        capability = _object(raw_capability, path)
        _keys(capability, path, {"id", "name", "effects"})
        _integer(capability["id"], f"{path}.id", 1)
        name = _identifier(capability["name"], f"{path}.name")
        capability_effects[name] = set(_validate_effects(capability["effects"], f"{path}.effects"))
    ceiling = set(_string_set(authority["ceiling"], "contract.authority.ceiling"))
    unknown_ceiling = sorted(ceiling - set(capability_effects))
    if unknown_ceiling:
        _fail("contract.authority.ceiling", "unknown capability(s): " + ", ".join(unknown_ceiling))

    _validate_state(root["abstract_state"], "contract.abstract_state", concrete=False)

    methods = _array(root["methods"], "contract.methods")
    if not methods:
        _fail("contract.methods", "must not be empty")
    _unique(methods, "contract.methods", "id")
    _unique(methods, "contract.methods", "name")
    method_ids: set[int] = set()
    for index, raw_method in enumerate(methods):
        path = f"contract.methods[{index}]"
        method = _object(raw_method, path)
        _keys(
            method,
            path,
            {
                "id",
                "name",
                "c_symbol",
                "resource",
                "receiver",
                "params",
                "results",
                "capabilities",
                "effects",
            },
        )
        method_id = _integer(method["id"], f"{path}.id", 1)
        method_ids.add(method_id)
        _identifier(method["name"], f"{path}.name")
        _c_identifier(method["c_symbol"], f"{path}.c_symbol")
        _identifier(method["resource"], f"{path}.resource")
        if method["receiver"] not in {"borrow", "own"}:
            _fail(f"{path}.receiver", "must be 'borrow' or 'own'")
        _validate_typed_fields(method["params"], f"{path}.params")
        _validate_typed_fields(method["results"], f"{path}.results")
        required_caps = set(_string_set(method["capabilities"], f"{path}.capabilities"))
        if not required_caps <= ceiling:
            _fail(f"{path}.capabilities", "method requests authority outside the ceiling")
        effects = set(_validate_effects(method["effects"], f"{path}.effects"))
        allowed = set().union(*(capability_effects[name] for name in required_caps))
        if not effects <= allowed:
            _fail(f"{path}.effects", "effects are not authorized by the method capability set")

    resources = _array(root["resources"], "contract.resources")
    if not resources:
        _fail("contract.resources", "must not be empty")
    _unique(resources, "contract.resources", "id")
    _unique(resources, "contract.resources", "name")
    resource_names: set[str] = set()
    resource_method_ids: dict[str, set[int]] = {}
    for index, raw_resource in enumerate(resources):
        path = f"contract.resources[{index}]"
        resource = _object(raw_resource, path)
        _keys(resource, path, {"id", "name", "handle", "abstract_state", "method_ids"})
        _integer(resource["id"], f"{path}.id", 1)
        resource_name = _identifier(resource["name"], f"{path}.name")
        resource_names.add(resource_name)
        handle = _object(resource["handle"], f"{path}.handle")
        _keys(handle, f"{path}.handle", {"representation", "identity"})
        if handle["representation"] != "u64":
            _fail(f"{path}.handle.representation", "MVP stable handles use u64")
        if handle["identity"] != "stable":
            _fail(f"{path}.handle.identity", "resource identity must be stable across replacement")
        if resource["abstract_state"] != root["abstract_state"]["id"]:
            _fail(f"{path}.abstract_state", "must reference the contract abstract state")
        ids = _array(resource["method_ids"], f"{path}.method_ids")
        if len(ids) != len(set(ids)):
            _fail(f"{path}.method_ids", "contains duplicate method IDs")
        for method_id in ids:
            _integer(method_id, f"{path}.method_ids", 1)
        if not set(ids) <= method_ids:
            _fail(f"{path}.method_ids", "references an unknown method")
        resource_method_ids[resource_name] = set(ids)
    for index, method in enumerate(methods):
        if method["resource"] not in resource_names:
            _fail(f"contract.methods[{index}].resource", "references an unknown resource")
        if method["id"] not in resource_method_ids[method["resource"]]:
            _fail(
                f"contract.methods[{index}].resource",
                "resource method_ids does not contain this method",
            )
        for field_kind in ("params", "results"):
            for field_index, field in enumerate(method[field_kind]):
                type_spec = field["type"]
                if type_spec["kind"] == "handle" and type_spec["resource"] not in resource_names:
                    _fail(
                        f"contract.methods[{index}].{field_kind}[{field_index}].type.resource",
                        "references an unknown resource",
                    )

    providers = _array(root["providers"], "contract.providers")
    if len(providers) < 2:
        _fail("contract.providers", "replacement contracts require at least two providers")
    _unique(providers, "contract.providers", "id")
    _unique(providers, "contract.providers", "name")
    provider_by_name: dict[str, dict[str, Any]] = {}
    for index, raw_provider in enumerate(providers):
        path = f"contract.providers[{index}]"
        provider = _object(raw_provider, path)
        _keys(
            provider,
            path,
            {
                "id",
                "name",
                "language",
                "source",
                "program",
                "concrete_state",
                "runtime_schema_symbols",
                "maps",
                "capabilities",
                "effects",
                "budgets",
                "assembly_leaves",
            },
        )
        _integer(provider["id"], f"{path}.id", 1)
        provider_name = _identifier(provider["name"], f"{path}.name")
        provider_by_name[provider_name] = provider
        if provider["language"] not in {"c", "rust"}:
            _fail(f"{path}.language", "normal providers must be C or Rust compiled through LLVM BPF")
        source_suffix = (".c",) if provider["language"] == "c" else (".rs",)
        _safe_relative_path(provider["source"], f"{path}.source", source_suffix)
        program = _object(provider["program"], f"{path}.program")
        _keys(program, f"{path}.program", {"section", "symbol"})
        section = _string(program["section"], f"{path}.program.section")
        if not C_SECTION_RE.fullmatch(section):
            _fail(f"{path}.program.section", "contains unsupported characters")
        _c_identifier(program["symbol"], f"{path}.program.symbol")
        _validate_state(provider["concrete_state"], f"{path}.concrete_state", concrete=True)
        runtime_symbols = _object(provider["runtime_schema_symbols"], f"{path}.runtime_schema_symbols")
        if not runtime_symbols:
            _fail(f"{path}.runtime_schema_symbols", "must not be empty")
        for group_id, symbol in runtime_symbols.items():
            _identifier(group_id, f"{path}.runtime_schema_symbols group")
            _c_identifier(symbol, f"{path}.runtime_schema_symbols.{group_id}")
        maps = _array(provider["maps"], f"{path}.maps")
        if len(maps) != 1:
            _fail(
                f"{path}.maps",
                "current kernel enrollment requires exactly one map per provider",
            )
        _unique(maps, f"{path}.maps", "id")
        _unique(maps, f"{path}.maps", "name")
        _unique(maps, f"{path}.maps", "symbol")
        map_bytes = sum(_validate_map(item, f"{path}.maps[{i}]") for i, item in enumerate(maps))
        provider_caps = set(_string_set(provider["capabilities"], f"{path}.capabilities"))
        if not provider_caps <= ceiling:
            _fail(f"{path}.capabilities", "provider requests authority outside the ceiling")
        provider_effects = set(_validate_effects(provider["effects"], f"{path}.effects"))
        allowed_effects = set().union(*(capability_effects[name] for name in provider_caps))
        if not provider_effects <= allowed_effects:
            _fail(f"{path}.effects", "effects are not authorized by provider capabilities")
        _validate_budgets(provider["budgets"], f"{path}.budgets", map_bytes)
        if provider["budgets"]["max_maps"] < len(maps):
            _fail(f"{path}.budgets.max_maps", "is below the number of declared maps")
        leaves = _array(provider["assembly_leaves"], f"{path}.assembly_leaves")
        _unique(leaves, f"{path}.assembly_leaves", "id")
        _unique(leaves, f"{path}.assembly_leaves", "name")
        for leaf_index, leaf in enumerate(leaves):
            _validate_leaf(leaf, f"{path}.assembly_leaves[{leaf_index}]")
        if leaves and "leaf.call" not in provider_effects:
            _fail(f"{path}.effects", "providers with assembly leaves must declare leaf.call")

    migrations = _array(root["migrations"], "contract.migrations")
    if not migrations:
        _fail("contract.migrations", "must not be empty")
    _unique(migrations, "contract.migrations", "id")
    for index, raw_migration in enumerate(migrations):
        path = f"contract.migrations[{index}]"
        migration = _object(raw_migration, path)
        _keys(
            migration,
            path,
            {"id", "from", "to", "operations", "capabilities", "max_deltas", "max_batch"},
        )
        _integer(migration["id"], f"{path}.id", 1)
        source_name = _identifier(migration["from"], f"{path}.from")
        target_name = _identifier(migration["to"], f"{path}.to")
        if source_name == target_name:
            _fail(path, "source and target providers must differ")
        if source_name not in provider_by_name or target_name not in provider_by_name:
            _fail(path, "references an unknown provider")
        operations = _string_set(migration["operations"], f"{path}.operations")
        unknown_operations = sorted(set(operations) - KNOWN_MIGRATION_OPS)
        if unknown_operations:
            _fail(f"{path}.operations", "unknown migration op(s): " + ", ".join(unknown_operations))
        missing_operations = sorted(REQUIRED_MIGRATION_OPS - set(operations))
        if missing_operations:
            _fail(f"{path}.operations", "missing safety op(s): " + ", ".join(missing_operations))
        migration_caps = set(_string_set(migration["capabilities"], f"{path}.capabilities"))
        source_caps = set(provider_by_name[source_name]["capabilities"])
        target_caps = set(provider_by_name[target_name]["capabilities"])
        amplified = sorted(target_caps - source_caps)
        if amplified:
            _fail(f"{path}.to", "authority amplification: target adds " + ", ".join(amplified))
        if not migration_caps <= source_caps & target_caps:
            _fail(f"{path}.capabilities", "migration authority is not held by both providers")
        _integer(migration["max_deltas"], f"{path}.max_deltas", 1)
        max_batch = _integer(migration["max_batch"], f"{path}.max_batch", 1)
        if max_batch > migration["max_deltas"]:
            _fail(f"{path}.max_batch", "cannot exceed max_deltas")

    _validate_source_checks(root["source_checks"], "contract.source_checks")
    source_constants: dict[str, dict[str, int]] = {}
    source_layouts: dict[str, dict[str, dict[str, Any]]] = {}
    for group in root["source_checks"]["groups"]:
        source_constants[group["id"]] = {
            item["name"]: _declared_integer(item["value"], "source constant")
            for item in group["constants"]
        }
        source_layouts[group["id"]] = {item["name"]: item for item in group["layouts"]}
    for provider_index, provider in enumerate(providers):
        runtime_hash = int(provider["concrete_state"]["runtime_schema_hash"], 16)
        runtime_symbols = provider["runtime_schema_symbols"]
        if set(runtime_symbols) != set(source_constants):
            _fail(
                f"contract.providers[{provider_index}].runtime_schema_symbols",
                "must bind the runtime schema hash in every source-check group",
            )
        for group_id, symbol in runtime_symbols.items():
            constants = source_constants[group_id]
            if symbol not in constants:
                _fail(
                    f"contract.providers[{provider_index}].runtime_schema_symbols.{group_id}",
                    "references an unchecked constant",
                )
            if constants[symbol] != runtime_hash:
                _fail(
                    f"contract.providers[{provider_index}].concrete_state.runtime_schema_hash",
                    f"runtime schema/source drift in group {group_id}",
                )
        for map_index, map_spec in enumerate(provider["maps"]):
            path = f"contract.providers[{provider_index}].maps[{map_index}]"
            binding = map_spec["source_tuple"]
            group_constants = source_constants.get(binding["group"])
            if group_constants is None:
                _fail(f"{path}.source_tuple.group", "references an unknown source-check group")
            for field in ("key_size", "value_size", "max_entries"):
                symbol = binding[field]
                if symbol not in group_constants:
                    _fail(f"{path}.source_tuple.{field}", "references an unchecked constant")
                if map_spec[field] != group_constants[symbol]:
                    _fail(
                        f"{path}.{field}",
                        f"map tuple/source drift: {map_spec[field]} != {symbol} ({group_constants[symbol]})",
                    )
    for method_index, method in enumerate(methods):
        for group_id, constants in source_constants.items():
            symbol = method["c_symbol"]
            if constants.get(symbol) != method["id"]:
                _fail(
                    f"contract.methods[{method_index}].id",
                    f"method/source drift for {symbol} in group {group_id}",
                )
    for flag_index, flag in enumerate(flags):
        expected = 1 << flag["bit"]
        for group_id, constants in source_constants.items():
            symbol = flag["c_symbol"]
            if constants.get(symbol) != expected:
                _fail(
                    f"contract.abi.flags[{flag_index}].bit",
                    f"flag/source drift for {symbol} in group {group_id}",
                )
    context_fields = {field["name"]: field["offset"] for field in context["fields"]}
    for group_id, layouts in source_layouts.items():
        source_context = layouts.get(context["name"])
        if source_context is None:
            _fail(
                f"contract.source_checks.groups[{group_id}]",
                f"does not check ABI context {context['name']}",
            )
        if source_context["size"] != context["size"] or source_context["align"] != context["align"]:
            _fail("contract.abi.context", f"layout/source drift in group {group_id}")
        source_fields = {field["name"]: field["offset"] for field in source_context["fields"]}
        if source_fields != context_fields:
            _fail("contract.abi.context.fields", f"layout/source drift in group {group_id}")


def _interface_view(contract: Mapping[str, Any]) -> dict[str, Any]:
    return {
        key: copy.deepcopy(contract[key])
        for key in ("component", "abi", "abstract_state", "resources", "methods", "migrations")
    }


def _provider_contract_view(provider: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "id": provider["id"],
        "name": provider["name"],
        "language": provider["language"],
        "source": provider["source"],
        "program": copy.deepcopy(provider["program"]),
        "schema_hash": provider["concrete_state"]["schema_hash"],
        "runtime_schema_hash": provider["concrete_state"]["runtime_schema_hash"],
        "runtime_schema_symbols": copy.deepcopy(provider["runtime_schema_symbols"]),
        "maps": copy.deepcopy(provider["maps"]),
        "capabilities": copy.deepcopy(provider["capabilities"]),
        "effects": copy.deepcopy(provider["effects"]),
        "budgets": copy.deepcopy(provider["budgets"]),
    }


def _validate_sha(value: Any, path: str) -> str:
    digest = _string(value, path)
    if not SHA256_RE.fullmatch(digest):
        _fail(path, "must be sha256 followed by 64 lowercase hex digits")
    return digest


def validate_policy(policy: Mapping[str, Any]) -> None:
    root = _object(policy, "policy")
    _keys(
        root,
        "policy",
        {
            "$schema",
            "format_version",
            "identity",
            "toolchain",
            "contract_constraints",
            "origins",
            "source_check_origins",
            "source_check_profiles",
            "authority",
            "providers",
            "assembly_leaves",
        },
    )
    _safe_relative_path(root["$schema"], "policy.$schema", (".json",))
    if root["format_version"] != FORMAT_VERSION:
        _fail("policy.format_version", f"must be {FORMAT_VERSION}")
    identity = _object(root["identity"], "policy.identity")
    _keys(identity, "policy.identity", {"id", "version", "component_id"})
    _identifier(identity["id"], "policy.identity.id")
    _integer(identity["version"], "policy.identity.version", 1)
    _declared_integer(identity["component_id"], "policy.identity.component_id")

    toolchain = _object(root["toolchain"], "policy.toolchain")
    _keys(
        toolchain,
        "policy.toolchain",
        {"clang", "bpftool", "cflags", "ir_cflags", "include_dirs"},
    )
    for tool_name in ("clang", "bpftool"):
        tool = _object(toolchain[tool_name], f"policy.toolchain.{tool_name}")
        _keys(tool, f"policy.toolchain.{tool_name}", {"executable", "sha256"})
        _string(tool["executable"], f"policy.toolchain.{tool_name}.executable")
        _validate_sha(tool["sha256"], f"policy.toolchain.{tool_name}.sha256")
    forbidden_flags = {"-c", "-S", "-emit-llvm", "-o", "-MF", "-MMD"}
    for flag_set_name in ("cflags", "ir_cflags"):
        flags = _array(toolchain[flag_set_name], f"policy.toolchain.{flag_set_name}")
        if not flags:
            _fail(f"policy.toolchain.{flag_set_name}", "must not be empty")
        for index, flag in enumerate(flags):
            flag = _string(flag, f"policy.toolchain.{flag_set_name}[{index}]")
            if flag in forbidden_flags or flag.startswith("-o"):
                _fail(
                    f"policy.toolchain.{flag_set_name}[{index}]",
                    "output/mode flags are controlled by component-gen",
                )
    if "-nostdinc" not in toolchain["cflags"]:
        _fail(
            "policy.toolchain.cflags",
            "must contain -nostdinc so provider dependency closure is hermetic",
        )
    if "-fdebug-compilation-dir=." not in toolchain["cflags"]:
        _fail(
            "policy.toolchain.cflags",
            "must normalize the debug compilation directory",
        )
    include_dirs = _array(toolchain["include_dirs"], "policy.toolchain.include_dirs")
    if not include_dirs:
        _fail("policy.toolchain.include_dirs", "must not be empty")
    for index, path in enumerate(include_dirs):
        _safe_relative_path(path, f"policy.toolchain.include_dirs[{index}]")

    constraints = _object(root["contract_constraints"], "policy.contract_constraints")
    _keys(
        constraints,
        "policy.contract_constraints",
        {"interface_hash", "source_checks_hash", "authority_hash", "abstract_schema_hash"},
    )
    for name, digest in constraints.items():
        _validate_sha(digest, f"policy.contract_constraints.{name}")

    origins = _array(root["origins"], "policy.origins")
    if not origins:
        _fail("policy.origins", "must not be empty")
    _unique(origins, "policy.origins", "path")
    _unique(origins, "policy.origins", "role")
    origin_paths: set[str] = set()
    for index, raw_origin in enumerate(origins):
        path = f"policy.origins[{index}]"
        origin = _object(raw_origin, path)
        _keys(origin, path, {"role", "path", "sha256"})
        _identifier(origin["role"], f"{path}.role")
        origin_paths.add(_safe_relative_path(origin["path"], f"{path}.path"))
        _validate_sha(origin["sha256"], f"{path}.sha256")

    source_origins = _object(root["source_check_origins"], "policy.source_check_origins")
    if not source_origins:
        _fail("policy.source_check_origins", "must not be empty")
    for group_id, paths in source_origins.items():
        _identifier(group_id, "policy.source_check_origins group")
        entries = _array(paths, f"policy.source_check_origins.{group_id}")
        if not entries:
            _fail(f"policy.source_check_origins.{group_id}", "must not be empty")
        for index, entry in enumerate(entries):
            relative = _safe_relative_path(
                entry, f"policy.source_check_origins.{group_id}[{index}]", (".h",)
            )
            if relative not in origin_paths:
                _fail(
                    f"policy.source_check_origins.{group_id}[{index}]",
                    "must reference a pinned origin",
                )

    source_profiles = _object(
        root["source_check_profiles"], "policy.source_check_profiles"
    )
    if set(source_profiles) != set(source_origins):
        _fail(
            "policy.source_check_profiles",
            "must define every trusted source-check group exactly once",
        )
    generated_paths_global: set[str] = set()
    for group_id, raw_profile in source_profiles.items():
        profile_path = f"policy.source_check_profiles.{group_id}"
        profile = _object(raw_profile, profile_path)
        _keys(
            profile,
            profile_path,
            {"nostdinc", "defines", "dependencies", "generated_headers"},
        )
        if profile["nostdinc"] is not True:
            _fail(f"{profile_path}.nostdinc", "must be true for a hermetic source check")
        defines = _array(profile["defines"], f"{profile_path}.defines")
        for index, define in enumerate(defines):
            define = _string(define, f"{profile_path}.defines[{index}]")
            if not C_DEFINE_RE.fullmatch(define):
                _fail(
                    f"{profile_path}.defines[{index}]",
                    "must be a literal C identifier or identifier=value definition",
                )
        if len(defines) != len(set(defines)):
            _fail(f"{profile_path}.defines", "contains duplicate definitions")
        dependencies = _array(profile["dependencies"], f"{profile_path}.dependencies")
        dependency_paths: list[str] = []
        for index, dependency in enumerate(dependencies):
            relative = _safe_relative_path(
                dependency, f"{profile_path}.dependencies[{index}]", (".h",)
            )
            if relative not in origin_paths:
                _fail(
                    f"{profile_path}.dependencies[{index}]",
                    "must reference a hash-pinned origin",
                )
            dependency_paths.append(relative)
        if len(dependency_paths) != len(set(dependency_paths)):
            _fail(f"{profile_path}.dependencies", "contains duplicate paths")
        if not set(source_origins[group_id]) <= set(dependency_paths):
            _fail(
                f"{profile_path}.dependencies",
                "must include every direct trusted header origin",
            )
        generated = _array(
            profile["generated_headers"], f"{profile_path}.generated_headers"
        )
        _unique(generated, f"{profile_path}.generated_headers", "path")
        for index, raw_header in enumerate(generated):
            header_path = f"{profile_path}.generated_headers[{index}]"
            header = _object(raw_header, header_path)
            _keys(header, header_path, {"path", "sha256", "content"})
            generated_path = _safe_relative_path(
                header["path"], f"{header_path}.path", (".h",)
            )
            if generated_path in origin_paths:
                _fail(f"{header_path}.path", "must not overlap a hash-pinned origin")
            if generated_path in generated_paths_global:
                _fail(
                    f"{header_path}.path",
                    "generated header paths must be globally unique across profiles",
                )
            generated_paths_global.add(generated_path)
            declared_hash = _validate_sha(header["sha256"], f"{header_path}.sha256")
            content = _string(header["content"], f"{header_path}.content")
            try:
                encoded = content.encode("ascii")
            except UnicodeEncodeError:
                _fail(f"{header_path}.content", "must be ASCII")
            actual_hash = "sha256:" + hashlib.sha256(encoded).hexdigest()
            if actual_hash != declared_hash:
                _fail(
                    f"{header_path}.sha256",
                    f"generated header hash mismatch: expected {declared_hash}, got {actual_hash}",
                )

    authority = _object(root["authority"], "policy.authority")
    _keys(authority, "policy.authority", {"capabilities", "ceiling"})
    capabilities = _array(authority["capabilities"], "policy.authority.capabilities")
    _unique(capabilities, "policy.authority.capabilities", "id")
    _unique(capabilities, "policy.authority.capabilities", "name")
    capability_effects: dict[str, set[str]] = {}
    for index, raw_capability in enumerate(capabilities):
        path = f"policy.authority.capabilities[{index}]"
        capability = _object(raw_capability, path)
        _keys(capability, path, {"id", "name", "effects"})
        _integer(capability["id"], f"{path}.id", 1)
        name = _identifier(capability["name"], f"{path}.name")
        capability_effects[name] = set(_validate_effects(capability["effects"], f"{path}.effects"))
    ceiling = set(_string_set(authority["ceiling"], "policy.authority.ceiling"))
    if not ceiling <= set(capability_effects):
        _fail("policy.authority.ceiling", "references an unknown stable capability")
    if constraints["authority_hash"] != content_hash(authority):
        _fail("policy.contract_constraints.authority_hash", "does not bind policy.authority")

    providers = _array(root["providers"], "policy.providers")
    if not providers:
        _fail("policy.providers", "must not be empty")
    _unique(providers, "policy.providers", "name")
    schema_to_runtime: dict[str, str] = {}
    runtime_to_schema: dict[str, str] = {}
    for index, raw_provider in enumerate(providers):
        path = f"policy.providers[{index}]"
        provider = _object(raw_provider, path)
        _keys(
            provider,
            path,
            {"name", "expected_elf_sha256", "contract", "dependencies", "audit"},
        )
        name = _identifier(provider["name"], f"{path}.name")
        _validate_sha(provider["expected_elf_sha256"], f"{path}.expected_elf_sha256")
        contract_view = _object(provider["contract"], f"{path}.contract")
        _keys(
            contract_view,
            f"{path}.contract",
            {
                "id",
                "name",
                "language",
                "source",
                "program",
                "schema_hash",
                "runtime_schema_hash",
                "runtime_schema_symbols",
                "maps",
                "capabilities",
                "effects",
                "budgets",
            },
        )
        contract_name = _identifier(contract_view["name"], f"{path}.contract.name")
        if contract_name != name:
            _fail(f"{path}.contract.name", "must match policy provider name")
        _integer(contract_view["id"], f"{path}.contract.id", 1)
        language = _string(contract_view["language"], f"{path}.contract.language")
        if language not in {"c", "rust"}:
            _fail(f"{path}.contract.language", "must be c or rust")
        source = _safe_relative_path(
            contract_view["source"],
            f"{path}.contract.source",
            (".c",) if language == "c" else (".rs",),
        )
        if source not in origin_paths:
            _fail(f"{path}.contract.source", "must be a pinned origin")
        schema_hash = _validate_sha(
            contract_view["schema_hash"], f"{path}.contract.schema_hash"
        )
        runtime_hash = _string(
            contract_view["runtime_schema_hash"],
            f"{path}.contract.runtime_schema_hash",
        )
        if not U64_RE.fullmatch(runtime_hash):
            _fail(f"{path}.contract.runtime_schema_hash", "must be a canonical u64 hex value")
        if schema_hash in schema_to_runtime and schema_to_runtime[schema_hash] != runtime_hash:
            _fail(
                f"{path}.contract.runtime_schema_hash",
                "trusted registry maps one full schema SHA to multiple runtime IDs",
            )
        if runtime_hash in runtime_to_schema and runtime_to_schema[runtime_hash] != schema_hash:
            _fail(
                f"{path}.contract.runtime_schema_hash",
                "trusted registry maps one runtime ID to multiple full schema SHAs",
            )
        schema_to_runtime[schema_hash] = runtime_hash
        runtime_to_schema[runtime_hash] = schema_hash
        runtime_symbols = _object(
            contract_view["runtime_schema_symbols"],
            f"{path}.contract.runtime_schema_symbols",
        )
        if set(runtime_symbols) != set(source_origins):
            _fail(
                f"{path}.contract.runtime_schema_symbols",
                "must bind every trusted source-check origin group",
            )
        for group_id, symbol in runtime_symbols.items():
            _identifier(group_id, f"{path}.contract.runtime_schema_symbols group")
            _c_identifier(
                symbol, f"{path}.contract.runtime_schema_symbols.{group_id}"
            )
        program = _object(contract_view["program"], f"{path}.contract.program")
        _keys(program, f"{path}.contract.program", {"section", "symbol"})
        section = _string(program["section"], f"{path}.contract.program.section")
        if not C_SECTION_RE.fullmatch(section):
            _fail(f"{path}.contract.program.section", "contains unsupported characters")
        _c_identifier(program["symbol"], f"{path}.contract.program.symbol")
        dependencies = _array(provider["dependencies"], f"{path}.dependencies")
        if source not in dependencies:
            _fail(f"{path}.dependencies", "must include the provider source")
        for dependency_index, dependency in enumerate(dependencies):
            dependency = _safe_relative_path(dependency, f"{path}.dependencies[{dependency_index}]")
            if dependency not in origin_paths:
                _fail(f"{path}.dependencies[{dependency_index}]", "must be a pinned origin")
        audit = _object(provider["audit"], f"{path}.audit")
        _keys(
            audit,
            f"{path}.audit",
            {
                "map_type_ids",
                "allowed_helpers",
                "context_effects",
                "derived_effects",
                "max_static_instructions",
            },
        )
        map_type_ids = _array(audit["map_type_ids"], f"{path}.audit.map_type_ids")
        maps = _array(contract_view["maps"], f"{path}.contract.maps")
        if len(maps) != 1:
            _fail(
                f"{path}.contract.maps",
                "current kernel enrollment requires exactly one map per provider",
            )
        map_bytes = sum(
            _validate_map(map_spec, f"{path}.contract.maps[{map_index}]")
            for map_index, map_spec in enumerate(maps)
        )
        _validate_budgets(contract_view["budgets"], f"{path}.contract.budgets", map_bytes)
        if contract_view["budgets"]["max_maps"] != 1:
            _fail(
                f"{path}.contract.budgets.max_maps",
                "must exactly match the one admitted map",
            )
        provider_caps = set(
            _string_set(contract_view["capabilities"], f"{path}.contract.capabilities")
        )
        declared_effects = set(
            _validate_effects(contract_view["effects"], f"{path}.contract.effects")
        )
        if len(map_type_ids) != len(maps):
            _fail(f"{path}.audit.map_type_ids", "must cover every contract map")
        for map_type_index, map_type_id in enumerate(map_type_ids):
            _integer(map_type_id, f"{path}.audit.map_type_ids[{map_type_index}]", 1)
        helpers = _array(audit["allowed_helpers"], f"{path}.audit.allowed_helpers")
        _unique(helpers, f"{path}.audit.allowed_helpers", "id")
        helper_effects: set[str] = set()
        for helper_index, raw_helper in enumerate(helpers):
            helper_path = f"{path}.audit.allowed_helpers[{helper_index}]"
            helper = _object(raw_helper, helper_path)
            _keys(helper, helper_path, {"id", "name", "count", "effects"})
            _integer(helper["id"], f"{helper_path}.id", 0)
            _identifier(helper["name"], f"{helper_path}.name")
            _integer(helper["count"], f"{helper_path}.count", 1)
            helper_effects.update(_validate_effects(helper["effects"], f"{helper_path}.effects"))
        context_effects = set(_validate_effects(audit["context_effects"], f"{path}.audit.context_effects"))
        derived_effects = set(_validate_effects(audit["derived_effects"], f"{path}.audit.derived_effects"))
        if derived_effects != helper_effects | context_effects:
            _fail(f"{path}.audit.derived_effects", "must be exactly helper effects union context effects")
        if derived_effects != declared_effects:
            _fail(f"{path}.contract.effects", "must equal ELF-derived effect inventory")
        if not provider_caps <= ceiling:
            _fail(f"{path}.contract.capabilities", "exceeds delegated policy ceiling")
        allowed_effects = set().union(*(capability_effects[cap] for cap in provider_caps))
        if not derived_effects <= allowed_effects:
            _fail(f"{path}.audit.derived_effects", "is not authorized by stable capability semantics")
        audited_instruction_limit = _integer(
            audit["max_static_instructions"],
            f"{path}.audit.max_static_instructions",
            1,
        )
        if audited_instruction_limit > contract_view["budgets"]["max_instructions"]:
            _fail(
                f"{path}.audit.max_static_instructions",
                "cannot exceed the declared instruction budget",
            )

    leaves = _array(root["assembly_leaves"], "policy.assembly_leaves")
    if leaves:
        _fail(
            "policy.assembly_leaves",
            "MVP has no proof verifier; assembly leaves remain fail-closed",
        )


def _resolve_source_check_headers(
    contract: Mapping[str, Any], source_root: pathlib.Path
) -> dict[str, list[str]]:
    resolved: dict[str, list[str]] = {}
    for group_index, group in enumerate(contract["source_checks"]["groups"]):
        group_paths: list[str] = []
        for header_index, header in enumerate(group["headers"]):
            matches: list[pathlib.Path] = []
            for include_dir in group["include_dirs"]:
                candidate = (source_root / include_dir / header).resolve()
                if candidate.is_file():
                    matches.append(candidate)
            if len(matches) != 1:
                _fail(
                    f"contract.source_checks.groups[{group_index}].headers[{header_index}]",
                    "must resolve to exactly one trusted origin",
                )
            try:
                group_paths.append(matches[0].relative_to(source_root).as_posix())
            except ValueError:
                _fail(
                    f"contract.source_checks.groups[{group_index}].headers[{header_index}]",
                    "escapes source root",
                )
        resolved[group["id"]] = sorted(group_paths)
    return resolved


def validate_contract_against_policy(
    contract: Mapping[str, Any],
    policy: Mapping[str, Any],
    expected_policy_hash: str,
    source_root: os.PathLike[str] | str,
) -> str:
    validate_contract(contract)
    validate_policy(policy)
    expected_policy_hash = _validate_sha(expected_policy_hash, "expected_policy_hash")
    actual_policy_hash = content_hash(policy)
    if actual_policy_hash != expected_policy_hash:
        _fail(
            "policy",
            f"external policy hash mismatch: expected {expected_policy_hash}, got {actual_policy_hash}",
        )
    if _declared_integer(contract["component"]["id"], "component id") != _declared_integer(
        policy["identity"]["component_id"], "policy component id"
    ):
        _fail("contract.component.id", "does not match trusted policy")
    constraints = policy["contract_constraints"]
    checks = {
        "interface_hash": content_hash(_interface_view(contract)),
        "source_checks_hash": content_hash(contract["source_checks"]),
        "authority_hash": content_hash(contract["authority"]),
        "abstract_schema_hash": contract["abstract_state"]["schema_hash"],
    }
    for name, actual in checks.items():
        if constraints[name] != actual:
            _fail(f"contract.{name}", f"does not match trusted policy ({actual})")
    if canonicalize_contract(contract["authority"]) != canonicalize_contract(policy["authority"]):
        _fail("contract.authority", "candidate cannot redefine stable capability semantics")

    contract_providers = {provider["name"]: provider for provider in contract["providers"]}
    policy_providers = {provider["name"]: provider for provider in policy["providers"]}
    if set(contract_providers) != set(policy_providers):
        _fail("contract.providers", "provider inventory does not match trusted policy")
    for name, trusted in policy_providers.items():
        candidate_view = canonicalize_contract(_provider_contract_view(contract_providers[name]))
        trusted_view = canonicalize_contract(trusted["contract"])
        if candidate_view != trusted_view:
            _fail(f"contract.providers.{name}", "provider declaration does not match trusted policy")
        if contract_providers[name]["assembly_leaves"]:
            _fail(
                f"contract.providers.{name}.assembly_leaves",
                "no proof-verified assembly leaf is authorized by this policy",
            )

    root = pathlib.Path(source_root).resolve()
    if not root.is_dir():
        _fail("source_root", "must be an existing directory")
    origins = {origin["path"]: origin for origin in policy["origins"]}
    for relative, origin in origins.items():
        path = _inside_root(root, relative, f"policy.origins.{origin['role']}")
        if not path.is_file():
            _fail(f"policy.origins.{origin['role']}", "trusted origin is missing")
        actual = elf_audit.sha256_file(path)
        if actual != origin["sha256"]:
            _fail(
                f"policy.origins.{origin['role']}",
                f"origin digest mismatch: expected {origin['sha256']}, got {actual}",
            )
    resolved_headers = _resolve_source_check_headers(contract, root)
    expected_headers = {
        group: sorted(paths) for group, paths in policy["source_check_origins"].items()
    }
    if resolved_headers != expected_headers:
        _fail("contract.source_checks", "header origins/groups do not match trusted policy")
    return actual_policy_hash


def _macro_name(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "_", value).upper()


def _c_uint(value: Any) -> str:
    integer = _declared_integer(value, "generated integer")
    if integer <= 0xFFFFFFFF:
        return f"{integer}ULL"
    return f"0x{integer:016x}ULL"


def render_header(
    contract: Mapping[str, Any],
    digest: str,
    policy_digest: str,
    audits: Mapping[str, Mapping[str, Any]] | None = None,
) -> str:
    component = contract["component"]
    prefix = "EBPFOS_CONTRACT_" + _macro_name(component["name"])
    guard = prefix + "_H"
    lines = [
        "/* Deterministically generated by tools/component-gen/component_gen.py. */",
        f"#ifndef {guard}",
        f"#define {guard}",
        "",
        f'#define {prefix}_CONTENT_HASH "{digest}"',
        f'#define {prefix}_POLICY_HASH "{policy_digest}"',
        f"#define {prefix}_ID {_c_uint(component['id'])}",
        f"#define {prefix}_VERSION {component['version']}U",
        f'#define {prefix}_ABSTRACT_SCHEMA_HASH "{contract["abstract_state"]["schema_hash"]}"',
        f"#define {prefix}_ABI_ID {_c_uint(contract['abi']['id'])}",
        f"#define {prefix}_ABI_VERSION {contract['abi']['version']}U",
        f"#define {prefix}_CONTEXT_SIZE {contract['abi']['context']['size']}U",
    ]
    for provider in contract["providers"]:
        provider_prefix = prefix + "_PROVIDER_" + _macro_name(provider["name"])
        runtime_hash = int(provider["concrete_state"]["runtime_schema_hash"], 16)
        lines.extend(
            [
                f"#define {provider_prefix}_ID {provider['id']}U",
                f"#define {provider_prefix}_RUNTIME_SCHEMA_HASH 0x{runtime_hash:016x}ULL",
                f'#define {provider_prefix}_SCHEMA_HASH "{provider["concrete_state"]["schema_hash"]}"',
            ]
        )
        if audits and provider["name"] in audits:
            lines.append(
                f'#define {provider_prefix}_ELF_SHA256 '
                f'"{audits[provider["name"]]["elf_sha256"]}"'
            )
    lines.append("")
    for group in contract["source_checks"]["groups"]:
        selector = prefix + "_SOURCE_CHECK_" + _macro_name(group["id"])
        lines.append(f"#if defined({selector})")
        for header in group["headers"]:
            lines.append(f'#include "{header}"')
        for constant in group["constants"]:
            lines.append(
                f'_Static_assert((unsigned long long)({constant["name"]}) == '
                f'{_c_uint(constant["value"])}, "{constant["name"]} drift");'
            )
        for layout in group["layouts"]:
            kind = "" if layout["kind"] == "type" else layout["kind"] + " "
            c_type = kind + layout["name"]
            lines.append(
                f'_Static_assert(sizeof({c_type}) == {layout["size"]}U, '
                f'"{layout["name"]} size drift");'
            )
            lines.append(
                f'_Static_assert(_Alignof({c_type}) == {layout["align"]}U, '
                f'"{layout["name"]} alignment drift");'
            )
            for field in layout["fields"]:
                lines.append(
                    f'_Static_assert(__builtin_offsetof({c_type}, {field["name"]}) == '
                    f'{field["offset"]}U, "{layout["name"]}.{field["name"]} offset drift");'
                )
        lines.append(f"#endif /* {selector} */")
        lines.append("")
    lines.extend([f"#endif /* {guard} */", ""])
    return "\n".join(lines)


def _budget_enforcement(
    provider: Mapping[str, Any], audit: Mapping[str, Any]
) -> dict[str, Any]:
    declared = provider["budgets"]
    instruction_count = audit["program"]["instructions"]
    map_count = len(audit["maps"])
    logical_map_bytes = audit["logical_map_bytes"]
    tail_call_sites = sum(
        helper["count"] for helper in audit["helpers"] if helper["id"] == 12
    )
    if instruction_count > min(
        declared["max_instructions"], audit["policy_static_instruction_limit"]
    ):
        _fail("ELF instruction count", "exceeds a trusted budget")
    if map_count > declared["max_maps"] or logical_map_bytes > declared["max_map_bytes"]:
        _fail("ELF map inventory", "exceeds a trusted budget")
    if declared["max_tail_calls"] == 0 and tail_call_sites:
        _fail("ELF helper inventory", "contains a forbidden tail-call helper")
    return {
        "max_instructions": {
            "declared_limit": declared["max_instructions"],
            "policy_static_limit": audit["policy_static_instruction_limit"],
            "measured_static_instruction_slots": instruction_count,
            "host_status": "static-elf-bound-enforced",
            "enforcer": "final-elf-audit",
            "runtime_status": "enrollment-required",
            "required_enforcer": "kernel-bpf-verifier-complexity-check",
            "note": "static slots are not verifier processed-insn complexity",
        },
        "max_maps": {
            "declared_limit": declared["max_maps"],
            "measured": map_count,
            "status": "host-enforced",
            "enforcer": "final-elf-and-btf-audit",
        },
        "max_map_bytes": {
            "declared_limit": declared["max_map_bytes"],
            "measured_logical_bytes": logical_map_bytes,
            "status": "host-enforced-logical-tuple-bound",
            "enforcer": "final-btf-audit",
        },
        "max_tail_calls": {
            "declared_limit": declared["max_tail_calls"],
            "static_helper_sites": tail_call_sites,
            "status": (
                "host-enforced-no-tail-call"
                if declared["max_tail_calls"] == 0
                else "runtime-enrollment-required"
            ),
            "enforcer": (
                "final-elf-helper-audit"
                if declared["max_tail_calls"] == 0
                else "kernel-verifier-and-enrollment-policy"
            ),
        },
        "max_stack_bytes": {
            "declared_limit": declared["max_stack_bytes"],
            "host_status": "pinned-llvm-bpf-backend-accepted",
            "runtime_status": "enrollment-required",
            "required_enforcer": "kernel-bpf-verifier",
        },
        "max_loop_iterations": {
            "declared_limit": declared["max_loop_iterations"],
            "host_status": "not-numerically-measured",
            "runtime_status": "enrollment-required",
            "required_enforcer": "kernel-bpf-verifier-and-enrollment-policy",
        },
        "max_call_bytes": {
            "declared_limit": declared["max_call_bytes"],
            "host_status": "not-runtime-measurable",
            "runtime_status": "enrollment-required",
            "required_enforcer": "component-dispatcher",
        },
    }


def load_check_metadata(
    contract: Mapping[str, Any],
    digest: str,
    policy: Mapping[str, Any],
    policy_digest: str,
    audits: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    provider_by_name = {provider["name"]: provider for provider in contract["providers"]}
    return {
        "format_version": FORMAT_VERSION,
        "artifact_kind": "host-admission-package",
        "host_admission_complete": True,
        "runtime_enrollment_complete": False,
        "runtime_enrollment": {
            "status": "required",
            "requirements": [
                "independently canonicalize the trusted policy and match its out-of-band hash",
                "rehash each final BPF ELF and match policy expected_elf_sha256",
                "load each object through the kernel BPF verifier",
                "enforce trusted map lifecycle flags before attachment",
                "enforce runtime-only budget requirements",
                "atomically bind component, contract, policy, ELF, and loaded-program digests",
            ],
        },
        "contract_hash": digest,
        "policy": {
            "id": policy["identity"]["id"],
            "version": policy["identity"]["version"],
            "hash": policy_digest,
        },
        "build_provenance": {
            "toolchain": copy.deepcopy(policy["toolchain"]),
            "origins": copy.deepcopy(policy["origins"]),
            "source_check_origins": copy.deepcopy(policy["source_check_origins"]),
            "source_check_profiles": copy.deepcopy(
                policy["source_check_profiles"]
            ),
        },
        "component": copy.deepcopy(contract["component"]),
        "abstract_state": copy.deepcopy(contract["abstract_state"]),
        "resources": copy.deepcopy(contract["resources"]),
        "methods": copy.deepcopy(contract["methods"]),
        "abi": {
            "id": contract["abi"]["id"],
            "version": contract["abi"]["version"],
            "context": copy.deepcopy(contract["abi"]["context"]),
        },
        "authority": copy.deepcopy(policy["authority"]),
        "providers": [
            {
                "id": provider_by_name[name]["id"],
                "name": name,
                "language": provider_by_name[name]["language"],
                "source": provider_by_name[name]["source"],
                "object": audit["object"],
                "schema_hash": provider_by_name[name]["concrete_state"]["schema_hash"],
                "runtime_schema_hash": provider_by_name[name]["concrete_state"]["runtime_schema_hash"],
                "runtime_schema_symbols": copy.deepcopy(
                    provider_by_name[name]["runtime_schema_symbols"]
                ),
                "maps": copy.deepcopy(provider_by_name[name]["maps"]),
                "capabilities": copy.deepcopy(provider_by_name[name]["capabilities"]),
                "effects": copy.deepcopy(audit["derived_effects"]),
                "declared_budgets": copy.deepcopy(provider_by_name[name]["budgets"]),
                "budget_enforcement": _budget_enforcement(
                    provider_by_name[name], audit
                ),
                "elf_audit": copy.deepcopy(audit),
                "assembly_leaves": [],
                "assembly_proof_status": "not-applicable",
            }
            for name, audit in sorted(audits.items())
        ],
        "migrations": copy.deepcopy(contract["migrations"]),
    }


def _write_json(path: pathlib.Path, value: Mapping[str, Any]) -> None:
    path.write_bytes(canonical_bytes(value))


def _publish_directory_no_replace(stage: pathlib.Path, destination: pathlib.Path) -> None:
    """Atomically publish a directory without replacing any raced-in path."""
    libc = ctypes.CDLL(None, use_errno=True)
    try:
        renameat2 = libc.renameat2
    except AttributeError as exc:
        raise ContractError(
            "atomic no-replace publication requires Linux renameat2"
        ) from exc
    renameat2.argtypes = [
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_uint,
    ]
    renameat2.restype = ctypes.c_int
    at_fdcwd = -100
    rename_noreplace = 1
    result = renameat2(
        at_fdcwd,
        os.fsencode(stage),
        at_fdcwd,
        os.fsencode(destination),
        rename_noreplace,
    )
    if result == 0:
        return
    error = ctypes.get_errno()
    if error == errno.EEXIST:
        raise ContractError(f"output path appeared during publication: {destination}")
    raise ContractError(
        f"atomic output publication failed: {os.strerror(error)} ({destination})"
    )


def _inside_root(root: pathlib.Path, relative: str, path: str) -> pathlib.Path:
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        _fail(path, "escapes the source root")
    return candidate


def _snapshot_policy_origins(
    policy: Mapping[str, Any], live_root: pathlib.Path, work_dir: pathlib.Path
) -> pathlib.Path:
    """Copy every hash-pinned input into a private, reverified build root."""
    snapshot_root = work_dir / "source-snapshot"
    snapshot_root.mkdir(parents=True, exist_ok=False)
    for origin in policy["origins"]:
        relative = origin["path"]
        source = _inside_root(live_root, relative, f"policy.origins.{origin['role']}")
        if not source.is_file():
            _fail(f"policy.origins.{origin['role']}", "trusted origin is missing")
        destination = snapshot_root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        copied_digest = elf_audit.sha256_file(destination)
        if copied_digest != origin["sha256"]:
            _fail(
                f"policy.origins.{origin['role']}",
                "origin changed while creating the private source snapshot: "
                f"expected {origin['sha256']}, got {copied_digest}",
            )
    return snapshot_root


def _compile_source_checks(
    contract: Mapping[str, Any],
    policy: Mapping[str, Any],
    root: pathlib.Path,
    clang: pathlib.Path,
    header: pathlib.Path,
    work_dir: pathlib.Path,
) -> None:
    prefix = "EBPFOS_CONTRACT_" + _macro_name(contract["component"]["name"])
    for index, group in enumerate(contract["source_checks"]["groups"]):
        profile = policy["source_check_profiles"][group["id"]]
        generated_root = work_dir / "source-check-generated" / group["id"]
        generated_root.mkdir(parents=True, exist_ok=True)
        expected_generated: list[str] = []
        for generated_index, generated in enumerate(profile["generated_headers"]):
            relative = generated["path"]
            target = generated_root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                with target.open("xb") as output_file:
                    output_file.write(generated["content"].encode("ascii"))
            except FileExistsError:
                # The final-header check reuses the private, already verified
                # profile. It never overwrites the first materialization.
                pass
            actual_generated_hash = elf_audit.sha256_file(target)
            if actual_generated_hash != generated["sha256"]:
                _fail(
                    f"policy.source_check_profiles.{group['id']}.generated_headers[{generated_index}]",
                    "generated header changed while materializing the source-check profile",
                )
            expected_generated.append(relative)
        include_args: list[str] = ["-I", str(generated_root.resolve())]
        for include_index, include_dir in enumerate(group["include_dirs"]):
            resolved = _inside_root(
                root,
                include_dir,
                f"contract.source_checks.groups[{index}].include_dirs[{include_index}]",
            )
            if not resolved.is_dir():
                _fail(
                    f"contract.source_checks.groups[{index}].include_dirs[{include_index}]",
                    f"does not exist under source root: {resolved}",
                )
            include_args.extend(["-I", str(resolved)])
        selector = prefix + "_SOURCE_CHECK_" + _macro_name(group["id"])
        output = work_dir / f"source-check-{group['id']}.o"
        depfile = work_dir / f"source-check-{group['id']}.d"
        command = [
            str(clang),
            "-std=gnu11",
            "-nostdinc",
            "-Wall",
            "-Wextra",
            "-Werror",
            *include_args,
            *(f"-D{define}" for define in profile["defines"]),
            f"-D{selector}=1",
            "-include",
            str(header),
            "-x",
            "c",
            "-MD",
            "-MF",
            str(depfile),
            "-c",
            "/dev/null",
            "-o",
            str(output),
        ]
        try:
            subprocess.run(
                command,
                check=True,
                text=True,
                capture_output=True,
                env=elf_audit.controlled_environment(),
                cwd=root,
            )
        except (OSError, subprocess.CalledProcessError) as exc:
            detail = (
                (exc.stderr or exc.stdout or "compiler failed").strip()
                if isinstance(exc, subprocess.CalledProcessError)
                else str(exc)
            )
            raise ContractError(f"source-check group {group['id']!r} failed:\n{detail}") from exc
        root = root.resolve()
        generated_root = generated_root.resolve()
        special_dependencies = {pathlib.Path("/dev/null").resolve(), header.resolve()}
        actual_snapshot: list[str] = []
        actual_generated: list[str] = []
        for dependency in elf_audit.dependency_paths(depfile, root):
            if dependency in special_dependencies:
                continue
            try:
                actual_snapshot.append(dependency.relative_to(root).as_posix())
                continue
            except ValueError:
                pass
            try:
                actual_generated.append(
                    dependency.relative_to(generated_root).as_posix()
                )
                continue
            except ValueError:
                _fail(
                    f"source-check group {group['id']}",
                    f"compiler dependency is outside the trusted snapshot: {dependency}",
                )
        expected_snapshot = sorted(profile["dependencies"])
        if sorted(set(actual_snapshot)) != expected_snapshot:
            _fail(
                f"source-check group {group['id']}",
                "trusted dependency closure mismatch: "
                f"expected {expected_snapshot}, got {sorted(set(actual_snapshot))}",
            )
        if sorted(set(actual_generated)) != sorted(expected_generated):
            _fail(
                f"source-check group {group['id']}",
                "generated dependency closure mismatch: "
                f"expected {sorted(expected_generated)}, "
                f"got {sorted(set(actual_generated))}",
            )


def _audit_provider_policy(policy_provider: Mapping[str, Any]) -> dict[str, Any]:
    trusted = copy.deepcopy(policy_provider["contract"])
    audit = policy_provider["audit"]
    for map_spec, type_id in zip(trusted["maps"], audit["map_type_ids"]):
        map_spec["type_id"] = type_id
    trusted["allowed_helpers"] = [
        {"id": helper["id"], "count": helper["count"]}
        for helper in audit["allowed_helpers"]
    ]
    trusted["max_static_instructions"] = audit["max_static_instructions"]
    trusted["derived_effects"] = audit["derived_effects"]
    return trusted


def _perform_admission(
    contract: Mapping[str, Any],
    policy: Mapping[str, Any],
    expected_policy_hash: str,
    source_root: os.PathLike[str] | str,
    work_dir: pathlib.Path,
    *,
    clang_override: str | None = None,
    bpftool_override: str | None = None,
) -> tuple[
    str,
    dict[str, dict[str, Any]],
    dict[str, pathlib.Path],
    pathlib.Path,
]:
    policy_digest = validate_contract_against_policy(
        contract, policy, expected_policy_hash, source_root
    )
    root = pathlib.Path(source_root).resolve()
    clang = elf_audit.resolve_pinned_tool(
        policy["toolchain"]["clang"]["executable"],
        policy["toolchain"]["clang"]["sha256"],
        clang_override,
    )
    bpftool = elf_audit.resolve_pinned_tool(
        policy["toolchain"]["bpftool"]["executable"],
        policy["toolchain"]["bpftool"]["sha256"],
        bpftool_override,
    )
    work_dir.mkdir(parents=True, exist_ok=False)
    snapshot_root = _snapshot_policy_origins(policy, root, work_dir)
    snapshot_headers = _resolve_source_check_headers(contract, snapshot_root)
    expected_headers = {
        group: sorted(paths)
        for group, paths in policy["source_check_origins"].items()
    }
    if snapshot_headers != expected_headers:
        _fail("source snapshot", "does not contain the trusted header origin groups")
    contract_digest = content_hash(contract)
    provisional_header = work_dir / "source-check.contract.h"
    provisional_header.write_text(
        render_header(contract, contract_digest, policy_digest),
        encoding="ascii",
        newline="\n",
    )
    _compile_source_checks(
        contract, policy, snapshot_root, clang, provisional_header, work_dir
    )
    audits: dict[str, dict[str, Any]] = {}
    objects: dict[str, pathlib.Path] = {}
    for provider in policy["providers"]:
        trusted = _audit_provider_policy(provider)
        object_path = elf_audit.build_bpf_object(
            {**trusted, "dependencies": provider["dependencies"]},
            policy["toolchain"],
            snapshot_root,
            work_dir,
            clang,
        )
        audit = elf_audit.audit_bpf_object(
            object_path,
            trusted,
            contract["abi"]["context"],
            bpftool,
            snapshot_root,
        )
        if audit["elf_sha256"] != provider["expected_elf_sha256"]:
            _fail(
                f"policy provider {provider['name']} expected_elf_sha256",
                f"final ELF digest mismatch: expected {provider['expected_elf_sha256']}, "
                f"got {audit['elf_sha256']}",
            )
        audits[provider["name"]] = audit
        objects[provider["name"]] = object_path
    return policy_digest, audits, objects, snapshot_root


def check_sources(
    contract: Mapping[str, Any],
    policy: Mapping[str, Any],
    expected_policy_hash: str,
    source_root: os.PathLike[str] | str,
    *,
    clang_override: str | None = None,
    bpftool_override: str | None = None,
) -> None:
    with tempfile.TemporaryDirectory(prefix="ebpfos-component-admission-") as temporary:
        _perform_admission(
            contract,
            policy,
            expected_policy_hash,
            source_root,
            pathlib.Path(temporary) / "work",
            clang_override=clang_override,
            bpftool_override=bpftool_override,
        )


def generate_contract(
    contract: Mapping[str, Any],
    policy: Mapping[str, Any],
    expected_policy_hash: str,
    source_root: os.PathLike[str] | str,
    output_dir: os.PathLike[str] | str,
    *,
    clang_override: str | None = None,
    bpftool_override: str | None = None,
) -> tuple[pathlib.Path, ...]:
    destination = pathlib.Path(output_dir).absolute()
    if os.path.lexists(destination):
        raise ContractError(f"output directory already exists: {destination}")
    parent = destination.parent
    if not parent.is_dir():
        raise ContractError(f"output parent must already exist: {parent}")
    stage = pathlib.Path(tempfile.mkdtemp(prefix=f".{destination.name}.stage-", dir=parent))
    try:
        work_dir = stage / ".work"
        policy_digest, audits, objects, snapshot_root = _perform_admission(
            contract,
            policy,
            expected_policy_hash,
            source_root,
            work_dir,
            clang_override=clang_override,
            bpftool_override=bpftool_override,
        )
        canonical = canonicalize_contract(contract)
        contract_digest = content_hash(canonical)
        stem = canonical["component"]["name"]
        artifact_paths: list[pathlib.Path] = []
        for name, source in sorted(objects.items()):
            filename = f"{stem}.{name}.bpf.o"
            target = stage / filename
            shutil.copyfile(source, target)
            copied_digest = elf_audit.sha256_file(target)
            if copied_digest != audits[name]["elf_sha256"]:
                _fail(
                    f"provider {name} output",
                    "copied ELF digest changed before publication",
                )
            audits[name]["object"] = {
                "file": filename,
                "sha256": copied_digest,
            }
            artifact_paths.append(target)
        header_path = stage / f"{stem}.contract.h"
        manifest_path = stage / f"{stem}.manifest.json"
        load_check_path = stage / f"{stem}.load-check.json"
        header_path.write_text(
            render_header(canonical, contract_digest, policy_digest, audits),
            encoding="ascii",
            newline="\n",
        )
        _compile_source_checks(canonical, policy, snapshot_root,
                               elf_audit.resolve_pinned_tool(
                                   policy["toolchain"]["clang"]["executable"],
                                   policy["toolchain"]["clang"]["sha256"],
                                   clang_override,
                               ), header_path, work_dir)
        manifest = {
            "format_version": FORMAT_VERSION,
            "artifact_kind": "host-admission-package",
            "host_admission_complete": True,
            "runtime_enrollment_complete": False,
            "contract_hash": contract_digest,
            "policy_hash": policy_digest,
            "artifacts": {
                name: copy.deepcopy(audit["object"])
                for name, audit in sorted(audits.items())
            },
            "contract": canonical,
        }
        _write_json(manifest_path, manifest)
        _write_json(
            load_check_path,
            load_check_metadata(canonical, contract_digest, policy, policy_digest, audits),
        )
        artifact_paths.extend([header_path, manifest_path, load_check_path])
        shutil.rmtree(work_dir)
        _publish_directory_no_replace(stage, destination)
        return tuple(destination / path.name for path in artifact_paths)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def _parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    def admission_arguments(command_parser: argparse.ArgumentParser) -> None:
        command_parser.add_argument("contract")
        command_parser.add_argument("--policy", required=True)
        command_parser.add_argument("--expected-policy-hash", required=True)
        command_parser.add_argument("--source-root", required=True)
        command_parser.add_argument("--clang")
        command_parser.add_argument("--bpftool")

    validate_parser = subparsers.add_parser("validate", help="run complete admission without output")
    admission_arguments(validate_parser)

    canonical_parser = subparsers.add_parser("canonicalize", help="write canonical JSON")
    canonical_parser.add_argument("contract")
    canonical_parser.add_argument("--output")

    generate_parser = subparsers.add_parser("generate", help="emit header and loader metadata")
    admission_arguments(generate_parser)
    generate_parser.add_argument("--output-dir", required=True)

    check_parser = subparsers.add_parser("check-source", help="run complete source and ELF admission")
    admission_arguments(check_parser)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(sys.argv[1:] if argv is None else argv)
    try:
        contract = load_contract(args.contract)
        if args.command == "validate":
            policy = load_contract(args.policy)
            check_sources(
                contract,
                policy,
                args.expected_policy_hash,
                args.source_root,
                clang_override=args.clang,
                bpftool_override=args.bpftool,
            )
        elif args.command == "canonicalize":
            validate_contract(contract)
            data = canonical_bytes(contract)
            if args.output:
                pathlib.Path(args.output).write_bytes(data)
            else:
                sys.stdout.buffer.write(data)
        elif args.command == "generate":
            policy = load_contract(args.policy)
            paths = generate_contract(
                contract,
                policy,
                args.expected_policy_hash,
                args.source_root,
                args.output_dir,
                clang_override=args.clang,
                bpftool_override=args.bpftool,
            )
            for path in paths:
                print(path)
        elif args.command == "check-source":
            policy = load_contract(args.policy)
            check_sources(
                contract,
                policy,
                args.expected_policy_hash,
                args.source_root,
                clang_override=args.clang,
                bpftool_override=args.bpftool,
            )
        else:  # pragma: no cover - argparse enforces this.
            raise AssertionError(args.command)
    except (ContractError, elf_audit.ElfAuditError) as exc:
        print(f"component-gen: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
