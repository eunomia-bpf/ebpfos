#!/usr/bin/env python3
"""Exercise the cut at a private/shared field boundary."""
import collections
import pathlib
import subprocess
import tempfile

from plan import (attach_lock_candidates, attach_service_btf, attach_service_declarations,
                  attach_wait_handoffs, attach_wait_ir_evidence,
                  combined_cut, cut,
                  exact_access_counts, external_definitions, external_entries)

ROOT = pathlib.Path(__file__).resolve().parents[3]


def main():
    with tempfile.TemporaryDirectory() as directory:
        solver = pathlib.Path(directory) / "mincut"
        subprocess.run(["c++", "-std=c++17", "-O2", str(ROOT / "tools/componentizer/plan/mincut.cpp"),
                        "-o", str(solver)], check=True)
        data = collections.defaultdict(lambda: {"functions": set(),
                                                  "calls": collections.defaultdict(set),
                                                  "call_sites": [],
                                                  "handoff_call_sites": [],
                                                  "sites": [], "tables": collections.defaultdict(list),
                                                  "asm": set(), "callbacks": [], "exports": set(),
                                                  "module_entries": [], "signatures": {},
                                                  "linkage": {}, "table_uses": []})
        owner = data["fs/eventfd.c"]
        owner["functions"].add("eventfd_read")
        owner["tables"]["eventfd_fops"].append(("struct.file_operations", "5", "eventfd_read"))
        owner["tables"]["eventfd_fops"].append(("struct.file_operations", "2", "noop_llseek"))
        owner["tables"]["other_ops"].append(("struct.file_operations", "1", "other_callback"))
        owner["signatures"]["noop_llseek"] = "i64 (ptr, i64, i32)"
        owner["signatures"]["mutex_lock"] = "void (ptr)"
        providers = {"mutex_lock": [("kernel/locking/mutex.c", "void (ptr)")]}
        provider = data["fs/read_write.c"]
        provider["functions"].add("noop_llseek")
        provider["linkage"]["noop_llseek"] = "external"
        provider["signatures"]["noop_llseek"] = "i64 (ptr, i64, i32)"
        owner["sites"] += [("eventfd_read", "eventfd_ctx", "count", "R", "source/fs/eventfd.c:1", "-", "use"),
                           ("eventfd_read", "file", "private_data", "R", "source/fs/eventfd.c:2", "-", "use")]
        owner["calls"]["eventfd_read"].add("mutex_lock")
        owner["call_sites"].append(("eventfd_read", "mutex_lock", "source/fs/eventfd.c:4", "-"))
        data["fs/splice.c"]["sites"].append(("splice_read", "eventfd_ctx", "count", "R",
                                              "source/fs/splice.c:3", "-", "use"))
        result = cut("fs/eventfd.c", "eventfd_fops", data, {"eventfd_ctx"},
                     collections.Counter(), solver, providers)
        assert result["field_crossings_before"] == 2
        assert result["crossings_before"] == result["crossings_after"] == 3
        assert {row["transaction_family"] for row in result["crossings"]} == {
            "file_binding", "eventfd_counter"}
        assert all(row["scope_candidate"] == "-" and row["memory_ssa"] == "use"
                   for row in result["crossings"])
        assert result["imports"][0]["effect_kind"] == "lock"
        assert result["imports"][0]["classification"] == "L1_service"
        assert "provider" not in result["imports"][0]
        assert len(result["entry_slots"]) == 2
        assert not result["unresolved_entry_slots"]
        assert result["external_entry_slots"][0]["source"] == "fs/read_write.c"
        combined = combined_cut("fs/eventfd.c", result, data, {"eventfd_ctx"},
                                collections.Counter(), solver, external_definitions(data), providers)
        assert combined["closure_functions"] == 2
        assert combined["crossings_before"] == combined["crossings_after"] == 3
        assert combined["weighted_cut_cost"] == 2
        assert combined["imports"][0]["classification"] == "L1_service"
        assert set(combined["transaction_families"]) == {"file_binding", "eventfd_counter"}
        assert sum(group["sites"] for group in combined["transaction_families"].values()) == \
            combined["split"]["handle_call"]
        assert all(row["scope_candidate"] == "-" and row["memory_ssa"] == "use"
                   for row in combined["crossings"])
        duplicate = data["fs/duplicate.c"]
        duplicate["functions"].add("noop_llseek")
        duplicate["linkage"]["noop_llseek"] = "external"
        duplicate["signatures"]["noop_llseek"] = "i64 (ptr, i64, i32)"
        _, unresolved = external_entries("fs/eventfd.c", owner["tables"]["eventfd_fops"],
                                         data, external_definitions(data))
        assert unresolved[0]["reason"] == "ambiguous_matching_definitions"
        imported = collections.defaultdict(data.default_factory)
        unit = imported["drivers/example.c"]
        unit["functions"].update({"entry", "helper"})
        unit["tables"]["example_ops"].append(("struct.example_ops", "0", "entry"))
        unit["calls"]["entry"].add("helper")
        unit["call_sites"].append(("entry", "helper", "source/drivers/example.c:1", "-"))
        for line, callee in ((2, "external_a"), (3, "external_b")):
            unit["call_sites"].append(("helper", callee,
                                       f"source/drivers/example.c:{line}", "-"))
        local = cut("drivers/example.c", "example_ops", imported, set(),
                    collections.Counter(), solver)
        optimized = combined_cut("drivers/example.c", local, imported, set(),
                                 collections.Counter(), solver, external_definitions(imported), {})
        assert optimized["crossings_before"] == 2
        assert optimized["crossings_after"] == optimized["weighted_cut_cost"] == 1
        assert optimized["outside_functions"] == ["drivers/example.c:helper"]
        field = {"classification": "handle_call", "function": "entry", "struct": "example",
                 "field": "state", "direction": "R", "location": "source/drivers/example.c:2"}
        unit["mustlocks"] = {("entry", "example", "state", "R", "source/drivers/example.c:2"):
                             [{"spin:example.guard", "mutex:unknown"},
                              {"spin:example.guard"}]}
        audit = {"objects": {"example": {"source": "drivers/example.c", "crossings": [field],
                                       "combined_cut": {"crossings": [field.copy()]}}}}
        attach_lock_candidates(audit, imported)
        for row in (field, audit["objects"]["example"]["combined_cut"]["crossings"][0]):
            assert row["must_lock_candidate_paths"] == ["spin:example.guard"]
            assert "must_lock_unknown_kinds" not in row
            assert row["must_lock_records"] == 2
        wait = {"classification": "L1_service", "effect_kind": "wait",
                "callee": "wait_handoff", "must_lock": "-"}
        partial = {**wait, "callee": "partial_wait"}
        unit["signatures"]["wait_handoff"] = "i32 (ptr, ptr)"
        unit["signatures"]["partial_wait"] = "i32 (ptr, ptr)"
        imported["kernel/wait.c"]["calls"]["wait_handoff"].update(
            {"spin_unlock_irq", "schedule", "spin_lock_irq"})
        imported["kernel/wait.c"]["handoff_call_sites"] += [
            ("wait_handoff", call, f"kernel/wait.c:{line}")
            for line, call in ((10, "spin_unlock_irq"), (11, "schedule"),
                               (12, "spin_lock_irq"))]
        imported["kernel/wait.c"]["calls"]["partial_wait"].update(
            {"spin_unlock_irq", "schedule"})
        audit["objects"]["example"]["imports"] = [wait, partial]
        audit["objects"]["example"]["combined_cut"]["imports"] = [wait.copy(), partial.copy()]
        attach_wait_handoffs(audit, imported,
                             {name: [("kernel/wait.c", "i32 (ptr, ptr)")]
                              for name in ("wait_handoff", "partial_wait")})
        assert wait["wait_handoff_candidate"]["kind"] == "irq_spin"
        assert [row["call"] for row in wait["wait_handoff_candidate"]["provider_ir_listing"]] == [
            "spin_unlock_irq", "schedule", "spin_lock_irq"]
        assert audit["objects"]["example"]["combined_cut"]["imports"][0][
            "wait_handoff_candidate"]["provider"] == "kernel/wait.c"
        assert "wait_handoff_candidate" not in partial
        provider_report = pathlib.Path(directory) / "provider.tsv"
        provider_report.write_text("function\tstatus\nwait_handoff\tsame_operand_ordered_block\n")
        caller_report = pathlib.Path(directory) / "caller.tsv"
        caller_report.write_text("function\tblock\toperand\tstatus\n"
                                 "entry\t7\t%3\theld_on_all_reachable_paths\n")
        wait["caller"] = "entry"
        audit["objects"]["example"]["combined_cut"]["imports"][0]["caller"] = "entry"
        attach_wait_ir_evidence(audit, provider_report, caller_report, "other.c")
        assert "ir_evidence" not in wait["wait_handoff_candidate"]
        attach_wait_ir_evidence(audit, provider_report, caller_report, "drivers/example.c")
        for entry in (wait, audit["objects"]["example"]["combined_cut"]["imports"][0]):
            evidence = entry["wait_handoff_candidate"]["ir_evidence"]
            assert evidence["provider_status"] == "same_operand_ordered_block"
            assert evidence["caller_status"] == "held_on_all_reachable_paths"
            assert evidence["caller_ssa_operand"] == "%3"
        service_report = pathlib.Path(directory) / "services.tsv"
        service_report.write_text(
            "consumer\tcallee\teffect_kind\tllvm_signature\tstatus\tprovider\tconsumer_c\tprovider_c\n"
            "drivers/example.c\twait_handoff\twait\ti32 (ptr, ptr)\tc_prototype_match\t"
            "kernel/wait.c\tint (wait_queue_head *)\tint (wait_queue_head *)\n"
            "drivers/example.c\tpartial_wait\twait\ti32 (ptr, ptr)\tmissing_or_ambiguous_dwarf\t"
            "kernel/wait.c\t-\t-\n")
        attach_service_declarations(audit, imported, service_report)
        assert wait["native_declaration_evidence"]["status"] == "c_prototype_match"
        assert partial["native_declaration_evidence"]["status"] == "missing_or_ambiguous_dwarf"
        assert audit["objects"]["example"]["combined_cut"]["imports"][0][
            "native_declaration_evidence"]["provider"] == "kernel/wait.c"
        btf_report = pathlib.Path(directory) / "service-btf.tsv"
        btf_report.write_text(
            "consumer\tcallee\teffect_kind\tprovider\tllvm_signature\tbtf_status\t"
            "btf_func_id\tbtf_proto_id\tbtf_abi\tstatic_set8_status\tsets\n"
            "drivers/example.c\twait_handoff\twait\tkernel/wait.c\ti32 (ptr, ptr)\t"
            "coarse_abi_match\t7\t8\ti32 (ptr, ptr)\tabsent_from_vmlinux_set8\t\n"
            "drivers/example.c\tpartial_wait\twait\tkernel/wait.c\ti32 (ptr, ptr)\t"
            "missing_function\t0\t0\t-\tno_btf_func_id\t\n")
        attach_service_btf(audit, imported, btf_report)
        assert wait["native_btf_evidence"]["function_id"] == 7
        assert wait["native_btf_evidence"]["static_vmlinux_set8"]["sets"] == []
        assert partial["native_btf_evidence"]["status"] == "missing_function"
        audit_ir = pathlib.Path(directory) / "ir"
        audit_ir.mkdir()
        (audit_ir / "example.tsv").write_text(
            "E2IR\taccess\t/workspaces/repository/kernel/drivers/example.c\tf\twidget\tstate\tR\texact\tkernel/include/widget.h:1\t-\tuse\n"
            "E2IR\taccess\t/workspaces/repository/kernel/drivers/example.c\tf\twidget\tstate\tR\tmay-alias\tkernel/include/widget.h:2\t-\tuse\n")
        assert exact_access_counts(audit_ir, {("drivers/example.c", "widget")}) == {
            ("drivers/example.c", "widget"): 1}
    print("planner cut fixture: ok")


if __name__ == "__main__":
    main()
