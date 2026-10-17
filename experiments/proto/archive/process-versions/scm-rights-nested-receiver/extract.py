#!/usr/bin/env python3
"""Extract reader lifetimes through a queued Unix receiver socket."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = "index first_view second_view task_view action source_receiver_fd source_errno initial_first_readers initial_second_readers outer_readable hold_ns held_first_readers held_second_readers outer_bytes outer_msg_flags outer_truncated outer_count outer_fd outer_fd_flags outer_ns outer_empty_errno socket_type inner_readable after_outer_first_readers after_outer_second_readers inner_bytes inner_msg_flags inner_truncated inner_count inner_first_fd inner_second_fd inner_first_flags inner_second_flags inner_first_view inner_second_view inner_ns socket_close_ns initial_release_first_readers initial_release_second_readers release_poll_count release_observed_ns data_first_bytes data_second_bytes data_first_bad data_second_bad read_first_ns read_second_ns close_first_ns close_second_ns final_first_readers final_second_readers final_first_entries final_second_entries".split()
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
    assert "PX1_CLIENT cases=32 status=pass" in raw and "PX1_EXIT=0" in raw
    assert not any(w in raw for w in ("PX1_FAIL", "WARNING:", "Oops:", "kernel BUG"))
    summaries = [line.split("PX1_RESULT ", 1)[1] for line in raw.splitlines() if "PX1_RESULT " in line]
    assert len(summaries) == 1
    totals = fields(summaries[0], TOTALS)
    assert totals == dict(zip(TOTALS, (64, 64, 0, 0, 16, 16, 0, 16, 0, 64, 0)))
    # The observed CPU 3 clock diagnostic split row 28 inside inner_ns.
    # Rejoin existing fragments in a parsing view; retain all raw bytes.
    pattern = r"\[\s*\d+\.\d+\] clocksource: Watchdog remote CPU 3 read timed out\r?\n"
    view, repairs = re.subn(pattern, "", raw)
    assert repairs <= 1
    rows = []
    for line in view.splitlines():
        if "PX1_ROW " not in line:
            continue
        row = fields(line.split("PX1_ROW ", 1)[1], FIELDS)
        index = len(rows)
        assert row["index"] == index and row["first_view"] == index // 16 + 1
        assert row["second_view"] == row["task_view"] == 3 - row["first_view"]
        action = (index // 4) % 4
        assert row["action"] == action and row["source_errno"] == 9
        recover = action in (0, 3)
        assert row["outer_readable"] == 1 and row["hold_ns"] > 0 and row["outer_ns"] > 0
        assert row["outer_bytes"] == (-1 if action == 2 else 1)
        assert row["outer_truncated"] == int(action == 1)
        assert row["outer_msg_flags"] == (0 if action == 2 else (1 << 30) | (8 if action == 1 else 0))
        assert row["outer_count"] == int(recover) and row["outer_fd_flags"] == (1 if recover else -1)
        assert (row["outer_fd"] >= 0) if recover else row["outer_fd"] == -1
        assert row["outer_empty_errno"] == (0 if action == 2 else 11)
        assert row["socket_type"] == (2 if recover else 0) and row["inner_readable"] == int(recover)
        assert (row["socket_close_ns"] > 0) == recover
        assert row["inner_bytes"] == (1 if action == 0 else -1)
        assert row["inner_msg_flags"] == ((1 << 30) if action == 0 else 0)
        assert row["inner_count"] == (2 if action == 0 else 0) and row["inner_truncated"] == 0
        assert (row["inner_ns"] > 0) == (action == 0)
        for prefix in ("first", "second"):
            assert row["initial_" + prefix + "_readers"] == row["held_" + prefix + "_readers"] == 1
            assert row["after_outer_" + prefix + "_readers"] in ((1,) if recover else (0, 1))
            assert row["inner_" + prefix + "_flags"] == (1 if action == 0 else -1)
            assert (row["inner_" + prefix + "_fd"] >= 0) if action == 0 else row["inner_" + prefix + "_fd"] == -1
            assert row["inner_" + prefix + "_view"] == (row[prefix + "_view"] if action == 0 else 0)
            assert row["data_" + prefix + "_bytes"] == (32 if action == 0 else 0)
            assert row["data_" + prefix + "_bad"] == row["final_" + prefix + "_readers"] == 0
            assert row["final_" + prefix + "_entries"] == int(action == 0)
            assert (row["read_" + prefix + "_ns"] > 0) == (action == 0)
            assert (row["close_" + prefix + "_ns"] > 0) == (action == 0)
        assert row["release_observed_ns"] > 0
        row.update({"run_" + k: v for k, v in totals.items()})
        rows.append(row)
    assert len(rows) == 32
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS + ["run_" + k for k in TOTALS], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(FIELDS)+len(TOTALS)} columns, {args.csv.stat().st_size} bytes")
    print(f"Parsing view removed {repairs} exact clock diagnostic; raw unchanged.")


if __name__ == "__main__":
    main()
