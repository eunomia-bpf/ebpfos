"""Compare real fixture returns with the kernel verifier's logged R0 facts.

This checks the union of observed main-function exit states only when the log
does not prune paths before their exits. It does not claim coverage of
intermediate registers, memory effects, or an entire opcode family.
No code from this module is imported by the image or compiler paths.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import json
import os
from pathlib import Path
import re

MASK64 = (1 << 64) - 1
DEFAULTS = dict(smin=-(1 << 63), smax=(1 << 63)-1, umin=0, umax=MASK64,
                smin32=-(1 << 31), smax32=(1 << 31)-1, umin32=0, umax32=(1 << 32)-1)
NUMBER = r"-?(?:0x[0-9a-fA-F]+|[0-9]+)"


def signed(value, width):
    value &= (1 << width)-1
    return value-(1 << width) if value & (1 << (width-1)) else value


def scalar(text):
    """Decode the existing print_reg_state/print_scalar_ranges text exactly."""
    text = text.removeprefix("P")
    result = dict(DEFAULTS, value=0, mask=MASK64)
    if re.fullmatch(NUMBER, text):
        value = int(text, 0) & MASK64
        result.update(value=value, mask=0, umin=value, umax=value,
                      smin=signed(value, 64), smax=signed(value, 64),
                      umin32=value & 0xffffffff, umax32=value & 0xffffffff,
                      smin32=signed(value, 32), smax32=signed(value, 32))
        return result
    if not text.startswith("scalar(") or not text.endswith(")"):
        return None
    for match in re.finditer(r"((?:[su](?:min|max)(?:32)?=)+)(" + NUMBER + r")", text):
        value = int(match[2], 0)
        for name in match[1].rstrip("=").split("="):
            result[name] = signed(value, 32 if name.endswith("32") else 64) if name[0] == "s" else value
    match = re.search(r"var_off=\((" + NUMBER + r");\s*(" + NUMBER + r")\)", text)
    if match:
        result.update(value=int(match[1], 0) & MASK64, mask=int(match[2], 0) & MASK64)
    return result


def register_zero(line):
    match = re.search(r"\bR0(?:_[a-z]+)?=", line)
    if not match:
        return None
    start = match.end()
    end, depth = start, 0
    while end < len(line):
        char = line[end]
        if depth == 0 and char.isspace():
            break
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        end += 1
    return line[start:end]


def exits(log):
    states, r0 = [], None
    frame, unsupported = 0, set()
    validating = False
    saw_validation = False
    for line in log.splitlines():
        validation = re.match(r"Validating .* func#([0-9]+)\.\.\.", line)
        if validation:
            saw_validation = True
            validating = validation[1] == "0"
            r0, frame = None, 0
            if not validating:
                unsupported.add("subprogram trace requires a separate frame model")
            continue
        # The earlier topology, stack-use and liveness dumps contain EXITs too,
        # but no register facts. Only do_check's validation trace is evidence.
        if not validating:
            continue
        # State pruning proves safety without enumerating every possible
        # scalar return. A cached safe suffix can omit a different result's
        # EXIT, so its printed exit union is not a complete postcondition.
        if re.search(r": safe\s*$", line):
            unsupported.add("pruned control flow omits exit states")
            r0 = None
            continue
        tag = re.search(r"\bframe([0-9]+):", line)
        if line.startswith("from "):
            frame = int(tag[1]) if tag else 0
            r0 = None
        elif tag:
            frame = int(tag[1])
        if frame:
            unsupported.add("subprogram trace requires a separate frame model")
            continue
        # State appended after an instruction describes its output; a following
        # EXIT consumes that state. A full 'from' state supplies a fresh path.
        found = register_zero(line)
        if found is not None:
            r0 = scalar(found)
        if re.search(r"^\s*[0-9]+: \(95\) exit(?:\s|$)", line):
            if r0 is None:
                unsupported.add("exit without a scalar R0 state")
            elif r0 not in states:
                states.append(r0.copy())
    if not saw_validation:
        unsupported.add("missing state-validation trace")
    return states, sorted(unsupported)


def contains(state, value):
    value &= MASK64
    checks = dict(umin=value, umax=value, smin=signed(value, 64), smax=signed(value, 64),
                  umin32=value & 0xffffffff, umax32=value & 0xffffffff,
                  smin32=signed(value, 32), smax32=signed(value, 32))
    return (all(checks[name] >= state[name] if "min" in name else checks[name] <= state[name]
                for name in DEFAULTS) and
            (value & (MASK64 ^ state["mask"])) == state["value"])


def read(path):
    return gzip.decompress(path.read_bytes()).decode(errors="replace") if path.suffix == ".gz" else path.read_text()


def run(raw, output):
    raw, output = Path(raw), Path(output)
    output.mkdir(parents=True, exist_ok=True)
    text = read(raw/"run/check.stdout.gz")
    samples, skipped = {}, {}
    for line in text.splitlines():
        values = dict(re.findall(r"([a-z_]+)=([^ ]+)", line))
        if line.startswith("compare name="):
            samples.setdefault(values["name"], []).append(values)
        elif line.startswith("claim-skip name="):
            skipped[values["name"]] = values
    paths = sorted((raw/"run").glob("claims-*.log.gz"))

    def inspect(path):
        name = path.name.removeprefix("claims-").removesuffix(".log.gz")
        states, issues = exits(read(path))
        observations = samples.get(name, [])
        actual = [row for row in observations if row.get("status") == "0"]
        cpu_failures = len(observations)-len(actual)
        failures = [row for row in actual if states and not issues and
                    not any(contains(state, int(row["actual"])) for state in states)]
        constrained = all(state != dict(DEFAULTS, value=0, mask=MASK64) for state in states)
        status = ("verification-rejected" if name in skipped else
                  "cpu-invocation-failed" if cpu_failures else
                  "missing-cpu-samples" if not actual else
                  "unsupported-trace" if issues else
                  "missing-exit-state" if not states else
                  "excluded-real-value" if failures else
                  "contained" if constrained else "unconstrained")
        return dict(name=name, status=status, exit_states=len(states),
                    cpu_samples=len(actual), cpu_failures=cpu_failures, excluded=len(failures),
                    native_mismatches=sum(row["match"] != "1" for row in actual)), dict(
                        name=name, states=states, issues=issues, excluded=failures)

    with ThreadPoolExecutor(max_workers=os.cpu_count() or 1) as workers:
        records = list(workers.map(inspect, paths))
    rows = [row for row, _ in records]
    if rows:
        with (output/"returns.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    (output/"states.json").write_text(json.dumps([data for _, data in records], indent=2)+"\n")
    summary = dict(scope="unpruned main-function return traces; pruned paths and intermediate register/memory/family coverage pending",
                   definitions=len(rows), cpu_samples=sum(row["cpu_samples"] for row in rows),
                   statuses={status: sum(row["status"] == status for row in rows)
                             for status in sorted({row["status"] for row in rows})},
                   cpu_failures=sum(row["cpu_failures"] for row in rows),
                   excluded=sum(row["excluded"] for row in rows),
                   native_mismatches=sum(row["native_mismatches"] for row in rows))
    (output/"summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    print(json.dumps(summary, indent=2))
    return 1 if summary["excluded"] or summary["native_mismatches"] or summary["cpu_failures"] else 2 if not rows or not samples else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(run(args.raw, args.output))
