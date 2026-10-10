#!/usr/bin/env python3
"""Inventory retained experiment data without following links or copying inputs.

This is report orchestration, not part of the compiler. Review and publication
of analyses, and removal of raw data, remain separate operations.
"""

import argparse
import collections
import contextlib
import csv
import datetime as dt
import gzip
import os
import io
import json
import math
from pathlib import Path
import re
import subprocess
import struct
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/history/data"
FIELDS = ["run", "bytes", "allocated_bytes", "date", "date_source", "lane",
          "analysis", "extract", "raw_status", "references", "mtime_utc",
          "freed_bytes", "newest_raw_utc"]


def read_inventory():
    rows = []
    paths = [DATA / "inventory.csv", *sorted(DATA.glob("inventory-[0-9][0-9][0-9].csv"))]
    for path in paths:
        if path.exists():
            with path.open(newline="") as source:
                rows.extend(csv.DictReader(source))
    return rows


def named_header(cells):
    known = {"function", "name", "symbol", "root", "status", "verdict", "result", "admitted", "cause",
             "failure", "kind", "category", "opcode", "idiom", "reason", "pass", "fail", "index", "id",
             "variant", "mode", "case", "phase", "count", "value", "type", "field", "offset", "size",
             "bytes", "time", "elapsed", "duration", "component", "path", "source", "operation", "seq",
             "cpu", "event", "number", "module", "site", "caller", "callee", "experiment", "metric", "observed_group", "first_missing_extern",
             "item", "target", "table", "object", "import", "link_unit", "pattern", "semantic_class",
             "form_id", "form_sha256", "object_type", "type_version", "entry", "program", "test", "recipe_id", "service", "struct", "llvm_type", "unit", "get", "consumer", "global", "section", "class", "command", "stop_reason", "guest_loader_status", "unmapped_import", "owner", "origin_callee"}
    if not cells or not all(cells) or len(set(cells)) != len(cells):
        return False
    identifiers = all(re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", h) for h in cells)
    return identifiers and cells[0].lower() in known


def utc(timestamp):
    return dt.datetime.fromtimestamp(timestamp, dt.timezone.utc).isoformat()


def run_date(name, timestamp):
    match = re.search(r"(?<!\d)(20\d{2})-?([01]\d)-?([0-3]\d)(?:T(\d{6})Z)?", name)
    if match:
        year, month, day, time = match.groups()
        return f"{year}-{month}-{day}" + (f"T{time[:2]}:{time[2:4]}:{time[4:]}Z" if time else ""), "name"
    return utc(timestamp), "raw mtime (run date unknown)"


def references():
    result = subprocess.run(["git", "grep", "-n", "-I", "results/", "HEAD", "--", "*.md"],
                            cwd=ROOT, capture_output=True, text=True)
    found = {}
    for line in result.stdout.splitlines():
        parts = line.split(":", 3)
        if len(parts) != 4 or parts[1].startswith("docs/history/data/"):
            continue
        document = parts[1]
        for name in re.findall(r"results/([^/\s`\"'<>),;]+)", parts[3]):
            found.setdefault(name.rstrip("."), set()).add(document)
    return found


def inventory():
    DATA.mkdir(parents=True, exist_ok=True)
    previous = {}
    previous = {row["run"]: row for row in read_inventory()}
    paths = sorted((ROOT / "results").iterdir())
    present = {path.name for path in paths}
    for name, row in previous.items():
        if name not in present and not row["raw_status"].startswith("deleted"):
            row["raw_status"] = "missing since prior inventory (removed outside DA)"
    # du does not follow symlinks. A WK writer can remove intermediates during
    # this read; its changing size is an observation, not a completed-run size.
    sizes = subprocess.run(["du", "-s", "-B1", "--", *map(str, paths)],
                           capture_output=True, text=True)
    allocated = {}
    for line in sizes.stdout.splitlines():
        size, name = line.split("\t", 1)
        allocated[Path(name).name] = int(size)
    if sizes.stderr:
        print(sizes.stderr, end="")
    refs = references()
    for path in paths:
        try:
            stat = path.lstat()
        except FileNotFoundError:
            prior = previous.get(path.name)
            if prior is not None and not prior["raw_status"].startswith("deleted"):
                prior["raw_status"] = "missing since prior inventory (removed outside DA)"
            print(f"{path.name}: removed during inventory; prior record retained if available")
            continue
        date, source = run_date(path.name, stat.st_mtime)
        base = re.sub(r"\.tar\.(?:gz|xz)$", "", path.name)
        documents = sorted(refs.get(path.name, set()) | refs.get(base, set()))
        lane = path.name.split("-")[0].upper()
        status = ("retained WK (excluded from cleanup)" if lane == "WK" or path.name.startswith(".wk")
                  else "dangling link" if path.is_symlink() and not path.exists()
                  else "retained link (target not inventoried)" if path.is_symlink()
                  else "retained archive" if path.name.endswith((".tar.gz", ".tar.xz"))
                  else "retained directory" if path.is_dir() else "retained file")
        row = dict(zip(FIELDS, [path.name, str(stat.st_size) if not path.is_dir() or path.is_symlink() else "",
                               str(allocated.get(path.name, 0)), date, source, lane, "", "", status,
                               ";".join(documents), utc(stat.st_mtime), "0"]))
        if path.name in previous:
            for key in ("analysis", "extract", "freed_bytes", "newest_raw_utc"):
                row[key] = previous[path.name].get(key, "")
            prior_status = previous[path.name]["raw_status"]
            if row["analysis"] and prior_status.startswith(status):
                row["raw_status"] = prior_status
            elif row["analysis"] and "further review" in prior_status:
                row["raw_status"] += " (further review retained)"
        previous[path.name] = row
    write(previous.values())


def write(rows):
    rows = sorted(rows, key=lambda row: (row["date"], row["run"]))
    # Inventory is data too: keep every CSV page below 1 MB.
    page_paths = []
    freed = sum(int(row["freed_bytes"] or 0) for row in rows)
    retained = sum(int(row["allocated_bytes"] or 0) for row in rows if not row["raw_status"].startswith(("deleted", "missing")))
    page = io.StringIO()
    writer = csv.DictWriter(page, FIELDS, lineterminator="\n")
    writer.writeheader()
    page_bytes = len(page.getvalue().encode())
    def save_page():
        path = DATA / ("inventory.csv" if not page_paths else f"inventory-{len(page_paths)+1:03d}.csv")
        # Readers share this checkout; never expose a partially rewritten page.
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=DATA,
                                         prefix=f".{path.name}.", delete=False) as output:
            temporary = Path(output.name)
            try:
                output.write(page.getvalue())
                output.flush()
                temporary.chmod(path.stat().st_mode & 0o777 if path.exists() else 0o644)
                os.replace(temporary, path)
            finally:
                temporary.unlink(missing_ok=True)
        page_paths.append(path)
    for row in rows:
        row["analysis"] = row["analysis"].split(";")[0]
        cell = io.StringIO()
        csv.DictWriter(cell, FIELDS, lineterminator="\n").writerow(row)
        encoded = cell.getvalue()
        if page_bytes + len(encoded.encode()) > 950_000:
            save_page()
            page = io.StringIO()
            writer = csv.DictWriter(page, FIELDS, lineterminator="\n")
            writer.writeheader()
            page_bytes = len(page.getvalue().encode())
        writer.writerow(row)
        page_bytes += len(encoded.encode())
    save_page()
    for path in DATA.glob("inventory-[0-9][0-9][0-9].csv"):
        if path not in page_paths:
            path.unlink()
    lines = ["# Retained result records", "",
             f"Inventory updated {utc(dt.datetime.now(dt.timezone.utc).timestamp())}. {len(rows)} entries.", "",
             f"Recorded retained storage: {retained:,} allocated bytes ({retained / 2**30:.3f} GiB). "
             f"Raw storage freed and recorded in this inventory: {freed:,} allocated bytes ({freed / 2**30:.3f} GiB).", "",
             "Coverage and remaining evidence limits: [review](REVIEW.md), [totals](review.csv).", "",
             "One row per top-level results/ entry, oldest named run first. Dates come from names; "
             "mtime is used only when a name has no date. Archive mtime can be the compression date. "
             "Sizes use allocated bytes without following links; live sizes can change. "
             "The CSV also retains file bytes, mtime and committed reference candidates. "
             "A reference candidate is not yet a reviewed analysis. Blank analysis/extract cells mean pending review. "
             "WK data and link targets are excluded from cleanup. Raw younger than 24 hours is retained. "
             "Deleted rows remain in the inventory. CSV pages: " + ", ".join(f"[{p.name}]({p.name})" for p in page_paths) + ".", "",
             "| Run | Allocated bytes | Date | Lane / experiment | Analysis | CSV extract | Raw status |",
             "|---|---:|---|---|---|---|---|"]
    for row in rows:
        def links(value):
            return ", ".join(f"[{Path(p).name}](../../../{p})" for p in value.split(";") if p)
        lines.append(f"| {row['run']} | {int(row['allocated_bytes']):,} | {row['date']} | "
                     f"{row['lane']}: {row['run'].split('.tar.')[0]} | {links(row['analysis'])} | "
                     f"{links(row['extract'])} | {row['raw_status']} |")
    (DATA / "INDEX.md").write_text("\n".join(lines) + "\n")


