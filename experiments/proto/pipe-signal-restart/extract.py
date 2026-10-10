#!/usr/bin/env python3
"""Extract case rows and observed run totals from unchanged KVM raw output."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = "index creator_view restart reader_view changed_view new_view first_entries after_signal_entries after_signal_waiters after_signal_registered interrupted_waits kernel_interrupt_rc user_eintr signal_count early_data_returned quiet_ns signal_to_handler_ns signal_to_interrupt_ns signal_to_rewait_ns data_entries eof_entries payload_bytes payload_bad write_to_read_ns close_to_eof_ns child_status eof_rc".split()
TOTALS = "created freed live wrong_layout reads writes sleeping_reads entries interrupted_waits".split()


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
    assert "PX1_CLIENT cases=24 status=pass" in raw and "PX1_EXIT=0" in raw
    assert not any(w in raw for w in ("PX1_FAIL", "WARNING:", "Oops:", "kernel BUG"))
    summary = [line.split("PX1_RESULT ", 1)[1] for line in raw.splitlines() if "PX1_RESULT " in line]
    assert len(summary) == 1
    totals = fields(summary[0], TOTALS)
    assert totals == dict(zip(TOTALS, (48, 48, 0, 0, 72, 48, 48, 96, 24)))
    rows = []
    for line in raw.splitlines():
        if "PX1_ROW " not in line:
            continue
        row = fields(line.split("PX1_ROW ", 1)[1], FIELDS)
        assert row["index"] == len(rows)
        assert row["creator_view"] == len(rows) // 12 + 1 and row["restart"] == (len(rows) // 6) % 2
        assert row["reader_view"] == row["creator_view"]
        assert row["changed_view"] == row["new_view"] == 3 - row["creator_view"]
        assert row["first_entries"] == row["interrupted_waits"] == row["signal_count"] == 1
        assert row["after_signal_entries"] == 1 + row["restart"]
        assert row["after_signal_waiters"] == row["after_signal_registered"] == row["restart"]
        assert row["user_eintr"] == 1 - row["restart"] and row["kernel_interrupt_rc"] == -512
        assert row["data_entries"] == 2 and row["eof_entries"] == 3 and row["payload_bytes"] == 32
        assert not any(row[k] for k in ("early_data_returned", "payload_bad", "child_status", "eof_rc"))
        row.update({"run_" + k: v for k, v in totals.items()})
        rows.append(row)
    assert len(rows) == 24
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS + ["run_" + k for k in TOTALS], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(FIELDS)+len(TOTALS)} columns, {args.csv.stat().st_size} bytes")


if __name__ == "__main__":
    main()
