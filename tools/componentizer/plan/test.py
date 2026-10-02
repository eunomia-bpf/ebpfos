#!/usr/bin/env python3
"""Exercise the cut at a private/shared field boundary."""
import collections
import pathlib
import subprocess
import tempfile

from plan import cut

ROOT = pathlib.Path(__file__).resolve().parents[3]


def main():
    with tempfile.TemporaryDirectory() as directory:
        solver = pathlib.Path(directory) / "mincut"
        subprocess.run(["c++", "-std=c++17", "-O2", str(ROOT / "tools/componentizer/plan/mincut.cpp"),
                        "-o", str(solver)], check=True)
        data = collections.defaultdict(lambda: {"functions": set(),
                                                  "calls": collections.defaultdict(set),
                                                  "call_sites": [],
                                                  "sites": [], "tables": collections.defaultdict(list),
                                                  "asm": set(), "callbacks": [], "exports": set(),
                                                  "module_entries": [], "signatures": {}})
        owner = data["fs/eventfd.c"]
        owner["functions"].add("eventfd_read")
        owner["tables"]["eventfd_fops"].append(("struct.file_operations", "5", "eventfd_read"))
        owner["tables"]["eventfd_fops"].append(("struct.file_operations", "2", "noop_llseek"))
        owner["tables"]["other_ops"].append(("struct.file_operations", "1", "other_callback"))
        owner["sites"] += [("eventfd_read", "eventfd_ctx", "count", "R", "source/fs/eventfd.c:1", "-", "use"),
                           ("eventfd_read", "file", "private_data", "R", "source/fs/eventfd.c:2", "-", "use")]
        owner["calls"]["eventfd_read"].add("mutex_lock")
        owner["call_sites"].append(("eventfd_read", "mutex_lock", "source/fs/eventfd.c:4", "-"))
        data["fs/splice.c"]["sites"].append(("splice_read", "eventfd_ctx", "count", "R",
                                              "source/fs/splice.c:3", "-", "use"))
        result = cut("fs/eventfd.c", "eventfd_fops", data, {"eventfd_ctx"},
                     collections.Counter(), solver)
        assert result["field_crossings_before"] == 2
        assert result["crossings_before"] == result["crossings_after"] == 3
        assert {row["transaction_family"] for row in result["crossings"]} == {
            "file_binding", "eventfd_counter"}
        assert result["imports"][0]["effect_kind"] == "lock"
        assert len(result["entry_slots"]) == 2
        assert result["unresolved_entry_slots"][0]["target"] == "noop_llseek"
    print("planner cut fixture: ok")


if __name__ == "__main__":
    main()
