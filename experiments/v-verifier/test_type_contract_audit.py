#!/usr/bin/env python3
"""Diagnostic regression: preserve slot/pointee/tag distinctions, grant nothing."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--libbpf", type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="v-type-contract-") as directory:
        work = Path(directory)
        fixture = work / "fixture.cpp"
        fixture.write_text(r'''#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstdlib>
static int check(int value) { if (value < 0) std::abort(); return value; }
int main(int argc, char **argv) {
  btf *types = btf__new_empty();
  if (libbpf_get_error(types) || argc != 2) return 1;
  int integer = check(btf__add_int(types, "u64", 8, 0));
  int payload = check(btf__add_struct(types, "payload", 8));
  check(btf__add_field(types, "value", integer, 0, 0));
  int protectedType = check(btf__add_type_tag(types, "rcu", payload));
  int pointer = check(btf__add_ptr(types, protectedType));
  int qualifiedSlot = check(btf__add_type_tag(types, "percpu", pointer));
  int slot = check(btf__add_var(types, "cpu_slot", BTF_VAR_GLOBAL_ALLOCATED,
                              qualifiedSlot));
  int scalar = check(btf__add_var(types, "cpu_scalar", BTF_VAR_GLOBAL_ALLOCATED,
                                integer));
  int decoy = check(btf__add_var(types, "tag_only", BTF_VAR_GLOBAL_ALLOCATED,
                               qualifiedSlot));
  (void)decoy;
  int user = check(btf__add_type_tag(types, "user", payload));
  int userPointer = check(btf__add_ptr(types, user));
  int doublePointer = check(btf__add_ptr(types, userPointer));
  check(btf__add_var(types, "two_levels", BTF_VAR_GLOBAL_ALLOCATED,
                    doublePointer));
  check(btf__add_datasec(types, ".data..percpu", 16));
  check(btf__add_datasec_var_info(types, slot, 0, 8));
  check(btf__add_datasec_var_info(types, scalar, 8, 8));
  __u32 size;
  const void *raw = btf__raw_data(types, &size);
  FILE *out = fopen(argv[1], "wb");
  if (!raw || !out || fwrite(raw, 1, size, out) != size) return 1;
  if (fclose(out)) return 1;
  btf__free(types);
}
''')
        subprocess.run(["clang++-18", "-I", str(ROOT / "kernel/tools/lib"),
                        "-I", str(ROOT / "kernel/tools/include"), str(fixture),
                        str(args.libbpf.resolve()), "-lelf", "-lz", "-lzstd",
                        "-o", str(work / "fixture")], check=True)
        subprocess.run([str(work / "fixture"), str(work / "fixture.btf")], check=True)
        source = work / "fixture.ll"
        source.write_text('''@cpu_slot = external global ptr
@cpu_scalar = global i64 7
@tag_only = external global ptr
@two_levels = external global ptr
@missing = external global ptr
@unused = external global ptr
define ptr @reader() {
  %slot = load ptr, ptr @cpu_slot
  %scalar = load i64, ptr @cpu_scalar
  %decoy = load ptr, ptr @tag_only
  %levels = load ptr, ptr @two_levels
  %unknown = load ptr, ptr @missing
  call void asm sideeffect "stac", "~{memory}"()
  ret ptr %slot
}
define ptr @unrelated() {
  %value = load ptr, ptr @unused
  ret ptr %value
}
''')
        out = work / "audit.json"
        command = [str(args.audit.resolve()), str(source),
                   str(work / "fixture.btf"), str(out), "reader"]
        subprocess.run(command, check=True)
        result = json.loads(out.read_text())
        globals_by_name = {row["name"]: row for row in result["referenced_globals"]}
        assert "unused" not in globals_by_name
        assert not globals_by_name["cpu_scalar"]["external_storage"]
        assert [row["name"] for row in result["functions"]] == ["reader"]
        assert globals_by_name["missing"]["btf_declarations"] == []
        slot = globals_by_name["cpu_slot"]["btf_declarations"][0]
        scalar = globals_by_name["cpu_scalar"]["btf_declarations"][0]
        decoy = globals_by_name["tag_only"]["btf_declarations"][0]
        levels = globals_by_name["two_levels"]["btf_declarations"][0]
        assert slot["pointer_valued_slot"] and slot["percpu_datasec"]
        assert scalar["percpu_datasec"] and not scalar["pointer_valued_slot"]
        assert not decoy["percpu_datasec"] and not decoy["pointer_valued_slot"]
        assert slot["qualifications"]["pointer_levels"] == 1
        assert [item["name"] for item in slot["qualifications"]["records"]] == [
            "percpu", "", "rcu", "payload"]
        assert levels["qualifications"]["pointer_levels"] == 2
        assert result["type_tag_names"] == {"percpu": 1, "rcu": 1, "user": 1}
        assert result["inline_assembly"] == [{"function": "reader", "ordinal": 0,
            "assembly": "stac", "constraints": "~{memory}",
            "side_effects": True, "callbr": False}]
        assert result["measurement_only"]
        first = out.read_bytes()
        subprocess.run(command, check=True)
        assert out.read_bytes() == first
        # Catch the actual audit trap: function extraction erases definitions
        # of referenced globals. A projected declaration is not a source gap.
        projection = work / "projected.bc"
        subprocess.run(["llvm-extract-18", "--recursive", "--func=reader",
                        str(source), "-o", str(projection)], check=True)
        subprocess.run([command[0], str(projection), command[2],
                        str(work / "projected.json"), "reader"], check=True)
        projected = json.loads((work / "projected.json").read_text())
        projected_globals = {row["name"]: row for row in projected["referenced_globals"]}
        assert projected_globals["cpu_scalar"]["external_storage"]
        bad = subprocess.run([command[0], str(source), str(work / "absent.btf"),
                              str(work / "bad.json")], capture_output=True)
        assert bad.returncode != 0 and not (work / "bad.json").exists()
        print("PASS: source tag order, pointer levels, actual per-CPU slots, unknown/unreachable controls, asm retention, projection-storage correction, repeatability and invalid BTF")


if __name__ == "__main__":
    main()
