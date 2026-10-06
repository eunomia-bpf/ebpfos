"""Read diagnostic batch logs, including every measured sub-batch when present."""
from collections import defaultdict


def read_batches(lines, prefix, legacy_repeats):
    rows = defaultdict(dict)
    sub_batches = defaultdict(dict)
    sizes, repeat_counts = set(), set()
    for line in lines:
        if not line.startswith((prefix + "_BATCH ", prefix + "_SUB_BATCH ", prefix + "_SUB_BATCHES ")):
            continue
        row = dict(item.split("=", 1) for item in line.split()[1:])
        key = row["mode"], int(row["sample"])
        if line.startswith(prefix + "_SUB_BATCHES "):
            base = int(row["base_calls"])
            assert (key, base) not in sub_batches
            parts = [int(ns) for ns in row["ns"].split(",")]
            assert all(ns >= 0 for ns in parts)
            sub_batches[key, base] = dict(enumerate(parts))
            continue
        ns = int(row["ns"])
        assert ns >= 0
        if line.startswith(prefix + "_SUB_BATCH "):
            base = int(row["base_calls"])
            repeat = int(row["repeat"])
            assert repeat >= 0 and repeat not in sub_batches[key, base]
            sub_batches[key, base][repeat] = ns
            continue
        count = int(row["calls"])
        repeats = int(row.get("sub_batches", legacy_repeats))
        assert repeats > 0
        base = int(row.get("base_calls", count // repeats))
        assert base in (2048, 4096)
        assert count == repeats * base and count not in rows[key]
        rows[key][count] = ns
        sizes.add(count)
        repeat_counts.add(repeats)
    assert len(sizes) == 2 and len(repeat_counts) == 1
    repeats, = repeat_counts
    small, large = sorted(sizes)
    if sub_batches:
        expected = {(key, count // repeats) for key, pair in rows.items() for count in pair}
        assert set(sub_batches) == expected
        for (key, base), parts in sub_batches.items():
            assert set(parts) == set(range(repeats))
            assert sum(parts.values()) == rows[key][base * repeats]
    return rows, small, large, repeats


def dispersion(values):
    ordered = sorted(values)
    return f"p10={ordered[3]:.3f} p90={ordered[27]:.3f}"
