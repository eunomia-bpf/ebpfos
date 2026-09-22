#!/usr/bin/env python3
"""An unreadable replacement transaction must not become an empty one.

The monitor reads 38 words of the successor's committed replacement
transaction.  A short read used to be replaced by 38 zeros -- which is exactly
the state a transaction that never committed has, so a failed read and a real
`epoch=0, commits=0, rollbacks=0` became the same observation.

The committed four-vCPU evidence shows that ambiguity is live, not theoretical:
results/selfhost-successor-busybox-echo-kvm-ee7-x5 reads all 38 words
successfully and every one of those counters is genuinely zero.  A zero-fill
on failure would have been indistinguishable from it.

These tests drive the monitor's own parser and the oracle literals; no KVM run
is required.
"""

import ast
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
MONITOR = ROOT / "scripts/run-selfhost-successor-publication-monitor.py"
EVIDENCE = ROOT / "results/selfhost-successor-busybox-echo-kvm-ee7-x5"

sys.dont_write_bytecode = True
sys.path.insert(0, str(MONITOR.parent))


def load_monitor():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "run_selfhost_successor_publication_monitor", MONITOR)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def committed_transaction_words() -> list[int]:
    """The 38 words the retained four-vCPU run actually read."""
    entries = json.loads((EVIDENCE / "runtime-entry-points.json").read_text())
    physical = entries["replacement_transaction_state_physical"]
    needle = format(physical, "x")
    for line in (EVIDENCE / "monitor.raw.ndjson").read_text().splitlines():
        value = json.loads(line).get("value")
        if not isinstance(value, dict):
            continue
        text = value.get("return")
        if not isinstance(text, str):
            continue
        if needle in text.replace("0x", "").lower():
            return [int(word, 16)
                    for word in re.findall(r"0x([0-9a-f]{16})", text)]
    raise AssertionError("no transaction read in the retained evidence")


def main() -> int:
    module = load_monitor()
    source = MONITOR.read_text(encoding="utf-8")

    # 1. The zero-fill is gone and both failure modes fail closed.
    assert "transaction_words = [0] * 38" not in source, (
        "a zero-filled transaction state is indistinguishable from an "
        "uncommitted one")
    assert "successor replacement transaction geometry is invalid" in source
    assert "successor replacement transaction state is unreadable" in source

    # 2. The parser really does return fewer than 38 words on a short read,
    #    so the length check is the thing that catches it.
    short = " ".join(f"0x{word:016x}" for word in range(10))
    assert len(module.parse_memory_qwords(short)) == 10
    full = " ".join(f"0x{word:016x}" for word in range(38))
    assert len(module.parse_memory_qwords(full)) == 38

    # 3. The retained run is the live instance: a successful 38-word read
    #    whose counters are all zero.  A zero-fill would have produced the
    #    identical vector.
    words = committed_transaction_words()
    assert len(words) == 38, f"retained evidence read {len(words)} words"
    epoch, commits, rollbacks, exact = words[3], words[34], words[35], words[36]
    assert (epoch, commits, rollbacks, exact) == (0, 0, 0, 0), (
        "the retained run's counters changed; update this pin deliberately: "
        f"epoch={epoch} commits={commits} rollbacks={rollbacks} "
        f"exact_rollback={exact}")

    # 4. The workload oracle reports the measured state instead of asserting
    #    the epoch switch and rollback are out of scope.
    tree = ast.parse(source)
    workload = None
    for node in ast.walk(tree):
        if not isinstance(node, ast.Dict):
            continue
        for key, value in zip(node.keys, node.values):
            if (isinstance(key, ast.Constant) and
                    key.value == "artifact_kind" and
                    isinstance(value, ast.Constant) and
                    value.value == "ebpfos-successor-workload-kvm-oracle"):
                workload = node
    assert workload is not None, "workload oracle literal is absent"
    names = {key.value for key in workload.keys
             if isinstance(key, ast.Constant) and isinstance(key.value, str)}
    assert "replacement_transaction_observed" in names, (
        "the workload oracle must carry the measured transaction state")
    assert "PRIOR_PUSHED_REGRESSION_NOT_GATED" not in source, (
        "the epoch switch and rollback are read from the successor's own "
        "state; they are no longer asserted out of scope")

    print("SELFHOST_SUCCESSOR_TRANSACTION_FAIL_CLOSED_PASS "
          f"retained_epoch={epoch} retained_commits={commits} "
          f"retained_rollbacks={rollbacks} retained_exact_rollback={exact}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
