#!/usr/bin/env python3
"""Extract native queued-file ownership across Unix datagram read shutdown."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = "index first_view second_view task_view shutdown action before_poll shutdown_ns after_shutdown_first_readers after_shutdown_second_readers after_shutdown_poll hold_ns held_first_readers held_second_readers held_first_entries held_second_entries action_ns received_bytes msg_flags truncated installed_count first_fd second_fd first_flags second_flags installed_first_view installed_second_view after_action_poll empty_bytes empty_errno after_action_first_readers after_action_second_readers data_first_bytes data_second_bytes data_first_bad data_second_bad read_first_ns read_second_ns close_first_ns close_second_ns final_first_readers final_second_readers final_first_entries final_second_entries".split()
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
    assert totals == dict(zip(TOTALS, (72, 72, 0, 0, 24, 24, 0, 24, 0, 72, 0)))
    # This observed input-device message split row 4 inside before_poll.
    # Rejoin existing fragments only in a parsing view; preserve raw bytes.
    pattern = r"\[\s*\d+\.\d+\] input: ImExPS/2 Generic Explorer Mouse as /devices/platform/i8042/serio1/input/input3\r?\n"
    view, repairs = re.subn(pattern, "", raw)
    assert repairs <= 1
    rows = []
    for line in view.splitlines():
        if "PX1_ROW " not in line:
            continue
        row = fields(line.split("PX1_ROW ", 1)[1], FIELDS)
        index = len(rows)
        assert row["index"] == index and row["first_view"] == index // 18 + 1
        assert row["second_view"] == row["task_view"] == 3 - row["first_view"]
        shut, action = (index // 9) % 2, (index // 3) % 3
        assert row["shutdown"] == shut and row["action"] == action
        install = action == 0
        assert row["before_poll"] & 1 and row["after_shutdown_poll"] & 1
        assert (row["shutdown_ns"] > 0) == bool(shut)
        assert row["hold_ns"] > 0 and row["action_ns"] > 0
        assert row["received_bytes"] == (1 if action < 2 else -1)
        assert row["truncated"] == int(action == 1)
        assert row["msg_flags"] == ((1 << 30) | (8 if action == 1 else 0) if action < 2 else 0)
        assert row["installed_count"] == (2 if install else 0)
        assert row["empty_bytes"] == (-1 if action < 2 else -2)
        assert row["empty_errno"] == (11 if action < 2 else 0)
        assert row["after_action_poll"] == (shut if action < 2 else 0)
        for prefix in ("first", "second"):
            assert row["after_shutdown_" + prefix + "_readers"] == row["held_" + prefix + "_readers"] == 1
            assert row["held_" + prefix + "_entries"] == 0
            assert row[prefix + "_flags"] == (1 if install else -1)
            assert (row[prefix + "_fd"] >= 0) if install else row[prefix + "_fd"] == -1
            assert row["installed_" + prefix + "_view"] == (row[prefix + "_view"] if install else 0)
            assert row["after_action_" + prefix + "_readers"] == int(install)
            assert row["data_" + prefix + "_bytes"] == (32 if install else 0)
            assert row["data_" + prefix + "_bad"] == row["final_" + prefix + "_readers"] == 0
            assert row["final_" + prefix + "_entries"] == int(install)
            assert (row["read_" + prefix + "_ns"] > 0) == install
            assert (row["close_" + prefix + "_ns"] > 0) == install
        row.update({"run_" + k: v for k, v in totals.items()})
        rows.append(row)
    assert len(rows) == 36
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS + ["run_" + k for k in TOTALS], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(FIELDS)+len(TOTALS)} columns, {args.csv.stat().st_size} bytes")
    print(f"Parsing view removed {repairs} exact input-device message; raw unchanged.")


if __name__ == "__main__":
    main()
