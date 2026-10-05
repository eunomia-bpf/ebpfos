#!/usr/bin/env python3
"""Join a selected cut load with raw guest diagnostics and typed-entry trial.

The decision class names describe the first observed barrier. A function can
have a second barrier after the first is removed. Libbpf failures have no
terminal verifier message and are kept in class c with their loader message.
"""

import argparse
import csv
from collections import Counter
from pathlib import Path
import re


PROCESSED = re.compile(r"^processed \d+ insns ")


def read_tsv(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def case_text(log, ident):
    # Console printk can split both human-readable case boundaries. Exact
    # libbpf object identities also delimit cases, including a later case
    # whose BEGIN and OBJECT lines were both interrupted. Never include its
    # terminal diagnostic in the preceding case.
    start = None
    offset = 0
    for line in log.splitlines(keepends=True):
        begin = re.search(r"F_CASE_BEGIN (\d+)__unit__closure", line)
        obj = re.search(r"^(?:OBJECT |libbpf: (?:loading object from|license of) )"
                        r"/objects/(\d+)__unit__closure\.o(?:\s|$)", line)
        marker = begin or obj
        if marker:
            current = marker.group(1)
            if start is not None and current != str(ident):
                return log[start:offset]
            if start is None and current == str(ident):
                start = offset
        if start is not None and re.search(
                r"F_CASE_END " + re.escape(str(ident)) + r"__unit__closure(?:\s|$)", line):
            return log[start:offset]
        offset += len(line)
    return log[start:] if start is not None else ""


def terminal(case):
    lines = [line.strip() for line in case.splitlines()]
    processed = [i for i, line in enumerate(lines) if PROCESSED.match(line)]
    if processed:
        index = processed[-1] - 1
        while index >= 0 and (not lines[index] or lines[index].startswith(
                ("old state:", "cur state:"))):
            index -= 1
        if index > 0 and lines[index].startswith("Caller passes invalid args into func#"):
            # Stock global-call checking appends this summary after the real
            # argument/type error. Preserve the observed cause, not the wrapper.
            cause = lines[index - 1]
            if cause.startswith(("access beyond", "cannot access ptr member",
                                 "arg#", "Arg#", "Global function ")) or \
                    re.match(r"R\d+ type=", cause):
                index -= 1
        return "verifier", lines[index] if index >= 0 else "verifier log truncated"

    open_fail = next((i for i, line in enumerate(lines) if line.startswith("OPEN_FAIL ")), None)
    if open_fail is not None:
        prefix = lines[:open_fail]
        candidates = [line for line in prefix if
                      "failed to find BTF for extern" in line or
                      "unsupported map linkage" in line or
                      "bad map relo" in line or
                      (line.startswith("libbpf:") and "failed" in line)]
        return "libbpf_open", candidates[-1] if candidates else lines[open_fail]

    for line in reversed(lines):
        if line.startswith("libbpf: extern ") and (
                "incompatible" in line or "not found" in line):
            return "libbpf_load", line
    for line in reversed(lines):
        if line.startswith("libbpf: prog ") and \
                "failed to find kernel BTF type ID" in line:
            # A typed entry can compile even when its attachment target has
            # no FUNC in this image. Preserve that cause, rather than the
            # later generic object-load cleanup message. No verifier ran.
            return "libbpf_load", line
    for line in reversed(lines):
        if line.startswith("libbpf:") and any(word in line for word in
                ("failed", "unsupported", "incompatible")) and \
                "failed (-22) to create BPF token" not in line:
            return "libbpf_load", line
    for line in reversed(lines):
        if line.startswith("LOAD_RESULT "):
            return "libbpf_load", line
    return "diagnostic", "guest case marker or terminal diagnostic missing"


def classify(kind, message, origin):
    if kind == "libbpf_open":
        if "failed to find BTF" in message:
            return "c", "missing_extern_btf", "native extern has no matching BTF VAR/FUNC", "I"
        if "unsupported map linkage" in message:
            return "c", "static_map_linkage", "generated map has unsupported ELF linkage", "I"
        if "bad map relo" in message:
            return "c", "bad_native_data_relocation", "native global or section relocation", "I"
        return "c", "libbpf_open_other", "ELF/BTF object open", "I"
    if kind == "libbpf_load" and "failed to find kernel BTF type ID" in message:
        return "c", "missing_entry_btf", "typed entry target has no matching image BTF FUNC", "F"
    if kind != "verifier":
        return "c", "libbpf_load_or_diagnostic", "loader or interrupted guest diagnostic", "I"
    if ("calling kernel function " in message or
            "ction _raw_spin_lock" in message) and "is not allowed" in message:
        return "c", "native_kfunc_permission", "native direct import without kfunc authority", "U"
    if "not registered as a KOperation" in message:
        return "c", "koperation_permission", "effect import has no allowed KOperation contract", "U"
    if "invalid mem access 'scalar'" in message:
        if origin == "compiler_arena_pointer":
            return "c", "generated_arena_scalar", (
                "compiler-generated arena scratch address remains scalar after allocation"), "V"
        return "a", "scalar_dereference", origin or "diagnostic map-backed pointer root", "V"
    if re.search(r"type=(?:scalar|map_value) expected=percpu", message):
        return "a", "percpu_pointer_provenance", origin or "per-CPU pointer copied into map or scalar entry", "V"
    if "pointer type UNKNOWN" in message:
        return "a", "unknown_effect_pointer", "effect argument loses source pointer type", "V"
    if "math between map_value pointer" in message:
        return "a", "map_pointer_arithmetic", "diagnostic map-backed argument arithmetic", "V"
    if re.search(r"ptr_\w+ invalid (?:negative access|variable offset)", message) or \
            "access beyond struct" in message or \
            "access beyond the end of member" in message or \
            "cannot access ptr member" in message:
        return "a", "typed_container_offset", "container-of or byte-offset struct access", "V"
    if "invalid mem access 'rcu_ptr_or_null_'" in message:
        return "b", "nullable_rcu_dereference", "source relies on a nonnull RCU pointer without a proved guard", "V"
    if "only read is supported" in message or "rdonly" in message or \
            "!read_ok" in message:
        return "b", "native_readonly_access", "source writes or reads beyond stock pointer permissions", "V"
    if "infinite loop" in message or "unbounded" in message or \
            "outside of the allowed memory range" in message or \
            "negative, either use unsigned" in message or \
            "misaligned access" in message or "memory, len pair" in message:
        return "b", "bounds_or_loop", "source bound, range, alignment or loop proof", "V"
    if "bitwise operator" in message or "pointer arithmetic with" in message or \
            "math between" in message:
        return "b", "pointer_integer_operation", "source pointer tagging or integer pointer arithmetic", "V"
    if "unmatched attempt to enable preemption" in message:
        return "b", "preemption_scope", "source effect scope", "V"
    if "map is exclusively owned" in message:
        return "c", "map_ownership", "BPF map ownership or lifetime", "U"
    if re.search(r"fd \d+ is not pointing to valid bpf_map", message):
        return "c", "invalid_map_fd", "map relocation or loader supplied an invalid map FD", "I"
    if "known opcode" in message:
        return "c", "invalid_bpf_form", "indirect function pointer emitted as BPF callx", "V"
    if "R11 is invalid" in message:
        return "c", "invalid_bpf_form", "LLVM stack snapshot emitted as pseudo-register R11", "V"
    if "last insn is not an exit" in message:
        return "c", "invalid_bpf_form", "diagnostic entry ends after a helper call", "V"
    if "variable args is unsupported" in message or \
            "return type STRUCT is unsupported" in message or \
            "Caller passes invalid args" in message or \
            "must point to scalar" in message:
        return "c", "unsupported_call_abi", "native import ABI is unsupported", "I"
    return "c", "other_verifier_or_interleaved", "non-type or interleaved verifier diagnostic", "I"


def entry_effect(ident, message, typed, typed_coverage, origin):
    attempt = typed_coverage.get(ident)
    if attempt is None:
        return "not_measured", "-", "-", "-"
    if attempt["bpf_codegen"] != "pass":
        return "typed_entry_compile_failed", "-", "codegen", "typed_entry_compile_failed"
    result = typed.get(ident)
    if result is None:
        return "typed_entry_log_not_extracted", "-", "diagnostic", "typed_entry_log_missing"
    detail = result["fentry_error"] or "-"
    if attempt["verified"] == "pass":
        return "typed_entry_admitted", detail, "admitted", "admitted"
    if detail == "-":
        return "typed_entry_failed_diagnostic_missing", detail, "diagnostic", "typed_entry_log_missing"
    kind = result.get("terminal_kind") or (
        "libbpf_load" if detail.startswith(("libbpf:", "LOAD_RESULT")) else "verifier")
    next_decision, next_cluster, _, _ = classify(kind, detail, origin)
    return (("same_rejection_no_admission" if detail == message else
             "changed_rejection_no_admission"), detail, next_decision, next_cluster)


def typed_guest_diagnostics(coverage):
    """Read terminal diagnostics directly from the matching-image typed run."""
    logs = {}
    details = {}
    for ident, row in coverage.items():
        if row["bpf_codegen"] != "pass":
            continue
        guests = [Path(part) for part in row["evidence"].split(";")
                  if part.endswith("guest.log")]
        if not guests:
            continue
        guest = guests[-1]
        if guest not in logs:
            logs[guest] = guest.read_text(errors="replace")
        kind, message = terminal(case_text(logs[guest], ident))
        details[ident] = {"fentry_error": message, "terminal_kind": kind}
    return details


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selection", type=Path, required=True)
    parser.add_argument("--load", type=Path, required=True)
    parser.add_argument("--typed", type=Path,
                        help="older pre-extracted typed diagnostics; omit to parse the typed guest logs")
    parser.add_argument("--typed-coverage", type=Path, required=True)
    parser.add_argument("--origins", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    selected = {row["id"]: row for row in read_tsv(args.selection)}
    typed_coverage = {row["id"]: row for row in read_tsv(args.typed_coverage)}
    typed = ({row["id"]: row for row in read_tsv(args.typed)} if args.typed else
             typed_guest_diagnostics(typed_coverage))
    origins = {row["id"]: row["origin"] for row in read_tsv(args.origins)}
    logs = {}
    rows = []
    for load in read_tsv(args.load):
        if load["verified"] != "fail":
            continue
        ident = load["id"]
        if selected[ident]["bpf_codegen"] != "pass":
            raise ValueError(f"rejected case {ident} has no compiled object")
        guest = load["guest"]
        log_path = args.load.parent / f"guest-{guest}" / "guest.log"
        if guest not in logs:
            logs[guest] = log_path.read_text(errors="replace")
        kind, message = terminal(case_text(logs[guest], ident))
        decision, cluster, source_pattern, owner = classify(
            kind, message, origins.get(ident, ""))
        effect, typed_message, typed_decision, typed_cluster = entry_effect(
            ident, message, typed, typed_coverage, origins.get(ident, "")) if decision == "a" else ("-", "-", "-", "-")
        rows.append((ident, load["function"], selected[ident]["source"],
                     decision, owner, cluster, source_pattern, kind, message,
                     effect, typed_message, typed_decision, typed_cluster,
                     str(log_path)))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("id", "function", "source", "decision", "owner",
                         "cluster", "source_pattern", "terminal_kind",
                         "terminal_message", "typed_entry_effect",
                         "typed_entry_terminal", "typed_next_decision",
                         "typed_next_cluster", "guest_log"))
        writer.writerows(rows)
    print("rows=" + str(len(rows)),
          " ".join(f"{key}={count}" for key, count in
                   sorted(Counter(row[3] for row in rows).items())))
    print("clusters=" + repr(Counter(row[5] for row in rows).most_common()))


if __name__ == "__main__":
    main()