def inspect(names):
    """Stream archive members; write a bounded diagnostic preview outside Git.

    No archive member is installed on disk. Large compiler inputs and images
    are skipped. The preview is for review, not automatically an analysis.
    """
    for name in names:
        path = ROOT / "results" / name
        members = []
        observations = []
        elf_headers = collections.Counter()
        newest = 0
        if path.is_symlink():
            observations.append((name, "link_target", os.readlink(path)))
        else:
            def read_member(member_name, size, source):
                members.append((member_name, size))
                base = Path(member_name).name.lower()
                if base.startswith("guest-logs") and base.endswith((".tar.gz", ".tar.xz")):
                    with source() as raw_stream, tarfile.open(fileobj=raw_stream, mode="r|*") as guest_logs:
                        for guest_member in guest_logs:
                            if guest_member.isfile():
                                read_member(member_name + ":" + guest_member.name,
                                            guest_member.size, lambda: guest_logs.extractfile(guest_member))
                    return
                if base.endswith((".o", ".elf", ".so")):
                    with source() as stream:
                        header = stream.read(20)
                    if len(header) == 20 and header[:4] == b"\x7fELF" and header[5] in (1, 2):
                        endian = "<" if header[5] == 1 else ">"
                        elf_type, machine = struct.unpack(endian + "HH", header[16:20])
                        elf_headers[f"class_{header[4]}_machine_{machine}_type_{elf_type}"] += 1
                    return
                compressed = base.endswith(".gz")
                if compressed:
                    base = base[:-3]
                # WK stage logs use logs/types.gz or <function-id>/types.gz,
                # without an inner .log suffix.
                # Keep their command/exit record and root compiler diagnostic.
                parent = Path(member_name).parent.name
                numeric_stage_log = parent.isdecimal() and base in {
                    "assembly-requirements", "assembly", "codegen", "driver",
                    "idioms", "load-codegen", "optimize", "types",
                }
                if compressed and "." not in base and (parent == "logs" or numeric_stage_log):
                    base += ".log"
                if not base.endswith((".txt", ".log", ".json", ".csv", ".tsv", ".md", ".jsonl")):
                    return
                if any(part in {"build", "node_modules", ".git", "include", "src", "source", "pinned-source", "pyelftools"}
                       for part in Path(member_name).parts[:-1]):
                    return
                if base.endswith((".csv", ".tsv")):
                    # Read complete tables, retaining counts and outcome columns
                    # rather than large instruction/address inventories.
                    with contextlib.ExitStack() as stack:
                        raw_stream = stack.enter_context(source())
                        stream = stack.enter_context(gzip.GzipFile(fileobj=raw_stream)) if compressed else raw_stream
                        reader = csv.reader((line.decode("utf-8", errors="replace") for line in stream),
                                            delimiter="\t" if base.endswith(".tsv") else ",")
                        first = next(reader, [])
                        preface = []
                        if base in {"section-features.tsv", "feature-bits.tsv"}:
                            while first and first[0].startswith("#"):
                                preface.append("\t".join(first))
                                first = next(reader, [])
                        has_header = named_header(first)
                        header = first if has_header else [f"column_{i+1}" for i in range(len(first))]
                        schema_known = has_header or not first
                        variable_width = False
                        schema_source = "named header" if has_header else "empty table" if not first else "unknown"
                        if not has_header and len(first) == 7 and first[0] in {"module_asm", "asm", "intrinsic"}:
                            header = ["kind", "asm_or_intrinsic_b64", "constraints_b64", "signature_b64", "function", "side_effect", "call_kind"]
                            schema_known = True
                            schema_source = "tools/componentizer/plan/x86_ir_pass.cpp: Inventory and whole_kernel/preflight.py"
                        elif (not has_header and len(first) == 8 and first[0].isdigit()
                              and first[1] in {"module_asm", "asm", "intrinsic"}):
                            header = ["form_index", "kind", "asm_or_intrinsic_b64", "constraints_b64", "signature_b64", "function", "side_effect", "call_kind"]
                            schema_known = True
                            schema_source = "tools/componentizer/whole_kernel/preflight.py: ready_forms indexed seven-cell inventory"
                        elif (not has_header and base == "counts.tsv" and len(first) == 2
                              and first[0] in {"pairs", "one_hop_matched_roots", "sites"}
                              and first[1].isdigit()):
                            header = ["metric", "count"]
                            schema_known = True
                            schema_source = "tools/componentizer/plan/import_layout_compare.py, import_second_hop_compare.py and module_machine_frontier.py: summary output"
                        elif (not has_header and base == "recursion.tsv" and len(first) in (2, 3)
                              and first[0].isdigit() and first[1].startswith("/")):
                            header = ["provider_expansion_depth", "source_file"] + (["added_functions"] if len(first) == 3 else [])
                            schema_known = True
                            schema_source = "df6925612 and a65311551:tools/componentizer/imports/trial.py recursion output (retired native-import route); optional third cell names added functions"
                        elif (not has_header and base == "route.tsv" and len(first) == 4
                              and first[0] in {"null_cmd_timer_expired", "none"}
                              and all(cell.isdigit() for cell in first[1:])):
                            header = ["timer_callback", "request_size_bytes", "timer_offset_bytes", "status_offset_bytes"]
                            schema_known = True
                            schema_source = "69661f1d0:tools/componentizer/context/build_route.py output and 072b381e:context/route_pass.cpp readRule (retired native block-completion route)"
                        elif (not has_header and base in {"route.tsv", "all-device-routes.tsv"}
                              and len(first) == 8
                              and all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", cell) for cell in first[:4])
                              and (first[4] == "none" or first[4].isdigit())
                              and all(cell.isdigit() for cell in first[5:7])
                              and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", first[7])):
                            header = ["callback", "driver_table", "probe_function", "remove_function", "features_offset_bytes_or_none", "device_private_offset_bytes", "owner_work_offset_bytes", "workqueue_symbol"]
                            schema_known = True
                            schema_source = "b13f89eea:tools/componentizer/context/build_vq_work.py direct-device output and 072b381e:context/device_work_route_pass.cpp readRules (retired native device-work route)"
                        elif (not has_header and base == "owner-bind.tsv" and len(first) == 3
                              and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", first[0])
                              and (first[1] == "direct" or first[1].isdigit())
                              and first[2].isdigit()):
                            header = ["callback", "queue_device_offset_bytes_or_direct", "device_private_offset_bytes"]
                            schema_known = True
                            schema_source = "b13f89eea:tools/componentizer/context/build_vq_work.py owner-bind output and 072b381e:context/vq_owner_bind_pass.cpp readRules (retired native owner-binding route)"
                        elif (not has_header and base == "route.tsv" and len(first) == 15
                              and all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", first[i]) for i in (0, 1, 3))
                              and all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", cell) for cell in first[2].split(","))
                              and all(cell.isdigit() for cell in first[4:]) and int(first[12]) > 0):
                            header = ["callback", "registration_function", "remove_functions", "element_type", "queue_device_offset_bytes", "device_private_offset_bytes", "queue_index_offset_bytes", "owner_array_offset_bytes", "element_size_bytes", "element_queue_offset_bytes", "element_napi_offset_bytes", "element_calls_offset_bytes_or_uint32_max", "queue_index_divisor", "queue_index_bias", "effect_flags"]
                            schema_known = True
                            schema_source = "12f7f42c9:tools/componentizer/context/build_vq_napi.py output and 072b381e:context/vq_napi_route_pass.cpp readRules (retired native NAPI route)"
                        elif (not has_header and re.fullmatch(r"[0-9]+\.tsv", base)
                              and len(first) == 3 and all(cell.isdigit() for cell in first)
                              and any(part.startswith("field-") or part.endswith("-field-load") or part in {"load-before", "load-after"}
                                      for part in Path(member_name).parts[:-1])):
                            header = ["btf_id", "offset_bytes", "size_bytes"]
                            schema_known = True
                            schema_source = "072b381e:tools/componentizer/imports/cut_authority.cpp: emit_fields per-program field declaration output (retired route)"
                        elif (not has_header and base in {"field-declaration.tsv", "wrong-declaration.tsv"}
                              and len(first) == 3 and all(cell.isdigit() for cell in first)):
                            header = ["btf_id", "offset_bytes", "size_bytes"]
                            schema_known = True
                            schema_source = "072b381e:experiments/u-imports/raw_field_load.c: read_declarations (retired native-field load-only probe)"
                        elif not has_header and first and first[0] == "PPLAN":
                            header = ["marker", "record_kind", "module", "subject"]
                            schema_known = True
                            variable_width = True
                            schema_source = "tools/componentizer/plan/inventory_pass.cpp: PPLAN output records; trailing fields depend on record_kind"
                        elif (not has_header and base in {"section-features.tsv", "feature-bits.tsv"}
                              and len(first) == 3 and first[0].isdigit() and first[1] in {"0", "1"}):
                            header = ["feature_bit", "present", "source_name"]
                            schema_known = True
                            schema_source = "tools/componentizer/sections/capture-features.sh and pass.cpp: cpuFeatures; third cell is archived source/name annotation"
                        elif not has_header and first and first[0] == "E2IR":
                            header = ["marker", "record_kind", "module", "function"]
                            schema_known = True
                            variable_width = True
                            schema_source = "tools/ownership/ir_pass.cpp and scale_report.py: read_raw"
                        elif (not has_header and base == "native-identities.tsv" and len(first) == 2
                              and re.fullmatch(r"[0-9a-fA-F]+", first[1])):
                            header = ["symbol", "native_address_hex"]
                            schema_known = True
                            schema_source = "072b381e:tools/componentizer/indirect/native_identity.cpp output loop (retired native route)"
                        elif (not has_header and base == "native-addresses.tsv" and len(first) == 2
                              and re.fullmatch(r"[0-9a-fA-F]+", first[1])):
                            header = ["symbol", "native_address_hex"]
                            schema_known = True
                            schema_source = "072b381e:tools/componentizer/indirect/native_identity.cpp input address reader (retired native route)"
                        elif (not has_header and base in {"koperation-ids.tsv", "image-btf-ids.tsv", "image-btf-ids-helper.tsv"} and len(first) == 2
                              and re.fullmatch(r"[0-9]+", first[1])):
                            header = ["operation", "btf_id"]
                            schema_known = True
                            schema_source = ("072b381e" if base == "koperation-ids.tsv" else "12f7f42c9") + ":tools/componentizer/plan/koperation_image_ids.sh printf output (historical operation descriptors)"
                        if not has_header and first:
                            import itertools
                            reader = itertools.chain([first], reader)
                        counters = {h: collections.Counter() for h in header
                                    if h and re.search(r"status|verdict|result|cause|kind|category|opcode|idiom|reason|pass|fail|admit|stage|mismatch|differences", h, re.I)}
                        selected = [h for h in header if h and re.fullmatch(
                            r"id|function|name|symbol|root|entry|index|status|verdict|result|admitted|cause|failure|first_failure|first_failure_stage|stage|reason|errno|lowering_status|compiler_emitted", h, re.I)]
                        outcomes = []
                        small_rows = []
                        numeric = {}
                        numeric_fields = [(i, h) for i, h in enumerate(header)
                                          if re.search(r"time|ticks|cycles|insns|count|calls|bytes|elapsed|duration|_ns|_us|_ms", h, re.I)]
                        counter_fields = [(header.index(h), h, c) for h, c in counters.items()]
                        selected_fields = [(header.index(h), h) for h in selected]
                        keep_outcomes = len(selected) >= 2 and any(re.search(
                            r"status|verdict|result|admitted|cause|failure|stage|reason|errno|compiler_emitted", h, re.I) for h in selected)
                        count = 0
                        malformed = 0
                        for cells in reader:
                            if not cells:
                                continue
                            count += 1
                            malformed += int(len(cells) < 3 if variable_width else len(cells) != len(header))
                            if count <= 1000:
                                small_rows.append(cells)
                            for i, h in numeric_fields:
                                value = cells[i] if i < len(cells) else None
                                try:
                                    number = float(value)
                                except (TypeError, ValueError):
                                    continue
                                if math.isfinite(number):
                                    item = numeric.setdefault(h, {"count": 0, "min": number, "max": number, "sum": 0})
                                    item["count"] += 1
                                    item["min"] = min(item["min"], number)
                                    item["max"] = max(item["max"], number)
                                    item["sum"] += number
                            for i, h, counter in counter_fields:
                                value = cells[i] if i < len(cells) else ""
                                if len(value) < 200 and (value in counter or len(counter) < 200):
                                    counter[value] += 1
                                else:
                                    counter["[other values]"] += 1
                            if keep_outcomes:
                                outcomes.append({h: cells[i] if i < len(cells) else None for i, h in selected_fields})
                    summary = {"rows": count, "columns": header, "malformed_rows": malformed,
                               "header_recognized": has_header, "preface": preface,
                               "schema_known": schema_known, "schema_source": schema_source,
                               "counts": {h: dict(c) for h, c in counters.items()}, "outcomes": outcomes,
                               "numeric": numeric, "small_rows": small_rows if count <= 1000 else []}
                    observations.append((member_name, "table_summary", json.dumps(summary)))
                    return
                if base.endswith((".log", ".txt")):
                    selected = {}
                    with source() as raw_stream:
                        stream = gzip.GzipFile(fileobj=raw_stream) if compressed else raw_stream
                        try:
                            for number, raw_line in enumerate(stream, 1):
                                if SKIP_LOG_BYTES.match(raw_line.lstrip()):
                                    continue
                                if b"\0" in raw_line:
                                    continue
                                line = ANSI.sub("", raw_line.decode("utf-8", errors="replace")).strip()
                                if key_log_line(member_name, line, base):
                                    if len(line.encode()) > 16000:
                                        observations.append((member_name, "large_text_not_read", "oversized single log line"))
                                    else:
                                        if line in selected:
                                            selected[line][1] = number
                                            selected[line][2] += 1
                                        else:
                                            selected[line] = [number, number, 1]
                        finally:
                            if compressed:
                                stream.close()
                    observations.append((member_name, "log_key_counts", json.dumps(
                        [[first, last, count, line] for line, (first, last, count) in selected.items()])))
                    return
                text_limit = 128_000_000 if base.endswith(".json") else 2_000_000
                if size > text_limit and not compressed:
                    observations.append((member_name, "large_text_not_read", str(size)))
                    return
                if compressed:
                    with gzip.GzipFile(fileobj=source()) as decoded:
                        data = decoded.read(text_limit + 1)
                    if len(data) > text_limit:
                        observations.append((member_name, "large_text_not_read", f"decompressed text exceeds {text_limit} bytes"))
                        return
                else:
                    with source() as stream:
                        data = stream.read()
                if b"\0" in data:
                    return
                content = data.decode("utf-8", errors="replace")
                # Tables and JSON are parsed in later reviewed extraction;
                # preserve a preview with explicit head/tail boundaries here.
                structured_text = base.endswith((".json", ".jsonl", ".csv", ".tsv"))
                observations.append((member_name, "text", content if structured_text or base.endswith((".log", ".txt")) or len(content) <= 12000
                                     else content[:6000] + "\n[preview omits middle]\n" + content[-6000:]))
            if path.name.endswith((".tar.gz", ".tar.xz")):
                with tarfile.open(path, "r|*") as archive:
                    for member in archive:
                        if member.isfile():
                            newest = max(newest, member.mtime)
                            read_member(member.name, member.size, lambda: archive.extractfile(member))
            elif path.is_dir():
                for folder, directories, files in os.walk(path, followlinks=False):
                    directories[:] = [d for d in directories if not (Path(folder) / d).is_symlink()]
                    for filename in files:
                        item = Path(folder) / filename
                        if not item.is_symlink():
                            newest = max(newest, item.stat().st_mtime)
                            read_member(str(item.relative_to(ROOT / "results")), item.stat().st_size, lambda: item.open("rb"))
            else:
                newest = path.stat().st_mtime
                read_member(name, path.stat().st_size, lambda: path.open("rb"))
        output = Path("/tmp") / ("ebpfos-da-" + name.replace("/", "_") + ".json")
        if members:
            artifact_counts = {"regular_files": len(members), "member_bytes": sum(size for member, size in members),
                               "extensions": dict(collections.Counter(Path(member).suffix or "[no suffix]" for member, size in members)),
                               "elf_headers": dict(elf_headers)}
            observations.append((name + ":artifact-counts", "artifact_summary", json.dumps(artifact_counts)))
        output.write_text(json.dumps({"run": name, "inspection_version": 11, "table_format_revision": 2, "members": members, "observations": observations,
                                      "newest_member_mtime": newest, "raw_mtime": path.lstat().st_mtime}, indent=2))
        print(name, len(members), "members;", len(observations), "text observations;", output, flush=True)


ANSI = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|.)")
SKIP_LOG_BYTES = re.compile(rb"(?:\d+:\s*\([0-9a-fA-F]{2}\)|\d+;|[Rr]\d+(?:_[a-z]+)?=|;\s|%[^ ]+\s*=|define\s|declare\s|target (?:triple|datalayout)|@[^ ]+\s*=)")
IMPORTANT = re.compile(r"(?:\b(?:PASS|FAIL|RESULT|SUMMARY|ERROR|VERDICT)\b|_[A-Z]*(?:PASS|FAIL|RESULT)|"
                       r"\b(?:error|fatal|rejected|admitted|verified|processed|elapsed|duration|mismatch|"
                       r"divergence|timeout|panic|invalid|unbounded|unsupported|passed|failed|"
                       r"Cannot select|not allowed|not supported|combined stack|stack depth|stack limit|"
                       r"infinite loop|back-edge|out of bounds|too many|is ready)\b)", re.I)
