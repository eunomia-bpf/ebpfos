#!/usr/bin/env python3
"""Extract queued file preservation after descriptor-limited MSG_PEEK."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = "index first_view second_view task_view free_slots soft_limit fill_errno filler_count ancillary_capacity peek_bytes peek_msg_flags peek_truncated peek_count peek_first_fd peek_second_fd peek_first_flags peek_second_flags peek_first_view peek_second_view peek_ns peek_readable after_peek_first_readers after_peek_second_readers peek_close_ns after_peek_close_first_readers after_peek_close_second_readers hold_ns held_first_readers held_second_readers consume_bytes consume_msg_flags consume_truncated consume_count consume_first_fd consume_second_fd consume_first_flags consume_second_flags consume_first_view consume_second_view consume_ns empty_errno after_consume_first_readers after_consume_second_readers data_first_bytes data_second_bytes data_first_bad data_second_bad read_first_ns read_second_ns close_first_ns after_first_close_first_readers after_first_close_second_readers close_second_ns final_first_readers final_second_readers final_first_entries final_second_entries".split()
TOTALS = "created freed live wrong_layout reads writes sleeping_reads entries interrupted_waits reader_releases dirty_releases".split()


def fields(text, names):
    pairs = re.findall(r"([a-z_]+)=(-?\d+)", text)
    assert [key for key, _ in pairs] == names, text
    return {key: int(value) for key, value in pairs}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    raw = gzip.decompress((args.run / "console.log.gz").read_bytes()).decode()
    assert "PX1_CLIENT cases=36 status=pass" in raw and "PX1_EXIT=0" in raw
    assert not any(w in raw for w in ("PX1_FAIL", "WARNING:", "Oops:", "kernel BUG"))
    summaries = [line.split("PX1_RESULT ", 1)[1] for line in raw.splitlines() if "PX1_RESULT " in line]
    assert len(summaries) == 1
    totals = fields(summaries[0], TOTALS)
    assert totals == dict(zip(TOTALS, (72, 72, 0, 0, 72, 72, 0, 72, 0, 72, 0)))
    # The module's complete summary split row 35 inside peek_ns. Validate
    # the summary above, then remove just that timestamped message from a
    # parsing view to rejoin existing client fragments. Preserve raw bytes.
    pattern = r"\[\s*\d+\.\d+\] PX1_RESULT " + re.escape(summaries[0]) + r"\r?\n"
    view, summaries_removed = re.subn(pattern, "", raw)
    assert summaries_removed == 1
    rows = []
    for line in view.splitlines():
        if "PX1_ROW " not in line:
            continue
        row = fields(line.split("PX1_ROW ", 1)[1], FIELDS)
        index = len(rows)
        assert row["index"] == index and row["first_view"] == index // 18 + 1
        assert row["second_view"] == row["task_view"] == 3 - row["first_view"]
        slots = (index // 6) % 3
        assert row["free_slots"] == row["peek_count"] == slots
        assert row["soft_limit"] == 32 and row["fill_errno"] == 24 and row["filler_count"] >= 2
        assert row["ancillary_capacity"] == 24 and row["peek_bytes"] == row["consume_bytes"] == 1
        assert row["peek_readable"] == 1 and row["empty_errno"] == 11
        assert row["peek_truncated"] == int(slots < 2) and row["consume_truncated"] == 0
        assert row["peek_msg_flags"] == (1 << 30) | (8 if slots < 2 else 0)
        assert row["consume_count"] == 2 and row["consume_msg_flags"] == (1 << 30)
        for i, prefix in enumerate(("first", "second")):
            peeked = i < slots
            assert row["peek_" + prefix + "_flags"] == (1 if peeked else -1)
            assert row["peek_" + prefix + "_view"] == (row[prefix + "_view"] if peeked else 0)
            assert (row["peek_" + prefix + "_fd"] >= 0) if peeked else row["peek_" + prefix + "_fd"] == -1
            assert row["consume_" + prefix + "_fd"] >= 0 and row["consume_" + prefix + "_flags"] == 1
            assert row["consume_" + prefix + "_view"] == row[prefix + "_view"]
            for stage in ("after_peek", "after_peek_close", "held", "after_consume"):
                assert row[stage + "_" + prefix + "_readers"] == 1
            assert row["data_" + prefix + "_bytes"] == 32 and not row["data_" + prefix + "_bad"]
            assert row["read_" + prefix + "_ns"] > 0 and row["close_" + prefix + "_ns"] > 0
            assert row["final_" + prefix + "_readers"] == 0 and row["final_" + prefix + "_entries"] == 1
        assert row["after_first_close_first_readers"] == 0 and row["after_first_close_second_readers"] == 1
        assert (row["peek_close_ns"] > 0) == (slots > 0)
        assert all(row[k] > 0 for k in ("peek_ns", "consume_ns", "hold_ns"))
        row.update({"run_" + k: v for k, v in totals.items()})
        rows.append(row)
    assert len(rows) == 36
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS + ["run_" + k for k in TOTALS], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(FIELDS)+len(TOTALS)} columns, {args.csv.stat().st_size} bytes")


if __name__ == "__main__":
    main()
