#!/usr/bin/env python3
"""Check that BTF layout changes and exact writes affect discovery."""

import json
from pathlib import Path
import tempfile

from generate import generate, load_btf


def fixture(directory, extra_field):
    layout = [{"name": "value", "type_id": 1, "bits_offset": 0}]
    if extra_field:
        layout.append({"name": "generation", "type_id": 1, "bits_offset": 32})
    path = directory / ("new.json" if extra_field else "old.json")
    path.write_text(json.dumps({"types": [
        {"id": 1, "kind": "INT", "name": "unsigned int", "size": 4,
         "encoding": "UNSIGNED"},
        {"id": 2, "kind": "STRUCT", "name": "state", "size": 8 if extra_field else 4,
         "members": layout},
        {"id": 3, "kind": "FUNC_PROTO", "name": "(anon)", "ret_type_id": 1,
         "params": [{"name": "state", "type_id": 2}]},
        {"id": 4, "kind": "FUNC", "name": "write_state", "type_id": 3},
        {"id": 5, "kind": "FUNC", "name": "read_state", "type_id": 3},
        {"id": 6, "kind": "STRUCT", "name": "other", "size": 16,
         "members": [{"name": "value", "type_id": 1, "bits_offset": 0},
                     {"name": "ops", "type_id": 10, "bits_offset": 64}]},
        {"id": 7, "kind": "FUNC", "name": "write_other", "type_id": 3},
        {"id": 8, "kind": "STRUCT", "name": "missing", "size": 16,
         "members": [{"name": "value", "type_id": 1, "bits_offset": 0},
                     {"name": "ops", "type_id": 10, "bits_offset": 64}]},
        {"id": 9, "kind": "STRUCT", "name": "state_ops", "size": 16,
         "members": [{"name": "first", "type_id": 11, "bits_offset": 0},
                     {"name": "second", "type_id": 11, "bits_offset": 64}]},
        {"id": 10, "kind": "PTR", "name": "(anon)", "type_id": 9},
        {"id": 11, "kind": "PTR", "name": "(anon)", "type_id": 3},
        {"id": 12, "kind": "FUNC_PROTO", "name": "(anon)", "ret_type_id": 1,
         "params": [{"name": "callback", "type_id": 11}]},
        {"id": 13, "kind": "FUNC", "name": "register_state", "type_id": 12},
        {"id": 16, "kind": "FUNC", "name": "write_state2", "type_id": 3},
        {"id": 17, "kind": "FUNC", "name": "write_state3", "type_id": 3},
    ]}))
    return path