SOURCE_DIRS = {"node_modules", ".git", "include", "src", "source", "pinned-source", "pyelftools", "Documentation"}


def key_log_line(member, line, base=None):
    # Instruction/register dumps are raw verifier logs, not a verdict table.
    if re.match(r"(?:\d+:\s*\([0-9a-fA-F]{2}\)|\d+;|[Rr]\d+(?:_[a-z]+)?=|;\s|%[^ ]+\s*=|define\s|declare\s|target (?:triple|datalayout)|@[^ ]+\s*=)", line):
        return False
    if "Command line:" in line or "Kernel command line:" in line:
        return False
    if line.startswith("{"):
        try:
            summary = json.loads(line)
        except json.JSONDecodeError:
            summary = None
        if isinstance(summary, dict) and any(key in summary for key in (
                "host_pairs", "paired_cases", "differences", "stock_admission_claim", "rc", "status")):
            return True
    if base is None:
        base = Path(member).name.lower().removesuffix(".gz")
    is_input = bool(re.search(r"command|identity|version|kernel-head", base))
    is_summary = bool(re.search(r"summary|result|verdict|exit.code|divergence", base))
    return bool(is_input or is_summary or IMPORTANT.search(line) or
                re.search(r"\bPX[0-9]+_[A-Z_]*(?:DEVICE|CASE|ROW|RESULT|IRQ)\b", line) or
                re.fullmatch(r"(?:Ran \d+ tests? in [\d.]+s|OK)", line) or
                re.search(r"(?:[A-Za-z]+Error|[A-Za-z]+Exception):|Segmentation fault|Bus error|Aborted \(core dumped\)", line) or
                re.search(r"!read_ok|\bexpected=|wasn't created|misaligned|prohibited|jump out of range|unknown (?:opcode|func)|stack of .*too deep", line) or
                re.search(r"Program arguments:|Linux version|clang version|qemu-system.*-enable-kvm", line) or
                re.match(r"(?:case|function|name|status|verdict|count|total|rows|calls|iterations|median|p99|elapsed|duration)=", line))


