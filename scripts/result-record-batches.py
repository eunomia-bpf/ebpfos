#!/usr/bin/env python3
"""Publish result records in small batches; repository rules are in AGENTS.md.

This is data/report orchestration. It never follows raw symlinks, inspects WK
raw data, or copies canonical inputs. Cleanup is a separate command.
"""

import argparse
import concurrent.futures
import datetime as dt
import importlib.util
import json
import os
from pathlib import Path
import shutil
import stat as file_modes
import subprocess
import tarfile
import time

SPEC = importlib.util.spec_from_file_location("records", Path(__file__).with_name("results-records.py"))
records = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(records)
ROOT = records.ROOT


def git(arguments):
    for attempt in range(12):
        while (ROOT / ".git/index.lock").exists():
            time.sleep(1)
        result = subprocess.run(["git", *arguments], cwd=ROOT, capture_output=True, text=True)
        if not result.returncode:
            return result.stdout.strip()
        if any(message in result.stderr for message in ("index.lock", "cannot lock ref", "failed to push",
                                                        "remote: error: unable to write file")):
            print("Git retry:", arguments[0], result.stderr[:200], flush=True)
            time.sleep(1)
            continue
        raise RuntimeError(result.stdout + result.stderr)
    raise RuntimeError("Git operation still failing after retries: " + arguments[0])


def inventory_paths():
    return ["docs/history/data/INDEX.md", "docs/history/data/inventory.csv",
            *[path.relative_to(ROOT).as_posix() for path in records.DATA.glob("inventory-[0-9][0-9][0-9].csv")]]


def publish(paths, message):
    paths = list(dict.fromkeys(paths))
    git(["status", "--short"])
    git(["add", "--", *paths])
    text_paths = [path for path in paths if not path.endswith(".csv")]
    if text_paths:
        git(["diff", "--cached", "--check", "--", *text_paths])
    git(["commit", "--only", *paths, "-m", message])
    commit = git(["rev-parse", "HEAD"])
    git(["push", "origin", "main"])
    git(["merge-base", "--is-ancestor", commit, "origin/main"])
    print("Pushed", commit[:8], message, flush=True)
    return commit


def preview_path(name):
    return Path("/tmp") / ("ebpfos-da-" + name + ".json")


def inspect_one(row):
    name = row["run"]
    preview = preview_path(name)
    raw = ROOT / "results" / name
    if row["lane"] == "WK" or name.startswith(".wk"):
        reason = "WK raw excluded from inspection and cleanup; use its committed lane report"
    elif not raw.exists() and not raw.is_symlink():
        reason = "raw absent at inspection; no output reconstructed"
    else:
        if preview.exists():
            try:
                cached = json.loads(preview.read_text())
                if cached.get("inspection_version", 1) >= 9 and cached.get("table_format_revision", 0) >= 2:
                    return
            except json.JSONDecodeError:
                pass
        try:
            records.inspect([name])
            return
        except (OSError, EOFError, ValueError, tarfile.TarError) as error:
            reason = "inspection stopped: " + repr(error)
            print(name, reason, flush=True)
    preview.write_text(json.dumps({"run": name, "members": [],
                                   "observations": [[name, "inspection_scope", reason]]}))


def recover_unpublished_records():
    # A reader restart once left index references ahead of their record files.
    # Recover those explicit paths before publishing another index update.
    committed = set(git(["ls-tree", "-r", "--name-only", "HEAD"]).splitlines())
    pending = []
    for row in records.read_inventory():
        if not row["analysis"]:
            continue
        for path in [row["analysis"].split(";")[0], *row["extract"].split(";")]:
            if path and path not in committed and (ROOT / path).exists():
                pending.append(path)
    for start in range(0, len(pending), 100):
        publish(pending[start:start+100], "docs(data): publish record files retained across reader restart")


def record(batch_size, jobs, cleanup_after_batch=False):
    recover_unpublished_records()
    pending = [row for row in records.read_inventory() if not row["analysis"]]
    for start in range(0, len(pending), batch_size):
        batch = pending[start:start+batch_size]
        with concurrent.futures.ProcessPoolExecutor(max_workers=jobs) as pool:
            list(pool.map(inspect_one, batch))
        records.analyze([row["run"] for row in batch])
        paths = Path("/tmp/ebpfos-da-created-paths.txt").read_text().splitlines()
        publish(paths + inventory_paths(), f"docs(data): record {len(batch)} retained runs through {batch[-1]['date'][:10]}")
        for row in batch:
            preview_path(row["run"]).unlink(missing_ok=True)
        print("Recorded", start + len(batch), "/", len(pending), flush=True)
        if cleanup_after_batch:
            cleanup(streamed_only=True)
        if Path("/tmp/ebpfos-da-stop-after-batch").exists():
            print("Stopped after pushed batch for reader update", flush=True)
            return