def main():
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        bpftool = root / "bpftool"
        bpftool.write_text('#!/bin/sh\ncat "$5"\n')
        bpftool.chmod(0o755)
        ownership = root / "ownership"
        ops = root / "ops"
        ownership.mkdir()
        ops.mkdir()
        (ownership / "unit.tsv").write_text(
            "E2IR\tfunction\tunit\twrite_state\texternal\tdirect-only\n"
            "E2IR\tfunction\tunit\tread_state\texternal\tdirect-only\n"
            "E2IR\taccess\tunit\twrite_state\tstate\tvalue\tW\texact\tfile.c:1\t-\tdef\n"
            "E2IR\taccess\tunit\twrite_state2\tstate\tvalue\tW\texact\tfile.c:1\t-\tdef\n"
            "E2IR\taccess\tunit\twrite_state3\tstate\tvalue\tW\texact\tfile.c:1\t-\tdef\n"
            "E2IR\taccess\tunit\twrite_state\tstate\t@bit32\tW\texact\tfile.c:1\t-\tdef\n"
            "E2IR\taccess\tunit\tread_state\tstate\tvalue\tR\texact\tfile.c:2\t-\tuse\n"
            "E2IR\taccess\tunit\tread_state\tstate\tvalue\tW\tmay-alias\tfile.c:2\t-\tdef\n"
            "E2IR\taccess\tunit\twrite_other\tother\tvalue\tW\texact\tfile.c:3\t-\tdef\n"
            "E2IR\taccess\tunit\twrite_missing\tmissing\tvalue\tW\texact\tfile.c:4\t-\tdef\n"
            "E2IR\tcall\tunit\twrite_state\tread_state\n"
            "E2IR\tcall\tunit\twrite_state\twrite_other\n"
            "E2IR\tcall\tunit\twrite_state\twrite_missing\n")
        (ops / "unit.tsv").write_text(
            "PPLAN\tfunction_source\tunit\twrite_state\t/src/driver/file.c\n"
            "PPLAN\tfunction_source\tunit\twrite_state2\t/src/driver/file.c\n"
            "PPLAN\tfunction_source\tunit\twrite_state3\t/src/driver/file.c\n"
            "PPLAN\tfunction_source\tunit\tread_state\t/src/driver/file.c\n"
            "PPLAN\tfunction_source\tunit\twrite_other\t/src/driver/other.c\n"
            "PPLAN\tfunction_source\tunit\twrite_missing\t/src/driver/missing.c\n"
            "PPLAN\ttable\tunit\tstate_ops\tstruct.state_ops\t0\twrite_state\n"
            "PPLAN\ttable\tunit\tother_ops\tstruct.wrong_alias\t0\twrite_state2\n"
            "PPLAN\ttable\tunit\tother_ops\tstruct.wrong_alias\t1\twrite_state3\n"
            "PPLAN\ttable\tunit\tunbound_ops\tstruct.state_ops\t0\twrite_state\n"
            "PPLAN\ttable\tunit\tuntyped_ops\tstruct.wrong_alias\t3\twrite_state\n"
            "PPLAN\ttable_use\tunit\twrite_state\tstate_ops\tstore\tstruct.state\t0\t0\t8\n"
            "PPLAN\ttable_use\tunit\twrite_other\tother_ops\tstore\tstruct.other\t1\t8\t16\n"
            "PPLAN\ttable_use\tunit\tread_state\tstate_ops\tcall_arg\tregister_ops\t0\t-1\t-1\n"
            "PPLAN\ttable_use\tunit\tread_state\tunbound_ops\tcall_arg\tunknown_use\t0\t-1\t-1\n"
            "PPLAN\ttable_binding\tunit\tstate_ops\tstate_descriptor\n"
            "PPLAN\ttable_binding\tunit\tuntyped_ops\tstate_descriptor\n"
            "PPLAN\ttable_binding\tunit\tunbound_ops\tllvm.compiler.used\n"
            "PPLAN\ttable_static_store\tunit\tunbound_ops\tstruct.state\t"
            "0\t0\t4\tllvm.compiler.used\n")
        with (ops / "unit.tsv").open("a") as stream:
            stream.write("PPLAN\tcallback_arg\tunit\twrite_state\t"
                         "register_state\t0\twrite_other\n")
        busybox = root / "busybox.tsv"
        busybox.write_text("function\nwrite_state\nread_state\nwrite_other\nwrite_missing\n")
        # A bulk write overlaps a known field but does not change its layout.
        # An existing table callback only reads it; the initializer is a writer.
        bulk_dir = root / "bulk-ownership"
        bulk_dir.mkdir()
        (bulk_dir / "unit.tsv").write_text(
            "E2IR\tbulk_access\tunit\tinitialize_state\tstate\t@bit0\tW\texact\t"
            "file.c:6\tmemset\t0\t4\t0\t4\n"
            "E2IR\tbulk_access\tunit\tcopy_state\tstate\t@bit0\tR\texact\t"
            "file.c:7\tmemcpy\t0\t4\t0\t4\n")
        bulk = generate(bulk_dir, ops, fixture(root, False), bpftool, busybox)
        bulk_state = next(c for c in bulk["components"] if c["object_type"] == "state")
        assert bulk_state["writer_functions"] == ["initialize_state"]
        assert bulk_state["field_accesses"]["value"]["writers"] == ["initialize_state"]
        assert bulk_state["field_accesses"]["value"]["readers"] == ["copy_state"]
        assert bulk["summary"]["bulk_field_access_records"] == 2
        assert bulk["summary"]["bulk_field_access_functions"] == 2
        assert bulk["bulk_field_accesses"][0]["ir_field"] == "@bit0"
        assert bulk["bulk_field_accesses"][0]["field"] == "value"
        assert bulk_state["write_type_versions"]["state"] == bulk_state["owned_type_version"]
        old = generate(ownership, ops, fixture(root, False), bpftool, busybox)
        new = generate(ownership, ops, fixture(root, True), bpftool, busybox)
        wrong_target = json.loads((root / "old.json").read_text())
        wrong_target["types"][5]["members"][1]["type_id"] = 1
        wrong_path = root / "wrong-target.json"
        wrong_path.write_text(json.dumps(wrong_target))
        wrong = generate(ownership, ops, wrong_path, bpftool, busybox)
        assert {t["table"] for t in wrong["unassigned_ops_tables"]
                if t["reason"] == "tied_writer_overlap"} == {"other_ops"}
        with (ops / "unit.tsv").open("a") as stream:
            stream.write("PPLAN\ttable_use\tunit\twrite_missing\tother_ops\tstore\t"
                         "struct.missing\t1\t8\t16\n")
        shared = generate(ownership, ops, root / "old.json", bpftool, busybox)
        assert {t["table"] for t in shared["unassigned_ops_tables"]
                if t["reason"] == "multiple_typed_field_targets"} == {"other_ops"}
        renamed = json.loads((root / "old.json").read_text())
        renamed["types"][2]["params"][0]["name"] = "renamed_argument"
        renamed_path = root / "renamed.json"
        renamed_path.write_text(json.dumps(renamed))
        assert load_btf(bpftool, root / "old.json")[0] == \
            load_btf(bpftool, renamed_path)[0]
        assert load_btf(bpftool, root / "old.json")[1] == \
            load_btf(bpftool, renamed_path)[1]
        narrow = json.loads((root / "old.json").read_text())
        narrow["types"][0]["nr_bits"] = 16
        narrow_path = root / "narrow-int.json"
        narrow_path.write_text(json.dumps(narrow))
        assert load_btf(bpftool, root / "old.json")[0]["state"][0]["version"] != \
            load_btf(bpftool, narrow_path)[0]["state"][0]["version"]
        enum_types = {"types": [
            {"id": 1, "kind": "ENUM", "name": "mode", "size": 4,
             "encoding": "UNSIGNED", "values": [{"name": "ACTIVE", "val": 1}]},
            {"id": 2, "kind": "STRUCT", "name": "state", "size": 4,
             "members": [{"name": "mode", "type_id": 1, "bits_offset": 0}]},
        ]}
        enum_old, enum_new = root / "enum-old.json", root / "enum-new.json"
        enum_old.write_text(json.dumps(enum_types))
        enum_types["types"][0]["values"][0]["val"] = 2
        enum_new.write_text(json.dumps(enum_types))
        assert load_btf(bpftool, enum_old)[0]["state"][0]["version"] != \
            load_btf(bpftool, enum_new)[0]["state"][0]["version"]
        nested = {"types": [
            {"id": 1, "kind": "INT", "name": "int", "size": 4,
             "encoding": "SIGNED"},
            {"id": 2, "kind": "STRUCT", "name": "child", "size": 4,
             "members": [{"name": "value", "type_id": 1, "bits_offset": 0}]},
            {"id": 3, "kind": "STRUCT", "name": "parent", "size": 4,
             "members": [{"name": "child", "type_id": 2, "bits_offset": 0}]},
            {"id": 4, "kind": "CONST", "name": "(anon)", "type_id": 2},
            {"id": 5, "kind": "PTR", "name": "(anon)", "type_id": 4},
            {"id": 6, "kind": "STRUCT", "name": "parent_ptr", "size": 8,
             "members": [{"name": "child", "type_id": 5, "bits_offset": 0}]},
        ]}
        nested_old, nested_new = root / "nested-old.json", root / "nested-new.json"
        nested_old.write_text(json.dumps(nested))
        nested["types"][1]["members"][0]["name"] = "renamed_value"
        nested_new.write_text(json.dumps(nested))
        assert load_btf(bpftool, nested_old)[0]["parent"][0]["version"] != \
            load_btf(bpftool, nested_new)[0]["parent"][0]["version"]
        assert load_btf(bpftool, nested_old)[0]["parent_ptr"][0]["version"] == \
            load_btf(bpftool, nested_new)[0]["parent_ptr"][0]["version"]
        alias_types = {"types": [
            {"id": 1, "kind": "INT", "name": "unsigned int", "size": 4,
             "encoding": "UNSIGNED"},
            {"id": 2, "kind": "STRUCT", "name": "(anon)", "size": 4,
             "members": [{"name": "value", "type_id": 1, "bits_offset": 0}]},
            {"id": 3, "kind": "TYPEDEF", "name": "alias_state", "type_id": 2},
            {"id": 4, "kind": "PTR", "name": "(anon)", "type_id": 3},
            {"id": 5, "kind": "STRUCT", "name": "parent_ptr", "size": 8,
             "members": [{"name": "child", "type_id": 4, "bits_offset": 0}]},
        ]}
        alias_old, alias_new = root / "alias-old.json", root / "alias-new.json"
        alias_old.write_text(json.dumps(alias_types))
        alias_types["types"][1]["size"] = 8
        alias_types["types"][1]["members"].append(
            {"name": "generation", "type_id": 1, "bits_offset": 32})
        alias_new.write_text(json.dumps(alias_types))
        with (ownership / "unit.tsv").open("a") as stream:
            stream.write("E2IR\taccess\tunit\twrite_alias\talias_state\tvalue\tW\t"
                         "exact\tfile.c:5\t-\tdef\n")
        with (ops / "unit.tsv").open("a") as stream:
            stream.write("PPLAN\tfunction_source\tunit\twrite_alias\t/src/driver/alias.c\n")
        alias_busybox = root / "alias-busybox.tsv"
        alias_busybox.write_text("function\nwrite_alias\n")
        alias_manifest = generate(ownership, ops, alias_old, bpftool, alias_busybox)
        assert alias_manifest["summary"]["component_candidates"] == 1
        assert alias_manifest["summary"]["typedef_struct_aliases"] == 1
        alias_entry = alias_manifest["components"][0]
        assert alias_entry["object_type"] == "alias_state"
        assert alias_entry["owned_type_version"] == \
            load_btf(bpftool, alias_old)[0]["alias_state"][0]["version"]
        assert alias_entry["owned_type_version"] != \
            load_btf(bpftool, alias_new)[0]["alias_state"][0]["version"]
        assert load_btf(bpftool, alias_old)[0]["parent_ptr"][0]["version"] == \
            load_btf(bpftool, alias_new)[0]["parent_ptr"][0]["version"]
        assert old["summary"]["component_candidates"] == 3
        assert old["summary"]["busybox_in_one_or_more_components"] == 3
        assert old["summary"]["cross_component_import_edges"] == 1
        assert old["summary"]["typed_callback_registration_sites"] == 1
        assert old["summary"]["cross_component_callback_registration_sites"] == 1
        registration = old["callback_registrations"][0]
        assert registration["status"] == "typed"
        assert registration["registrar_components"] == ["struct:state"]
        assert registration["callback_components"] == ["struct:other"]
        ambiguous_api = json.loads((root / "old.json").read_text())
        ambiguous_api["types"].extend([
            {"id": 14, "kind": "FUNC_PROTO", "name": "(anon)",
             "ret_type_id": 1, "params": [{"name": "callback", "type_id": 10}]},
            {"id": 15, "kind": "FUNC", "name": "register_state", "type_id": 14},
        ])
        ambiguous_path = root / "ambiguous-api.json"
        ambiguous_path.write_text(json.dumps(ambiguous_api))
        ambiguous_manifest = generate(ownership, ops, ambiguous_path, bpftool, busybox)
        assert ambiguous_manifest["callback_registrations"][0]["status"] == \
            "ambiguous_api_btf"
        assert old["summary"]["unresolved_cross_component_import_edges"] == 1
        assert old["cross_component_imports"][0][:3] == \
            ("struct:state", "struct:other", "write_other")
        assert old["unresolved_cross_component_imports"][0] == \
            ("struct:state", "struct:missing", "write_missing", "missing_btf_type")
        component = next(c for c in old["components"] if c["object_type"] == "state")
        exported = next(e for e in component["exports"] if e["symbol"] == "write_state")
        assert exported["btf"][0]["type_versions"] == {
            "state": component["owned_type_version"]}
        assert component["writer_functions"] == ["write_state", "write_state2",
                                                 "write_state3"]
        assert component["field_accesses"]["value"] == {
            "readers": ["read_state"],
            "writers": ["write_state", "write_state2", "write_state3"],
            "writer_sources": ["driver/file.c"]}
        assert "@bit32" not in component["field_accesses"]
        assert "@bit32" not in component["offset_accesses"]
        assert old["out_of_bounds_offset_accesses"] == [{
            "object_type": "state", "bit_offset": 32, "btf_sizes_bits": [32],
            "readers": [], "writers": ["write_state"]}]
        assert component["ops_tables"][0]["symbol"] == "state_ops"
        assert component["ops_tables"][0]["registration_functions"] == ["write_state"]
        assert component["ops_tables"][0]["call_argument_users"] == ["read_state"]
        assert component["ops_tables"][0]["static_bindings"] == ["state_descriptor"]
        assert component["ops_tables"][0]["btf_type"] == "state_ops"
        assert component["ops_tables"][0]["btf_type_version"]
        untyped = next(t for t in component["ops_tables"]
                       if t["symbol"] == "untyped_ops")
        assert untyped["btf_type"] is None and untyped["btf_type_version"] is None
        assert component["member_functions"] == ["write_state", "write_state2",
                                                 "write_state3"]
        other = next(c for c in old["components"] if c["object_type"] == "other")
        assert other["ops_tables"][0]["symbol"] == "other_ops"
        assert other["ops_tables"][0]["btf_type"] == "state_ops"
        assert other["ops_tables"][0]["assignment_basis"] == "typed_store"
        assert other["ops_tables"][0]["registration_sites"][0]["typed_target"]["field"] == "ops"
        assert old["summary"]["assigned_tables_with_binding_evidence"] == 3
        assert old["summary"]["assigned_tables_with_typed_store_owner"] == 1
        assert old["summary"]["tables_without_binding_evidence"] == 1
        assert old["summary"]["tables_with_compiler_retention_only"] == 1
        assert {t["table"] for t in old["unassigned_ops_tables"]
                if t["reason"] == "compiler_retention_only"} == {"unbound_ops"}
        new_component = next(c for c in new["components"] if c["object_type"] == "state")
        assert new_component["field_accesses"]["generation"]["writers"] == ["write_state"]
        assert new_component["offset_accesses"] == {}
        assert new["resolved_named_offset_accesses"] == [{
            "object_type": "state", "bit_offset": 32, "btf_field": "generation",
            "readers": [], "writers": ["write_state"]}]
        anonymous = json.loads((root / "new.json").read_text())
        anonymous["types"].append({
            "id": 30, "kind": "STRUCT", "name": "(anon)", "size": 4,
            "members": [{"name": "generation", "type_id": 1, "bits_offset": 0}]})
        anonymous["types"][1]["members"][1] = {
            "name": "(anon)", "type_id": 30, "bits_offset": 32}
        anonymous_path = root / "anonymous.json"
        anonymous_path.write_text(json.dumps(anonymous))
        nested_offset = generate(ownership, ops, anonymous_path, bpftool, busybox)
        nested_state = next(c for c in nested_offset["components"]
                            if c["object_type"] == "state")
        assert nested_state["field_accesses"]["generation"]["writers"] == ["write_state"]
        anonymous["types"][-1]["kind"] = "UNION"
        anonymous["types"][-1]["members"].append(
            {"name": "alias", "type_id": 1, "bits_offset": 0})
        anonymous_path.write_text(json.dumps(anonymous))
        nested_ambiguous = generate(ownership, ops, anonymous_path, bpftool, busybox)
        ambiguous_state = next(c for c in nested_ambiguous["components"]
                               if c["object_type"] == "state")
        assert ambiguous_state["offset_accesses"]["@bit32"]["writers"] == ["write_state"]
        overlapping = json.loads((root / "new.json").read_text())
        overlapping["types"][1]["members"].append(
            {"name": "alias", "type_id": 1, "bits_offset": 32})
        overlapping_path = root / "overlapping.json"
        overlapping_path.write_text(json.dumps(overlapping))
        ambiguous_offset = generate(ownership, ops, overlapping_path, bpftool, busybox)
        ambiguous_state = next(c for c in ambiguous_offset["components"]
                               if c["object_type"] == "state")
        assert ambiguous_state["offset_accesses"]["@bit32"]["writers"] == ["write_state"]
        assert ambiguous_offset["resolved_named_offset_accesses"] == []
        assert component["owned_type_version"] != new_component["owned_type_version"]
        new_export = next(e for e in new_component["exports"]
                          if e["symbol"] == "write_state")
        assert new_export["btf"][0]["type_versions"]["state"] == \
            new_component["owned_type_version"]
        assert new["type_versions"]["state"][0]["fields"][1][0] == "generation"
        with (ops / "unit.tsv").open("a") as stream:
            stream.write("PPLAN\ttable\tunit\tstatic_ops\tstruct.state_ops\t0\tread_state\n"
                         "PPLAN\ttable_binding\tunit\tstatic_ops\tdriver_desc\n"
                         "PPLAN\ttable_static_store\tunit\tstatic_ops\tstruct.other\t"
                         "1\t8\t16\tdriver_desc\n")
        initialized = generate(ownership, ops, root / "old.json", bpftool, busybox)
        other = next(c for c in initialized["components"] if c["object_type"] == "other")
        static_table = next(t for t in other["ops_tables"] if t["symbol"] == "static_ops")
        assert static_table["assignment_basis"] == "typed_initializer"
        assert static_table["initializer_sites"][0]["typed_target"]["field"] == "ops"
        assert initialized["summary"]["assigned_tables_with_typed_initializer_owner"] == 1
        opaque = json.loads((root / "old.json").read_text())
        opaque["types"].extend([
            {"id": 18, "kind": "STRUCT", "name": "context", "size": 8,
             "members": [{"name": "ops", "type_id": 25, "bits_offset": 0}]},
            {"id": 19, "kind": "FUNC_PROTO", "name": "(anon)",
             "ret_type_id": 1, "params": [{"name": "ctx", "type_id": 26}]},
            {"id": 20, "kind": "FUNC", "name": "context_cb1", "type_id": 19},
            {"id": 21, "kind": "FUNC", "name": "context_cb2", "type_id": 19},
            {"id": 22, "kind": "FUNC", "name": "context_register", "type_id": 19},
            {"id": 23, "kind": "STRUCT", "name": "context_ops", "size": 16,
             "members": [{"name": "first", "type_id": 24, "bits_offset": 0},
                         {"name": "second", "type_id": 24, "bits_offset": 64}]},
            {"id": 24, "kind": "PTR", "name": "(anon)", "type_id": 19},
            {"id": 25, "kind": "PTR", "name": "(anon)", "type_id": 23},
            {"id": 26, "kind": "PTR", "name": "(anon)", "type_id": 18},
        ])
        opaque_path = root / "opaque.json"
        opaque_path.write_text(json.dumps(opaque))
        with (ownership / "unit.tsv").open("a") as stream:
            stream.write("E2IR\taccess\tunit\tcontext_cb1\tother\tvalue\tW\texact\tfile.c:6\t-\tdef\n"
                         "E2IR\taccess\tunit\tcontext_cb2\tother\tvalue\tW\texact\tfile.c:7\t-\tdef\n"
                         "E2IR\taccess\tunit\tcontext_register\tcontext\tops\tW\texact\tfile.c:8\t-\tdef\n")
        with (ops / "unit.tsv").open("a") as stream:
            stream.write("PPLAN\tfunction_source\tunit\tcontext_register\t/src/driver/context.c\n"
                         "PPLAN\ttable\tunit\tcontext_table\tstruct.folded\t0\tcontext_cb1\n"
                         "PPLAN\ttable\tunit\tcontext_table\tstruct.folded\t1\tcontext_cb2\n"
                         "PPLAN\ttable_use\tunit\tcontext_register\tcontext_table\tstore\t"
                         "<unknown>\t-1\t-1\t-1\n")
        resolved = generate(ownership, ops, opaque_path, bpftool, busybox)
        context = next(c for c in resolved["components"] if c["object_type"] == "context")
        table = next(t for t in context["ops_tables"] if t["symbol"] == "context_table")
        assert table["btf_type"] == "context_ops"
        assert table["assignment_basis"] == "callback_field_registration"
        assert resolved["summary"]["assigned_tables_with_callback_field_owner"] == 1
        with (ops / "unit.tsv").open("a") as stream:
            stream.write("PPLAN\ttable\tunit\tuntyped_callback_table\tstruct.folded\t"
                         "0\tmissing_callback\n"
                         "PPLAN\ttable_binding\tunit\tuntyped_callback_table\tcontext_global\n"
                         "PPLAN\ttable_static_store\tunit\tuntyped_callback_table\t"
                         "struct.context\t0\t0\t8\tcontext_global\n")
        inferred = generate(ownership, ops, opaque_path, bpftool, busybox)
        context = next(c for c in inferred["components"] if c["object_type"] == "context")
        table = next(t for t in context["ops_tables"]
                     if t["symbol"] == "untyped_callback_table")
        assert table["btf_type"] == "context_ops"
        assert table["assignment_basis"] == "typed_initializer"
        with (ops / "unit.tsv").open("a") as stream:
            stream.write("PPLAN\ttable\tunit\tshifted_index\tstruct.folded\t"
                         "0\tcontext_cb1\n"
                         "PPLAN\ttable_binding\tunit\tshifted_index\tcontext_global\n"
                         "PPLAN\ttable_static_store\tunit\tshifted_index\t"
                         "struct.context\t5\t0\t8\tcontext_global\n")
        shifted = generate(ownership, ops, opaque_path, bpftool, busybox)
        context = next(c for c in shifted["components"] if c["object_type"] == "context")
        table = next(t for t in context["ops_tables"] if t["symbol"] == "shifted_index")
        assert table["assignment_basis"] == "typed_initializer"
        assert table["initializer_sites"][0]["typed_target"]["field"] == "ops"
        opaque["types"].append(
            {"id": 27, "kind": "STRUCT", "name": "ambiguous_ops", "size": 16,
             "members": [{"name": "first", "type_id": 24, "bits_offset": 0},
                         {"name": "second", "type_id": 24, "bits_offset": 64}]})
        ambiguous_field_path = root / "ambiguous-field.json"
        ambiguous_field_path.write_text(json.dumps(opaque))
        with (ops / "unit.tsv").open("a") as stream:
            stream.write("PPLAN\ttable\tunit\tambiguous_static\tstruct.folded\t"
                         "0\tcontext_cb1\n"
                         "PPLAN\ttable\tunit\tambiguous_static\tstruct.folded\t"
                         "1\tcontext_cb2\n"
                         "PPLAN\ttable_binding\tunit\tambiguous_static\tcontext_global\n"
                         "PPLAN\ttable_static_store\tunit\tambiguous_static\t"
                         "struct.context\t5\t0\t8\tcontext_global\n")
        disambiguated = generate(ownership, ops, ambiguous_field_path, bpftool, busybox)
        context = next(c for c in disambiguated["components"]
                       if c["object_type"] == "context")
        table = next(t for t in context["ops_tables"]
                     if t["symbol"] == "ambiguous_static")
        assert table["btf_type"] == "context_ops"
        assert table["assignment_basis"] == "typed_initializer"
        with (ops / "unit.tsv").open("a") as stream:
            stream.write("PPLAN\ttable_static_store\tunit\tambiguous_static\t"
                         "struct.other\t1\t8\t16\tother_global\n")
        conflicting = generate(ownership, ops, ambiguous_field_path, bpftool, busybox)
        table = next(t for c in conflicting["components"] for t in c["ops_tables"]
                     if t["symbol"] == "ambiguous_static")
        assert table["btf_type"] is None and table["btf_type_version"] is None
        with (ops / "unit.tsv").open("a") as stream:
            stream.write("PPLAN\ttable\tunit\tconflicting_owner\tstruct.state_ops\t"
                         "0\twrite_state2\n"
                         "PPLAN\ttable\tunit\tconflicting_owner\tstruct.state_ops\t"
                         "1\twrite_state3\n"
                         "PPLAN\ttable_use\tunit\twrite_other\tconflicting_owner\t"
                         "store\tstruct.other\t1\t8\t16\n"
                         "PPLAN\ttable_use\tunit\twrite_state\tconflicting_owner\t"
                         "store\t<unknown>\t-1\t-1\t-1\n")
        owner_conflict = generate(ownership, ops, root / "old.json", bpftool, busybox)
        assert {t["reason"] for t in owner_conflict["unassigned_ops_tables"]
                if t["table"] == "conflicting_owner"} == {"conflicting_typed_target"}
        descriptor = json.loads((root / "old.json").read_text())
        descriptor["types"].append({
            "id": 31, "kind": "STRUCT", "name": "descriptor", "size": 8,
            "members": [{"name": "ops", "type_id": 10, "bits_offset": 0}]})
        descriptor_path = root / "descriptor.json"
        descriptor_path.write_text(json.dumps(descriptor))
        with (ops / "unit.tsv").open("a") as stream:
            stream.write("PPLAN\ttable\tunit\tdescriptor_ops\tstruct.state_ops\t"
                         "0\twrite_state\n"
                         "PPLAN\ttable_binding\tunit\tdescriptor_ops\tdescriptor_global\n"
                         "PPLAN\ttable_static_store\tunit\tdescriptor_ops\t"
                         "struct.descriptor\t0\t0\t8\tdescriptor_global\n")
        table_only = generate(ownership, ops, descriptor_path, bpftool, busybox)
        candidate = next(c for c in table_only["components"]
                         if c["object_type"] == "descriptor")
        assert candidate["ownership"] == "table_only_candidate"
        assert candidate["writer_functions"] == []
        assert candidate["ops_tables"][0]["symbol"] == "descriptor_ops"
        opaque = json.loads((root / "old.json").read_text())
        opaque["types"].extend([
            {"id": 40, "kind": "PTR", "name": "(anon)", "type_id": 0},
            {"id": 41, "kind": "STRUCT", "name": "opaque_ops", "size": 16,
             "members": [{"name": "opaque", "type_id": 40, "bits_offset": 0},
                         {"name": "typed", "type_id": 11, "bits_offset": 64}]},
        ])
        opaque_path = root / "opaque-slots.json"
        opaque_path.write_text(json.dumps(opaque))
        with (ops / "unit.tsv").open("a") as stream:
            stream.write("PPLAN\ttable\tunit\topaque_table\tstruct.opaque_ops\t"
                         "0\tread_state\n"
                         "PPLAN\ttable\tunit\topaque_table\tstruct.opaque_ops\t"
                         "1\twrite_state\n"
                         "PPLAN\ttable_binding\tunit\topaque_table\topaque_global\n")
        nominal = generate(ownership, ops, opaque_path, bpftool, busybox)
        state = next(c for c in nominal["components"] if c["object_type"] == "state")
        table = next(t for t in state["ops_tables"] if t["symbol"] == "opaque_table")
        assert table["btf_type"] == "opaque_ops"
        assert table["btf_type_basis"] == "nominal_slots"
        opaque["types"][-1]["members"][1]["type_id"] = 1
        wrong_path = root / "nonpointer-slot.json"
        wrong_path.write_text(json.dumps(opaque))
        rejected = generate(ownership, ops, wrong_path, bpftool, busybox)
        state = next(c for c in rejected["components"] if c["object_type"] == "state")
        table = next(t for t in state["ops_tables"] if t["symbol"] == "opaque_table")
        assert table["btf_type"] != "opaque_ops"
        with (ops / "unit.tsv").open("a") as stream:
            stream.write("PPLAN\ttable\tunit\tself_descriptor\tstruct.opaque_ops\t"
                         "0\tread_state\n"
                         "PPLAN\ttable\tunit\tself_descriptor\tstruct.opaque_ops\t"
                         "1\tread_state\n"
                         "PPLAN\ttable_binding\tunit\tself_descriptor\tself_global\n"
                         "PPLAN\ttable\tunit\tretained_descriptor\tstruct.opaque_ops\t"
                         "0\tread_state\n"
                         "PPLAN\ttable\tunit\tretained_descriptor\tstruct.opaque_ops\t"
                         "1\tread_state\n"
                         "PPLAN\ttable_binding\tunit\tretained_descriptor\tllvm.used\n")
        self_owned = generate(ownership, ops, opaque_path, bpftool, busybox)
        descriptor = next(c for c in self_owned["components"]
                          if c["object_type"] == "opaque_ops")
        assert descriptor["ownership"] == "table_only_candidate"
        assert descriptor["ops_tables"][0]["assignment_basis"] == "typed_descriptor"
        assert {item["reason"] for item in self_owned["unassigned_ops_tables"]
                if item["table"] == "retained_descriptor"} == {"compiler_retention_only"}
        with (ops / "unit.tsv").open("a") as stream:
            stream.write("PPLAN\ttable\tunit\tindexed_ops\tstruct.state_ops\t"
                         "0\twrite_state\n"
                         "PPLAN\ttable_use\tunit\twrite_indexed\tindexed_ops\t"
                         "store\tstruct.other\t1\t8\t16\n"
                         "PPLAN\tfunction_source\tunit\twrite_indexed\t"
                         "/src/driver/other.c\n")
        indexed = generate(ownership, ops, root / "old.json", bpftool, busybox)
        other = next(c for c in indexed["components"] if c["object_type"] == "other")
        assert "write_indexed" in other["writer_functions"]
        assert other["field_accesses"]["ops"]["writers"] == [
            "write_indexed", "write_other"]
        assert next(t for t in other["ops_tables"] if t["symbol"] ==
                    "indexed_ops")["assignment_basis"] == "typed_store"
        aliases = json.loads((root / "old.json").read_text())
        aliases["types"] += [
            {"id": 60, "kind": "TYPEDEF", "name": "state_alias", "type_id": 2},
            {"id": 61, "kind": "FUNC_PROTO", "name": "(anon)", "ret_type_id": 1,
             "params": [{"name": "state", "type_id": 60}]},
            {"id": 62, "kind": "PTR", "name": "(anon)", "type_id": 60},
            {"id": 63, "kind": "PTR", "name": "(anon)", "type_id": 2},
            {"id": 64, "kind": "FUNC_PROTO", "name": "(anon)", "ret_type_id": 1,
             "params": [{"name": "state", "type_id": 62}]},
            {"id": 65, "kind": "FUNC_PROTO", "name": "(anon)", "ret_type_id": 1,
             "params": [{"name": "state", "type_id": 63}]},
            {"id": 66, "kind": "FUNC", "name": "alias_ptr", "type_id": 64},
            {"id": 67, "kind": "FUNC", "name": "underlying_ptr", "type_id": 65},
        ]
        next(t for t in aliases["types"] if t.get("name") == "write_state")["type_id"] = 61
        alias_path = root / "callback-alias.json"
        alias_path.write_text(json.dumps(aliases))
        alias_versions, alias_functions, _ = load_btf(bpftool, alias_path)
        assert alias_versions == load_btf(bpftool, root / "old.json")[0]
        callback = alias_functions["write_state"][0]
        underlying = alias_functions["read_state"][0]
        assert callback["prototype"] != underlying["prototype"]
        assert callback["canonical_prototype"] == underlying["canonical_prototype"]
        assert alias_functions["alias_ptr"][0]["canonical_prototype"] == \
            alias_functions["underlying_ptr"][0]["canonical_prototype"]
        alias_manifest = generate(ownership, ops, alias_path, bpftool, busybox)
        state = next(c for c in alias_manifest["components"] if c["object_type"] == "state")
        table = next(t for t in state["ops_tables"] if t["symbol"] == "state_ops")
        assert table["btf_type"] == "state_ops"
        alias = next(t for t in aliases["types"] if t["id"] == 60)
        aliases["types"].append({"id": 68, "kind": "CONST", "type_id": 2})
        alias["type_id"] = 68
        alias_path.write_text(json.dumps(aliases))
        qualified = load_btf(bpftool, alias_path)[1]
        assert qualified["alias_ptr"][0]["canonical_prototype"] != \
            qualified["underlying_ptr"][0]["canonical_prototype"]
        alias["type_id"] = 1
        alias_path.write_text(json.dumps(aliases))
        mismatched = generate(ownership, ops, alias_path, bpftool, busybox)
        state = next(c for c in mismatched["components"] if c["object_type"] == "state")
        table = next(t for t in state["ops_tables"] if t["symbol"] == "state_ops")
        assert table["btf_type"] != "state_ops"
        with (ops / "unit.tsv").open("a") as stream:
            stream.write("PPLAN\tsignature\tunit\tread_state\ti32 (%state)\timport\n"
                         "PPLAN\ttable\tunit\tstate_ops\tstruct.state_ops\t1\tread_state\n")
        declared = generate(ownership, ops, root / "old.json", bpftool, busybox)
        state = next(c for c in declared["components"] if c["object_type"] == "state")
        assert "read_state" in state["external_slot_functions"]
        assert "read_state" not in state["member_functions"]
        assert "read_state" not in {e["symbol"] for e in state["exports"]}
        assert "read_state" in {e["symbol"] for e in state["imports"]}
        # A declaration from another unit cannot remove a linked definition.
        with (ops / "unit.tsv").open("a") as stream:
            stream.write("PPLAN\tsignature\tunit\tread_state\ti32 (%state)\tdefinition\n"
                         "PPLAN\tsignature\tother_unit\tread_state\ti32 (%state)\timport\n")
        defined = generate(ownership, ops, root / "old.json", bpftool, busybox)
        state = next(c for c in defined["components"] if c["object_type"] == "state")
        assert "read_state" in state["member_functions"]
        assert "read_state" not in state["external_slot_functions"]
        with (ownership / "unit.tsv").open("a") as stream:
            stream.write("E2IR\tidentity_ambiguous\tunit\twrite_state\tstate\t@bit0\n")
        uncertain = generate(ownership, ops, root / "old.json", bpftool, busybox)
        state = next(c for c in uncertain["components"] if c["object_type"] == "state")
        assert state["field_accesses"]["value"]["ambiguous_type_writers"] == ["write_state"]
        assert state["ownership"] == "shared_or_unresolved"
    print("BTF typedef layout, added-field version, exact writes, and typed table store: OK")


if __name__ == "__main__":
    main()