def analyze(names, refresh=False):
    """Record observed fields, tables and limitations; never infer PASS from exit.

    Reports with unread large text, truncated tables or no outcome remain
    retained. This command does not authorize or perform raw deletion.
    """
    rows = read_inventory()
    byname = {row["run"]: row for row in rows}
    document_cache = {}
    created = []
    for name in names:
        row = byname[name]
        if row["analysis"] and not refresh:
            continue
        old_extracts = [p for p in row["extract"].split(";") if p] if refresh else []
        supplements = [p for p in old_extracts
                      if (ROOT / p).parent.resolve() != DATA.resolve()
                      or p.endswith((".header-audit.csv", ".exceptions.csv", ".diagnostics.csv"))]
        if refresh:
            row["raw_status"] = row["raw_status"].replace(" (further review retained)", "")
        preview = Path("/tmp") / ("ebpfos-da-" + name + ".json")
        data = json.loads(preview.read_text())
        if data.get("newest_member_mtime"):
            row["newest_raw_utc"] = utc(data["newest_member_mtime"])
        if data.get("raw_mtime"):
            row["mtime_utc"] = utc(data["raw_mtime"])
        values = []
        findings = []
        inputs = []
        limitations = []
        structured = []
        outcome_count = 0
        for member, kind, content in data["observations"]:
            if any(part in SOURCE_DIRS for part in Path(member).parts[:-1]):
                continue
            base = Path(member).name.lower().removesuffix(".gz")
            if kind == "large_text_not_read":
                limitations.append(f"{member}: text exceeded the reader limit; its size is recorded in the CSV")
                values.append([member, 0, "limitation", "unread_bytes", content])
                continue
            if kind == "inspection_scope":
                values.append([member, 0, "scope", "inspection", content])
                inputs.append(f"Inspection scope: `{content}`.")
                continue
            if kind == "link_target":
                values.append([member, 0, "link", "target", content])
                inputs.append(f"Link target: `{content}` (target bytes were not followed).")
                continue
            if "[preview omits middle]" in content and base.endswith((".json", ".jsonl", ".csv", ".tsv")):
                limitations.append(f"{member}: structured text exceeds the preview; full table extraction pending")
                values.append([member, 0, "limitation", "table", "truncated preview; not a complete table"])
            elif kind not in {"log_key_lines", "log_key_counts"} and (base.endswith((".json", ".jsonl")) or kind in {"table_summary", "artifact_summary"}):
                try:
                    if base.endswith(".jsonl"):
                        try:
                            parsed = json.loads(content)
                        except json.JSONDecodeError:
                            parsed = {"source_lines": {str(number): json.loads(line)
                                      for number, line in enumerate(content.splitlines(), 1) if line.strip()}}
                    else:
                        parsed = json.loads(content)
                except json.JSONDecodeError:
                    limitations.append(f"{member}: JSON parsing failed; preserved diagnostic lines only")
                else:
                    start = len(values)
                    if kind == "table_summary" and parsed.get("malformed_rows", 0):
                        limitations.append(f"{member}: some rows disagree with the table header; the CSV records the extent")
                    if kind == "table_summary" and not parsed.get("schema_known", parsed.get("header_recognized", True)):
                        limitations.append(f"{member}: no unambiguous named header; cells retained by position, column meanings need review")
                    def flatten(value, key=""):
                        if isinstance(value, dict):
                            for k, v in value.items():
                                flatten(v, key + ("." if key else "") + str(k))
                        elif isinstance(value, list):
                            values.append([member, 0, "json", key + ".length", str(len(value))])
                            if key == "small_rows" and "asm_or_intrinsic_b64" in parsed.get("columns", []):
                                # These cells are compiler input assembly
                                # inventories, not verdicts or timings.
                                return
                            outcome_pattern = r"status|verdict|admit|mismatch|(?:^|_)(?:native|bpf)(?:_|$)|first_failure|expected|actual|differences|errno"
                            outcome_list = bool(re.search(outcome_pattern, key, re.I) or
                                                (value and isinstance(value[0], dict) and
                                                 any(re.search(outcome_pattern, k, re.I) for k in value[0])))
                            if len(value) > 100 and not outcome_list:
                                # Nested compiler input inventories can expand
                                # small JSONs into millions of repeated cells.
                                # Keep their size and categorical source facts.
                                counters = collections.defaultdict(collections.Counter)
                                def collect(item, field=""):
                                    if isinstance(item, dict):
                                        for name, cell in item.items():
                                            collect(cell, name)
                                    elif isinstance(item, list):
                                        for cell in item:
                                            collect(cell, field)
                                    elif (re.search(r"status|verdict|closed|unknown|reason|kind|category|failure|error", field, re.I)
                                          and isinstance(item, (str, bool, int))):
                                        counter = counters[field]
                                        label = json.dumps(item) if not isinstance(item, str) else item
                                        if len(label) > 200:
                                            label = "[long values]"
                                        counter[label if label in counter or len(counter) < 200 else "[other values]"] += 1
                                for item in value:
                                    collect(item)
                                for field, counter in counters.items():
                                    for label, count in counter.items():
                                        values.append([member, 0, "json", f"{key}.counts.{field}.{label}", str(count)])
                                return
                            for i, v in enumerate(value):
                                flatten(v, f"{key}[{i}]")
                        else:
                            text = json.dumps(value, ensure_ascii=False) if not isinstance(value, str) else value
                            if isinstance(value, str) and len(text) > 1000 and re.search(r"(?:log|stdout|stderr)$", key, re.I):
                                lines = [line.strip() for line in ANSI.sub("", text).splitlines() if key_log_line(member, line.strip())]
                                text = "\n".join(dict.fromkeys(lines[:4] + lines[-2:]))
                            if len(text.encode()) <= 16000:
                                values.append([member, 0, "json", key, text])
                                if (re.search(r"count|total|pass|fail|status|verdict|admit|elapsed|duration|mismatch|error|reason", key, re.I)
                                        and not (kind in {"table_summary", "artifact_summary"}
                                                 and re.search(r"rows|bytes|regular_files|^counts|^elf_headers", key, re.I))):
                                    findings.append((member, f"{key}={text}"))
                            else:
                                limitations.append(f"{member}: scalar {key} too large for a key-data record")
                    flatten(parsed)
                    structured.append(member)
                    outcome_count += sum(1 for m, i, k, key, v in values[start:] if re.search(r"status|verdict|pass|fail|admit|mismatch", key, re.I))
                    continue
            elif base.endswith((".csv", ".tsv")):
                if "[preview omits middle]" not in content:
                    table = list(csv.reader(io.StringIO(content), delimiter="\t" if base.endswith(".tsv") else ","))
                    if table:
                        header = table[0]
                        values.append([member, 0, "table", "rows_excluding_header", str(len(table)-1)])
                        for i, cells in enumerate(table[1:], 1):
                            values.append([member, i, "table_row", "columns", json.dumps(dict(zip(header, cells)), ensure_ascii=False)])
                        findings.append((member, f"Recorded table columns: {', '.join(header[:20])}; see the linked CSV"))
                        structured.append(member)
                        outcome_count += int(any(re.search(r"status|verdict|pass|fail|admit|result", h, re.I) for h in header))
                        continue
            if kind == "log_key_counts":
                log_lines = []
                for first, last, count, text in json.loads(content):
                    log_lines.append([first, text])
                    if count > 1:
                        values.append([member, first, "repeated_observation", "occurrences", str(count)])
                        values.append([member, first, "repeated_observation", "last_source_line", str(last)])
            elif kind == "log_key_lines":
                log_lines = json.loads(content)
            else:
                content = ANSI.sub("", content).replace("\r", "\n")
                log_lines = enumerate(content.splitlines(), 1)
            for no, line in log_lines:
                line = line.strip()
                if not line or line == "[preview omits middle]":
                    continue
                is_input = bool(re.search(r"command|identity|version|kernel-head", base)) or bool(re.search(r"Program arguments:|Linux version|clang version|qemu-system.*-enable-kvm", line))
                is_summary = bool(re.search(r"summary|result|verdict|exit.code|divergence", base))
                significant = bool(IMPORTANT.search(line) or re.search(
                    r"(?:[A-Za-z]+Error|[A-Za-z]+Exception):|Segmentation fault|Bus error|Aborted \(core dumped\)", line))
                if not key_log_line(member, line, base):
                    continue
                # Do not turn an IR dump, a compiler stack trace or a boot
                # configuration line into an execution conclusion.
                if len(line.encode()) > 16000:
                    limitations.append(f"{member}: oversized observation omitted")
                    continue
                values.append([member, no, "observation", "text", line])
                if line.startswith("{"):
                    try:
                        summary = json.loads(line)
                    except json.JSONDecodeError:
                        summary = None
                    if isinstance(summary, dict):
                        for key, value in summary.items():
                            if isinstance(value, (str, int, float, bool)) or value is None:
                                values.append([member, no, "json_log_field", key,
                                               value if isinstance(value, str) else json.dumps(value)])
                for key, value in re.findall(r'([A-Za-z_][\w.-]*)=("[^"]*"|[^\s]+)', line):
                    values.append([member, no, "field", key, value])
                if is_input and ("command" in base or re.search(r"Program arguments:|Linux version|clang version|kernel-head", line)):
                    inputs.append(f"`{member}`: {line}")
                if significant or is_summary:
                    displayed = line
                    if re.search(r'"rows"\s*:', line):
                        try:
                            metadata = json.loads(line)
                        except json.JSONDecodeError:
                            metadata = None
                        if isinstance(metadata, dict) and "rows" in metadata:
                            displayed = "Table report recorded in the linked CSV."
                            if metadata.get("error"):
                                displayed += " Reported error: " + str(metadata["error"])
                            if metadata.get("status"):
                                displayed += " Reported status: " + str(metadata["status"])
                    findings.append((member, displayed))
                    outcome_count += 1
        if not values:
            values.append([name, 0, "scope", "outcomes", "no result observations extracted"])
        if not data["members"]:
            limitations.append("No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.")
        # Each CSV is independently below the operator's 1 MB limit.
        extract_paths = []
        chunk = io.StringIO()
        writer = csv.writer(chunk, lineterminator="\n")
        writer.writerow(["member", "line_in_preview", "record", "key", "value"])
        chunk_bytes = len(chunk.getvalue().encode())
        def save_chunk():
            path = DATA / f"{name}.{len(extract_paths)+1:03d}.csv"
            path.write_text(chunk.getvalue())
            assert path.stat().st_size <= 1_000_000
            extract_paths.append(path.relative_to(ROOT).as_posix())
            created.append(path.relative_to(ROOT).as_posix())
        for value in values:
            cell = io.StringIO()
            csv.writer(cell, lineterminator="\n").writerow(value)
            encoded = cell.getvalue()
            encoded_size = len(encoded.encode())
            if chunk_bytes + encoded_size > 950_000:
                save_chunk()
                chunk = io.StringIO()
                writer = csv.writer(chunk, lineterminator="\n")
                writer.writerow(["member", "line_in_preview", "record", "key", "value"])
                chunk_bytes = len(chunk.getvalue().encode())
            writer.writerow(value)
            chunk_bytes += encoded_size
        save_chunk()
        refs = [p for p in row["references"].split(";") if p]
        refs.sort(key=lambda p: (p.startswith("docs/lessons/"), p in ("docs/algorithm.md", "docs/algorithm/STATUS.md"), not p.endswith("README.md"), p))
        contexts = []
        bare = re.sub(r"\.tar\.(gz|xz)$", "", name)
        for document in refs:
            if document not in document_cache:
                document_cache[document] = subprocess.check_output(["git", "show", "HEAD:" + document], cwd=ROOT).decode(errors="replace")
            content = document_cache[document]
            paragraphs = content.split("\n\n")
            matches = [i for i, p in enumerate(paragraphs) if bare in p or name in p]
            if matches:
                i = matches[0]
                paragraph = paragraphs[i]
                if len(paragraph.strip()) < 240:
                    paragraph = "\n\n".join(paragraphs[max(0, i-1):i+2])
                contexts.append((document, paragraph))
            if len(contexts) >= 1:
                break
        lines = [f"# {name}", "", f"Recorded 2026-10-10 from `results/{name}`. "
                 f"Run date {row['date']} ({row['date_source']}); lane {row['lane']}. "
                 "Storage and raw availability are recorded in the [inventory](INDEX.md).", ""]
        if contexts:
            lines += ["The existing committed document records experiment context and inputs:", ""]
            for document, paragraph in contexts:
                # Context is a historical statement, not newly asserted truth.
                paragraph = paragraph.strip()
                if (re.search(r"\b[0-9][0-9,]*\s+rows?\b", paragraph, re.I)
                        or re.search(r"\.csv[^\n]*\b[0-9][0-9,]*\s+bytes?\b", paragraph, re.I)):
                    lines += [f"Experiment context and CSV data: [{document}](../../../{document}).", ""]
                    continue
                if len(paragraph) > 1600:
                    paragraph = paragraph[:1600] + " [context excerpt ends]"
                paragraph = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", paragraph)
                lines += [f"From [{document}](../../../{document}):", "", *["> " + s for s in paragraph.splitlines()], ""]
        else:
            lines += ["No committed document mentioning this exact run was found. The entry was inspected "
                      "as a retained experiment artifact; its named subject is " + bare.replace("-", " ") + ". "
                      "The commands, tables and diagnostics below define the recoverable scope.", ""]
        unique_inputs = list(dict.fromkeys(inputs))
        if unique_inputs:
            lines += ["Recorded command/input/tool observations:", ""]
            lines += ["- " + s.replace("\n", " ")[:600] for s in unique_inputs[:3]] + [""]
        else:
            lines += ["No explicit invocation was recovered from the selected text; the existing analysis and "
                      "member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.", ""]
        # Deduplicate only the displayed observations; CSV retains repetitions
        # and separates source members, so reruns and failures remain visible.
        distinct = list(dict.fromkeys(findings))
        failure = [(m, s) for m, s in distinct if re.search(r"FAIL|error:|fatal|rejected|mismatch|not allowed|divergence", s, re.I)]
        failure.sort(key=lambda item: ("ACPI Error" in item[1], "BTF loading error" in item[1]))
        shown = list(dict.fromkeys(failure[:2] + distinct[:3] + distinct[-3:]))
        if shown:
            lines += ["Observed results (source statements, including failed attempts):", ""]
            lines += [f"- `{m}`: {s.replace(chr(10), ' ')[:640]}" for m, s in shown] + [""]
            lines += ["The linked CSV extracts retain observations, fields and table summaries. "
                      "These observations establish the recorded "
                      "outputs for the named inputs; counts of log lines are not counts of independent experiments. "
                      "Success tokens and process exits keep their original meaning and do not replace the workload oracle.", ""]
        else:
            lines += ["No admission or execution outcome was recoverable from the selected retained text. "
                      "The extract records the available input/storage facts; it cannot support a successful experiment claim.", ""]
        if row["date"][:10] < "2026-10-06":
            lines += ["Current assessment: the observed outputs remain historical facts for this source/tool/image "
                      "combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier "
                      "semantics from this era are retired by [the current design](../../design.md). "
                      "A result using those mechanisms is not current compiler admission or an eBPF kernel boot. "
                      "No fresh execution or current-version equivalence is inferred here.", ""]
        else:
            lines += ["Current assessment: this retains the recorded result, not a rerun of today's compiler. "
                      "Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. "
                      "The observations do not enlarge the original experiment's claim or establish whole-kernel boot, "
                      "universal interleavings or a proof of semantic equivalence.", ""]
        coordinate = ("Logs were streamed in full and selected key lines retain their source line numbers. "
                      if data.get("inspection_version", 1) >= 6 else
                      "Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. "
                      if data.get("inspection_version", 1) >= 2 else
                      "Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. ")
        lines += [f"Inspection listed {len(data['members']):,} regular files and read "
                  f"{len(data['observations']):,} selected text members. Images, IR, BTF and objects were not copied. "
                  + coordinate +
                  "They preserve key observations rather than large raw logs.", ""]
        if data.get("inspection_version", 1) >= 8:
            lines += ["Identical selected lines within one log are stored once with occurrence count and "
                      "first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. "
                      "The extract does not preserve the ordering of identical repetitions.", ""]
        if data.get("inspection_version", 1) >= 9:
            lines += ["Stored artifact counts and ELF header classifications are build/input diagnostics. "
                      "They do not establish stock admission or guest execution; missing invocation and outcome logs "
                      "remain missing. No object instructions, images or canonical input bytes were copied.", ""]
        lines += ["Key-data format revision: 2.", "", f"Reader inspection version: {data.get('inspection_version', 1)}.", ""]
        if data.get("table_format_revision"):
            lines += [f"Table format revision: {data['table_format_revision']}.", ""]
        if limitations:
            lines += ["Extraction limitations (current raw availability is recorded in the inventory):", ""]
            unique = list(dict.fromkeys(limitations))
            lines += ["- " + s for s in unique[:8]] + [""]
            if len(unique) > 8:
                lines += [f"{len(unique):,} limitations in total; large-text/table limitations are recorded in the CSV. "
                          "The displayed list is abbreviated.", ""]
        if refresh:
            lines += ["This review streamed the retained raw again after the reader correction. "
                      "It replaces the earlier bounded extract; the earlier report remains in Git history. "
                      "Any adjacent header-audit CSV records the correction to that earlier extract, "
                      "not a loss of the raw reread performed here.", ""]
        extract_paths.extend(supplements)
        lines += ["CSV extracts: " + ", ".join(f"[{Path(p).name}]({os.path.relpath(ROOT / p, DATA)})" for p in extract_paths) + ".", ""]
        report = DATA / (name + ".md")
        report.write_text("\n".join(line.rstrip() for line in lines))
        created.append(report.relative_to(ROOT).as_posix())
        row["analysis"] = report.relative_to(ROOT).as_posix() + (";" + ";".join(refs) if refs else "")
        row["extract"] = ";".join(extract_paths)
        has_inventory_result = any(kind == "json" and re.search(r"(?:^|\.)rows$|count|total|\.length$|^regular_files$", key, re.I)
                                   for member, number, kind, key, value in values)
        if limitations or (not outcome_count and not has_inventory_result):
            row["raw_status"] += " (further review retained)"
        for old_path in old_extracts:
            if old_path not in extract_paths:
                (ROOT / old_path).unlink(missing_ok=True)
                created.append(old_path)
        print(name, "recorded", len(values), "CSV rows;", len(limitations), "limitations", flush=True)
    changed = {row["run"]: row for row in rows if row["run"] in names}
    latest = read_inventory()
    write([changed.get(row["run"], row) for row in latest])
    Path("/tmp/ebpfos-da-created-paths.txt").write_text("\n".join(created) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["inventory", "inspect", "analyze"])
    parser.add_argument("runs", nargs="*")
    args = parser.parse_args()
    if args.command == "inventory":
        inventory()
    elif args.command == "inspect":
        inspect(args.runs)
    else:
        analyze(args.runs)