def refresh(batch_size, jobs, cleanup_after_batch=False):
    pending = [row for row in records.read_inventory()
               if row["analysis"]
               and row["lane"] != "WK" and not row["run"].startswith(".wk")
               and "M2 reviewed" not in row["raw_status"]
               and not row["raw_status"].startswith(("deleted", "missing"))
               and (ROOT / "results" / row["run"]).exists()
               and not (ROOT / "results" / row["run"]).is_symlink()
               and ("Reader inspection version: 9." not in (ROOT / row["analysis"]).read_text()
                    or ("further review" in row["raw_status"]
                        and "Table format revision: 2." not in (ROOT / row["analysis"]).read_text())
                    or (row["lane"] == "SC"
                        and "Key-data format revision: 2." not in (ROOT / row["analysis"]).read_text()
                        and sum((ROOT / path).stat().st_size for path in row["extract"].split(";") if path and (ROOT / path).exists()) > 20_000_000))]
    for start in range(0, len(pending), batch_size):
        batch = pending[start:start+batch_size]
        with concurrent.futures.ProcessPoolExecutor(max_workers=jobs) as pool:
            list(pool.map(inspect_one, batch))
        records.analyze([row["run"] for row in batch], refresh=True)
        paths = Path("/tmp/ebpfos-da-created-paths.txt").read_text().splitlines()
        publish(paths + inventory_paths(), f"docs(data): reread {len(batch)} retained runs after reader correction")
        for row in batch:
            preview_path(row["run"]).unlink(missing_ok=True)
        print("Refreshed", start + len(batch), "/", len(pending), flush=True)
        if cleanup_after_batch:
            cleanup(streamed_only=True)


def cleanup(streamed_only=False):
    rows = records.read_inventory()
    published = git(["rev-parse", "origin/main"])
    changes = 0
    freed = 0
    removed = {}
    def save_removed(message):
        latest = records.read_inventory()
        records.write([removed.get(row["run"], row) for row in latest])
        publish(inventory_paths(), message)
        removed.clear()
    for row in rows:
        name = row["run"]
        if row["lane"] == "WK" or name.startswith(".wk") or not row["analysis"] or not row["extract"]:
            continue
        if row["raw_status"].startswith(("deleted", "missing")) or "further review" in row["raw_status"]:
            continue
        if streamed_only and "Reader inspection version: 9." not in (ROOT / row["analysis"]).read_text():
            continue
        raw = ROOT / "results" / name
        if raw.is_symlink() or not raw.exists():
            continue
        directory = raw.is_dir()
        if not directory and (not name.endswith((".tar.gz", ".tar.xz", ".log", ".json", ".csv", ".tsv", ".txt", ".log.gz", ".csv.gz", ".tsv.gz", ".txt.gz")) or not raw.is_file()):
            continue
        stat = raw.stat()
        age_date = row.get("newest_raw_utc") or row["mtime_utc"]
        age = time.time() - dt.datetime.fromisoformat(age_date).timestamp()
        if age < 86400:
            continue
        if directory:
            allocated = stat.st_blocks * 512
            newest = stat.st_mtime
            shared_file = False
            for folder, directories, files in os.walk(raw, followlinks=False):
                for item in [*directories, *files]:
                    item_path = Path(folder) / item
                    item_stat = item_path.lstat()
                    allocated += item_stat.st_blocks * 512
                    newest = max(newest, item_stat.st_mtime)
                    if not file_modes.S_ISDIR(item_stat.st_mode) and item_stat.st_nlink != 1:
                        shared_file = True
                directories[:] = [item for item in directories if not (Path(folder) / item).is_symlink()]
            if time.time() - newest < 86400 or shared_file or allocated != int(row["allocated_bytes"]):
                continue
        elif stat.st_size != int(row["bytes"]) or stat.st_nlink != 1:
            continue
        observed_mtime = dt.datetime.fromisoformat(row["mtime_utc"]).timestamp()
        if abs(stat.st_mtime - observed_mtime) > 0.001:
            continue
        paths = [row["analysis"].split(";")[0], *row["extract"].split(";")]
        # Both committed/pushed and unchanged on disk; staged changes count.
        committed = set(git(["ls-tree", "-r", "--name-only", published, "--", *paths]).splitlines())
        if set(paths) != committed:
            continue
        if subprocess.run(["git", "diff", "--quiet", published, "--", *paths], cwd=ROOT).returncode:
            continue
        in_use = False
        for command in Path("/proc").glob("[0-9]*/cmdline"):
            try:
                text = command.read_bytes().decode(errors="replace")
            except OSError:
                continue
            if str(raw) in text or "results/" + name in text:
                in_use = True
                break
        if in_use:
            continue
        if directory:
            shutil.rmtree(raw)
        else:
            raw.unlink()
        row["freed_bytes"] = row["allocated_bytes"]
        row["raw_status"] = "deleted after analysis/extract push " + published[:8]
        removed[name] = row
        freed += int(row["allocated_bytes"])
        changes += 1
        if changes % 20 == 0:
            save_removed("docs(data): record cleanup of 20 published raw entries")
    if changes % 20:
        save_removed(f"docs(data): record cleanup of {changes % 20} published raw entries")
    print("Freed", freed, "allocated bytes from", changes, "raw entries", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["record", "refresh", "cleanup"])
    parser.add_argument("--batch-size", type=int, default=40)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--streamed-only", action="store_true")
    parser.add_argument("--cleanup-after-batch", action="store_true")
    args = parser.parse_args()
    if args.command == "record":
        record(args.batch_size, args.jobs, args.cleanup_after_batch)
    elif args.command == "refresh":
        refresh(args.batch_size, args.jobs, args.cleanup_after_batch)
    else:
        cleanup(streamed_only=args.streamed_only)
