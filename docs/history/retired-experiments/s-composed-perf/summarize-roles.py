#!/usr/bin/env python3
"""Validate real multi-role entry batches and retain unfiltered HPET estimates."""
import json
import statistics
import sys
from collections import defaultdict


def summarize(path):
    rows = defaultdict(dict)
    bundles, rebinds, passed = [], [], []
    with open(path) as stream:
        lines = stream.read().splitlines()
        assert "S_SLOT_GUEST_EXIT status=0" in lines
        assert "S_SLOT_CLOCK hpet" in lines and "S_SLOT_CLOCK_END hpet" in lines
        for line in lines:
            if not line.startswith(("S_SLOT_ROLE_BATCH ", "S_SLOT_ROLE_BUNDLE_PASS ", "S_SLOT_ROLE_REBIND_PASS ", "S_SLOT_ROLES_PASS ")):
                continue
            fields = dict(item.split("=", 1) for item in line.split()[1:])
            if line.startswith("S_SLOT_ROLE_BUNDLE_PASS "):
                bundles.append(fields)
            elif line.startswith("S_SLOT_ROLE_REBIND_PASS "):
                rebinds.append(fields)
            elif line.startswith("S_SLOT_ROLES_PASS "):
                passed.append(fields)
            else:
                key = tuple(int(fields[name]) for name in ("native", "roles", "position", "sample"))
                calls = int(fields["calls"])
                durations = [int(value) for value in fields["durations"].split(",")]
                assert len(durations) == int(fields["sub_batches"]) == 64
                assert all(value >= 0 for value in durations)
                assert sum(durations) == int(fields["ns"])
                assert calls in (131072, 262144) and calls not in rows[key]
                rows[key][calls] = sum(durations)
    expected_bundles = {(native, size) for native in (0, 1) for size in (1, 2, 3, 4, 8, 16, 32, 64)}
    assert len(bundles) == 16
    assert {(int(row["native"]), int(row["roles"])) for row in bundles} == expected_bundles
    assert all(row["active"] == row["errors"] == "0" and row["missing"] == "3" for row in bundles)
    assert len(rebinds) == 2 and {row["native"] for row in rebinds} == {"0", "1"}
    assert all(row["old_roles"] == "64" and row["new_roles"] == "63" and row["epoch"] == "2"
               and row["retired_entries"] == row["removed_role_entries"] == row["active"] == "0" for row in rebinds)
    assert len(passed) == 1 and passed[0] == {
        "checked_roles": "386", "missing": "50", "calls": "103809410", "active": "0", "failures": "0"}
    groups = {(native, size, position) for native in (0, 1)
              for size, positions in ((1, (0,)), (64, (0, 32, 63))) for position in positions}
    assert set(rows) == {(*group, sample) for group in groups for sample in range(33)}
    assert all(set(pair) == {131072, 262144} for pair in rows.values())
    estimates = []
    for native, size, position in sorted(groups):
        pairs = [rows[native, size, position, sample] for sample in range(2, 33)]
        slopes = [(pair[262144] - pair[131072]) / 131072 for pair in pairs]
        ordered = sorted(slopes)
        estimates.append({
            "native": native, "roles": size, "position": position, "samples": len(pairs),
            "ns_per_call_median": statistics.median(slopes),
            "p10": ordered[3], "p90": ordered[27],
            "negative_estimates": sum(value < 0 for value in slopes),
            "absolute_large_batch_median": statistics.median(pair[262144] / 262144 for pair in pairs),
        })
    return {"pass": passed[0], "warmup_pairs": 2, "filtered_pairs": 0, "estimates": estimates}


if __name__ == "__main__":
    print(json.dumps(summarize(sys.argv[1]), indent=2))
