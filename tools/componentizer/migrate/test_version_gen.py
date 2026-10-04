#!/usr/bin/env python3
"""Exercise BTF add-field migration and callback-type rejection."""

import json
from pathlib import Path
import tempfile

from version_gen import bind_component, migration, owner_pointer, type_shape


def fixture(path, name, added, callback_arg, parameter_name):
    members = [{"name": "callback", "type_id": 4, "bits_offset": 0},
               {"name": "count", "type_id": 2, "bits_offset": 64}]
    if added:
        members.append({"name": "generation", "type_id": 2, "bits_offset": 128})
    path.write_text(json.dumps({"types": [
        {"id": 1, "kind": "INT", "name": "int", "size": 4,
         "encoding": "SIGNED"},
        {"id": 2, "kind": "INT", "name": "unsigned long", "size": 8,
         "encoding": "UNSIGNED"},
        {"id": 3, "kind": "FUNC_PROTO", "name": "(anon)",
         "ret_type_id": 1, "params": [{"name": parameter_name,
                                       "type_id": callback_arg}]},
        {"id": 4, "kind": "PTR", "name": "(anon)", "type_id": 3},
        {"id": 5, "kind": "STRUCT", "name": name,
         "size": 24 if added else 16, "members": members},
    ]}))


def main():
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        bpftool = root / "bpftool"
        bpftool.write_text('#!/bin/sh\ncat "$5"\n')
        bpftool.chmod(0o755)
        old, safe, changed = (root / name for name in
                              ("old.json", "safe.json", "changed.json"))
        fixture(old, "state", False, 1, "original_name")
        fixture(safe, "state_v2", True, 1, "renamed_parameter")
        fixture(changed, "state_v2", True, 2, "original_name")
        source, report = migration(bpftool, old, safe, "state", "state_v2", "count")
        assert report["copied"] == 2 and report["added"] == [("generation", 16, 8)]
        assert report["observed"] == {"name": "count", "old_offset": 8,
                                      "new_offset": 8, "size": 8}
        assert "#define GM_OBSERVED_OFFSET 8" in source
        assert "memcpy((char *)target + 0, (const char *)source + 0, 8)" in source
        component = {"components": [{"id": "struct:state", "object_type": "state",
                                     "owned_type_version": report["from"]}]}
        assert bind_component(report.copy(), "state", component)["component"] == \
            "struct:state"
        component["components"][0]["owned_type_version"] = "wrong-layout"
        try:
            bind_component(report.copy(), "state", component)
        except ValueError as error:
            assert "layout differs" in str(error)
        else:
            raise AssertionError("mismatched component layout accepted")
        owner_types = {
            1: {"kind": "STRUCT", "name": "state", "size": 16},
            2: {"kind": "PTR", "type_id": 1},
            3: {"kind": "STRUCT", "name": "owner", "size": 16,
                "members": [{"name": "items", "type_id": 2,
                             "bits_offset": 64}]},
        }
        assert owner_pointer(owner_types, "owner", "state") == ("items", 8)
        old32, safe32 = root / "old32.json", root / "safe32.json"
        for source_path, target_path in ((old, old32), (safe, safe32)):
            layout = json.loads(source_path.read_text())
            layout["types"][4]["members"][1]["type_id"] = 1
            target_path.write_text(json.dumps(layout))
        _, narrow_report = migration(bpftool, old32, safe32,
                                     "state", "state_v2", "count")
        assert narrow_report["observed"]["size"] == 4
        try:
            migration(bpftool, old, safe, "state", "state_v2", "callback")
        except ValueError as error:
            assert "copied four- or eight-byte integer" in str(error)
        else:
            raise AssertionError("pointer field selected as observed scalar")
        try:
            migration(bpftool, old, changed, "state", "state_v2")
        except ValueError as error:
            assert "changed field type callback" in str(error)
        else:
            raise AssertionError("changed callback signature was copied")
        narrow = json.loads(safe.read_text())
        narrow["types"][1]["nr_bits"] = 32
        narrow_path = root / "narrow-int.json"
        narrow_path.write_text(json.dumps(narrow))
        try:
            migration(bpftool, old, narrow_path, "state", "state_v2")
        except ValueError as error:
            assert "changed field type count" in str(error)
        else:
            raise AssertionError("changed integer bit width was copied")
        overlap = json.loads(safe.read_text())
        overlap["types"][4]["members"][2]["bits_offset"] = 64
        overlap_path = root / "overlap.json"
        overlap_path.write_text(json.dumps(overlap))
        try:
            migration(bpftool, old, overlap_path, "state", "state_v2")
        except ValueError as error:
            assert "new fields count and generation overlap" in str(error)
        else:
            raise AssertionError("overlapping added field was copied")
        outside = json.loads(safe.read_text())
        outside["types"][4]["members"][2]["bits_offset"] = 192
        outside_path = root / "outside.json"
        outside_path.write_text(json.dumps(outside))
        try:
            migration(bpftool, old, outside_path, "state", "state_v2")
        except ValueError as error:
            assert "outside its BTF size" in str(error)
        else:
            raise AssertionError("out-of-bounds added field was copied")
        alias_types = {"types": [
            {"id": 1, "kind": "INT", "name": "unsigned int", "size": 4,
             "encoding": "UNSIGNED"},
            {"id": 2, "kind": "STRUCT", "name": "(anon)", "size": 4,
             "members": [{"name": "value", "type_id": 1, "bits_offset": 0}]},
            {"id": 3, "kind": "TYPEDEF", "name": "alias", "type_id": 2},
        ]}
        alias_old, alias_new = root / "alias-old.json", root / "alias-new.json"
        alias_old.write_text(json.dumps(alias_types))
        alias_types["types"][1]["size"] = 8
        alias_types["types"][1]["members"].append(
            {"name": "generation", "type_id": 1, "bits_offset": 32})
        alias_types["types"][2]["name"] = "alias_v2"
        alias_new.write_text(json.dumps(alias_types))
        _, alias_report = migration(bpftool, alias_old, alias_new,
                                    "alias", "alias_v2")
        assert alias_report["copied"] == 1
        assert alias_report["added"] == [("generation", 4, 4)]
        enum_old = {1: {"kind": "ENUM", "name": "mode", "size": 4,
                        "encoding": "UNSIGNED",
                        "values": [{"name": "ACTIVE", "val": 1}]}}
        enum_new = {1: {**enum_old[1], "values": [{"name": "ACTIVE", "val": 2}]}}
        assert type_shape(enum_old, 1) != type_shape(enum_new, 1)
    print("BTF migration checks layouts, field ranges and callback types: OK")


if __name__ == "__main__":
    main()
